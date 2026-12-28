import tempfile
import threading
import unittest
from contextlib import closing
from http.server import HTTPServer
from pathlib import Path
from unittest.mock import patch

from demo import Receiver
from relay import connect, drain, ingest


class QueueTests(unittest.TestCase):
    def test_round_trip_across_restart(self):
        events = [{"update_id": key} for key in [101, 101, 104, 105]]
        with tempfile.TemporaryDirectory() as tmp, HTTPServer(("127.0.0.1", 0), Receiver) as server:
            server.failed_once = False
            thread = threading.Thread(target=server.serve_forever, daemon=True)
            thread.start()
            try:
                path = Path(tmp) / "queue.sqlite"
                with closing(connect(path)) as db:
                    ingest(db, events)
                    drain(db, server.server_port, lambda: 10)
                with closing(connect(path)) as db:
                    ingest(db, events)
                    drain(db, server.server_port, lambda: 11)
                    self.assertEqual(db.execute("SELECT attempts FROM queue WHERE id=101").fetchone(), (1,))
                    drain(db, server.server_port, lambda: 12)
                    self.assertEqual(db.execute("SELECT state,attempts FROM queue ORDER BY id").fetchall(),
                                     [("sent", 2), ("sent", 1), ("dead", 1)])
            finally:
                server.shutdown()
                thread.join()

    def test_conflict_rolls_back_whole_batch(self):
        with closing(connect(":memory:")) as db:
            with self.assertRaises(ValueError):
                ingest(db, [{"update_id":7}, {"update_id":7,"message":"other"}])
            self.assertEqual(db.execute("SELECT count(*) FROM queue").fetchone(), (0,))

    @patch("relay.post", return_value=429)
    def test_retry_limit(self, send):
        with closing(connect(":memory:")) as db:
            ingest(db, [{"update_id":1}])
            for t in (0, 2, 6, 14, 30):
                drain(db, 8765, lambda: t)
            self.assertEqual(send.call_count, 4)
            self.assertEqual(db.execute("SELECT state FROM queue").fetchone(), ("dead",))

