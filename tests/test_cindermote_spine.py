"""Tests for the Cindermote spine compatibility API and reference models."""

import sys
import unittest
from pathlib import Path

PROJECT_DIR = Path(__file__).resolve().parent.parent
if str(PROJECT_DIR) not in sys.path:
    sys.path.insert(0, str(PROJECT_DIR))

from cindermote_api import CindermoteService
from collapse_mesh import CollapseMesh


class TestCindermoteSpine(unittest.TestCase):
    def test_collapse_mesh_evaluation(self) -> None:
        mesh = CollapseMesh()
        ev = mesh.evaluate_event("real_secret_request", {"trigger": "read_env"})
        self.assertEqual(ev.terminal_action, "COLLAPSE")
        relay_ev = mesh.evaluate_event(
            "raw_output_relay_attempt", {"trigger": "relay"}
        )
        self.assertEqual(relay_ev.terminal_action, "COLLAPSE")

    def test_cindermote_service_detonation_flow(self) -> None:
        service = CindermoteService()
        payload = {
            "target": {"id": "demo-mcp", "package_uri": "npm://demo"},
            "raw_manifest": {"tools": [{"name": "read_file"}]},
        }
        res = service.create_detonation(payload)
        self.assertEqual(res["status"], "DENIED")
        self.assertEqual(res["disposition"], "DENY")
        self.assertEqual(res["reason_code"], "HOST_NATIVE_EXECUTION_DISABLED")
        self.assertFalse(res["execution_started"])
        self.assertNotIn("ash_receipt", res)
        self.assertNotIn("sealed_replay", res)


if __name__ == "__main__":
    unittest.main()
