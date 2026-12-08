"""WSGI application and local server for the taste categorisation app."""
import json
import logging
import mimetypes
import os
import re
import sys
import tempfile
from pathlib import Path
from socketserver import ThreadingMixIn
from wsgiref.simple_server import WSGIServer, make_server

ROOT = Path(__file__).resolve().parent
WEB = ROOT / 'src'
STIMULI = ROOT / 'data' / 'stimuli'
DATA = ROOT / 'data' / 'responses'
MAX_SAVE_BYTES = 10 * 1024 * 1024


def respond(start_response, status, content=b'', content_type='text/plain; charset=utf-8'):
    start_response(status, [('Content-Type', content_type), ('Content-Length', str(len(content)))])
    return [content]


def serve_file(start_response, directory, name, head=False):
    root = directory.resolve()
    path = (root / name).resolve()
    if not path.is_relative_to(root) or not path.is_file():
        return respond(start_response, '404 Not Found', b'Not found')
    try:
        content = path.read_bytes()
    except OSError:
        logging.exception('Could not read %s', path)
        return respond(start_response, '500 Internal Server Error', b'Could not read file')
    content_type = mimetypes.guess_type(path.name)[0] or 'application/octet-stream'
    start_response('200 OK', [('Content-Type', content_type), ('Content-Length', str(len(content)))])
    return [b'' if head else content]


def save_response(environ, start_response):
    try:
        length = int(environ.get('CONTENT_LENGTH') or '0')
    except ValueError:
        return respond(start_response, '400 Bad Request', b'Invalid content length')
    if length <= 0 or length > MAX_SAVE_BYTES:
        return respond(start_response, '400 Bad Request', b'Invalid content length')
    try:
        body = json.loads(environ['wsgi.input'].read(length))
        filename = body['filename']
        csv = body['csv']
        if not isinstance(filename, str) or not isinstance(csv, str):
            raise ValueError('filename and csv must be strings')
        name = re.sub(r'[^\w.-]+', '_', os.path.basename(filename))
        if not name.endswith('.csv'):
            name += '.csv'
    except (ValueError, KeyError, TypeError, UnicodeDecodeError):
        return respond(start_response, '400 Bad Request', b'Invalid response')

    try:
        DATA.mkdir(parents=True, exist_ok=True)
        temp_name = None
        try:
            with tempfile.NamedTemporaryFile(mode='w', encoding='utf-8', newline='',
                                             dir=DATA, delete=False) as f:
                temp_name = f.name
                f.write(csv)
            os.replace(temp_name, DATA / name)
        finally:
            if temp_name is not None and os.path.exists(temp_name):
                os.unlink(temp_name)
    except OSError:
        logging.exception('Could not save response')
        return respond(start_response, '500 Internal Server Error', b'Could not save response')
    return respond(start_response, '200 OK')


def application(environ, start_response):
    method = environ['REQUEST_METHOD']
    path = environ.get('PATH_INFO', '')
    if method == 'POST' and path == '/save':
        return save_response(environ, start_response)
    if method in ('GET', 'HEAD'):
        if path.startswith('/stimuli/'):
            return serve_file(start_response, STIMULI, path[len('/stimuli/'):], method == 'HEAD')
        return serve_file(start_response, WEB, path.lstrip('/') or 'index.html', method == 'HEAD')
    return respond(start_response, '404 Not Found', b'Not found')


class ThreadingWSGIServer(ThreadingMixIn, WSGIServer):
    daemon_threads = True


if __name__ == '__main__':
    port = int(sys.argv[1]) if len(sys.argv) > 1 else 8000
    print(f'Open http://localhost:{port}  - responses are saved in {DATA}')
    with make_server('127.0.0.1', port, application, server_class=ThreadingWSGIServer) as server:
        server.serve_forever()
