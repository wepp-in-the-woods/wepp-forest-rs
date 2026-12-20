"""Small release boundary tests. No network, toolchain, credentials or real deposits."""
import copy
import hashlib
import io
from urllib.error import HTTPError
import json
from pathlib import Path
import subprocess
import tarfile
import tempfile
import unittest
from unittest.mock import patch
import zipfile

from release_candidate import TARGETS, save
from release_distribution import GITHUB, LICENSE, REPO, unpack, verify_public, verify_snapshot, version_doi
from release_fetch import check_receipt
from release_record import index, inspect, outstanding, require_release
from release_sidecars import finalize_pair
from release_source import check_revision, inventory, package, sha256, vendor


class DirectoryTest(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.path = Path(tmp.name)


class SourceTests(DirectoryTest):
    def test_bad_revision(self):
        with patch("release_source.run", return_value="a" * 40):
            with self.assertRaisesRegex(ValueError, "tested commit"):
                check_revision("wepp_forest_rs_260101", "b" * 40)

    def test_conflicting_cargo_config_survives(self):
        config = self.path / ".cargo/config"
        config.parent.mkdir()
        config.write_text("original")
        with self.assertRaisesRegex(ValueError, "configuration"):
            vendor(self.path)
        self.assertEqual(config.read_text(), "original")

    def test_missing_crate_wrong_digest_and_missing_license(self):
        (self.path / "Cargo.lock").write_text(
            '[[package]]\nname="local"\nversion="1"\nsource="registry"\nchecksum="123"\n')
        directory = self.path / "vendor"
        directory.mkdir()
        with self.assertRaisesRegex(ValueError, "missing vendored crates"):
            inventory(self.path)
        crate = directory / "local-1"
        crate.mkdir()
        (crate / "Cargo.toml").write_text('[package]\nname="local"\nversion="1"\nlicense="MIT"\n')
        save(crate / ".cargo-checksum.json", {"package": "other"})
        with self.assertRaisesRegex(ValueError, "mismatched crate"):
            inventory(self.path)
        save(crate / ".cargo-checksum.json", {"package": "123"})
        with self.assertRaisesRegex(ValueError, "review license"):
            inventory(self.path)
        (crate / "LICENSE").write_text("test license")
        self.assertEqual(inventory(self.path)[0]["license_files"], ["vendor/local-1/LICENSE"])

    def test_interrupted_vendor_leaves_no_package(self):
        def export_fixture(commit, folder):
            folder.mkdir()
            (folder / "Cargo.toml").write_text('[package]\nversion="1.3.1"\n')

        def interrupted(folder, *args):
            self.assertEqual(args[:3], ("cargo", "vendor", "--locked"))
            (folder / "vendor").mkdir()
            raise subprocess.CalledProcessError(1, args)

        with patch("release_source.check_revision"), patch("release_source.export", export_fixture), \
                patch("release_source.run", interrupted):
            with self.assertRaises(subprocess.CalledProcessError):
                package(TAG, "a" * 40, self.path / "source")
        self.assertEqual(list(self.path.iterdir()), [])

    def test_snapshot_checks_files_below_prefix(self):
        blob = hashlib.sha1(b"blob 1\0x", usedforsecurity=False).hexdigest()
        listing = f"100644 blob {blob}\tCargo.lock\0".encode()
        path = self.path / "snapshot.zip"
        with patch("release_distribution.subprocess.check_output", return_value=listing):
            for member, content in [("archive/Cargo.lock", b"x"), ("archive/Cargo.lock", b"y"),
                                    ("archive/extra", b"x"), ("archive/", b"")]:
                with zipfile.ZipFile(path, "w") as archive:
                    archive.writestr(member, content)
                if member == "archive/Cargo.lock" and content == b"x":
                    verify_snapshot(path, "f" * 40)
                else:
                    with self.assertRaises(ValueError):
                        verify_snapshot(path, "f" * 40)

    def test_archives_cannot_escape_staging(self):
        z = self.path / "bad.zip"
        with zipfile.ZipFile(z, "w") as archive:
            archive.writestr("stem/../../outside", "bad")
        t = self.path / "bad.tar.gz"
        with tarfile.open(t, "w:gz") as archive:
            member = tarfile.TarInfo("stem/link")
            member.type = tarfile.SYMTYPE
            member.linkname = "../../outside"
            archive.addfile(member)
        for path in (z, t):
            with self.assertRaises(ValueError):
                unpack(path, self.path / "dest", "stem")
        self.assertFalse((self.path / "outside").exists())


TAG = "wepp_forest_rs_260101"
DOI = "10.5281/zenodo.123"
CONCEPT = "10.5281/zenodo.122"


class DistributionTests(DirectoryTest):
    def test_zenodo_identity(self):
        valid = dict(id=123, doi=DOI, conceptdoi=CONCEPT, files=[dict(key="project.zip")],
                     metadata=dict(version=TAG, resource_type=dict(type="software"),
                                   license=dict(id=LICENSE), creators=[dict(name="Lew, Roger")],
                                   related_identifiers=[dict(identifier=GITHUB + "/tree/" + TAG)]))
        self.assertEqual(version_doi(valid, TAG, "1.3.2"), DOI)
        for key, value in (("version", "1.3.1"), ("license", dict(id="MIT")), ("creators", []),
                           ("related_identifiers", [dict(identifier="https://example.org/tree/" + TAG)])):
            invalid = copy.deepcopy(valid)
            invalid["metadata"][key] = value
            with self.assertRaisesRegex(ValueError, "Zenodo record"):
                version_doi(invalid, TAG, "1.3.2")
        for item in (dict(valid, doi=CONCEPT), dict(valid, files=[]), dict(valid, conceptdoi=DOI)):
            with self.assertRaises(ValueError):
                version_doi(item, TAG, "1.3.2")
        with self.assertRaisesRegex(ValueError, "1.3.2"):
            version_doi(valid, TAG, "1.3.1")

    def test_legacy_zenodo_license_requires_exact_spdx_confirmation(self):
        record = dict(id=123, doi=DOI, conceptdoi=CONCEPT, files=[dict(key="project.zip")],
                      metadata=dict(version=TAG, resource_type=dict(type="software"),
                                    license=dict(id="apgl-v3"), creators=[dict(name="Lew, Roger")],
                                    related_identifiers=[dict(identifier=GITHUB + "/tree/" + TAG)]))
        for doi, license_id in ((DOI, "agpl-3.0-only"), (CONCEPT, "agpl-3.0-only"),
                                (DOI, "agpl-3.0-or-later")):
            item = dict(id="123", pids=dict(doi=dict(identifier=doi)),
                        metadata=dict(rights=[dict(id=license_id, props=dict(scheme="spdx"))]))
            with patch("release_distribution.urllib.request.urlopen",
                       return_value=io.BytesIO(json.dumps(item).encode())) as get:
                if doi == DOI and license_id == "agpl-3.0-only":
                    self.assertEqual(version_doi(record, TAG, "1.3.2"), DOI)
                else:
                    with self.assertRaisesRegex(ValueError, "Zenodo"):
                        version_doi(record, TAG, "1.3.2")
                request, = get.call_args.args
                self.assertEqual(request.full_url, "https://zenodo.org/api/records/123")
                self.assertEqual(request.get_header("Accept"), "application/vnd.inveniordm.v1+json")

    def test_delayed_record_resumes_without_publishing(self):
        data = b"sample archive"
        record = dict(id=123, doi=DOI, conceptdoi=CONCEPT,
                      files=[dict(key="example.zip", checksum="md5:" + hashlib.md5(data).hexdigest())],
                      metadata=dict(version=TAG, resource_type=dict(type="software"),
                                    license=dict(id=LICENSE), creators=[dict(name="Lew, Roger")],
                                    related_identifiers=[dict(identifier=GITHUB + "/tree/" + TAG)]))
        source = dict(source_tag=TAG, package_version="1.3.2", source_url="https://example.org/source",
                      source_sha256=hashlib.sha256(b"source").hexdigest())
        landing = io.BytesIO()
        landing.url = "https://zenodo.org/records/123"
        responses = [HTTPError("test", 404, "pending", {}, None),
                     io.BytesIO(json.dumps(record).encode()), landing, io.BytesIO(data), io.BytesIO(b"source")]
        with patch("release_distribution.urllib.request.urlopen", side_effect=responses) as opener:
            with self.assertRaisesRegex(ValueError, TAG + r'.*retry the same release'):
                verify_public(123, source, self.path)
            self.assertNotIn("source_doi", source)
            self.assertEqual(verify_public(123, source, self.path).read_bytes(), data)
            self.assertEqual(source["source_doi"], DOI)
            self.assertEqual(opener.call_count, 5)

    def test_receipt_binds_download_to_run(self):
        save(self.path / "receipt.json", dict(native_run=5, source_commit="abc"))
        with self.assertRaisesRegex(ValueError, "different run"):
            check_receipt(self.path, dict(native_run=6, source_commit="abc"))

    def test_role_pair_validates_before_edit(self):
        q = dict(release_tag="260101", source_commit="a" * 40, package_version="1.3.2",
                 rustc="test", target=TARGETS[1])
        for role, suffix in (("watershed", ".exe"), ("hillslope", "_hill.exe")):
            binary = self.path / (TAG + suffix)
            binary.write_bytes(b"candidate")
            sidecar = binary.with_name(binary.name + ".json")
            save(sidecar, dict(q, schema="wepp-binary-release-metadata-v1", features={},
                               source_repo=REPO, binary_name=binary.name, binary_role=role,
                               sha256=sha256(binary), validation=dict(status="candidate")))
        q["binary_sha256"] = sha256(binary)
        binary.write_bytes(b"unexpected")
        with self.assertRaisesRegex(ValueError, "candidate mismatch"):
            finalize_pair(self.path, q, {}, rehearsal=True)
        first = self.path / (TAG + ".exe.json")
        self.assertEqual(json.loads(first.read_bytes())["validation"]["status"], "candidate")
        binary.write_bytes(b"candidate")
        # The 1.3.2 archive predates the required sediment declarations.
        for path in (first, sidecar):
            save(path, json.loads(path.read_bytes()) | {"package_version": "1.3.3"})
        with self.assertRaisesRegex(ValueError, "sediment"):
            finalize_pair(self.path, q | {"package_version": "1.3.3"}, {}, rehearsal=False)
        for path in (first, sidecar):
            original = json.loads(path.read_bytes())
            self.assertEqual(original["validation"], {"status": "candidate"})
            save(path, original | {"package_version": "1.3.2"})
        finalize_pair(self.path, q, dict(source_doi=DOI), rehearsal=False)
        for path in (first, sidecar):
            data = json.loads(path.read_bytes())
            self.assertEqual(data["source_doi"], DOI)
            self.assertEqual(data["sha256"], q["binary_sha256"])
            self.assertEqual(data["validation"], {"release_notes": TAG + "_release_notes.md"})

    def test_resume_upload_no_clobber(self):
        record = dict(source_tag=TAG, notes="notes.md", targets={})
        names = [TAG + "_source.tar.gz", "notes.md", "SHA256SUMS"]
        for name, key in zip(names, ("source_sha256", "notes_sha256", "checksums_sha256"), strict=True):
            (self.path / name).write_text(name)
            record[key] = sha256(self.path / name)
        assets = {names[0]: {"digest": "sha256:" + record["source_sha256"]}}
        self.assertEqual(outstanding(record, self.path, assets), names[1:])
        assets[names[1]] = {"digest": "sha256:conflict"}
        with self.assertRaisesRegex(ValueError, "public asset mismatch"):
            outstanding(record, self.path, assets)

    def test_preview_requires_public_source_doi_and_checked_tag(self):
        record = dict(source_tag=TAG, source_commit="a" * 40, package_version="1.3.2",
                      rehearsal=False, source_doi=DOI, concept_doi=CONCEPT,
                      source_url=GITHUB + "/source", zenodo_record="https://zenodo.org/api/records/123",
                      targets={}, notes="notes.md", snapshot_sha256=sha256(Path(__file__)))
        for target in TARGETS:
            (self.path / target).write_text(target)
            record["targets"][target] = dict(archive=target, sha256=sha256(self.path / target))
        source = TAG + "_source.tar.gz"
        for name, key in ((source, "source_sha256"), ("notes.md", "notes_sha256"),
                          ("SHA256SUMS", "checksums_sha256")):
            (self.path / name).write_text(name)
            record[key] = sha256(self.path / name)
        save(self.path / "record.json", record)
        release = dict(tag_name=TAG, draft=False, body=record["source_url"], assets=[])

        def response(data):
            return io.BytesIO(json.dumps(data).encode())

        with patch("release_record.check_revision"), patch("release_record.urllib.request.urlopen") as get, \
                patch("release_record.verify_public", return_value=Path(__file__)) as public:
            get.side_effect = [response(release)]
            with self.assertRaisesRegex(ValueError, "DOI links"):
                inspect(self.path, True)
            release["body"] += " https://doi.org/" + DOI
            get.side_effect = [response(release)]
            with self.assertRaisesRegex(ValueError, "restore public source"):
                inspect(self.path, True)
            release["assets"].append(dict(name=source, digest="sha256:" + record["source_sha256"]))
            get.side_effect = [response(release), response(dict(sha="b" * 40))]
            with self.assertRaisesRegex(ValueError, "public tag"):
                inspect(self.path, True)
            public.assert_not_called()
            get.side_effect = [response(release), response(dict(sha=record["source_commit"]))]
            with patch("builtins.print") as output:
                inspect(self.path, True)
                output.assert_called_once_with("Missing assets:", *sorted(TARGETS), "notes.md", "SHA256SUMS")
            public.assert_called_once()

    def test_only_verified_new_releases_in_index(self):
        record = dict(source_tag=TAG, package_version="1.3.2", rehearsal=False, verified_utc="test",
                      source_doi=DOI, concept_doi=CONCEPT, targets=dict.fromkeys(TARGETS),
                      release_url=GITHUB, source_url=GITHUB)
        for bad in (dict(record, rehearsal=True), dict(record, package_version="1.3.1"),
                    dict(record, source_doi=CONCEPT)):
            with self.assertRaises(ValueError):
                require_release(bad)
        page = self.path / "DOIS.md"
        page.write_text("<!-- verified versions -->\nstale\n<!-- end versions -->\n261219\n")
        (self.path / "records").mkdir()
        save(self.path / "records" / (TAG + ".json"), record)
        with self.assertRaisesRegex(ValueError, "stale"):
            index(self.path)
        index(self.path, write=True)
        index(self.path)
        self.assertIn(DOI, page.read_text())
        self.assertTrue(page.read_text().endswith("261219\n"))
