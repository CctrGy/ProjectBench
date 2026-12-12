import pytest

from projectbench import file_io


@pytest.mark.parametrize("blocked", [1, 8])
def test_replacement_preserves_data_during_windows_reader_locks(tmp_path, monkeypatch, blocked):
    source, target = tmp_path / "new.tmp", tmp_path / "metadata.json"
    source.write_text("new", encoding="utf-8")
    target.write_text("old", encoding="utf-8")
    original, attempts = file_io.os.replace, []

    def replace(src, dst):
        attempts.append(True)
        if len(attempts) <= blocked:
            raise PermissionError("A reader still holds this file")
        return original(src, dst)

    monkeypatch.setattr(file_io.os, "replace", replace)
    monkeypatch.setattr(file_io.time, "sleep", lambda seconds: None)
    if blocked == 8:
        with pytest.raises(PermissionError):
            file_io.replace_file(source, target)
        assert target.read_text(encoding="utf-8") == "old" and source.exists()
    else:
        file_io.replace_file(source, target)
        assert target.read_text(encoding="utf-8") == "new" and not source.exists()
