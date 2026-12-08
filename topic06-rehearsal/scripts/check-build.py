"""Verify the build badge with an HTTP request. No extra packages required."""
import argparse
import os
import re
import subprocess
import sys
import time
from html.parser import HTMLParser
from pathlib import Path
from urllib.request import urlopen


class Badge(HTMLParser):
    def __init__(self):
        super().__init__()
        self.tag = None
        self.in_badge = self.in_code = False
        self.label = ""

    def handle_starttag(self, tag, attrs):
        attrs = dict(attrs)
        if tag == "footer" and "build-badge" in attrs.get("class", "").split():
            self.in_badge = True
            self.tag = attrs.get("title")
        elif self.in_badge and tag == "code":
            self.in_code = True

    def handle_endtag(self, tag):
        if tag == "footer":
            self.in_badge = self.in_code = False
        elif tag == "code":
            self.in_code = False

    def handle_data(self, data):
        if self.in_code:
            self.label += data


def verify(url, label, tag, timeout):
    deadline = time.monotonic() + timeout
    while True:
        try:
            with urlopen(url, timeout=min(timeout, 5)) as response:
                if "no-store" not in response.headers.get("Cache-Control", "").lower():
                    raise ValueError("app response must use Cache-Control: no-store")
                badge = Badge()
                badge.feed(response.read(1024 * 1024).decode())
            if (badge.label.strip(), badge.tag) != (label, f"Image tag: {tag}"):
                raise ValueError(
                    f"expected {label!r} / {tag!r}; "
                    f"got {badge.label.strip()!r} / {badge.tag!r}"
                )
            return
        except (OSError, ValueError) as error:
            if time.monotonic() >= deadline:
                raise SystemExit(f"Build check failed: {error}") from None
            time.sleep(1)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--local", action="store_true", help="smoke test a freshly staged app")
    parser.add_argument("--url", help="Bring Your Own Mission app homepage")
    parser.add_argument("--build", help="Actions run number, or number.attempt on a rerun")
    parser.add_argument("--tag", help="exact image tag reported by Actions")
    parser.add_argument("--timeout", type=int, default=30)
    args = parser.parse_args()
    if args.timeout < 1:
        parser.error("--timeout must be positive")
    if args.local:
        if args.url or args.build or args.tag:
            parser.error("--local does not accept --url, --build or --tag")
        # Boot on an ephemeral loopback port. A subprocess keeps app/config state
        # separate from the seed script and prevents inherited build metadata.
        env = {k: v for k, v in os.environ.items() if k not in (
            "APP_VERSION", "APP_BUILD_NUMBER", "APP_BUILD_ATTEMPT", "PYTHONPATH",
        )}
        env["PYTHONDONTWRITEBYTECODE"] = "1"
        program = (
            "from app.main import Handler; from http.server import ThreadingHTTPServer; "
            "s=ThreadingHTTPServer(('127.0.0.1',0),Handler); "
            "print(s.server_port,flush=True); s.serve_forever()"
        )
        with subprocess.Popen([sys.executable, "-c", program],
                              cwd=Path(__file__).resolve().parents[1], env=env,
                              stdout=subprocess.PIPE, text=True) as app:
            try:
                port = app.stdout.readline().strip()
                if not port.isdigit():
                    raise SystemExit("Staged app failed to start")
                verify(f"http://127.0.0.1:{port}/", "Local build", "local", args.timeout)
            finally:
                app.terminate()
        print("Bring Your Own Mission staged app: Local build badge verified.")
    else:
        if not (args.url and args.url.startswith(("http://", "https://"))
                and args.build and re.fullmatch(r"[1-9]\d*(?:\.[1-9]\d*)?", args.build)
                and args.tag and re.fullmatch(r"main-[a-f0-9]{7}-[0-9]+", args.tag)):
            parser.error("provide --url, --build N[.ATTEMPT], and --tag main-SHA-TIMESTAMP")
        verify(args.url, f"Build {args.build}", args.tag, args.timeout)
        print(f"Verified Build {args.build} / {args.tag}.")


if __name__ == "__main__":
    main()
