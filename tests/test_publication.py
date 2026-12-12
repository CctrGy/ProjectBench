import io
import json
import zipfile
from pathlib import Path

from projectbench.publication import Publication, Publications


def project(client, root):
    value = client.post("/api/v1/projects", json={"name": "Prueba pública", "root_path": str(root)}).json()
    return value, "/api/v1/projects/" + value["id"] + "/publication"


def test_opt_in_and_deterministic_allowlist_export(client, project_root):
    _, endpoint = project(client, project_root)
    draft = client.get(endpoint).json()
    assert not draft["exists"] and not (project_root / ".web").exists()
    assert draft["publication"]["license"] is None
    assert client.get(endpoint + "/export").status_code == 400
    saved = client.put(endpoint, json={k: draft[k] for k in ("publication", "contents", "fingerprint")})
    assert saved.status_code == 200, saved.text
    (project_root / ".web/private.txt").write_text("private")
    first = client.get(endpoint + "/export")
    assert first.status_code == 200
    assert first.content == client.get(endpoint + "/export").content
    with zipfile.ZipFile(io.BytesIO(first.content)) as archive:
        assert set(archive.namelist()) == {".web/README.md", ".web/publication.json", *[".web/" + p for p in draft["contents"]]}
    assert client.put(endpoint, json={k: draft[k] for k in ("publication", "contents", "fingerprint")}).status_code == 409


def test_contract_and_identity(client, project_root):
    _, endpoint = project(client, project_root)
    draft = client.get(endpoint).json()
    body = {k: draft[k] for k in ("publication", "contents", "fingerprint")}
    body["publication"]["schema"] = 2
    assert client.put(endpoint, json=body).status_code == 422
    body["publication"]["schema"] = 1
    body["publication"]["secret"] = "no"
    assert client.put(endpoint, json=body).status_code == 422
    del body["publication"]["secret"]
    body["publication"]["project_id"] = "different"
    assert client.put(endpoint, json=body).status_code == 400
    assert not (project_root / ".web").exists()
    (project_root / ".project").mkdir(exist_ok=True)
    (project_root / ".project/projectbench.json").write_text(json.dumps({"id": "portable-identity"}))
    draft = client.get(endpoint).json()
    assert draft["publication"]["project_id"] == "portable-identity"


def test_paths_missing_assets_and_locales(client, project_root):
    _, endpoint = project(client, project_root)
    draft = client.get(endpoint).json()
    body = {k: draft[k] for k in ("publication", "contents", "fingerprint")}
    body["publication"]["assets"]["icon"] = "assets/../../secret.txt"
    assert client.put(endpoint, json=body).status_code == 400
    body["publication"]["assets"]["icon"] = "assets/missing.png"
    assert client.put(endpoint, json=body).status_code == 400
    body["publication"]["assets"]["icon"] = None
    body["publication"]["default_locale"] = "en"
    assert client.put(endpoint, json=body).status_code == 422
    assert not (project_root / ".web").exists()


def test_symlink_escape_is_rejected(client, project_root, tmp_path):
    import pytest
    _, endpoint = project(client, project_root)
    client.get(endpoint)
    web = project_root / ".web"
    web.mkdir()
    outside = tmp_path / "outside"
    outside.mkdir()
    try:
        (web / "content").symlink_to(outside, target_is_directory=True)
    except OSError:
        pytest.skip("El sistema no permite crear enlaces simbólicos")
    assert client.get(endpoint).status_code == 400
    assert not list(outside.iterdir())


def test_projectbench_publication_fixture_and_schema():
    root = Path(__file__).resolve().parent / "fixtures/projectbench-publication"
    value = Publication.model_validate_json((root / ".web/publication.json").read_bytes())
    manifest = json.loads((root / ".project/projectbench.json").read_text(encoding="utf-8"))
    assert value.project_id == manifest["id"]
    assert value.slug == "ProjectBench"
    assert value.distribution.selected_release is None
    assert value.license is None
    assert json.loads((root / "publication.schema.json").read_text(encoding="utf-8")) == Publication.model_json_schema()
    class Tools:
        def root(self, project_id):
            return {"id": manifest["id"]}, root
    assert Publications(Tools()).view(manifest["id"])["exists"]


def test_metadata_write_preserves_publication_identity(client, project_root):
    import uuid
    portable = str(uuid.uuid4())
    (project_root / ".project").mkdir()
    (project_root / ".project/projectbench.json").write_text(json.dumps({
        "format": "projectbench.project", "schema": 1, "id": portable,
        "name": "Portable", "kind": "software", "status": "active", "parts": [],
    }))
    value, endpoint = project(client, project_root)
    draft = client.get(endpoint).json()
    assert draft["publication"]["project_id"] == portable
    assert client.put(endpoint, json={k: draft[k] for k in ("publication", "contents", "fingerprint")}).status_code == 200
    preview = client.post("/api/v1/projects/" + value["id"] + "/metadata/write/preview",
                          json={"expected_revision": value["revision"]})
    assert preview.status_code == 200, preview.text
    assert preview.json()["plan"]["manifest"]["id"] == portable
    assert client.get(endpoint).status_code == 200


def test_real_assets_and_release_label_are_preserved(client, project_root):
    _, endpoint = project(client, project_root)
    draft = client.get(endpoint).json()
    web = project_root / ".web"
    assert client.put(endpoint, json={k: draft[k] for k in ("publication", "contents", "fingerprint")}).status_code == 200
    (web / "assets").mkdir()
    (web / "assets/icon.png").write_bytes(b"selected-public-image")
    draft = client.get(endpoint).json()
    body = {k: draft[k] for k in ("publication", "contents", "fingerprint")}
    body["publication"]["assets"]["icon"] = "assets/icon.png"
    body["publication"]["distribution"]["selected_release"] = {
        "tag": "v0.4.0-beta.2", "url": "https://example.org/release", "prerelease": True,
        "assets": [{"name": "original.zip", "url": "https://example.org/original.zip",
                    "platform": "Windows", "architecture": "x64", "hashes_url": None}],
    }
    result = client.put(endpoint, json=body)
    assert result.status_code == 200, result.text
    assert result.json()["publication"]["distribution"]["selected_release"]["tag"] == "v0.4.0-beta.2"
    with zipfile.ZipFile(io.BytesIO(client.get(endpoint + "/export").content)) as archive:
        assert archive.read(".web/assets/icon.png") == b"selected-public-image"
