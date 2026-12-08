"""Serves the app from ./src and saves responses to ./data/responses.
Run: python server.py [port]  (default 8000, then open http://localhost:8000)"""
import json
import os
import re
import sys
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from urllib.parse import unquote, urlparse

ROOT = os.path.dirname(os.path.abspath(__file__))
WEB = os.path.join(ROOT, 'src')
STIMULI = os.path.join(ROOT, 'data', 'stimuli')
DATA = os.path.join(ROOT, 'data', 'responses')
os.makedirs(DATA, exist_ok=True)


class Handler(SimpleHTTPRequestHandler):
    def __init__(self, *a, **kw):
        super().__init__(*a, directory=WEB, **kw)

    def do_GET(self):
        if self.path.startswith('/stimuli/'):
            name = os.path.basename(unquote(urlparse(self.path).path))
            path = os.path.join(STIMULI, name)
            if not os.path.isfile(path):
                self.send_error(404)
                return
            with open(path, 'rb') as f:
                data = f.read()
            self.send_response(200)
            self.send_header('Content-Type', 'application/octet-stream')
            self.send_header('Content-Length', str(len(data)))
            self.end_headers()
            self.wfile.write(data)
            return
        super().do_GET()

    def do_POST(self):
        if self.path != '/save':
            self.send_error(404)
            return
        try:
            body = json.loads(self.rfile.read(int(self.headers.get('Content-Length', 0))))
            name = re.sub(r'[^\w.-]+', '_', os.path.basename(body['filename']))
            if not name.endswith('.csv'):
                name += '.csv'
            with open(os.path.join(DATA, name), 'w', encoding='utf-8', newline='') as f:
                f.write(body['csv'])
            self.send_response(200)
        except Exception:
            self.send_response(400)
        self.end_headers()


if __name__ == '__main__':
    port = int(sys.argv[1]) if len(sys.argv) > 1 else 8000
    print(f'Open http://localhost:{port}  - responses are saved in', DATA)
    ThreadingHTTPServer(('127.0.0.1', port), Handler).serve_forever()
