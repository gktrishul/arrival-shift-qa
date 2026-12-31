import csv
import unittest
from unittest.mock import patch

from analysis import historical as h
from analysis.tables import DATA


class HistoricalTests(unittest.TestCase):
    def test_paper_values(self):
        text = h.report(DATA)
        for fragment in ('9/9', '0.356 → 0.694', '0.277 → 0.294', 'nq_open: 5 seeds; mean arrival change +0.103', 'a10_fp16: 3 seeds; mean arrival change +0.145', 'a10_inloop_int8: 3 seeds; mean arrival change +0.165', 'frozen, nonempty: 0/6', 'frozen, empty: 9/9'):
            self.assertIn(fragment, text)

    def corrupt(self, name, mutate, func, message):
        original = h.read
        def patched(path, *args):
            rows = original(path, *args)
            if path.name == name:
                mutate(rows)
            return rows
        with patch.object(h, 'read', side_effect=patched), self.assertRaisesRegex(ValueError, message):
            func(DATA)

    def test_missing_cycle(self):
        self.corrupt('ece_cycles.csv', lambda rs: rs.pop(), h.windows, 'Missing cycle')

    def test_shock_crosscheck(self):
        self.corrupt('ece_cycles.csv', lambda rs:rs[0].update(ece='0'), h.windows, 'does not match')

    def test_wrong_device(self):
        self.corrupt('ece_cycles.csv', lambda rs:rs[-1].update(backend='mps'), h.windows, 'metadata')

    def test_missing_pair(self):
        self.corrupt('calibration_pairs.csv', lambda rs:rs.pop(), h.windows, 'roster')

    def test_impossible_joint_count(self):
        self.corrupt('historical_blanks.csv', lambda rs:rs[0].update(credited_blanks='7'), h.blanks, 'Impossible')
