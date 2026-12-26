import json
import os
import sqlite3
import unittest
from contextlib import closing
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch

import httpx
import r2_ai as ai
from demo_seed.__main__ import apply
from fastapi import FastAPI
from fastapi.testclient import TestClient


class ExplanationTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.folder = TemporaryDirectory()
        cls.addClassCleanup(cls.folder.cleanup)
        cls.db = Path(cls.folder.name) / "source.sqlite"
        with closing(sqlite3.connect(cls.db)) as db, db:
            db.execute("PRAGMA foreign_keys=ON")
            apply(db, 150)
        app = FastAPI()
        app.include_router(ai.router)
        cls.client = TestClient(app)

    def setUp(self):
        self.env = patch.dict(
            os.environ,
            {
                "BIDSPHERE_DB": str(self.db),
                "GEMINI_API_KEY": "",
                "OPENROUTER_API_KEY": "",
            },
        )
        self.env.start()
        self.addCleanup(self.env.stop)

    def explain(self, code="DEMO2-0001", version="01"):
        return self.client.post(
            "/api/r2/explain", json={"code": code, "version": version}
        )

    def test_no_keys_and_old_version(self):
        response = self.explain().json()
        self.assertEqual(response["status"], "Theo")
        self.assertEqual(response["method"], "rules")
        self.assertTrue(response["needs_review"])
        self.assertEqual(
            [a["state"] for a in response["provider_status"]],
            ["missing_key", "missing_key"],
        )
        self.assertIn("500000000", response["citations"][0]["quote"])
        old = self.explain(version="00").json()
        self.assertEqual(old["status"], "Chưa đối chiếu")
        self.assertIn("600000000", old["citations"][0]["quote"])
        self.assertEqual(self.explain(version="99").status_code, 404)
        self.assertEqual(self.explain(code="IB2600636833").status_code, 422)

    def test_unanchored_source_abstains(self):
        row = {
            "hsmt_html": "<p>Chưa có bản trích</p>",
            "requirements": '[{"id":"NL01","label":"Doanh thu"}]',
        }
        citations = ai.excerpts(row)
        self.assertFalse(citations)
        response = ai.explain_with_sources(
            "DEMO2-0001", "01", "Theo", "Đủ", citations, {}
        )
        self.assertEqual(response["status"], "Thiếu căn cứ")
        self.assertEqual(response["provider_status"], [])

    def test_provider_success_and_fallback_without_profile_or_keys_in_output(self):
        for first in (
            "ok",
            "timeout",
            "quota",
            "invalid_id",
            "invalid_json",
            "network",
        ):
            with self.subTest(first=first):
                calls = []

                def serve(request, first=first, calls=calls):
                    calls.append(request.url.host)
                    body = json.loads(request.content)
                    self.assertNotIn("6,000,000,000", str(body))
                    self.assertEqual(body["response_format"]["type"], "json_schema")
                    self.assertIn("authorization", request.headers)
                    answer = {"clause_ids": ["NL02", "NL01"], "next_check": "capacity"}
                    content = json.dumps(answer)
                    if len(calls) == 1:
                        if first == "timeout":
                            raise httpx.ReadTimeout("timeout", request=request)
                        if first == "quota":
                            return httpx.Response(429)
                        if first == "network":
                            raise httpx.ConnectError("connect", request=request)
                        if first == "invalid_id":
                            content = json.dumps(
                                {"clause_ids": ["MADE_UP"], "next_check": "capacity"}
                            )
                        if first == "invalid_json":
                            content = "invalid"
                    return httpx.Response(
                        200, json={"choices": [{"message": {"content": content}}]}
                    )

                transport = httpx.MockTransport(serve)
                factory = httpx.Client
                with (
                    patch.dict(
                        os.environ,
                        {
                            "GEMINI_API_KEY": "test-google",
                            "OPENROUTER_API_KEY": "test-openrouter",
                        },
                    ),
                    patch.object(
                        ai.httpx,
                        "Client",
                        side_effect=lambda factory=factory, transport=transport, **kwargs: (
                            factory(transport=transport, **kwargs)
                        ),
                    ),
                ):
                    response = self.explain().json()
                self.assertEqual(
                    response["method"], "gemini" if first == "ok" else "openrouter"
                )
                self.assertEqual(response["citations"][0]["id"], "NL02")
                self.assertEqual(len(calls), 1 if first == "ok" else 2)
                self.assertNotIn("test-google", str(response))
                self.assertNotIn("test-openrouter", str(response))

    def test_both_invalid_and_local_model_unavailable(self):
        with (
            patch.dict(
                os.environ, {"GEMINI_API_KEY": "demo", "OPENROUTER_API_KEY": "demo"}
            ),
            patch.object(ai, "provider_selection", side_effect=ValueError("invalid")),
        ):
            self.assertEqual(self.explain().json()["method"], "rules")
        with patch.object(ai, "TRAINING", Path(self.folder.name) / "missing"):
            response = self.client.post(
                "/api/r2/extract-local", json={"code": "DEMO2-0001", "version": "01"}
            ).json()
        self.assertEqual(response["state"], "model_unavailable")
        self.assertEqual(response["fields"][0]["result"]["amount"], 500000000)
        self.assertEqual(response["fields"][-1]["result"]["unit"], "ngày")
