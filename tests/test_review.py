"""Controlled regression tests, including forced detector and decoder omissions."""
from pathlib import Path
from io import BytesIO
import sys, unittest
from unittest.mock import patch
from xml.etree import ElementTree as ET
from zipfile import ZipFile

import cv2 as cv
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
import engine
from export_docx import document
from review import audit,structural


def fixture(name):
    return (ROOT/name).read_bytes()


class ReviewTests(unittest.TestCase):
    def test_crossouts(self):
        report=engine.analyze(fixture('web/draft.png'))
        spans=[(s['row'],s['start'],s['end']) for s in report['suggestions'] if s['kind']=='strike']
        self.assertEqual(spans,[(1,2,4),(3,2,4)])
        self.assertIn('昨日',''.join(e['char'] for e in report['lines'][3]))

    def test_math_underline_and_clean_pages(self):
        for name in ['note','math','poem']:
            report=engine.analyze(fixture('web/'+name+'.png'))
            self.assertEqual(report['suggestions'],[],name)
        page=cv.imread(str(ROOT/'web/poem.png'))
        cv.line(page,(65,126),(730,126),(5,5,5),3)
        report=engine.analyze(cv.imencode('.png',page)[1].tobytes())
        self.assertNotIn('strike',[s['kind'] for s in report['suggestions']])

    def test_narrow_pair(self):
        report=engine.analyze(fixture('tests/pair.png'))
        self.assertEqual(''.join(e['char'] for e in report['lines'][0]),'女马')
        self.assertIn(('merge','妈'),[(s['kind'],s['text']) for s in report['suggestions']])
        regular=engine.analyze(fixture('tests/separate.png'))
        self.assertEqual(''.join(e['char'] for e in regular['lines'][0]),'女子')
        self.assertEqual(regular['suggestions'],[])

    def test_missing_word(self):
        # Intentionally withhold one detected text box. Leave pixels and recognizer intact.
        im=cv.imread(str(ROOT/'web/draft.png'))
        boxes=engine.detect(im)
        reduced=[b for b in boxes if b[0]<950]
        self.assertLess(len(reduced),len(boxes))
        with patch.object(engine,'detect',return_value=reduced):
            report=engine.analyze(fixture('web/draft.png'))
        got=[s for s in report['suggestions'] if s['kind']=='missing']
        self.assertEqual([(s['row'],s['start'],s['text']) for s in got],[(5,6,'星期六')])

    def test_uncovered_single_character(self):
        page=cv.imread(str(ROOT/'web/note.png'))
        lines=engine.analyze(fixture('web/note.png'))['lines']
        del lines[1][7]
        candidates=audit(page,lines,engine.read)['suggestions']
        self.assertIn(('春',1,7),[(s['text'],s['row'],s['start']) for s in candidates])

    def test_overwide_box(self):
        im=cv.imread(str(ROOT/'web/note.png'))
        # Simulate two glyphs collapsed into one token by CTC.
        line=[dict(char='今',box=[86,354,172,90])]
        proposals=structural(im,line,0,90,engine.read,set(),[1])
        self.assertEqual([(s['kind'],s['text']) for s in proposals],[('split','今天')])

    def test_word_round_trip(self):
        with ZipFile(BytesIO(document('手稿\n\n　　A < B & C\n春天。'))) as z:
            root=ET.fromstring(z.read('word/document.xml'))
            self.assertEqual([t.text or '' for t in root.findall('.//{*}t')],['手稿','','　　A < B & C','春天。'])

if __name__=='__main__':unittest.main()
