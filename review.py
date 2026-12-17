"""Geometry-first checks. Suggestions never silently replace an OCR observation."""
import re
import cv2 as cv
import numpy as np

HAN = re.compile('[一-鿿⺀-⿟]')
# Ambiguous pairs are proposals only, and require compressed geometry.
PAIRS = dict(pair.split('=') for pair in """
女马=妈 女子=好 亻木=休 亻门=们 亻尔=你 亻言=信 亻主=住 木木=林 木寸=村
木交=校 木目=相 木几=机 木公=松 木才=材 讠青=请 讠己=记 讠十=计 讠舌=话
日月=明 日青=晴 日寸=时 氵青=清 氵每=海 氵去=法 氵工=江 氵可=河
氵也=池 氵羊=洋 氵先=洗 忄青=情 忄生=性 扌丁=打 扌巴=把 扌白=拍 口十=叶
口马=吗 口巴=吧 口乞=吃 口土=吐 土也=地 土成=城 王里=理 火丁=灯 火山=灿
纟工=红 纟田=细 纟及=级 女也=她 子子=孖 女生=姓 石皮=破 石马=码
""".split())


def extent(boxes):
    l = min(b[0] for b in boxes)
    t = min(b[1] for b in boxes)
    return [l, t, max(x+w for x,y,w,h in boxes)-l, max(y+h for x,y,w,h in boxes)-t]


def proposal(kind,row,start,end,box,text,reason):
    return dict(kind=kind,row=row,start=start,end=end,box=box,text=text,reason=reason)


def reread(im,box,read):
    x,y,w,h=box
    tile=im[y:y+h,x:x+w]
    if min(tile.shape[:2])<4: return '',0
    pad=max(3,round(h*.16))
    tile=cv.copyMakeBorder(tile,pad,pad,pad,pad,cv.BORDER_CONSTANT,value=(255,)*3)
    events=read(tile)
    return ''.join(e['char'] for e in events).strip(),min((e['score'] for e in events),default=0)


def strike_ranges(im, line, row, em):
    """Require a long, nearly continuous line with ink on BOTH sides of its axis."""
    indexed=[(i,e['box']) for i,e in enumerate(line) if e.get('box')]
    if not indexed or em<12: return []
    x,y,w,h=extent([box for _,box in indexed])
    if h>3.5*em: return []
    pad=round(em*.26)
    x0=max(0,x-pad)
    crop=im[y:y+h,x0:x+w+pad]
    gray=cv.cvtColor(crop,cv.COLOR_BGR2GRAY)
    if gray.mean()<110: gray=255-gray
    level,mask=cv.threshold(gray,0,255,cv.THRESH_BINARY_INV+cv.THRESH_OTSU)
    if level>228: mask[gray>228]=0
    # Search shallow slopes by shearing the ink into horizontal runs. Each
    # candidate is validated against the original mask to reject interpolation.
    spans=[]
    width=mask.shape[1]
    minimum=max(10,round(em*1.04))
    kernel=np.ones((1,minimum),np.uint8)
    for slope in (0,-.02,.02,-.04,.04,-.07,.07,-.10,.10,-.14,.14,-.18,.18):
        flat=cv.warpAffine(mask,np.float32([[1,0,0],[-slope,1,slope*width/2]]),
                           (width,h),flags=cv.INTER_NEAREST) if slope else mask
        solid=cv.morphologyEx(flat,cv.MORPH_OPEN,kernel,borderType=cv.BORDER_CONSTANT,borderValue=0)
        for contour in cv.findContours(solid,cv.RETR_EXTERNAL,cv.CHAIN_APPROX_SIMPLE)[0]:
            a,b,length,thick=cv.boundingRect(contour)
            if thick>em*.25:continue
            c=a+length-1
            b+=(thick-1)/2
            ay=round(b+slope*(a-width/2)); cy=round(b+slope*(c-width/2))
            if min(ay,cy)>=0 and max(ay,cy)<h: spans.append((a,ay,c,cy))
    hits=set()
    for a,b,c,d in spans:
        if c-a<em or abs(d-b)>.21*(c-a): continue
        # Reject rules spanning the whole page, and broken "lines" on a text baseline.
        if c-a>im.shape[1]*.9 and c-a>em*7: continue
        X=np.arange(a,c+1)
        Y=np.rint(b+(d-b)*(X-a)/(c-a)).astype(int)
        if np.mean(mask[Y,X]>0)<.89: continue
        found=[]
        for i,(l,t,bw,bh) in indexed:
            if bh<.48*em or not line[i]['char'].isalnum():continue
            mid=l-x0+bw/2
            if not a+.09*em<=mid<=c-.09*em: continue
            axis=b+(d-b)*(mid-a)/(c-a)
            if not .24< (axis+y-t)/bh <.77: continue
            local=mask[t-y:t-y+bh,l-x0:l-x0+bw]
            offset=int(axis+y-t)
            if min(np.count_nonzero(local[:max(0,int(offset-bh*.105))]),
                   np.count_nonzero(local[int(offset+bh*.105):]))<bw*bh*.015: continue
            found.append(i)
        if not found: continue
        if len(found)==1:
            l,_,bw,_=line[found[0]]['box']
            # A single horizontal stroke within the glyph may be intrinsic.
            if c-a<em*1.17 or bw<em*.43: continue
            if not HAN.fullmatch(line[found[0]]['char']):continue
        hits.update(found)
    groups=[]
    for i in sorted(hits):
        if groups and all(not line[j].get('box') for j in range(groups[-1][1],i)):
            groups[-1][1]=i+1
        else: groups.append([i,i+1])
    return [proposal('strike',row,i,j,extent([e['box'] for e in line[i:j] if e.get('box')]),'',
                     '长线穿过字身，线上下均有墨迹。请核对是否为删除线。') for i,j in groups]


def structural(im,line,row,em,read,blocked,budget):
    chars=[(i,e) for i,e in enumerate(line) if e.get('box')]
    result=[]
    for k,(i,e) in enumerate(chars):
        if not budget[0]: break
        if i in blocked or not HAN.fullmatch(e['char']): continue
        x,y,w,h=e['box']
        if h<.48*em: continue
        if w>1.56*em and w>1.43*h and w<4.2*em:
            budget[0]-=1
            s,p=reread(im,e['box'],read)
            if 2<=len(s)<=4 and p>.55 and all(HAN.fullmatch(c) for c in s):
                result.append(proposal('split',row,i,i+1,e['box'],s,'单字框明显偏宽，裁剪复读得到多个字。'))
                blocked.add(i)
                continue
        if k==len(chars)-1: continue
        j,n=chars[k+1]
        if j in blocked or not HAN.fullmatch(n['char']): continue
        a,b,u,v=n['box']
        box=extent([e['box'],n['box']])
        pair=e['char']+n['char']
        if (min(h,v)<.43*em or abs(y+h/2-b-v/2)>.32*em or
            box[2]>1.47*em or box[2]>1.42*box[3] or a-x-w>.29*em or
            min(w,u)>.70*em):continue
        budget[0]-=1
        s,p=reread(im,box,read)
        visual=len(s)==1 and HAN.fullmatch(s) and s not in pair and p>=.58
        candidate=s if visual else PAIRS.get(pair)
        if candidate:
            reason='相邻字框偏窄，整块复读为一个汉字。' if visual else '相邻字框偏窄，可能是左右偏旁。合字表仅供参考。'
            result.append(proposal('merge',row,i,j+1,box,candidate,reason))
            blocked.update([i,j])
    return result


def locate(box,layout,lines,em):
    """Return insertion before line[row][index], or a separate row above row."""
    x,y,w,h=box
    for r,meta in enumerate(layout):
        a,b,u,v=meta['box']
        delta=y+h/2-b-v/2
        if abs(delta)<.57*max(em,v):
            idx=next((i for i,e in enumerate(lines[r]) if e.get('box') and e['box'][0]>x),len(lines[r]))
            return r,idx,False
        if delta<0:return r,0,True
    return len(lines),0,True


def uncovered(im,lines,layout,em,read):
    """Find unclaimed ink independently of the detector, with capped secondary inference."""
    h,w=im.shape[:2]
    if em<10 or min(w,h)<16:return []
    gray=cv.cvtColor(im,cv.COLOR_BGR2GRAY)
    if gray.mean()<110:gray=255-gray
    block=max(9,min(101,int(em)//2*2+1))
    fg=cv.adaptiveThreshold(gray,255,cv.ADAPTIVE_THRESH_MEAN_C,cv.THRESH_BINARY_INV,block,13)
    pad=max(2,int(em*.10))
    for line in lines:
        for e in line:
            if not e.get('box'): continue
            x,y,u,v=e['box']
            fg[max(0,y-pad):y+v+pad,max(0,x-pad):x+u+pad]=0
    kernel=np.ones((max(2,round(em*.25)),max(2,round(em*.42))),np.uint8)
    joined=cv.dilate(fg,kernel)
    contours=cv.findContours(joined,cv.RETR_EXTERNAL,cv.CHAIN_APPROX_SIMPLE)[0]
    candidates=[]
    for c in sorted(contours,key=cv.contourArea,reverse=True)[:120]:
        x,y,u,v=cv.boundingRect(c)
        a,b,ww,hh=cv.boundingRect(fg[y:y+v,x:x+u])
        x+=a;y+=b
        if not (.39*em<=hh<=2.1*em and .23*em<=ww<=24*em):continue
        density=cv.countNonZero(fg[y:y+hh,x:x+ww])/(ww*hh)
        if not .035<density<.72:continue
        candidates.append([x,y,ww,hh])
    proposals=[]
    for box in candidates[:12]:
        text,p=reread(im,box,read)
        if not text or p<.45 or not any(ch.isalnum() for ch in text):continue
        row,idx,separate=locate(box,layout,lines,em)
        item=proposal('missing',row,idx,idx,box,text,'已有字框之外仍有墨迹，局部复读得到候选，请核对插入位置。')
        item.update(separate=separate,score=p)
        proposals.append(item)
    return proposals


def audit(im,lines,read):
    sizes=[e['box'][3] for l in lines for e in l if e.get('box') and e['char'].isalnum()]
    em=max(8,int(np.median(sizes))) if sizes else max(16,round(min(im.shape[:2])*.08))
    layout=[]; suggestions=[]; budget=[20]
    for r,line in enumerate(lines):
        boxes=[e['box'] for e in line if e.get('box')]
        box=extent(boxes)
        layout.append(dict(box=box))
        local=int(np.median([e['box'][3] for e in line if e.get('box') and e['char'].isalnum()] or [em]))
        strikes=strike_ranges(im,line,r,local)
        blocked={i for s in strikes for i in range(s['start'],s['end'])}
        suggestions.extend(strikes)
        suggestions.extend(structural(im,line,r,local,read,blocked,budget))
    suggestions.extend(uncovered(im,lines,layout,em,read))
    return dict(layout=layout,em=em,suggestions=sorted(suggestions,key=lambda s:(s['row'],s['start'],s['box'][0])))
