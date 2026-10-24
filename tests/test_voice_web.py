"""The static route serves the built UI's files and nothing else (plan/261024-1212/PO1)."""
from http.client import HTTPConnection
from http.server import ThreadingHTTPServer
from pathlib import Path
import tempfile
import threading
import unittest
from unittest import mock

from tools.voice.ui import server


class StaticRouteTests(unittest.TestCase):
    port: int

    @classmethod
    def setUpClass(cls) -> None:
        root = Path(cls.enterClassContext(tempfile.TemporaryDirectory()))
        built = root / "dist"
        (built / "assets").mkdir(parents=True)
        (built / "index.html").write_text("<!doctype html>")
        (built / "assets" / "index.js").write_text("export {};")
        (built / "assets" / "notes.txt").write_text("no type")
        (root / "secret.js").write_text("outside the build")
        cls.enterClassContext(mock.patch.object(server, "WEB_DIR", built))
        # The static route never reads the server state.
        httpd = ThreadingHTTPServer(("127.0.0.1", 0), server.Handler)
        threading.Thread(target=httpd.serve_forever, daemon=True).start()
        cls.addClassCleanup(httpd.server_close)
        cls.addClassCleanup(httpd.shutdown)
        cls.port = httpd.server_address[1]

    def get(self, path: str) -> tuple[int, str]:
        connection = HTTPConnection("127.0.0.1", self.port)
        self.addCleanup(connection.close)
        connection.request("GET", path)
        response = connection.getresponse()
        response.read()
        return response.status, response.getheader("content-type") or ""

    def test_a_module_is_served_as_javascript(self) -> None:
        status, content_type = self.get("/static/assets/index.js")
        self.assertEqual(status, 200)
        self.assertTrue(content_type.startswith("text/javascript"), content_type)

    def test_the_page_is_served_at_the_root(self) -> None:
        status, content_type = self.get("/")
        self.assertEqual(status, 200)
        self.assertTrue(content_type.startswith("text/html"), content_type)

    def test_a_path_out_of_the_build_is_refused(self) -> None:
        for path in ("/static/../secret.js", "/static/%2e%2e/secret.js",
                     "/static/assets/..%2f..%2fsecret.js", "/static/assets/%2e%2e/%2e%2e/secret.js"):
            with self.subTest(path=path):
                self.assertEqual(self.get(path)[0], 404)

    def test_a_folder_or_an_unknown_type_is_refused(self) -> None:
        self.assertEqual(self.get("/static/assets")[0], 404)
        self.assertEqual(self.get("/static/assets/notes.txt")[0], 404)


if __name__ == "__main__":
    unittest.main()
