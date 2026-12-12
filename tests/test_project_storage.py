import json

import pytest

from projectbench.errors import DomainError
from projectbench.models import ProjectCreate
from projectbench.project_storage import documents_directory, project_destination
from projectbench.store import Store


def test_default_resolves_documents_and_persists(store, tmp_path, monkeypatch):
    documents = tmp_path / 'Redirected Documents'
    documents.mkdir()
    monkeypatch.setattr('projectbench.store.documents_directory', lambda: documents)
    expected = documents / 'ProjectBench'
    assert store.get_project_path() == {'path': str(expected)}
    assert expected.is_dir()
    assert Store(store.db.data_dir).get_project_path()['path'] == str(expected)


@pytest.mark.parametrize('name', ['../escape', 'a/b', 'a\\b', 'CON', 'nul.txt', 'LPT1', 'Archived',
                                  'bad:', 'bad?', 'bad.', '.', '..', ' a', 'a ', 'a\x00b'])
def test_invalid_names(tmp_path, name):
    with pytest.raises(DomainError, match='nombre'):
        project_destination(str(tmp_path), name)
    assert list(tmp_path.iterdir()) == []


def test_creation_collision_preference_and_portability(store, tmp_path):
    root = tmp_path / 'projects'
    root.mkdir()
    store.set_project_path({'path': str(root)})
    project = store.create_project(ProjectCreate(name='Módulo', create_folder=True))
    folder = root / 'Módulo'
    assert project['root_path'] == str(folder)
    manifest = json.loads((folder / '.project/projectbench.json').read_text(encoding='utf-8'))
    assert 'project_path' not in manifest
    assert Store(store.db.data_dir).project(project['id'])['id'] == project['id']
    with pytest.raises(DomainError):
        store.create_project(ProjectCreate(name='módulo', create_folder=True))
    second = tmp_path / 'another'
    second.mkdir()
    store.set_project_path({'path': str(second)})
    assert store.project(project['id'])['root_path'] == str(folder)
    assert folder.is_dir() and list(second.iterdir()) == []
    assert store.projects()['total'] == 1


def test_unavailable_never_falls_back(store, tmp_path):
    store.set_project_path({'path': str(tmp_path)})
    missing = tmp_path / 'offline'
    with pytest.raises(DomainError):
        store.set_project_path({'path': str(missing)})
    assert store.get_project_path()['path'] == str(tmp_path)
    assert not missing.exists()
    with pytest.raises(DomainError):
        store.set_project_path({'path': 'relative'})


def test_api_new_and_existing(client, tmp_path):
    assert client.put('/api/v1/settings/project_path', json={'path': str(tmp_path)}).status_code == 200
    assert client.get('/api/v1/settings/project_path').json()['value']['path'] == str(tmp_path)
    new = client.post('/api/v1/projects', json={'name': 'New', 'create_folder': True})
    assert new.status_code == 201, new.text
    assert client.post('/api/v1/projects', json={'name': 'New', 'create_folder': True}).status_code == 409
    assert client.post('/api/v1/projects', json={'name': 'CON', 'create_folder': True}).status_code == 400
    existing = tmp_path / 'existing'
    existing.mkdir()
    (existing / 'source.txt').write_text('keep')
    incorporated = client.post('/api/v1/projects', json={'name': 'Existing', 'root_path': str(existing)})
    assert incorporated.status_code == 201
    assert (existing / 'source.txt').read_text() == 'keep'
    assert client.get('/api/v1/exports/catalog.json').status_code == 200


def test_windows_documents_shell():
    assert documents_directory().is_absolute()


def test_write_failure_and_stale_proposal(store, tmp_path, monkeypatch):
    store.set_project_path({'path': str(tmp_path)})
    with pytest.raises(DomainError) as error:
        store.create_project(ProjectCreate(name='New', create_folder=True, root_path=str(tmp_path / 'old')))
    assert error.value.code == 'project_destination_changed'
    assert not (tmp_path / 'New').exists()

    def fail(*args):
        raise RuntimeError('database failure')

    monkeypatch.setattr(store, '_create_project', fail)
    with pytest.raises(RuntimeError):
        store.create_project(ProjectCreate(name='New', create_folder=True))
    assert not (tmp_path / 'New').exists()
    assert store.projects()['total'] == 0


def test_no_write_permission_keeps_preference(store, tmp_path, monkeypatch):
    store.set_project_path({'path': str(tmp_path)})

    def denied(**kwargs):
        raise PermissionError('denied')

    monkeypatch.setattr('projectbench.project_storage.tempfile.TemporaryFile', denied)
    with pytest.raises(DomainError) as error:
        store.set_project_path({'path': str(tmp_path)})
    assert error.value.code == 'project_path_unavailable'
    with pytest.raises(DomainError):
        store.create_project(ProjectCreate(name='New', create_folder=True))
    assert not (tmp_path / 'New').exists()
    assert store.get_project_path()['path'] == str(tmp_path)
