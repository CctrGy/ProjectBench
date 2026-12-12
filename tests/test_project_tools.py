import json
import os
import subprocess
import sys
import time


def project(client, root):
    result = client.post("/api/v1/projects", json={"name": "Herramientas QA", "root_path": str(root)})
    assert result.status_code == 201
    return result.json()


def configure(client, value, recipes, profiles=None):
    response = client.put(
        f"/api/v1/projects/{value['id']}/tools",
        json={"expected_revision": value["revision"], "recipes": recipes, "profiles": profiles or {}},
    )
    assert response.status_code == 200, response.text
    return response.json()


def recipe(name="hello", script="print('salida de prueba')", **extra):
    return {"name": name, "label": name, "command": [sys.executable, "-c", script], **extra}


def run_and_wait(client, value, body, key="qa-run"):
    endpoint = f"/api/v1/projects/{value['id']}/runs"
    preview = client.post(endpoint + "/preview", json=body)
    assert preview.status_code == 200, preview.text
    headers = {"Idempotency-Key": key, "X-Confirmation-Token": preview.json()["confirmation_token"]}
    result = client.post(endpoint, json=body, headers=headers)
    assert result.status_code == 200, result.text
    return endpoint, headers, result.json()


def wait_finished(client, endpoint, run_id):
    for _ in range(100):
        result = client.get(endpoint + "/" + run_id).json()
        if result["status"] not in {"queued", "running"}:
            return result
        time.sleep(0.05)
    raise AssertionError("La tarea no termino")


def test_project_files_are_confined_and_downloaded_as_attachments(client, project_root):
    (project_root / "texto <ejemplo>.txt").write_text(
        "Contenido QA", encoding="utf-8"
    ) if os.name != "nt" else (project_root / "texto ejemplo.txt").write_text(
        "Contenido QA", encoding="utf-8"
    )
    file = next(project_root.iterdir())
    outside = project_root.parent / "outside.txt"
    outside.write_text("No debe leerse", encoding="utf-8")
    value = project(client, project_root)
    endpoint = f"/api/v1/projects/{value['id']}"
    listing = client.get(endpoint + "/files").json()
    assert any(entry["name"] == file.name for entry in listing["entries"])
    assert any(entry["name"] == ".project" and entry["directory"] for entry in listing["entries"])
    assert client.get(endpoint + "/file-preview", params={"path": file.name}).json()["text"] == "Contenido QA"
    download = client.get(endpoint + "/file", params={"path": file.name})
    assert download.status_code == 200 and "attachment" in download.headers["content-disposition"]
    for suffix in ("files", "file-preview", "file"):
        assert client.get(endpoint + "/" + suffix, params={"path": "../outside.txt"}).status_code == 403
    assert client.post(endpoint + "/open-folder").status_code == 403  # cliente remoto autenticado


def test_git_view_reads_actual_history_and_renames(client, project_root):
    def git(*args):
        return subprocess.run(["git", "-C", str(project_root), *args], check=True, capture_output=True)

    git("init")
    git("config", "user.name", "Prueba local")
    git("config", "user.email", "qa@example.invalid")
    old = project_root / "archivo con espacios.txt"
    old.write_text("Contenido inicial\n", encoding="utf-8")
    git("add", ".")
    git("commit", "-m", "Primer commit de prueba")
    git("mv", old.name, "archivo renombrado.txt")
    value = project(client, project_root)
    response = client.get(f"/api/v1/projects/{value['id']}/git")
    assert response.status_code == 200, response.text
    data = response.json()
    assert data["repository"] and data["commits"][0]["subject"] == "Primer commit de prueba"
    assert data["changes"][0]["path"] == "archivo renombrado.txt"
    assert data["changes"][0]["previous_path"] == old.name


def test_runs_require_exact_confirmation_and_are_idempotent(client, project_root):
    value = project(client, project_root)
    value = configure(
        client,
        value,
        [
            recipe(
                script="from pathlib import Path; Path('result.txt').write_text('ejecutado'); print('salida de prueba')"
            )
        ],
    )
    endpoint = f"/api/v1/projects/{value['id']}/runs"
    body = {"action": "hello"}
    preview = client.post(endpoint + "/preview", json=body).json()
    assert not (project_root / "result.txt").exists()
    assert client.post(endpoint, json=body, headers={"Idempotency-Key": "no-confirm"}).status_code == 409
    swapped = {"action": "hello", "arguments": ["cambiado"]}
    headers = {"Idempotency-Key": "exact", "X-Confirmation-Token": preview["confirmation_token"]}
    assert client.post(endpoint, json=swapped, headers=headers).status_code == 409
    result = client.post(endpoint, json=body, headers=headers)
    assert result.status_code == 200, result.text
    run_id = result.json()["id"]
    assert client.post(endpoint, json=body, headers=headers).json()["id"] == run_id
    record = wait_finished(client, endpoint, run_id)
    assert record["status"] == "succeeded", record
    assert "salida de prueba" in record["output"] and (project_root / "result.txt").exists()
    assert len(client.get(f"/api/v1/projects/{value['id']}/tools").json()["runs"]) == 1
    assert client.post(endpoint, json=body, headers=headers).json()["id"] == run_id
    actions = [event["action"] for event in client.get(f"/api/v1/projects/{value['id']}/activity").json()]
    assert "project.run.started" in actions and "project.run.finished" in actions


def test_cancellation_timeout_and_cross_project_ownership(client, project_root, tmp_path):
    value = configure(
        client,
        project(client, project_root),
        [recipe(script="import time; print('esperando',flush=True); time.sleep(30)")],
    )
    endpoint, _, run = run_and_wait(client, value, {"action": "hello"})
    other_root = tmp_path / "other"
    other_root.mkdir()
    other = project(client, other_root)
    assert client.post(f"/api/v1/projects/{other['id']}/runs/{run['id']}/stop").status_code == 404
    assert client.post(endpoint + "/" + run["id"] + "/stop").status_code == 200
    assert wait_finished(client, endpoint, run["id"])["status"] == "cancelled"
    value = configure(client, value, [recipe(script="import time; time.sleep(30)", timeout=1)])
    endpoint, _, run = run_and_wait(client, value, {"action": "hello"}, "timeout")
    assert wait_finished(client, endpoint, run["id"])["status"] == "timeout"


def test_changed_configuration_invalidates_plan_and_secrets_stay_out_of_logs(client, project_root):
    value = configure(
        client,
        project(client, project_root),
        [recipe(script="import os; print(os.environ['API_TOKEN'])")],
        {"qa": {"environment": {"API_TOKEN": "secreto-sintetico-qa"}}},
    )
    endpoint = f"/api/v1/projects/{value['id']}/runs"
    body = {"action": "hello", "profile": "qa"}
    preview = client.post(endpoint + "/preview", json=body).json()
    assert "secreto-sintetico-qa" not in json.dumps(preview)
    value = configure(client, value, [recipe()], {})
    headers = {"Idempotency-Key": "stale", "X-Confirmation-Token": preview["confirmation_token"]}
    assert client.post(endpoint, json={"action": "hello"}, headers=headers).status_code == 409
    value = configure(
        client,
        value,
        [recipe(script="import os; print(os.environ['API_TOKEN'])")],
        {"qa": {"environment": {"API_TOKEN": "secreto-sintetico-qa"}}},
    )
    endpoint, _, run = run_and_wait(client, value, body)
    record = wait_finished(client, endpoint, run["id"])
    assert record["status"] == "succeeded"
    assert "secreto-sintetico-qa" not in record["output"] and "[OCULTO]" in record["output"]


def test_groups_and_legacy_recipes_are_read_without_overwriting(client, project_root):
    directory = project_root / ".project" / "recipes"
    directory.mkdir(parents=True)
    legacy = {"name": "heredada", "command": [sys.executable, "-c", "print('heredada')"]}
    path = directory / "heredada.json"
    path.write_text(json.dumps(legacy), encoding="utf-8")
    original = path.read_bytes()
    value = configure(
        client,
        project(client, project_root),
        [recipe(), {"name": "grupo", "label": "Grupo", "steps": ["hello", "heredada"], "mode": "parallel"}],
    )
    endpoint, _, run = run_and_wait(client, value, {"action": "grupo"})
    record = wait_finished(client, endpoint, run["id"])
    assert record["status"] == "succeeded", record
    assert "heredada" in record["output"] and "salida de prueba" in record["output"]
    assert path.read_bytes() == original


def test_git_recipes_init_branch_and_tag_with_confirmations(client, project_root):
    value = project(client, project_root)
    base = f"/api/v1/projects/{value['id']}"
    tools = client.get(base + '/tools').json()
    names = {action['name'] for action in tools['actions']}
    assert {'git-init', 'git-stage', 'git-commit', 'git-switch', 'git-branch-create', 'git-tag', 'git-push', 'git-pull'} <= names
    body = {'action': 'git-init'}
    assert client.post(base + '/runs', json=body, headers={'Idempotency-Key': 'no-confirm-init'}).status_code == 409
    endpoint, _, run = run_and_wait(client, value, body, 'git-init-test')
    assert wait_finished(client, endpoint, run['id'])['status'] == 'succeeded'
    def git(*args):
        return subprocess.run(['git', '-C', str(project_root), *args], check=True, capture_output=True)
    git('config', 'user.name', 'QA')
    git('config', 'user.email', 'qa@example.invalid')
    (project_root / 'VERSION').write_text('0.1.0', encoding='utf-8')
    for index, (action, args) in enumerate([('git-stage', []), ('git-commit', ['Initial QA']), ('git-branch-create', ['feature/qa']), ('git-tag', ['v0.1.0-beta.1'])]):
        endpoint, _, run = run_and_wait(client, value, {'action': action, 'arguments': args}, f'git-operation-{index}')
        result = wait_finished(client, endpoint, run['id'])
        assert result['status'] == 'succeeded', result
    overview = client.get(base + '/git').json()
    assert overview['branch'] == 'feature/qa'
    assert 'feature/qa' in overview['branches']
    assert 'v0.1.0-beta.1' in overview['tags']
    body = {'action': 'git-switch', 'arguments': ['feature/qa']}
    preview = client.post(base + '/runs/preview', json=body).json()
    (project_root / 'VERSION').write_text('0.2.0', encoding='utf-8')
    result = client.post(base + '/runs', json=body, headers={'Idempotency-Key': 'stale-git-plan', 'X-Confirmation-Token': preview['confirmation_token']})
    assert result.status_code == 409
