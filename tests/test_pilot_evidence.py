"""Offline pilot checks, including invalid aggregates. No item-level fixtures."""

import csv
import io
from pathlib import Path
import sys
import unittest
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from analysis import pilot

DATA = ROOT / 'data'
FLOW = 'pilot_transitions.csv'
SCORES = 'pilot_scoring.csv'
BLOCKS = 'passage_blocks.csv'


def changed_report(changes):
    """Apply a change to each named CSV in memory, leaving distributed files untouched."""
    texts = {}
    for name, change in changes.items():
        with (DATA / name).open(encoding='utf-8', newline='') as stream:
            reader = csv.DictReader(stream)
            fields, rows = reader.fieldnames, list(reader)
        change(rows)
        buf = io.StringIO(newline='')
        writer = csv.DictWriter(buf, fieldnames=fields)
        writer.writeheader()
        writer.writerows(rows)
        texts[name] = buf.getvalue()
    original_open = Path.open

    def read(path, *args, **kwargs):
        if path.name in texts:
            return io.StringIO(texts[path.name], newline='')
        return original_open(path, *args, **kwargs)

    with patch.object(Path, 'open', read):
        return pilot.report(DATA)


def change_one(selector, **edits):
    def apply(rows):
        matches = [r for r in rows if all(r[k] == v for k, v in selector.items())]
        if len(matches) != 1:
            raise AssertionError('Expected exactly one aggregate cell')
        matches[0].update(edits)
    return apply


class PilotEvidenceTests(unittest.TestCase):
    def test_paired_scope_and_unanswerable_movements(self):
        text = pilot.report(DATA)
        self.assertIn('384 frozen/live item pairs (768 outputs)', text)
        self.assertIn('| SmolLM2-1.7B | unanswerable | 96 | 4 | 60 | 60 | 0 | 32 |', text)
        self.assertIn('| Qwen2.5-1.5B | unanswerable | 96 | 47 | 30 | 0 | 8 | 0 |', text)

    def test_scoring_provenance_and_sensitivity(self):
        text = pilot.report(DATA)
        for expected in ('14 automatic exact abstentions', '237 automatic blanks',
                         '494 unchanged rule proposals', '23 manual selections',
                         '6 marker-only responses retained as substantive',
                         '| SmolLM2-1.7B | frozen | 9/96 | 1 | 8/96 |',
                         '| SmolLM2-1.7B | live | 43/96 | 0 | 43/96 |',
                         '| Qwen2.5-1.5B | frozen | 61/96 | 0 | 61/96 |',
                         '| Qwen2.5-1.5B | live | 59/96 | 0 | 59/96 |'):
            self.assertIn(expected, text)

    def test_either_wrong_margin_is_rejected_with_same_denominator(self):
        cell = dict(model='smollm2', seed='101', stratum='unanswerable',
                    frozen_label='blank', live_label='substantive')
        for arm in ('live', 'frozen'):
            with self.subTest(arm=arm), self.assertRaisesRegex(ValueError, f'{arm} margin'):
                changed_report({FLOW: change_one(cell, **{arm + '_label': 'malformed'})})

    def test_joint_counts_not_inferred_from_margins(self):
        def swap(rows):
            # Swap the live outcomes of two pairs. All Table 3 margins remain intact.
            subset = [r for r in rows if (r['model'], r['seed'], r['stratum']) ==
                      ('smollm2', '104', 'unanswerable')]
            for r in subset:
                r['count'] = str(int(r['count']) + (-1 if r['frozen_label'] == r['live_label'] else 1))
            rows.append(dict(subset[0], frozen_label='substantive', live_label='blank', count='1'))
        text = changed_report({FLOW: swap})
        self.assertIn('| SmolLM2-1.7B | unanswerable | 96 | 3 | 61 | 61 | 1 | 31 |', text)

    def test_missing_shared_panel_even_if_all_files_agree(self):
        def omit_panel(rows):
            rows[:] = [r for r in rows if r['seed'] != '104']
        with self.assertRaisesRegex(ValueError, 'Incomplete paired pilot scope'):
            changed_report({name: omit_panel for name in (FLOW, SCORES, BLOCKS)})

    def test_missing_scoring_block(self):
        with self.assertRaisesRegex(ValueError, 'Incomplete scoring scope'):
            changed_report({SCORES: lambda rows: rows.pop()})

    def test_duplicate_bad_label_and_negative_count_rejected(self):
        for fault, edit in [('duplicate', lambda rows: rows.append(rows[0])),
                            ('Unknown transition label', lambda rows: rows[0].update(live_label='other')),
                            ('nonnegative integer', lambda rows: rows[0].update(count='-1'))]:
            with self.subTest(fault=fault), self.assertRaisesRegex(ValueError, fault):
                changed_report({FLOW: edit})

    def test_method_and_ballot_totals(self):
        cell = dict(model='qwen15', seed='101', arm='live', stratum='answerable')
        for fault, edits in [('partition', dict(preserved_rule='23')),
                             ('automatic labels', dict(preserved_rule='23', auto_exact='1')),
                             ('manual choices', dict(preserved_rule='23', manual='1')),
                             ('saved review audit', dict(preserved_rule='23', manual='1',
                                                        manual_marker_substantive='1'))]:
            with self.subTest(fault=fault), self.assertRaisesRegex(ValueError, fault):
                changed_report({SCORES: change_one(cell, **edits)})

    def test_em_must_match_archive_and_fit_both_response_subsets(self):
        blank = dict(model='smollm2', seed='101', arm='frozen', stratum='answerable')
        nonblank = dict(model='qwen15', seed='101', arm='live', stratum='answerable')
        for fault, cell, edits in [
            ('archived EM', blank, dict(exact_matches='0')),
            ('impossible blank/nonblank', blank, dict(blank_exact_matches='0')),
            ('impossible blank/nonblank', nonblank, dict(blank_exact_matches='1')),
            ('unanswerable EM', dict(blank, stratum='unanswerable'), dict(blank_exact_matches='0')),
        ]:
            with self.subTest(fault=fault, cell=cell), self.assertRaisesRegex(ValueError, fault):
                changed_report({SCORES: change_one(cell, **edits)})


if __name__ == '__main__':
    unittest.main()
