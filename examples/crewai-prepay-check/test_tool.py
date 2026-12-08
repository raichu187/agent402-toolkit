"""Regression tests with mocked CLI output: no network, LLM or payments."""

import json
import subprocess
import unittest
from unittest.mock import patch

from main import verdict
from tool import PrepayCheckTool, valid_https

URL = "https://example.com/paid"


def report(fixes=0):
    return {
        "url": URL, "fixes": fixes, "signedOrPaid": False,
        "findings": ([{"level": "fix", "code": "header_undecodable",
                       "message": "Invalid payment header"}] if fixes else
                     [{"level": "ok", "code": "price", "message": "0.05 USDC"}]),
    }


class ToolTests(unittest.TestCase):
    def setUp(self):
        self.tool = PrepayCheckTool(allowed_url=URL)

    @patch("tool.subprocess.run")
    def test_rejects_non_https_and_other_endpoints(self, run):
        for url in ("http://127.0.0.1:8402/paid", "http://example.com/paid",
                    "file:///tmp/data", "https://example.com/other",
                    "https://other.example/paid"):
            with self.subTest(url=url):
                self.assertIn("error", json.loads(self.tool._run(url)))
        run.assert_not_called()

    def test_url_validation(self):
        self.assertTrue(valid_https(URL))
        for url in ("https://", "https://user:pass@example.com",
                    "https://example.com:99999", "https://example.com#fragment"):
            self.assertFalse(valid_https(url))

    @patch("tool.subprocess.run")
    def test_clean_report_and_one_cli_invocation(self, run):
        run.return_value = subprocess.CompletedProcess([], 0, json.dumps(report()), "")
        first = self.tool._run(URL)
        self.assertEqual(first, self.tool._run(URL))
        run.assert_called_once()
        self.assertEqual(run.call_args.args[0][0:2], ["npx", "-y"])
        self.assertEqual(run.call_args.args[0][-3:], ["check", URL, "--json"])
        self.assertNotIn("OPENAI_API_KEY", run.call_args.kwargs["env"])
        self.assertEqual(verdict(json.loads(first)), "Preflight passed; no payment made")

    @patch("tool.subprocess.run")
    def test_broken_report(self, run):
        run.return_value = subprocess.CompletedProcess([], 1, json.dumps(report(1)), "")
        result = json.loads(self.tool._run(URL))
        self.assertEqual(result["fixes"], 1)
        self.assertEqual(verdict(result), "Will not pay")

    @patch("tool.subprocess.run")
    def test_bad_report_fails_closed(self, run):
        run.return_value = subprocess.CompletedProcess([], 0, '{"fixes": 0}', "")
        self.assertEqual(verdict(json.loads(self.tool._run(URL))), "Will not pay")

    @patch("tool.subprocess.run")
    def test_timeout_fails_closed_and_is_not_retried(self, run):
        run.side_effect = subprocess.TimeoutExpired("npx", 120)
        self.assertEqual(verdict(json.loads(self.tool._run(URL))), "Will not pay")
        self.tool._run(URL)
        run.assert_called_once()


if __name__ == "__main__":
    unittest.main()
