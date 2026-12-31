"""Offline regression and input validation checks: python3 -B -m unittest -v."""
import csv
import unittest
from unittest.mock import patch, mock_open

from analysis import tables as r


class AggregateTests(unittest.TestCase):
    def test_paper_calibration(self):
        _, rows = r.calibration(r.DATA)
        self.assertEqual(len(rows),5)
        self.assertEqual(sum(row[1] for row in rows),29)
        self.assertEqual([row for row in rows if row[0]=='SmolLM2-1.7B'][0][3:],('0.338','0.017','+0.321','[+0.272,+0.345]'))

    def test_paper_reference_strata(self):
        _,rows=r.smol(r.DATA)
        self.assertEqual(len(rows),10)
        self.assertEqual({row[2:] for row in rows if row[0]=='frozen'},{('3/21','9/27',15,'0.512','0.295')})

    def test_paper_pilot(self):
        _, rows=r.passage(r.DATA)
        self.assertEqual(dict((x[0],x[1:]) for x in rows),{
            'SmolLM2-1.7B':('4/96','64/96','+62.5','9/96','43/96','+35.4'),
            'Qwen2.5-1.5B':('55/96','77/96','+22.9','61/96','59/96','-2.1')})

    def test_seed_differences_not_unpaired_extremes(self):
        # With parallel seed variation, the paired differences are constant.
        text='model,seed,probe_n,live_shock,frozen_shock\nqwen15,7,10,0.3,0.2\nqwen15,8,10,0.2,0.1\n'
        with patch.object(r.Path,'open',mock_open(read_data=text)):
            _,rows=r.calibration(r.DATA)
        self.assertEqual(rows[0][1:],(2,10,'0.250','0.150','+0.100','[+0.100,+0.100]'))

    def test_duplicate_seed(self):
        text='model,seed,probe_n,live_shock,frozen_shock\nqwen15,7,10,0.3,0.2\nqwen15,07,10,0.3,0.2\n'
        with patch.object(r.Path,'open',mock_open(read_data=text)),self.assertRaisesRegex(ValueError,'duplicate'):
            r.calibration(r.DATA)

    def test_invalid_blocks_rejected(self):
        with (r.DATA/'passage_blocks.csv').open(newline='') as f: base=list(csv.DictReader(f))
        for fault,msg in [('missing','incomplete'),('total','partition'),('em','Too many exact')]:
            with self.subTest(fault=fault):
                rows=[dict(x) for x in base]
                if fault=='missing':rows.pop()
                if fault=='total':rows[0]['n']='1000'
                if fault=='em':next(x for x in rows if x['stratum']=='answerable')['exact_matches']='1000'
                with patch.object(r,'read',return_value=rows),self.assertRaisesRegex(ValueError,msg):r.passage(r.DATA)

    def test_nonfinite_values_rejected(self):
        for value in ('nan','inf','-inf'):
            with self.subTest(value=value),self.assertRaises(ValueError):r.bounded(value,-1,1)


if __name__=='__main__':
    unittest.main()
