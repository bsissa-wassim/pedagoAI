"""Essential checks without synthetic successful lessons or model responses."""

import unittest
from pathlib import Path

from pydantic import ValidationError
from starlette.testclient import TestClient

from frontend.server import app
from backend.services.assets import AssetService
from backend.services.prompts import constrained_output_schema
from schemas.generation import PedagogyOutput
from schemas.request import SessionRequest


class Contracts(unittest.TestCase):
    def test_frontend_and_rejected_request(self):
        with TestClient(app) as client:
            self.assertEqual(client.get("/").status_code, 200)
            self.assertEqual(client.get("/static/app.js").status_code, 200)
            self.assertEqual(client.post("/api/runs", json={"grade": 2}).status_code, 422)

    def test_invalid_asset_is_not_a_placeholder(self):
        with self.assertRaises(ValueError):
            AssetService().get_asset("missing")

    def test_unsupported_grade_is_rejected(self):
        with self.assertRaises(ValidationError):
            SessionRequest.model_validate({"subject": "science", "grade": 2, "topic": "Nutrition", "duration_minutes": 35, "language": "fr"})

    def test_no_cloud_backend_is_shipped(self):
        self.assertFalse(Path("backend/services/openrouter.py").exists())
        self.assertFalse(Path("backend/services/drafts.py").exists())

    def test_schema_requires_structured_plan(self):
        schema = constrained_output_schema("pedagogy_agent", {}, PedagogyOutput)
        self.assertIn("learning_objectives", schema["required"])
        self.assertFalse(schema["additionalProperties"])
