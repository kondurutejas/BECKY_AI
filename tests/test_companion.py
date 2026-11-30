import unittest
from fastapi.testclient import TestClient
from becky import server


class CompanionTest(unittest.TestCase):
    def test_screen_and_status(self):
        with TestClient(server.app) as client:
            page = client.get("/")
            self.assertEqual(page.status_code, 200)
            self.assertIn('fetch("/state"', page.text)
            self.assertEqual(client.get("/state").json(), {"thinking": False})
            with server._conversation_lock:
                self.assertEqual(client.get("/state").json(), {"thinking": True})
