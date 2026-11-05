"""The static route serves the built UI's files and nothing else (plan/261024-1212/PO1)."""
from http.client import HTTPConnection
from http.server import ThreadingHTTPServer
import json
from pathlib import Path
import shutil
import subprocess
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



FINISHED = Path(server.__file__).parent / "web" / "src" / "finished.js"


@unittest.skipIf(shutil.which("node") is None, "node is not installed")
class FinishedJobsTests(unittest.TestCase):
    """The page acts once on each finished rebuild job, by its id, whatever
    path brought the status (web/src/finished.js)."""

    def acted(self, statuses: list[dict[str, object] | None]) -> list[str]:
        """The ids the tracker returns over `statuses`, in order."""
        script = (f"const {{ finishedJobs }} = await import({json.dumps(FINISHED.as_uri())});\n"
                  "const seen = finishedJobs();\n"
                  f"const acted = {json.dumps(statuses)}.map(seen).filter(Boolean).map(j => j.id);\n"
                  "console.log(JSON.stringify(acted));\n")
        done = subprocess.run(["node", "--input-type=module", "-e", script], text=True,
                              stdout=subprocess.PIPE, stderr=subprocess.PIPE, check=False)
        self.assertEqual(done.returncode, 0, done.stderr)
        return list(json.loads(done.stdout))

    def test_a_job_first_seen_running_is_acted_on_when_it_finishes(self) -> None:
        # Codex's case: the page's status was already busy (a click or a
        # group reload) before the poll that brought the finished job.
        running, finished = {"id": "a", "running": True}, {"id": "a", "running": False}
        self.assertEqual(self.acted([None, running, finished]), ["a"])
        self.assertEqual(self.acted([running, finished]), ["a"])

    def test_each_job_is_acted_on_once_by_whichever_path_comes_first(self) -> None:
        # The stream and a group reload both bring the finished job; a
        # stream back after the job ended brings it unseen running.
        finished = {"id": "a", "running": False}
        self.assertEqual(self.acted([None, finished, finished, {"id": "b", "running": False}]),
                         ["a", "b"])

    def test_a_job_finished_before_the_page_opened_is_not_news(self) -> None:
        self.assertEqual(self.acted([{"id": "a", "running": False}, None,
                                     {"id": "a", "running": False}]), [])


if __name__ == "__main__":
    unittest.main()
