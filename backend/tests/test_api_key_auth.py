import os
import unittest
from unittest.mock import patch

with patch.dict(os.environ, {"GROQ_API_KEY": "test-groq-api-key"}):
    from fastapi.testclient import TestClient

    from app.main import app


TEST_ENV = {
    "CODEBASE_API_KEY": "test-codebase-api-key",
    "GROQ_API_KEY": "test-groq-api-key",
}


class APIKeyAuthTests(unittest.TestCase):
    def setUp(self) -> None:
        self.search_payload = {
            "repo_name": "missing-repo",
            "query": "authentication flow",
            "top_k": 1,
        }

    def test_api_request_without_key_returns_401(self) -> None:
        with patch.dict(os.environ, TEST_ENV, clear=False):
            client = TestClient(app)
            response = client.post("/api/search", json=self.search_payload)

        self.assertEqual(response.status_code, 401)

    def test_api_request_with_incorrect_key_returns_401(self) -> None:
        with patch.dict(os.environ, TEST_ENV, clear=False):
            client = TestClient(app)
            response = client.post(
                "/api/search",
                headers={"X-API-Key": "wrong-key"},
                json=self.search_payload,
            )

        self.assertEqual(response.status_code, 401)

    def test_api_request_with_correct_key_is_allowed(self) -> None:
        with patch.dict(os.environ, TEST_ENV, clear=False):
            client = TestClient(app)
            response = client.post(
                "/api/search",
                headers={"X-API-Key": "test-codebase-api-key"},
                json=self.search_payload,
            )

        self.assertEqual(response.status_code, 404)

    def test_api_request_when_configured_key_missing_returns_401(self) -> None:
        with patch.dict(os.environ, {"GROQ_API_KEY": "test-groq-api-key"}, clear=True):
            client = TestClient(app)
            response = client.post(
                "/api/search",
                headers={"X-API-Key": "provided-key"},
                json=self.search_payload,
            )

        self.assertEqual(response.status_code, 401)

    def test_health_remains_public_without_key(self) -> None:
        with patch.dict(os.environ, {}, clear=True):
            client = TestClient(app)
            response = client.get("/health")

        self.assertEqual(response.status_code, 200)


if __name__ == "__main__":
    unittest.main()
