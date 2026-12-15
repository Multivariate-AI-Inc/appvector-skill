import contextlib
import importlib.util
import io
import json
import os
from pathlib import Path
import tempfile
import unittest
from unittest import mock

SCRIPT = Path(__file__).resolve().parents[1] / "scripts" / "av_api.py"
spec = importlib.util.spec_from_file_location("av_api", SCRIPT)
av = importlib.util.module_from_spec(spec)
spec.loader.exec_module(av)


class SkillTests(unittest.TestCase):
    def test_connect_only_launches_when_missing(self):
        with mock.patch.object(av.sys, "argv", ["av_api.py", "connect"]), mock.patch.object(
            av, "read_token", side_effect=["private-example", ""]
        ), mock.patch.object(av, "setup") as launch, contextlib.redirect_stdout(io.StringIO()) as output:
            self.assertEqual(av.main(), 0)
            launch.assert_not_called()
            self.assertNotIn("private-example", output.getvalue())
            self.assertEqual(av.main(), 0)
            launch.assert_called_once_with(launch=True)

    def test_helper_targets_production(self):
        self.assertEqual(av.HOST, "https://appvector.io")
        self.assertEqual(av.CACHE.name, "production-openapi.json")

    def test_setup_saves_private_token_and_precedence(self):
        with tempfile.TemporaryDirectory() as directory, mock.patch.dict(os.environ, {"XDG_CONFIG_HOME": directory}, clear=True):
            env = Path(directory) / ".env"
            with mock.patch.object(av.sys.stdin, "isatty", return_value=True), mock.patch.object(av.getpass, "getpass", return_value="saved-token"), contextlib.redirect_stdout(io.StringIO()):
                av.setup(no_browser=True)
            path = av.credentials_path()
            self.assertEqual(path.stat().st_mode & 0o777, 0o600)
            self.assertEqual(path.parent.stat().st_mode & 0o777, 0o700)
            self.assertEqual(av.read_token(env), "saved-token")
            env.write_text("MY_AV_TOKEN=env-file-token\n")
            self.assertEqual(av.read_token(env), "env-file-token")
            with mock.patch.dict(os.environ, {"MY_AV_TOKEN": "environment-token"}):
                self.assertEqual(av.read_token(env), "environment-token")

    def test_setup_rejects_noninteractive_and_bad_input(self):
        with mock.patch.object(av.sys.stdin, "isatty", return_value=False):
            with self.assertRaises(av.ApiError):
                av.setup(no_browser=True)
        with mock.patch.object(av.sys.stdin, "isatty", return_value=True), mock.patch.object(av.getpass, "getpass", return_value="bad token"):
            with self.assertRaises(av.ApiError):
                av.setup(no_browser=True)

    def test_setup_opens_token_page_with_fallback(self):
        with tempfile.TemporaryDirectory() as directory, mock.patch.dict(os.environ, {"XDG_CONFIG_HOME": directory}, clear=True), mock.patch.object(av.sys.stdin, "isatty", return_value=True), mock.patch.object(av.getpass, "getpass", return_value="token"), mock.patch.object(av.webbrowser, "open", return_value=False) as browser, contextlib.redirect_stdout(io.StringIO()) as output:
            av.setup()
            browser.assert_called_once_with("https://appvector.io/users/get_token/")
            self.assertIn("visit the link above manually", output.getvalue())

    def test_dry_run_does_not_change_cache(self):
        with tempfile.TemporaryDirectory() as directory:
            cache = Path(directory) / "schema.json"
            old = json.dumps({"openapi": "3.0.0", "paths": {"/old": {}}})
            cache.write_text(old)
            live = {"openapi": "3.0.0", "paths": {"/new": {}, "/other": {}}}
            with mock.patch.object(av, "CACHE", cache), mock.patch.object(av, "redoc_schema", return_value=live), contextlib.redirect_stdout(io.StringIO()):
                av.update_docs("", dry_run=True)
            self.assertEqual(cache.read_text(), old)

    def test_rejects_schema_echoing_token(self):
        with mock.patch.object(av, "redoc_schema", return_value={"openapi": "3.0", "paths": {"/secret-token": {}}}):
            with self.assertRaises(av.ApiError):
                av.update_docs("secret-token", dry_run=True)

    def test_redoc_spec_url_stays_on_production_host(self):
        self.assertEqual(av.redoc_schema_path('<redoc spec-url="/api/schema/?format=json"></redoc>'), "/api/schema/?format=json")
        with self.assertRaises(av.ApiError):
            av.redoc_schema_path('<redoc spec-url="https://elsewhere.example/schema.json"></redoc>')
        with self.assertRaises(av.ApiError):
            av.redoc_schema_path('<html></html>')


if __name__ == "__main__":
    unittest.main()
