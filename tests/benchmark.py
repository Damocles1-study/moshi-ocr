"""Reproducible image checks. Character error rate uses Unicode code points."""
import sys, json, re, platform
from pathlib import Path
from io import BytesIO
from PIL import Image
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
from engine import analyze, verify, combine

def distance(a,b):
    d=list(range(len(b)+1))
    for i,x in enumerate(a,1):
        r=[i]
        for j,y in enumerate(b,1):
            r.append(min(d[j]+1,r[-1]+1,d[j-1]+int(x!=y)))
        d=r
    return d[-1]
def compact(text):
    return re.sub(r'\s+','',text).replace('−','-')

references={
    'note':'见字如面。\n今天的风，带着春天的气息。\nA little light in the morning.\n12 + 8 = 20',
    'poem':'山中一夜雨，树杪百重泉。\n清晨入古寺，初日照高林。\n曲径通幽处，禅房花木深。',
    'math':'12 + 8 = 20\n9 − 3 = 6\n3 × 4 = 12\n8 ÷ 2 = 4\nx + y = 5\n5 > 2\nHello, World!'
}
def run(path,reference=None):
    r=analyze(path.read_bytes())
    entries=[e for l in r['lines'] for e in l if 'box' in e]
    for e in entries:
        x,y,w,h=e['box']
        assert min(x,y)>=0 and min(w,h)>0 and x+w<=r['width'] and y+h<=r['height']
        assert all(e[k].startswith('data:image/png') for k in ['binary','components','skeleton'])
    assert len(entries)==r['count']
    text='\n'.join(''.join(e['char'] for e in l) for l in r['lines'])
    info=dict(file=path.name,ms=r['ms'],review=sum(e['review'] for e in entries),text=text)
    if reference:
        info.update(reference=reference,characters=len(reference),edits=distance(reference,text),
                    normalizedLength=len(compact(reference)),normalizedEdits=distance(compact(reference),compact(text)))
    print(info)
    return info

if __name__=='__main__':
    results=[run(ROOT/'web'/f'{k}.png',v) for k,v in references.items()]
    assert all(not r['normalizedEdits'] for r in results)
    for size in [(500,300),(1500,50),(500,1300)]:
        buff=BytesIO()
        Image.new('RGB',size,'white').save(buff,'PNG')
        assert not analyze(buff.getvalue())['count']
    assert combine([[1,0,40,30],[42,1,60,29]])==[[1,0,60,30]]
    events=[dict(char=c,score=1.,alt=[(c,1.)]) for c in '马克思生义者']
    events[3].update(score=.853,alt=[('生',.853),('主',.135)])
    verify(events)
    assert events[3]['char']=='主' and events[3]['review']
    if len(sys.argv)>1:
        for path in sorted(Path(sys.argv[1]).glob('*.jpg')): results.append(run(path))
    (ROOT/'tests/results.json').write_text(json.dumps(dict(platform=platform.machine(),results=results),ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
