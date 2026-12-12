"""Genera una instantánea navegable; SQLite y manifiestos se abren solo para lectura."""
import argparse
import json
import os
import sqlite3
from datetime import UTC, datetime
from pathlib import Path

TABLES = ('projects', 'parts', 'part_relations', 'version_history', 'variants',
          'conditions', 'locations', 'balances', 'movements', 'material_needs',
          'documents', 'events')


def build(database, destination):
    connection = sqlite3.connect(database.resolve().as_uri() + '?mode=ro', uri=True)
    connection.row_factory = sqlite3.Row
    try:
        connection.execute('BEGIN')
        tables = {}
        for table in TABLES:
            rows = [dict(row) for row in connection.execute(f'SELECT * FROM "{table}"')]
            for row in rows:
                for key, value in row.items():
                    if isinstance(value, str) and value.startswith(('{', '[')):
                        try:
                            row[key] = json.loads(value)
                        except ValueError:
                            pass
            tables[table] = rows
        integrity = [list(row) for row in connection.execute('PRAGMA foreign_key_check')]
    finally:
        connection.close()
    projects = []
    for project in tables['projects']:
        root = Path(project['root_path'])
        issues = []
        files = {}
        for relative in ('.project/projectbench.json', '.project/hardware.local.json', '.version'):
            path = root / relative
            if not path.is_file():
                files[relative] = {'status': 'ausente'}
                continue
            try:
                raw = path.read_text(encoding='utf-8-sig')
                try:
                    content = json.loads(raw)
                except ValueError:
                    content = raw
                files[relative] = {'status': 'leído', 'content': content}
            except (OSError, UnicodeError) as error:
                files[relative] = {'status': 'error', 'error': str(error)}
        manifest = files['.project/projectbench.json'].get('content')
        if isinstance(manifest, dict):
            for key in ('id', 'name', 'description', 'kind', 'status'):
                if manifest.get(key) != project.get(key):
                    issues.append({'field': key, 'sqlite': project.get(key), 'manifest': manifest.get(key)})
            version = {k: project[k] for k in ('a', 'b', 'c')} if project['a'] is not None else None
            if manifest.get('version') != version:
                issues.append({'field': 'version', 'sqlite': version, 'manifest': manifest.get('version')})
            for key in ('classification', 'content_types'):
                if manifest.get(key) != project['metadata'].get(key):
                    issues.append({'field': key, 'sqlite': project['metadata'].get(key), 'manifest': manifest.get(key)})
        else:
            issues.append({'field': 'manifest', 'message': 'Manifiesto no disponible o no estructurado'})
        if not project['description']:
            issues.append({'field': 'description', 'message': 'Sin descripción registrada'})
        if not root.is_dir():
            issues.append({'field': 'root_path', 'message': 'Carpeta no disponible'})
        projects.append({'record': project, 'files': files, 'issues': issues})
    snapshot = {'generated_at': datetime.now(UTC).isoformat(), 'tables': tables,
                'projects': projects, 'foreign_key_issues': integrity}
    template = Path(__file__).with_name('template.html').read_text(encoding='utf-8')
    encoded = json.dumps(snapshot, ensure_ascii=False).replace('<', '\\u003c').replace('>', '\\u003e').replace('&', '\\u0026')
    destination.mkdir(parents=True, exist_ok=True)
    (destination / 'index.html').write_text(template.replace('__SNAPSHOT__', encoded), encoding='utf-8')
    (destination / 'snapshot.json').write_text(json.dumps(snapshot, ensure_ascii=False, indent=2), encoding='utf-8')
    print(json.dumps({'projects': len(projects), 'rows': {k: len(v) for k, v in tables.items()},
                      'foreign_key_issues': integrity, 'output': str(destination.resolve())}, ensure_ascii=False))
    return snapshot


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--database', type=Path, default=Path(os.environ.get('LOCALAPPDATA', '.')) / 'ProjectBench/data/projectbench.sqlite3')
    parser.add_argument('--output', type=Path, default=Path(__file__).parent / 'preview')
    args = parser.parse_args()
    build(args.database, args.output)
