#!/usr/bin/env python3
"""Inspect AppVector OpenAPI contracts or call authorized production endpoints."""

import argparse
import getpass
from html.parser import HTMLParser
import json
import os
from pathlib import Path
import shlex
import shutil
import subprocess
import sys
import warnings
import webbrowser
from tempfile import NamedTemporaryFile
from urllib.error import HTTPError, URLError
from urllib.parse import urlencode, urljoin, urlsplit
from urllib.request import HTTPRedirectHandler, Request, build_opener

HOST = "https://appvector.io"
REDOC = HOST + "/api/redoc/"
TOKEN_URL = HOST + "/users/get_token/"
CACHE = Path(__file__).resolve().parents[1] / "references" / "production-openapi.json"
USER_AGENT = "Mozilla/5.0 (compatible; AppVector-API-Client/1.0)"
METHODS = ("GET", "POST", "PUT", "PATCH", "DELETE", "HEAD", "OPTIONS")
SECRET_KEYS = {"access_token", "api_key", "authorization", "client_secret", "password",
               "refresh_token", "session_token", "token"}


class ApiError(Exception):
    pass


class NoRedirect(HTTPRedirectHandler):
    def redirect_request(self, request, response, code, message, headers, new_url):
        return None


def read_token(env_file):
    token = os.getenv("MY_AV_TOKEN", "").strip()
    if token:
        return token
    for line in env_file.read_text().splitlines() if env_file.is_file() else []:
        key, _, value = line.strip().removeprefix("export ").partition("=")
        if key.strip() == "MY_AV_TOKEN":
            parts = shlex.split(value, comments=True)
            if parts:
                return parts[0]
    path = credentials_path()
    if not path.is_file():
        return ""
    try:
        data = json.loads(path.read_text())
        token = data.get("token", "")
        if not isinstance(token, str) or not token or any(c.isspace() or ord(c) < 32 for c in token):
            raise ValueError
        return token
    except (ValueError, AttributeError):
        raise ApiError("Saved credentials are invalid; run setup again.") from None


def credentials_path():
    return Path(os.environ.get("XDG_CONFIG_HOME") or Path.home() / ".config") / "appvector" / "credentials.json"


def setup(launch=False, no_browser=False):
    if launch:
        command = [sys.executable, str(Path(__file__).resolve()), "setup"]
        manual = "Run this in your own terminal on the assistant's computer: " + shlex.join(command)
        if no_browser:
            command.append("--no-browser")
        if sys.platform == "darwin":
            shell_command = " ".join(shlex.quote(part) for part in command)
            if os.getenv("XDG_CONFIG_HOME"):
                shell_command = "XDG_CONFIG_HOME=" + shlex.quote(os.environ["XDG_CONFIG_HOME"]) + " " + shell_command
            script = 'tell application "Terminal" to do script ' + json.dumps(shell_command)
            try:
                subprocess.run(["osascript", "-e", script], check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
            except (OSError, subprocess.CalledProcessError):
                raise ApiError("Could not launch setup. " + manual) from None
        elif sys.platform.startswith("linux") and (os.getenv("DISPLAY") or os.getenv("WAYLAND_DISPLAY")):
            terminal = next((shutil.which(name) for name in ("x-terminal-emulator", "gnome-terminal", "konsole", "xterm") if shutil.which(name)), None)
            if not terminal:
                raise ApiError("No desktop terminal found. " + manual)
            separator = "--" if Path(terminal).name == "gnome-terminal" else "-e"
            try:
                subprocess.Popen([terminal, separator, *command], stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, start_new_session=True)
            except OSError:
                raise ApiError("Could not launch setup. " + manual) from None
        else:
            raise ApiError("Terminal launch is unavailable here. " + manual)
        print("Setup launched. Enter your AppVector production token privately in that terminal; then check auth-status.")
        return
    if not sys.stdin.isatty():
        raise ApiError("Run setup in your own interactive terminal; do not enter a token in agent chat.")
    print(f"Sign in and obtain your API token at {TOKEN_URL}")
    if not no_browser:
        try:
            if not webbrowser.open(TOKEN_URL):
                print("Could not open a browser; visit the link above manually.")
        except (webbrowser.Error, OSError):
            print("Could not open a browser; visit the link above manually.")
    try:
        with warnings.catch_warnings():
            warnings.simplefilter("error", getpass.GetPassWarning)
            token = getpass.getpass("AppVector production token (input hidden): ")
    except (EOFError, KeyboardInterrupt, getpass.GetPassWarning):
        raise ApiError("Setup cancelled; credentials unchanged.") from None
    if not token or any(c.isspace() or ord(c) < 32 for c in token):
        raise ApiError("Token must be non-empty and contain no whitespace or control characters.")
    path = credentials_path()
    path.parent.mkdir(parents=True, exist_ok=True, mode=0o700)
    os.chmod(path.parent, 0o700)
    temporary = None
    try:
        with NamedTemporaryFile(mode="w", dir=path.parent, delete=False, encoding="utf-8") as output:
            temporary = Path(output.name)
            os.chmod(temporary, 0o600)
            json.dump({"token": token}, output)
        temporary.replace(path)
    finally:
        if temporary:
            temporary.unlink(missing_ok=True)
    print("Credentials saved locally. Environment and .env credentials take precedence.")


def request(method, path, token="", body=None):
    headers = {"Accept": "application/json", "User-Agent": USER_AGENT}
    if token:
        headers["Authorization"] = "Token " + token
    if body is not None:
        headers["Content-Type"] = "application/json"
    req = Request(HOST + path, data=body, headers=headers, method=method)
    try:
        with build_opener(NoRedirect()).open(req, timeout=30) as response:
            raw = response.read()
            return json.loads(raw) if raw else None
    except HTTPError as error:
        try:
            result = json.load(error)
        except ValueError:
            result = {}
        code = (result.get("error_code") or result.get("code")) if isinstance(result, dict) else None
        suffix = f" ({code})" if isinstance(code, (int, str)) else ""
        if error.code == 403 and str(code) == "1010":
            suffix += " from Cloudflare"
        raise ApiError(f"HTTP {error.code}{suffix}") from None
    except (URLError, TimeoutError) as error:
        raise ApiError(f"Production request failed ({type(error).__name__}).") from None
    except ValueError:
        raise ApiError("Production returned a non-JSON response.") from None


class RedocParser(HTMLParser):
    def __init__(self):
        super().__init__()
        self.spec_url = None

    def handle_starttag(self, tag, attrs):
        if tag.lower() == "redoc":
            self.spec_url = dict(attrs).get("spec-url")


def redoc_schema_path(html):
    parser = RedocParser()
    parser.feed(html)
    if not parser.spec_url:
        raise ApiError("The production Redoc page did not expose a spec-url; inspect the page to locate its schema.")
    url = urlsplit(urljoin(REDOC, parser.spec_url))
    if url.scheme != "https" or url.netloc != "appvector.io" or url.fragment:
        raise ApiError("The Redoc schema URL is not on the AppVector production host.")
    return url.path + ("?" + url.query if url.query else "")


def redoc_schema(token):
    headers = {"Accept": "text/html", "User-Agent": USER_AGENT}
    if token:
        headers["Authorization"] = "Token " + token
    try:
        with build_opener(NoRedirect()).open(Request(REDOC, headers=headers), timeout=30) as response:
            html = response.read().decode("utf-8")
    except (HTTPError, URLError, TimeoutError, UnicodeError) as error:
        raise ApiError(f"Could not load the production Redoc page ({type(error).__name__}).") from None
    return request("GET", redoc_schema_path(html), token)


def update_docs(token, dry_run=False):
    schema = redoc_schema(token)
    if not isinstance(schema, dict) or not schema.get("openapi") or not schema.get("paths"):
        raise ApiError("Production did not return a valid OpenAPI schema.")
    content = json.dumps(schema, indent=2, ensure_ascii=False) + "\n"
    if token and token in content:
        raise ApiError("Production echoed the credential in its schema response.")
    if dry_run:
        cached = json.loads(CACHE.read_text()) if CACHE.is_file() else {}
        print(f"Dry run: {len(cached.get('paths', {}))} cached paths, {len(schema['paths'])} live paths; cache unchanged.")
        return
    with NamedTemporaryFile(mode="w", dir=CACHE.parent, delete=False, encoding="utf-8") as temporary:
        temp_path = Path(temporary.name)
        try:
            temporary.write(content)
            temporary.close()
            temp_path.replace(CACHE)
        finally:
            temp_path.unlink(missing_ok=True)
    print(f"Updated {CACHE.name} with {len(schema['paths'])} paths.")


def operations(schema):
    for path, endpoints in schema.get("paths", {}).items():
        for method, operation in endpoints.items():
            if method.upper() in METHODS and not operation.get("deprecated"):
                yield method.upper(), path, operation


def show_operation(schema, lookup, method):
    matches = {
        f"{verb} {path}": operation for verb, path, operation in operations(schema)
        if (lookup == path or lookup == operation.get("operationId"))
        and (method is None or verb == method)
    }
    if not matches:
        raise ApiError("Operation not found. Run search against the cached schema.")
    sections = schema.get("components", {}).get("schemas", {})
    referenced = {}

    def collect(node):
        if isinstance(node, list):
            for item in node:
                collect(item)
        elif isinstance(node, dict):
            ref = node.get("$ref", "")
            if ref.startswith("#/components/schemas/"):
                name = ref.rsplit("/", 1)[-1]
                if name in sections and name not in referenced:
                    referenced[name] = sections[name]
                    collect(referenced[name])
            for value in node.values():
                if isinstance(value, (dict, list)):
                    collect(value)

    collect(matches)
    print(json.dumps({"operations": matches, "schemas": referenced}, indent=2, ensure_ascii=False))


def redact(value, token):
    if isinstance(value, dict):
        return {key: "[redacted]" if key.lower() in SECRET_KEYS else redact(item, token)
                for key, item in value.items()}
    if isinstance(value, list):
        return [redact(item, token) for item in value]
    return value.replace(token, "[redacted]") if token and isinstance(value, str) else value


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--env-file", type=Path, default=Path(".env"))
    commands = parser.add_subparsers(dest="command", required=True)
    commands.add_parser("update-docs").add_argument("--dry-run", action="store_true")
    setup_command = commands.add_parser("setup")
    setup_command.add_argument("--launch", action="store_true")
    setup_command.add_argument("--no-browser", action="store_true")
    commands.add_parser("connect", help="Open private setup only if no token is configured")
    commands.add_parser("auth-status")
    commands.add_parser("validate")
    commands.add_parser("search").add_argument("query")
    show = commands.add_parser("show")
    show.add_argument("operation")
    show.add_argument("--method", choices=METHODS)
    call = commands.add_parser("call")
    call.add_argument("method", choices=METHODS)
    call.add_argument("path")
    call.add_argument("--query", action="append", default=[], metavar="KEY=VALUE")
    payload = call.add_mutually_exclusive_group()
    payload.add_argument("--json")
    payload.add_argument("--json-file", type=Path)
    args = parser.parse_args()

    token = ""
    try:
        if args.command in ("call", "connect", "auth-status"):
            token = read_token(args.env_file)
        if args.command == "setup":
            setup(args.launch, args.no_browser)
        elif args.command == "connect" and not token:
            setup(launch=True)
        elif args.command in ("auth-status", "connect"):
            if not token:
                raise ApiError("No production credentials configured. Run setup in your own terminal or set MY_AV_TOKEN.")
            print("AppVector production credentials are configured; API access has not been verified.")
        elif args.command == "validate":
            if not CACHE.is_file():
                raise ApiError("Production schema is not cached. Run update-docs first.")
            schema = json.loads(CACHE.read_text())
            if not isinstance(schema, dict) or not schema.get("openapi") or not isinstance(schema.get("paths"), dict) or not schema["paths"]:
                raise ApiError("Cached schema is invalid.")
            print(f"Cached schema is valid: {len(schema['paths'])} paths.")
        elif args.command == "update-docs":
            update_docs(token, args.dry_run)
        elif args.command == "call":
            if not token:
                raise ApiError("No production credentials configured. Run setup in your own terminal or set MY_AV_TOKEN.")
            if not args.path.startswith("/api/") or "?" in args.path or "#" in args.path:
                raise ApiError("Provide a production /api/ path. Use --query for query parameters.")
            query = [tuple(item.split("=", 1)) for item in args.query]
            if any(len(item) != 2 or not item[0] for item in query):
                raise ApiError("Use --query KEY=VALUE for each parameter.")
            path = args.path + ("?" + urlencode(query) if query else "")
            raw = args.json_file.read_text() if args.json_file else args.json
            body = json.dumps(json.loads(raw)).encode() if raw is not None else None
            result = request(args.method, path, token, body)
            print(json.dumps(redact(result, token), indent=2, ensure_ascii=False))
        else:
            if not CACHE.is_file():
                raise ApiError("Production schema is not cached. Run update-docs to fetch it before searching.")
            schema = json.loads(CACHE.read_text())
            if args.command == "show":
                show_operation(schema, args.operation, args.method)
            else:
                terms = args.query.lower().split()
                for verb, path, operation in operations(schema):
                    summary = operation.get("summary", "")
                    text = f"{verb} {path} {operation.get('operationId', '')} {summary}".lower()
                    if all(term in text for term in terms):
                        print(f"{verb} {path}  {summary}")
    except (ApiError, OSError, ValueError) as error:
        print(redact(str(error), token), file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
