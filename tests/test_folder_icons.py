import json
import shutil
from pathlib import Path

from projectbench.folder_icons import ASSETS, apply_folder_icons


def test_portable_icons_repeat_and_preserve_foreign_customization(tmp_path):
    root = tmp_path / "project"
    (root / ".docs/api").mkdir(parents=True)
    (root / ".hardware").mkdir()
    foreign = root / ".hardware/desktop.ini"
    foreign.write_text("[.ShellClassInfo]\nIconFile=my-own.ico\n")
    (root / "firmware/.docs").mkdir(parents=True)
    (root / "firmware/.git").mkdir()
    result = apply_folder_icons(root)
    assert set(result["applied"]) == {".project", ".docs", ".docs/api"}
    assert len(result["skipped"]) == 1 and not result["errors"]
    assert "my-own.ico" in foreign.read_text()
    assert list((root / "firmware/.docs").iterdir()) == []
    ini = root / ".docs/api/desktop.ini"
    original = ini.read_bytes()
    assert apply_folder_icons(root)["errors"] == []
    assert ini.read_bytes() == original
    copied = tmp_path / "moved"
    shutil.copytree(root, copied)
    for folder in (".project", ".docs", ".docs/api"):
        text = (copied / folder / "desktop.ini").read_text(encoding="utf-16")
        reference = next(line.split("=", 1)[1] for line in text.splitlines() if line.startswith("IconFile="))
        icon = copied / folder / Path(reference.replace("\\", "/"))
        assert icon.resolve().is_relative_to(copied) and icon.is_file()


def test_catalog_has_valid_packaged_assets():
    catalog = json.loads((ASSETS / "catalog.json").read_text(encoding="utf-8"))
    for kind in catalog["paths"].values():
        definition = catalog["types"][kind]
        assert (ASSETS / definition["ico"]).read_bytes().startswith(b"\0\0\1\0")
        assert "<svg" in (ASSETS / definition["svg"]).read_text()


def test_custom_sections_use_catalog_icons_without_touching_git(tmp_path):
    root = tmp_path / "project"
    (root / ".notes").mkdir(parents=True)
    (root / ".git").mkdir()
    result = apply_folder_icons(root, [{"path": ".notes", "icon": "guides"}, {"path": ".GIT", "icon": "data"}])
    assert ".notes" in result["applied"]
    assert "guides.ico" in (root / ".notes/desktop.ini").read_text(encoding="utf-16")
    assert list((root / ".git").iterdir()) == []
