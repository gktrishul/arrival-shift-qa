import hashlib
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

from verify_release import verify

ROOT = Path(__file__).resolve().parents[1]


class CommandTests(unittest.TestCase):
    def run_cli(self, *args):
        return subprocess.run([sys.executable,'-B','-S',str(ROOT/'reproduce.py'),*args], cwd=ROOT/'tests', text=True, capture_output=True)

    def test_tables_without_external_packages_or_project_cwd(self):
        result=self.run_cli(); self.assertEqual(result.returncode,0,result.stderr)
        self.assertEqual(result.stdout.count('## Table '),3)
        self.assertIn('0.338 | 0.017 | +0.321', result.stdout)

    def test_joint_evidence_cli(self):
        result=self.run_cli('--evidence'); self.assertEqual(result.returncode,0,result.stderr)
        self.assertIn('SmolLM2-1.7B | unanswerable | 96 | 4 | 60 | 60 | 0 | 32',result.stdout)
        self.assertIn('a10_inloop_int8',result.stdout)
        self.assertIn('live: 4/240 blanks at cycle 1; 10/1440 over cycles 1-6',result.stdout)

    def test_figure_cli(self):
        result=self.run_cli('--figure'); self.assertEqual(result.returncode,0,result.stderr)
        self.assertIn('## Figure 1.',result.stdout); self.assertIn('| 7 | SQuAD 2.0 | 15.0 | 0.0 | 0.294 | 0.694 |',result.stdout)

    def test_missing_data_fails_cleanly(self):
        result=self.run_cli('--data-dir',str(ROOT/'tests'),'--table','3')
        self.assertNotEqual(result.returncode,0); self.assertIn('Invalid aggregate input',result.stderr);self.assertNotIn('Traceback',result.stderr)

    def test_integrity_rejects_changes_and_unlisted_files(self):
        with tempfile.TemporaryDirectory(prefix='tmp_rovo_integrity_',dir=ROOT) as temp:
            path=Path(temp); f=path/'summary.csv'; f.write_bytes(b'counts\n'); digest=hashlib.sha256(f.read_bytes()).hexdigest()
            (path/'MANIFEST.sha256').write_text(f'{digest}  summary.csv\n',encoding='ascii');self.assertEqual(verify(path),1)
            f.write_bytes(b'changed\n')
            with self.assertRaisesRegex(ValueError,'Content differs'):verify(path)
            (path/'extra.csv').touch()
            with self.assertRaisesRegex(ValueError,'File list differs'):verify(path)
