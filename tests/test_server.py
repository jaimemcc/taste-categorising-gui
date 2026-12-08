import io
import json
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch
from wsgiref.util import setup_testing_defaults
from wsgiref.validate import validator

import server


class ApplicationTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.responses = Path(self.temp.name)
        patcher = patch.object(server, 'DATA', self.responses)
        patcher.start()
        self.addCleanup(patcher.stop)

    def request(self, method, path, body=b''):
        environ = {}
        setup_testing_defaults(environ)
        environ.update(REQUEST_METHOD=method, PATH_INFO=path,
                       QUERY_STRING='', CONTENT_LENGTH=str(len(body)),
                       **{'wsgi.input': io.BytesIO(body)})
        response = {}

        def start_response(status, headers, exc_info=None):
            response['status'] = status
            response['headers'] = dict(headers)

        result = validator(server.application)(environ, start_response)
        try:
            response['body'] = b''.join(result)
        finally:
            result.close()
        return response

    def test_static_stimuli_and_private_paths(self):
        self.assertIn(b'Taste categorisation', self.request('GET', '/')['body'])
        self.assertEqual(self.request('GET', '/stimuli/foods.xlsx')['status'], '200 OK')
        self.assertEqual(self.request('GET', '/data/responses/example.csv')['status'], '404 Not Found')
        self.assertEqual(self.request('GET', '/stimuli/../../server.py')['status'], '404 Not Found')
        response = self.request('HEAD', '/app.js')
        self.assertEqual(response['status'], '200 OK')
        self.assertEqual(response['body'], b'')
        self.assertGreater(int(response['headers']['Content-Length']), 0)

    def test_saves_and_replaces_csv(self):
        def save(csv):
            body = json.dumps({'filename': 'AB12CD34_2026-01-01.csv', 'csv': csv}).encode()
            return self.request('POST', '/save', body)

        self.assertEqual(save('first')['status'], '200 OK')
        self.assertEqual(save('first\nsecond')['status'], '200 OK')
        self.assertEqual((self.responses / 'AB12CD34_2026-01-01.csv').read_text(), 'first\nsecond')
        self.assertEqual(len(list(self.responses.iterdir())), 1)

    def test_invalid_save_is_rejected(self):
        for body in (b'{', b'{}', b'{"filename": 1, "csv": "x"}'):
            with self.subTest(body=body):
                self.assertEqual(self.request('POST', '/save', body)['status'], '400 Bad Request')
        self.assertEqual(list(self.responses.iterdir()), [])


if __name__ == '__main__':
    unittest.main()
