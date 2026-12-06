import json
import sqlite3
import unittest
import uuid
from datetime import datetime, timezone, timedelta

from space.app.desktop_bridge_cache import latest_pos_snapshot


class DesktopBridgeSnapshotTests(unittest.TestCase):
    def setUp(self):
        self.connection = sqlite3.connect(":memory:")
        self.connection.row_factory = sqlite3.Row
        self.connection.execute("""CREATE TABLE desktop_bridge_commands(
            id TEXT PRIMARY KEY, business_id TEXT NOT NULL, command_type TEXT NOT NULL,
            payload_json TEXT NOT NULL, status TEXT NOT NULL, result_json TEXT,
            updated_at TEXT NOT NULL)""")
        self.business_id = str(uuid.uuid4())
        self.now = datetime.now(timezone.utc)

    def tearDown(self):
        self.connection.close()

    def _insert(self, command_id, business_id, department_id, status="completed", age=0):
        stamp = (self.now - timedelta(seconds=age)).isoformat()
        result = {"date": "2026-12-06", "total_cash": 125.5, "total_transfer": 20,
                  "items": [{"code": "000123", "quantity": 2, "unit_price": 72.75}]}
        self.connection.execute(
            "INSERT INTO desktop_bridge_commands VALUES(?,?,?,?,?,?,?)",
            (command_id, business_id, "pull_pos_sales",
             json.dumps({"department_id": department_id, "caja_ids": [2, 3]}),
             status, json.dumps(result), stamp))

    def test_latest_completed_snapshot_is_available_without_live_bridge(self):
        self._insert("cmd-1", self.business_id, 4)
        snapshot = latest_pos_snapshot(self.connection, self.business_id, 4, self.now)
        self.assertEqual(snapshot["status"], "cached")
        self.assertEqual(snapshot["department_id"], 4)
        self.assertEqual(snapshot["result"]["items"][0]["code"], "000123")
        self.assertFalse(snapshot["is_stale"])

    def test_latest_snapshot_is_scoped_to_business_and_department(self):
        self._insert("cmd-other-dept", self.business_id, 7)
        self._insert("cmd-other-business", str(uuid.uuid4()), 4)
        with self.assertRaises(LookupError):
            latest_pos_snapshot(self.connection, self.business_id, 4, self.now)

    def test_stale_snapshot_is_returned_with_explicit_stale_flag(self):
        self._insert("cmd-old", self.business_id, 4, age=1800)
        snapshot = latest_pos_snapshot(self.connection, self.business_id, 4, self.now)
        self.assertTrue(snapshot["is_stale"])
        self.assertEqual(snapshot["age_seconds"], 1800)


if __name__ == "__main__":
    unittest.main()


# Keep the cash-count persistence regression tests in the schema CI test suite.
from tests.test_original_cash_count import OriginalCashCountTests
