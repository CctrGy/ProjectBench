import json
import subprocess

from projectbench.project_identity import numeric_version


def register(client, root, **extra):
    response = client.post(
        "/api/v1/projects", json={"name": "Proyecto portable", "root_path": str(root), **extra}
    )
    assert response.status_code == 201, response.text
    return response.json()


def git(root, *args):
    return subprocess.run(["git", "-C", str(root), *args], check=True, capture_output=True)


def make_repository(root):
    git(root, "init")
    git(root, "config", "user.name", "Prueba local")
    git(root, "config", "user.email", "qa@example.invalid")
    (root / "VERSION").write_text("0.1.1\n", encoding="utf-8")
    git(root, "add", ".")
    git(root, "commit", "-m", "Version inicial")
    git(root, "tag", "v0.1.1")


def apply_metadata(client, project, action, key):
    endpoint = f"/api/v1/projects/{project['id']}/metadata/{action}"
    body = {"expected_revision": project["revision"]}
    preview = client.post(endpoint + "/preview", json=body)
    assert preview.status_code == 200, preview.text
    headers = {"Idempotency-Key": key, "X-Confirmation-Token": preview.json()["confirmation_token"]}
    response = client.post(endpoint, json=body, headers=headers)
    assert response.status_code == 200, response.text
    return endpoint, body, headers, response.json()


def test_detection_reads_tracked_and_working_versions_without_changing_registered(client, project_root):
    make_repository(project_root)
    value = register(client, project_root)
    endpoint = f"/api/v1/projects/{value['id']}/identity"
    identity = client.get(endpoint).json()["versions"]
    assert identity["proposed"] == {"a": 0, "b": 1, "c": 1} and not identity["conflict"]
    assert any(candidate["source"].startswith("Git") for candidate in identity["candidates"])
    (project_root / "VERSION").write_text("0.2.0\n", encoding="utf-8")
    identity = client.get(endpoint).json()["versions"]
    assert identity["conflict"] and identity["proposed"] is None
    assert any(candidate["source"].endswith("@ HEAD") for candidate in identity["candidates"])
    assert client.get(f"/api/v1/projects/{value['id']}").json()["version"] is None
    assert numeric_version("256.1.1") is None
    assert numeric_version({"a": True, "b": 0, "c": 1}) is None
    assert numeric_version("v255.255.255") == {"a": 255, "b": 255, "c": 255}
    assert numeric_version("0.3.4-alpha.8") == {"a": 0, "b": 3, "c": 4}


def test_manifest_write_is_confirmed_idempotent_and_preserves_legacy(client, project_root):
    folder = project_root / ".project"
    folder.mkdir()
    legacy = folder / "project.json"
    legacy.write_text(
        json.dumps({"name": "Original ProjectDock", "id": "legacy-logical-id", "version": "0.1.1"}),
        encoding="utf-8",
    )
    original = legacy.read_bytes()
    value = register(client, project_root)
    automatic = (folder / "projectbench.json").read_bytes()
    endpoint = f"/api/v1/projects/{value['id']}/metadata/write"
    body = {"expected_revision": value["revision"]}
    assert client.post(endpoint, json=body, headers={"Idempotency-Key": "no-token"}).status_code == 409
    preview = client.post(endpoint + "/preview", json=body)
    assert preview.status_code == 200 and (folder / "projectbench.json").read_bytes() == automatic
    endpoint, body, headers, result = apply_metadata(client, value, "write", "write-once")
    assert result["written"]
    path = folder / "projectbench.json"
    first = path.read_bytes()
    assert client.post(endpoint, json=body, headers=headers).json() == result
    assert path.read_bytes() == first and legacy.read_bytes() == original
    assert json.loads(first)["format"] == "projectbench.project"


def test_manifest_import_creates_parts_without_overwriting_registered_versions(client, project_root):
    folder = project_root / ".project"
    folder.mkdir()
    path = folder / "projectbench.json"
    path.write_text(
        json.dumps(
            {
                "format": "projectbench.project",
                "schema": 1,
                "id": "portable-identity",
                "name": "Nombre desde archivo",
                "kind": "mixed",
                "content_types": ["software", "firmware"],
                "version": {"a": 1, "b": 2, "c": 3},
                "parts": [
                    {
                        "id": "firmware-logical-id",
                        "name": "Firmware",
                        "kind": "firmware",
                        "relative_path": "firmware",
                        "version": {"a": 4, "b": 5, "c": 6},
                    }
                ],
            }
        ),
        encoding="utf-8",
    )
    value = register(client, project_root, version={"a": 0, "b": 0, "c": 1})
    discovery = client.post("/api/v1/projects/discover", json={"root_path": str(project_root)}).json()
    assert discovery["found"] and discovery["name"] == "Nombre desde archivo"
    endpoint, body, headers, result = apply_metadata(client, value, "load", "load-once")
    assert result["versions_unchanged"]
    current = client.get(f"/api/v1/projects/{value['id']}").json()
    assert current["version"] == value["version"] and current["name"] == "Nombre desde archivo"
    assert len(current["parts"]) == 1 and current["parts"][0]["version"] is None
    assert set(current["content_types"]) == {"software", "firmware"}
    assert current["metadata"]["portable_id"] == "portable-identity"
    assert client.post(endpoint, json=body, headers=headers).json() == result
    versions = client.get(f"/api/v1/projects/{value['id']}/identity").json()["versions"]
    assert any(
        candidate["scope"] == "part" and candidate["version"] == {"a": 4, "b": 5, "c": 6}
        for candidate in versions["candidates"]
    )


def test_changed_or_escaping_manifest_is_rejected(client, project_root):
    folder = project_root / ".project"
    folder.mkdir()
    path = folder / "projectbench.json"
    data = {"format": "projectbench.project", "schema": 1, "name": "Portable"}
    path.write_text(json.dumps(data), encoding="utf-8")
    value = register(client, project_root)
    endpoint = f"/api/v1/projects/{value['id']}/metadata/load"
    body = {"expected_revision": value["revision"]}
    preview = client.post(endpoint + "/preview", json=body).json()
    data["name"] = "Modificado fuera de ProjectBench"
    path.write_text(json.dumps(data), encoding="utf-8")
    assert (
        client.post(
            endpoint,
            json=body,
            headers={"Idempotency-Key": "changed", "X-Confirmation-Token": preview["confirmation_token"]},
        ).status_code
        == 409
    )
    data["parts"] = [{"name": "Fuera", "relative_path": "../outside"}]
    path.write_text(json.dumps(data), encoding="utf-8")
    assert client.post(endpoint + "/preview", json=body).status_code == 400
    assert client.get(f"/api/v1/projects/{value['id']}").json()["name"] == value["name"]


def test_git_big_picture_produces_themed_svg_and_png(client, project_root):
    make_repository(project_root)
    git(project_root, "branch", "feature")
    git(project_root, "config", "big-picture.viewer", "this-must-not-be-executed")
    value = register(client, project_root)
    endpoint = f"/api/v1/projects/{value['id']}/git-graph"
    graph = client.get(endpoint)
    assert graph.status_code == 200 and graph.json()["available"], graph.text
    image = client.get(graph.json()["svg_url"])
    assert image.status_code == 200 and image.headers["content-type"].startswith("image/svg+xml")
    assert "sandbox" in image.headers["content-security-policy"]
    assert "#d0f58a" in image.text and "#101513" in image.text and "Segoe UI" in image.text
    assert "v0.1.1" in image.text and "feature" in image.text
    png = client.get(graph.json()["png_url"])
    assert png.content.startswith(b"\x89PNG\r\n\x1a\n")


def test_mixed_content_is_derived_consistently_in_list_and_detail(client, project_root):
    value = register(client, project_root, status="inactive", metadata={"content_types": ["software", "web"]})
    client.post(
        f"/api/v1/projects/{value['id']}/parts",
        json={"name": "Chip", "kind": "firmware", "relative_path": "firmware"},
    )
    detail = client.get(f"/api/v1/projects/{value['id']}").json()
    listing = client.get("/api/v1/projects?status=inactive").json()["items"][0]
    assert set(detail["content_types"]) == {"software", "web", "firmware"}
    assert detail["content_types"] == listing["content_types"] and listing["parts_count"] == 1


def test_classification_separates_domains_deliverables_and_languages(client, project_root):
    value = register(
        client,
        project_root,
        metadata={
            "classification": {
                "domains": ["software"],
                "deliverables": ["desktop"],
                "languages": ["Python", "python"],
            }
        },
    )
    assert value["classification"] == {
        "domains": ["software"],
        "deliverables": ["desktop"],
        "languages": ["Python"],
    }
    endpoint = f"/api/v1/projects/{value['id']}"
    part = client.post(
        endpoint + "/parts",
        json={
            "name": "Sensor",
            "relative_path": "sensor",
            "kind": "firmware",
            "metadata": {"classification": {"languages": ["C++"]}},
        },
    ).json()
    pcb = client.post(
        endpoint + "/parts", json={"name": "Placa", "relative_path": "pcb", "kind": "pcb"}
    ).json()
    expected = {
        "domains": ["software", "hardware"],
        "deliverables": ["desktop", "firmware", "pcb"],
        "languages": ["Python", "C++"],
    }
    detail = client.get(endpoint).json()
    assert detail["classification"] == expected
    assert client.get("/api/v1/projects").json()["items"][0]["classification"] == expected
    assert part["classification"]["domains"] == ["software"]
    # Updating a kind through the API also changes its domain; obsolete metadata cannot pin it.
    client.patch(f"/api/v1/parts/{pcb['id']}", json={"expected_revision": pcb["revision"], "kind": "web"})
    detail = client.get(endpoint).json()
    assert detail["classification"]["domains"] == ["software"]
    assert "pcb" not in detail["classification"]["deliverables"]
    assert detail["metadata"]["classification"]["deliverables"] == ["desktop"]


def test_classification_metadata_roundtrip_preserves_project_and_part_scopes(client, project_root):
    value = register(
        client,
        project_root,
        metadata={
            "classification": {"domains": ["software"], "deliverables": ["web"], "languages": ["JavaScript"]}
        },
    )
    endpoint = f"/api/v1/projects/{value['id']}"
    client.post(
        endpoint + "/parts",
        json={
            "name": "Firmware",
            "relative_path": "firmware",
            "kind": "firmware",
            "metadata": {"classification": {"languages": ["C++", "C"]}},
        },
    )
    apply_metadata(client, value, "write", "classified-write")
    manifest = json.loads((project_root / ".project/projectbench.json").read_text(encoding="utf-8"))
    assert manifest["classification"]["deliverables"] == ["web"]
    assert manifest["parts"][0]["classification"]["languages"] == ["C++", "C"]
    discovery = client.post("/api/v1/projects/discover", json={"root_path": str(project_root)}).json()
    assert discovery["classification"]["languages"] == ["JavaScript", "C++", "C"]
    apply_metadata(client, value, "load", "classified-load")
    loaded = client.get(endpoint).json()
    assert loaded["classification"] == discovery["classification"]
    assert loaded["version"] is None and loaded["parts"][0]["version"] is None


def test_legacy_generic_software_does_not_imply_a_pc_program(client, project_root):
    value = register(client, project_root)
    assert value["classification"] == {"domains": ["software"], "deliverables": [], "languages": []}
    invalid = client.patch(
        f"/api/v1/projects/{value['id']}",
        json={
            "expected_revision": value["revision"],
            "metadata": {"classification": {"domains": ["firmware"]}},
        },
    )
    assert invalid.status_code == 422
    assert client.get(f"/api/v1/projects/{value['id']}").json()["revision"] == value["revision"]


def test_full_release_and_configurable_sources_are_preserved(client, project_root):
    root = project_root
    (root / 'pyproject.toml').write_text('[project]\nname="example"\nversion="0.3.4-alpha.8"\n', encoding='utf-8')
    (root / 'config').mkdir()
    (root / 'config' / 'release.json').write_text(json.dumps({'build': {'release': '0.3.4-beta.23'}}), encoding='utf-8')
    value = register(client, root)
    identity = client.get(f"/api/v1/projects/{value['id']}/identity").json()['versions']
    assert identity['detected'] == '0.3.4-alpha.8'
    endpoint = f"/api/v1/projects/{value['id']}/metadata/write"
    body = {'expected_revision': value['revision'], 'version_sources': [{'path': 'config/release.json', 'format': 'json', 'key': 'build.release'}]}
    preview = client.post(endpoint + '/preview', json=body)
    assert preview.status_code == 200, preview.text
    assert (root / '.project/projectbench.json').is_file()
    assert json.loads((root / '.project/projectbench.json').read_text(encoding='utf-8'))['version_sources'] == []
    result = client.post(endpoint, json=body, headers={'Idempotency-Key': 'configured-release', 'X-Confirmation-Token': preview.json()['confirmation_token']})
    assert result.status_code == 200, result.text
    identity = client.get(f"/api/v1/projects/{value['id']}/identity").json()['versions']
    assert identity['detected'] == '0.3.4-beta.23'
    assert identity['proposed'] == {'a': 0, 'b': 3, 'c': 4}
    assert client.get(f"/api/v1/projects/{value['id']}").json()['version'] is None


def test_custom_version_parsers_are_static_and_confined(client, project_root):
    from projectbench.project_identity import file_version
    assert file_version('release.dat', '1.2.3-beta.1', {'format': 'text'}) == '1.2.3-beta.1'
    assert file_version('info.toml', '[release]\nlabel="2.3.4"', {'format': 'toml', 'key': 'release.label'}) == '2.3.4'
    assert file_version('custom.py', 'raise RuntimeError("never executed")\nRELEASE="3.4.5"', {'format': 'python', 'key': 'RELEASE'}) == '3.4.5'
    assert file_version('custom.py', 'RELEASE=calculate()', {'format': 'python', 'key': 'RELEASE'}) is None
    outside = project_root.parent / 'private-version.txt'
    outside.write_text('9.9.9', encoding='utf-8')
    folder = project_root / '.project'
    folder.mkdir()
    (folder / 'projectbench.json').write_text(json.dumps({'name': 'Confined', 'version_sources': [{'path': '../private-version.txt', 'format': 'text'}]}), encoding='utf-8')
    value = register(client, project_root)
    identity = client.get(f"/api/v1/projects/{value['id']}/identity").json()['versions']
    assert not identity['candidates']
