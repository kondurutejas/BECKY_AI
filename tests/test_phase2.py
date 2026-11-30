"""Phase 2 tests use FastAPI's in-process client and never open a port."""

import json
import unittest
from unittest import mock

from fastapi.testclient import TestClient

from becky import server
from becky.config import SERVER_HOST


class TestBeckyServer(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.client = TestClient(server.app)

    def test_server_is_localhost_only(self):
        self.assertEqual(SERVER_HOST, "127.0.0.1")

    def test_ping(self):
        response = self.client.get("/ping")
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.json(), {"status": "ok", "assistant": "Becky"})

    def test_chat_requires_no_bearer_token(self):
        with (
            mock.patch.object(server._agent, "chat", return_value="Hello there."),
            mock.patch.object(server, "log_event") as log_event,
        ):
            response = self.client.post("/chat", json={"message": "Hi Becky"})

        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.text, "Hello there.")
        self.assertTrue(response.headers["content-type"].startswith("text/plain"))
        logged = json.dumps(log_event.call_args_list, default=str)
        self.assertNotIn("Hi Becky", logged)
        self.assertNotIn("Hello there.", logged)

    def test_chat_rejects_empty_or_oversized_messages(self):
        self.assertEqual(self.client.post("/chat", json={"message": ""}).status_code, 422)
        self.assertEqual(self.client.post("/chat", json={"message": "x" * 4001}).status_code, 422)

    def test_chat_formats_spoken_replies(self):
        for raw, expected in (
            ("Seven! 😊", "Seven!"),
            ("It’s 7️⃣! 👩🏽‍💻🇮🇳", "It’s 7!"),
            ("Hi❤️Tejas!", "Hi Tejas!"),
            ("₹50 for café #2.", "₹50 for café #2."),
            ("👍", "Could you ask me again?"),
        ):
            with self.subTest(raw=raw), mock.patch.object(server._agent, "chat", return_value=raw), mock.patch.object(server, "log_event"):
                result = self.client.post("/chat", json={"message": "Hi"})
                self.assertEqual(result.text, expected)

    def test_server_errors_do_not_return_exception_details(self):
        with (
            mock.patch.object(server._agent, "chat", side_effect=RuntimeError("private diagnostic")),
            mock.patch.object(server, "log_event"),
        ):
            response = self.client.post("/chat", json={"message": "Hi Becky"})

        self.assertEqual(response.status_code, 503)
        self.assertNotIn("private diagnostic", response.text)
        self.assertEqual(response.json()["detail"], "Becky could not process the request.")


if __name__ == "__main__":
    unittest.main(verbosity=2)
