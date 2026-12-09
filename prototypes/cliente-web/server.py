"""Servidor de demostración de ProjectBench. Estado solo en memoria; sin dependencias."""
from __future__ import annotations

import argparse
import base64
import ipaddress
import json
import os
import secrets
import socket
import ssl
import threading
from datetime import UTC, datetime
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import urlsplit

ROOT = Path(__file__).resolve().parent
STATE = {'version': None}
LOCK = threading.Lock()
MAX_BODY = 8192


def uint8(value):
    return type(value) is int and 0 <= value <= 255


class Handler(BaseHTTPRequestHandler):
    server_version = 'ProjectBenchPrototype/1'

    def log_message(self, fmt, *args):
        # No registrar cabeceras, credenciales ni cuerpos de peticiones.
        pass

    def respond(self, code, payload, content_type='application/json; charset=utf-8'):
        data = payload if isinstance(payload, bytes) else json.dumps(payload, ensure_ascii=False).encode('utf-8')
        self.send_response(code)
        self.send_header('Content-Type', content_type)
        self.send_header('Content-Length', str(len(data)))
        self.send_header('Cache-Control', 'no-store')
        self.send_header('X-Content-Type-Options', 'nosniff')
        self.send_header('Referrer-Policy', 'same-origin')
        self.send_header('Content-Security-Policy', "default-src 'self'; style-src 'self' 'unsafe-inline'; script-src 'self' 'unsafe-inline'; connect-src 'self'; img-src 'self' data:; frame-ancestors 'none'")
        self.end_headers()
        self.wfile.write(data)

    def guard(self, writing=False):
        try:
            host = urlsplit('//'+self.headers.get('Host', '')).hostname
        except ValueError:
            host = None
        if host not in self.server.allowed_hosts:
            self.respond(400, {'error': 'Nombre de servidor no permitido.'})
            return False
        if writing:
            origin = self.headers.get('Origin')
            expected = ('https' if self.server.tls else 'http')+'://'+self.headers.get('Host', '')
            if origin and origin != expected:
                self.respond(403, {'error': 'El origen de la petición no está permitido.'})
                return False
            if self.headers.get('Sec-Fetch-Site') == 'cross-site':
                self.respond(403, {'error': 'Petición de otro sitio rechazada.'})
                return False
        if ipaddress.ip_address(self.client_address[0]).is_loopback and not self.server.test_require_auth:
            return True
        if not self.server.password:
            self.respond(403, {'error': 'El acceso desde la red no está activado.'})
            return False
        supplied = self.headers.get('Authorization', '')
        expected = 'Basic '+base64.b64encode(('taller:'+self.server.password).encode()).decode()
        if not secrets.compare_digest(supplied.encode(), expected.encode()):
            self.send_response(401)
            self.send_header('WWW-Authenticate', 'Basic realm="ProjectBench demo", charset="UTF-8"')
            self.send_header('Content-Length', '0')
            self.end_headers()
            return False
        return True

    def do_GET(self):
        if not self.guard():
            return
        path = urlsplit(self.path).path
        if path in ('/', '/index.html'):
            self.respond(200, (ROOT/'index.html').read_bytes(), 'text/html; charset=utf-8')
        elif path == '/api/prototype/health':
            self.respond(200, {'ok': True, 'protocol': 1, 'prototype': True})
        elif path == '/favicon.ico':
            self.respond(204, b'', 'image/x-icon')
        else:
            self.respond(404, {'error': 'Recurso no disponible.'})

    def do_POST(self):
        if not self.guard(writing=True):
            return
        if self.headers.get('Content-Type', '').split(';')[0].strip() != 'application/json':
            self.respond(415, {'error': 'Se requiere application/json.'})
            return
        try:
            length = int(self.headers.get('Content-Length', '0'))
            if not 0 < length <= MAX_BODY:
                self.respond(413, {'error': 'Tamaño de petición no permitido.'})
                return
            self.connection.settimeout(8)
            raw = self.rfile.read(length)
            def reject(value):
                raise ValueError('Número no finito')
            data = json.loads(raw, parse_constant=reject)
            if not isinstance(data, dict) or type(data.get('protocol')) is not int or data['protocol'] != 1:
                raise ValueError('Protocolo no compatible.')
            path = urlsplit(self.path).path
            if path == '/api/prototype/hello':
                client = data.get('client_id')
                tab = data.get('tab_id')
                if not isinstance(client, str) or not 1 <= len(client) <= 100 or not isinstance(tab, str) or not 1 <= len(tab) <= 100:
                    raise ValueError('Identificador de cliente o pestaña inválido.')
                viewport = data.get('viewport')
                if not isinstance(viewport, dict) or any(type(viewport.get(key)) is not int or not 1 <= viewport[key] <= 32768 for key in ('width', 'height')):
                    raise ValueError('Tamaño de pantalla inválido.')
                preference = data.get('requested_layout', 'auto')
                if not isinstance(preference, str) or preference not in {'auto', 'compact', 'wide'}:
                    raise ValueError('Preferencia de vista inválida.')
                width = viewport['width']
                layout = preference if preference != 'auto' else 'compact' if width < 760 else 'medium' if width < 1120 else 'wide'
                with LOCK:
                    version = STATE['version']
                self.respond(200, {'protocol': 1, 'prototype': True, 'server': 'ProjectBench', 'client_id': client, 'client_label': 'Cliente web', 'layout': layout, 'viewport': {'width': width, 'height': viewport['height']}, 'access': 'local' if ipaddress.ip_address(self.client_address[0]).is_loopback else 'lan', 'server_time': datetime.now(UTC).isoformat(), 'demo_version': version})
            elif path == '/api/prototype/version':
                version = data.get('version')
                if not isinstance(version, dict) or set(version) != {'a', 'b', 'c'} or not all(uint8(version[key]) for key in ('a', 'b', 'c')):
                    raise ValueError('La versión requiere a, b y c enteros entre 0 y 255.')
                with LOCK:
                    STATE['version'] = dict(version)
                self.respond(200, {'protocol': 1, 'prototype': True, 'version': version})
            else:
                self.respond(404, {'error': 'Operación no disponible.'})
        except (ValueError, UnicodeError, TimeoutError) as exc:
            self.respond(400, {'error': str(exc)})


def make_server(host='127.0.0.1', port=8765, password='', require_auth=False):
    server = ThreadingHTTPServer((host, port), Handler)
    server.daemon_threads = True
    server.password = password
    server.test_require_auth = require_auth
    server.tls = False
    server.allowed_hosts = {'localhost', '127.0.0.1', socket.gethostname(), socket.getfqdn()}
    server.allowed_hosts.update(row[4][0] for row in socket.getaddrinfo(socket.gethostname(), None, socket.AF_INET))
    if host not in {'0.0.0.0', ''}:
        server.allowed_hosts.add(host)
    return server


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--host', default='127.0.0.1')
    parser.add_argument('--port', type=int, default=8765)
    parser.add_argument('--cert', type=Path)
    parser.add_argument('--key', type=Path)
    args = parser.parse_args()
    password = os.environ.get('PROJECTBENCH_DEMO_PASSWORD', '')
    if args.host not in {'127.0.0.1', 'localhost'} and not password:
        parser.error('Para red local, define PROJECTBENCH_DEMO_PASSWORD con una clave temporal de prueba.')
    if bool(args.cert) != bool(args.key):
        parser.error('--cert y --key se necesitan juntos.')
    server = make_server(args.host, args.port, password)
    if args.cert:
        context = ssl.SSLContext(ssl.PROTOCOL_TLS_SERVER)
        context.load_cert_chain(args.cert, args.key)
        server.socket = context.wrap_socket(server.socket, server_side=True)
        server.tls = True
    scheme = 'https' if server.tls else 'http'
    print(f'Prototipo disponible en {scheme}://{args.host}:{server.server_port}', flush=True)
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        pass
    finally:
        server.server_close()


if __name__ == '__main__':
    main()
