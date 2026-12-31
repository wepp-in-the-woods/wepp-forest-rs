"""Link F passes on the host before the container binds both scratch aliases."""

from histories import x

folder = x / "network/F/hills"
folder.mkdir(exist_ok=True, parents=True)
for hill in range(1, 602):
    home = x / "F" / str(hill)
    src = (home / "pass.hbp").resolve(strict=True)
    assert (home / "ok").is_file()
    dest = folder / f"H{hill}.hbp"
    if not dest.exists():
        dest.hardlink_to(src)
    assert dest.samefile(src)
