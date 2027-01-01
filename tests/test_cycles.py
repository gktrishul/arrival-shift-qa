import unittest
from unittest.mock import patch

from analysis import cycles as c
from analysis.tables import DATA


class CycleTests(unittest.TestCase):
    def test_paper_values(self):
        text = c.report(DATA)
        for fragment in ('mean 15.8/48 blanks, range 13 to 19', 'live: 4/240 blanks at cycle 1; 10/1440 over cycles 1-6',
                         'frozen: 63/240 blanks at cycle 1; 447/1440 over cycles 1-6',
                         'live arm, cycles 0-14: 1050; blank 0; refusal-like 0',
                         'frozen arm, cycles 0-14: 1050; blank 0; refusal-like 0'):
            self.assertIn(fragment, text)

    def test_figure_coordinates(self):
        text = c.figure(DATA)
        for row in ('| 0 | TriviaQA | 15.8 | 15.8 |  |  |', '| 1 | TriviaQA | 12.6 | 0.8 | 0.275 | 0.306 |',
                    '| 6 | TriviaQA | 15.2 | 0.2 | 0.280 | 0.463 |', '| 7 | SQuAD 2.0 | 15.0 | 0.0 | 0.294 | 0.694 |'):
            self.assertIn(row, text)

    def corrupt(self, name, mutate, func, message):
        original = c.read
        def patched(path, *args):
            rows = original(path, *args)
            if path.name == name:
                mutate(rows)
            return rows
        with patch.object(c, 'read', side_effect=patched), self.assertRaisesRegex(ValueError, message):
            func(DATA)

    def test_missing_cycle(self):
        self.corrupt('smollm2_cycle_blanks.csv', lambda rs: rs.pop(), c.blank_counts, 'Incomplete')

    def test_arms_must_agree_before_updates(self):
        def bump(rs):
            r = next(r for r in rs if r['arm'] == 'live' and r['cycle'] == '0')
            r['blanks'] = str(int(r['blanks']) + 1)
        self.corrupt('smollm2_cycle_blanks.csv', bump, c.blank_counts, 'before any update')

    def test_arrival_crosscheck(self):
        def bump(rs):
            r = next(r for r in rs if r['arm'] == 'frozen' and r['cycle'] == '7')
            r['blanks'] = '14'
        self.corrupt('smollm2_cycle_blanks.csv', bump, c.blank_counts, 'Table 2')

    def test_blanks_cannot_exceed_batch(self):
        self.corrupt('smollm2_cycle_blanks.csv', lambda rs: rs[0].update(blanks='49'), c.blank_counts, 'Invalid')

    def test_teacher_route_count(self):
        self.corrupt('smollm2_teacher_answers.csv', lambda rs: rs[0].update(n='13'), c.teacher_counts, 'Invalid')


if __name__ == '__main__':
    unittest.main()
