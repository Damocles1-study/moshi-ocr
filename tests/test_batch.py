import unittest
import csv
from tempfile import TemporaryDirectory
from pathlib import Path
from shutil import copyfile
import sys
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
import batch


class BatchTests(unittest.TestCase):
    def test_partial_failure_and_exclusive_directory(self):
        with TemporaryDirectory() as folder:
            source=Path(folder)
            target=source/'out'
            (source/'=bad.jpg').write_bytes(b'invalid')
            copyfile(ROOT/'web/draft.png',source/'draft.png')
            self.assertEqual(batch.run(source,target),1)
            self.assertIn('昨日',(target/'0002.txt').read_text(encoding='utf-8'))
            self.assertTrue((target/'0002.docx').exists())
            with (target/'汇总.csv').open(encoding='utf-8-sig') as f:
                rows=list(csv.reader(f))
                self.assertEqual(rows[1][0],"'=bad.jpg")
                self.assertEqual(rows[2][4],'2')
            with self.assertRaises(FileExistsError):
                batch.run(source,target)
