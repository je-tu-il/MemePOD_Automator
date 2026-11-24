"""
Unit and Integration Tests for MemePOD Automator
"""
import unittest
import os
import tempfile
from unittest.mock import patch
import json
import urllib.request
import urllib.parse
import threading
import socketserver

import server

class TestMemePOD(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        database = tempfile.TemporaryDirectory()
        cls.addClassCleanup(database.cleanup)
        engine = server.AuthEngine(os.path.join(database.name, "accounts.db"))
        auth_patch = patch.object(server, "auth_engine", engine)
        auth_patch.start()
        cls.addClassCleanup(auth_patch.stop)

        cls.httpd = socketserver.TCPServer(("127.0.0.1", 0), server.MemePODHandler)
        cls.port = cls.httpd.server_address[1]
        cls.addClassCleanup(cls.httpd.server_close)
        cls.thread = threading.Thread(target=cls.httpd.serve_forever, daemon=True)
        cls.thread.start()
        cls.addClassCleanup(cls.thread.join)
        cls.addClassCleanup(cls.httpd.shutdown)

    def test_health_check(self):
        url = f"http://127.0.0.1:{self.port}/health"
        req = urllib.request.Request(url)
        with urllib.request.urlopen(req, timeout=5) as resp:
            self.assertEqual(resp.status, 200)
            data = json.loads(resp.read().decode("utf-8"))
            self.assertEqual(data["status"], "healthy")
            self.assertEqual(data["service"], "MemePOD Automator")

    def test_workflows_list(self):
        url = f"http://127.0.0.1:{self.port}/api/workflows"
        req = urllib.request.Request(url)
        with urllib.request.urlopen(req, timeout=5) as resp:
            self.assertEqual(resp.status, 200)
            data = json.loads(resp.read().decode("utf-8"))
            self.assertIn("workflows", data)
            filenames = [w["filename"] for w in data["workflows"]]
            self.assertIn("workflow_meme_tiktok.json", filenames)
            self.assertIn("workflow_modifie.json", filenames)
            self.assertIn("workflow_a_envoyer.json", filenames)

    def test_calc_margin(self):
        url = f"http://127.0.0.1:{self.port}/api/calc_margin"
        payload = {
            "retail_price": 30.0,
            "cost_price": 10.0,
            "shipping": 5.0,
            "shipping_charged": 0.0,
            "cpa": 5.0,
            "platform_fee_pct": 5.0,
            "monthly_units": 100
        }
        req = urllib.request.Request(
            url,
            data=json.dumps(payload).encode("utf-8"),
            headers={"Content-Type": "application/json"}
        )
        with urllib.request.urlopen(req, timeout=5) as resp:
            self.assertEqual(resp.status, 200)
            data = json.loads(resp.read().decode("utf-8"))
            self.assertEqual(data["status"], "success")
            metrics = data["metrics"]
            # 30 rev - 10 cost - 5 ship - 5 cpa - 1.5 fee = 8.5 net profit
            self.assertAlmostEqual(metrics["net_profit_per_unit"], 8.5, places=1)
            self.assertEqual(metrics["monthly_net_profit"], 850.0)

    @patch.object(server, "GEMINI_API_KEY", "")
    def test_slogan_generator(self):
        url = f"http://127.0.0.1:{self.port}/api/generate_slogan"
        payload = {"niche": "dev", "tone": "Satirique"}
        req = urllib.request.Request(
            url,
            data=json.dumps(payload).encode("utf-8"),
            headers={"Content-Type": "application/json"}
        )
        with urllib.request.urlopen(req, timeout=10) as resp:
            self.assertEqual(resp.status, 200)
            data = json.loads(resp.read().decode("utf-8"))
            self.assertEqual(data["status"], "success")
            self.assertTrue(len(data["concepts"]) >= 1)
            self.assertIn("slogan", data["concepts"][0])

    def test_auth_routes_and_payload(self):
        # Test Register
        url = f"http://127.0.0.1:{self.port}/api/auth/register"
        payload = {"email": "podseller@store.com", "password": "StoreSecret2026", "name": "POD Master"}
        req = urllib.request.Request(
            url,
            data=json.dumps(payload).encode("utf-8"),
            headers={"Content-Type": "application/json"}
        )
        with urllib.request.urlopen(req, timeout=5) as resp:
            self.assertEqual(resp.status, 200)
            data = json.loads(resp.read().decode("utf-8"))
            self.assertTrue(data["success"])
            token = data["data"]["token"]
            self.assertEqual(data["data"]["user"]["email"], "podseller@store.com")

        # Test Auth /me with Bearer token
        url_me = f"http://127.0.0.1:{self.port}/api/auth/me"
        req_me = urllib.request.Request(
            url_me,
            headers={"Authorization": f"Bearer {token}"}
        )
        with urllib.request.urlopen(req_me, timeout=5) as resp:
            self.assertEqual(resp.status, 200)
            data_me = json.loads(resp.read().decode("utf-8"))
            self.assertTrue(data_me["success"])
            self.assertEqual(data_me["user"]["email"], "podseller@store.com")

if __name__ == "__main__":
    unittest.main()
