import unittest
from datetime import datetime, timedelta, timezone
from decimal import Decimal
from unittest.mock import patch

import forward_validation_adx30 as feed
import paper_trader as paper


class SignalTests(unittest.TestCase):
    def test_cross_and_adx_boundary(self):
        for averages, expected in [
            ([3, 2, 1, 2], (True, False)),
            ([1, 2, 3, 2], (False, True)),
            ([2, 2, 2, 2], (False, False)),
        ]:
            with patch.object(paper.engine, "_segmented_moving_average", side_effect=averages):
                up, down, adx = paper.signal_at([], 1, [0, 0], [None, Decimal("30")])
            self.assertEqual((up, down), expected)
            self.assertEqual(adx, Decimal("30"))

    def test_entry_threshold(self):
        candle = {"time": datetime(2026, 11, 2, tzinfo=timezone.utc), "close": Decimal("100")}
        for adx, expected in [(Decimal("29.99"), False), (Decimal("30"), True), (Decimal("31"), True)]:
            state = paper.new_state()
            with patch.object(paper, "signal_at", return_value=(True, False, adx)):
                paper.process_candle(state, [candle], [], 0, [], [])
            self.assertEqual(state["pending_entry"], expected)

    def test_gap_resets_cross(self):
        self.assertEqual(paper.signal_at([], 1, [0, 1], [None, None]), (False, False, None))

    def test_missing_download_is_not_no_signal(self):
        end = datetime(2026, 10, 31, 3, tzinfo=timezone.utc)
        with patch.object(feed, "fetch_batch", return_value=[]):
            with self.assertRaisesRegex(RuntimeError, "Datos atrasados"):
                feed.download_closed_candles(end, {}, end + timedelta(hours=3))

    def test_incomplete_hour_not_saved(self):
        end = datetime(2026, 10, 31, 3, tzinfo=timezone.utc)
        ms = int((end + timedelta(hours=1)).timestamp() * 1000)
        row = [ms, "100", "101", "99", "100", "0", ms + feed.HOUR_MS - 1]
        cached = {}
        with patch.object(feed, "fetch_batch", return_value=[row]), patch.object(feed, "save_forward_candles") as save:
            self.assertEqual(feed.download_closed_candles(end, cached, end + timedelta(hours=1, minutes=30)), 0)
            self.assertEqual(cached, {})
            save.assert_not_called()

    def test_duplicate_batch_is_rejected(self):
        end = datetime(2026, 10, 31, 3, tzinfo=timezone.utc)
        ms = int((end + timedelta(hours=1)).timestamp() * 1000)
        row = [ms, "100", "101", "99", "100", "0", ms + feed.HOUR_MS - 1]
        with patch.object(feed, "fetch_batch", return_value=[row, row]):
            with self.assertRaisesRegex(ValueError, "duplicadas"):
                feed.download_closed_candles(end, {}, end + timedelta(hours=3))


if __name__ == "__main__":
    unittest.main()
