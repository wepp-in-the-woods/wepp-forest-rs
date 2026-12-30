"""Build a disposable overlay for the R10 integration test, never the application."""

import sys
from pathlib import Path

template = Path(sys.argv[1]).read_text()
setup = """
    from tests.nodb import test_forest_inputs as tests
    from wepp_runner.forest_release import digest
    from wepppy.soils.forest_rs import coverage, project
    frozen = coverage.catalog("/opt/catalog", kernel())
    PINS = replace(PINS, catalog=frozen.identity, builder_sha=digest(Path(kernel().__file__)))
    monkeypatch.setattr(tests, 'PINS', PINS)
    catalog = (frozen.pool, frozen.identity)
    resolve = evidence.resolve
    def capture(groups, pool):
        # Fixture contains one service body per key, preserving the raw rows.
        records = resolve(groups, pool)
        source = {g['mapunit'][0]['mukey']:g for g in groups}
        assert all(len(g['mapunit'])==1 for g in groups)
        return {k:(records[k],source[k]) for k in records}
    def offline(directory,hills,units,inventory,*args,**kwargs):
        combined = coverage.Units(inventory.catalog,{k:v[0] for k,v in units.items()},
                                 {k:v[1] for k,v in units.items()})
        coverage.build(directory,hills,combined,*args,**kwargs)
    monkeypatch.setattr(evidence,'resolve',capture)
    monkeypatch.setattr(project,'build',offline)
"""
cases = """
    units = job._read(Path("/opt/rs5-units.json"))
    meta = job._read(source / "metadata.json")
    def rerun():
        job.run(climate,soils,pins,catalog,job.admit(climate,soils,pins),
                threads=1,deadline=time.monotonic()+180,cancelled=lambda:False)
        return job.report(climate,soils,pins)
    summaries = []
    for key in ['61829','61859','61718','1652136','464804','69576']:
        tables=units['source'][key]
        body={k:meta[k] for k in evidence.IDENTITY}
        body.update(missing=[], tables=tables,counts={k:len(t) for k,t in tables.items()})
        plane=plan['hills']['1'][0]
        plane['weights_m2']={key:100}
        evidence.publish(source/'plan.json', plan)
        evidence.publish(source/'survey.json',[body])
        with pytest.raises(ValueError,match='Stale'):
            job.report(climate,soils,pins)
        report=rerun()
        row,=report['ofes']
        assert row['rock_area_fraction']==units['records'][key]['rock_pct']/100
        assert report['days']==731 and row['mukey']==key
        summaries.append(report)
        if key=='61829':
            plane.update(selected='998',effective='998',authority='manual')
            evidence.publish(source/'plan.json',plan)
            edited=rerun()
            now,=edited['ofes']
            for field in ('base_sha256','evidence_sha256','rock_area_fraction'):
                assert now[field]==row[field]
            assert now['soil_sha256']!=row['soil_sha256'] and now['authority']=='manual'
            summaries.append(edited)
            plane.update(selected='42',effective='42',authority='landcover')
            evidence.publish(source/'plan.json',plan)
            restored=rerun()
            assert all(restored[k]==report[k] for k in report if k!='generation')
    choice=climate.config_get_str("climate","observed_reconstruction")
    evidence.publish(Path('/opt/receipt')/f'cases-{choice}.json',summaries)
    old=(root/'current').read_bytes()
    body['counts']['component']+=1
    evidence.publish(source/'survey.json',[body])
    with pytest.raises(ValueError,match='incomplete survey projection'):
        rerun()
    evidence.publish(source/'survey.json',[dict(body,counts={k:len(t) for k,t in tables.items()})])
    assert job.report(climate,soils,pins)==report
"""
a = template.index("    catalog = evidence.catalog(")
b = template.index("    recipe =", a)
c = template.index('    plan["hills"]["1"][0]["weights_m2"]')
d = template.index('    assert (root / "current").read_bytes() == old', c)
print(
    (template[:a] + setup + template[b:c] + cases + template[d:]).replace(
        'job.current(climate)["passes"] == result["hbp"]',
        'job.current(climate)["passes"] == report["hbp"]',
    )
)
