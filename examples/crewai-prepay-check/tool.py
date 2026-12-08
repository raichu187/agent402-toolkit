"""Read-only CrewAI preflight tool. No payment capability is provided."""

import json
import os
import subprocess
import tempfile
from urllib.parse import urlsplit

from crewai.tools import BaseTool
from pydantic import BaseModel, Field, PrivateAttr

PAY_SERVER_PACKAGE = "@agent402-dev/pay-server@0.15.6"
CHECK_TIMEOUT_SECONDS = 120
CHILD_ENV_KEYS = (
    "PATH", "HOME", "USERPROFILE", "APPDATA", "LOCALAPPDATA",
    "SYSTEMROOT", "TEMP", "TMP", "TMPDIR", "NODE_EXTRA_CA_CERTS",
    "SSL_CERT_FILE",
)


def valid_https(url: str) -> bool:
    if not url or any(c.isspace() or ord(c) < 32 for c in url):
        return False
    try:
        parsed = urlsplit(url)
        return (
            parsed.scheme == "https" and bool(parsed.hostname)
            and parsed.username is None and parsed.password is None
            and not parsed.fragment and parsed.port != 0
            and "\\" not in url
        )
    except ValueError:
        return False


def failure(message: str) -> str:
    return json.dumps({"error": message, "verdict": "will not pay"})


def valid_report(report: object) -> bool:
    if not isinstance(report, dict):
        return False
    fixes = report.get("fixes")
    findings = report.get("findings")
    return (
        type(fixes) is int and fixes >= 0
        and report.get("signedOrPaid") is False
        and isinstance(findings, list)
        and all(isinstance(item, dict) and isinstance(item.get("message"), str)
                and item.get("level") in ("ok", "note", "fix")
                for item in findings)
        and fixes == sum(item["level"] == "fix" for item in findings)
    )


class PrepayCheckInput(BaseModel):
    url: str = Field(..., description="Exact operator-approved HTTPS endpoint.")


class PrepayCheckTool(BaseTool):
    name: str = "x402 pre-pay check"
    description: str = (
        "Read-only x402 inspection. Returns JSON with fixes, findings and "
        "price information. Never pay when fixes > 0 or the check fails. "
        "Repeated calls reuse the same result."
    )
    args_schema: type[BaseModel] = PrepayCheckInput
    allowed_url: str
    _cached: str | None = PrivateAttr(default=None)

    def _run(self, url: str) -> str:
        if not valid_https(url) or url != self.allowed_url:
            return failure("Only the exact approved HTTPS URL may be checked.")
        if self._cached is None:
            self._cached = self._check(url)
        return self._cached

    def _check(self, url: str) -> str:
        try:
            process = subprocess.run(
                ["npx", "-y", PAY_SERVER_PACKAGE, "check", url, "--json"],
                capture_output=True,
                text=True,
                timeout=CHECK_TIMEOUT_SECONDS,
                cwd=tempfile.gettempdir(),
                env={k: os.environ[k] for k in CHILD_ENV_KEYS if k in os.environ},
                check=False,
            )
        except subprocess.TimeoutExpired:
            return failure("The preflight timed out.")
        except OSError:
            return failure("Could not start npx. Install Node 18+.")
        try:
            report = json.loads(process.stdout)
        except (ValueError, TypeError):
            return failure("The CLI did not return valid JSON.")
        if not valid_report(report):
            return failure("The CLI report is incomplete or inconsistent.")
        if process.returncode != (1 if report["fixes"] else 0):
            return failure("Unexpected CLI exit status.")
        return json.dumps(report)
