import json
import threading
import unittest
from urllib.error import HTTPError
from urllib.request import Request, urlopen

from app import make_server


class ServiceTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.server = make_server(host="127.0.0.1", port=0, enable_crash=False)
        cls.thread = threading.Thread(target=cls.server.serve_forever, daemon=True)
        cls.thread.start()
        cls.base_url = f"http://127.0.0.1:{cls.server.server_port}"

    @classmethod
    def tearDownClass(cls):
        cls.server.shutdown()
        cls.server.server_close()
        cls.thread.join(timeout=2)

    def get_json(self, path):
        with urlopen(self.base_url + path, timeout=2) as response:
            return response.status, json.load(response)

    def test_healthz(self):
        self.assertEqual(self.get_json("/healthz"), (200, {"status": "ok"}))

    def test_hello_with_url_encoded_name(self):
        self.assertEqual(self.get_json("/hello?name=Ada%20Lovelace"),
                         (200, {"message": "Hello, Ada Lovelace!"}))

    def test_hello_missing_name_uses_default(self):
        self.assertEqual(self.get_json("/hello"), (200, {"message": "Hello, World!"}))

    def test_unknown_path_returns_404(self):
        with self.assertRaises(HTTPError) as error:
            urlopen(self.base_url + "/missing", timeout=2)
        self.assertEqual(error.exception.code, 404)
        error.exception.close()

    def test_crash_disabled_returns_404(self):
        request = Request(self.base_url + "/crash", method="POST")
        with self.assertRaises(HTTPError) as error:
            urlopen(request, timeout=2)
        self.assertEqual(error.exception.code, 404)
        error.exception.close()


if __name__ == "__main__":
    unittest.main()
