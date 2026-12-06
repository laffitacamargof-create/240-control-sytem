import json
import sqlite3
import unittest
import uuid
from contextlib import contextmanager
from datetime import datetime, timezone
from unittest.mock import patch

from starlette.requests import Request

from space.app import main


class DesktopBridgeSnapshotTests(unittest.TestCase):
    def setUp(self):
        self.connection = sqlite3.connect(":memory:")
        self.connection.row_factory = sqlite3.Row
        self.connection.execute("""CREATE TABLE desktop_bridge_commands(
            id TEXT PRIMARY KEY, business_id TEXT NOT NULL, command_type TEXT NOT NULL,
            payload_json TEXT NOT NULL, status TEXT NOT NULL, result_json TEXT,
            updated_at TEXT NOT NULL)""")
        self.business_id = str(uuid.uuid4())

        @contextmanager
        def test_db():
            yield self.connection

        self.db_patch = patch.object(main, "db", test_db)
        self.db_patch.start()

    def tearDown(self):
        self.db_patch.stop()
        self.connection.close()

    def _request(self):
        request = Request({"type": "http", "method": "GET", "path": "/api/desktop/bridge/latest",
                           "headers": [], "query_string": b"", "server": ("test", 80),
                           "scheme": "http"})
        request.state.desktop_sync_business_id = self.business_id
        return request

    def test_latest_completed_snapshot_is_available_without_live_bridge(self):
        stamp = datetime.now(timezone.utc).isoformat()
        result = {"date": "2026-12-06", "total_cash": 125.5, "total_transfer": 20,
                  "items": [{"code": "000123", "quantity": 2, "unit_price": 72.75}]}
        self.connection.execute(
            "INSERT INTO desktop_bridge_commands VALUES(?,?,?,?,?,?,?)",
            ("cmd-1", self.business_id, "pull_pos_sales",
             json.dumps({"department_id": 4, "caja_ids": [2, 3]}),
             "completed", json.dumps(result), stamp))
        snapshot = main.get_latest_desktop_bridge_snapshot(self._request(), department_id=4)
        self.assertEqual(snapshot["status"], "cached")
        self.assertEqual(snapshot["department_id"], 4)
        self.assertEqual(snapshot["result"]["items"][0]["code"], "000123")
        self.assertFalse(snapshot["is_stale"])

    def test_latest_snapshot_is_scoped_to_business_and_department(self):
        stamp = datetime.now(timezone.utc).isoformat()
        for business_id, department_id, command_id in [
            (self.business_id, 7, "cmd-other-dept"),
            (str(uuid.uuid4()), 4, "cmd-other-business")
        ]:
            self.connection.execute(
                "INSERT INTO desktop_bridge_commands VALUES(?,?,?,?,?,?,?)",
                (command_id, business_id, "pull_pos_sales",
                 json.dumps({"department_id": department_id, "caja_ids": [1]}),
                 "completed", json.dumps({"items": [{"code": command_id}]}), stamp))
        with self.assertRaises(main.HTTPException) as raised:
            main.get_latest_desktop_bridge_snapshot(self._request(), department_id=4)
        self.assertEqual(raised.exception.status_code, 404)


if __name__ == "__main__":
    unittest.main()
