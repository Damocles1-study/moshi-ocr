"""Local handwriting pipeline. All pixel bounds are half open."""
from pathlib import Path
import time, math, re, base64
import numpy as np
import cv2 as cv
import onnxruntime as ort
from review import audit
from PIL import Image, ImageOps
from io import BytesIO

ROOT = Path(__file__).resolve().parent
cv.setNumThreads(2)
opts = ort.SessionOptions()
opts.intra_op_num_threads = 4
opts.inter_op_num_threads = 1
def model(name):
    return ort.InferenceSession(str(ROOT/f'models/PP-OCRv6_{name}_small.onnx'), opts, providers=['CPUExecutionProvider'])
det, rec = model('det'), model('rec')
keys = ['']+rec.get_modelmeta().custom_metadata_map['character'].split('\n')+[' ']
assert len(keys)==rec.get_outputs()[0].shape[-1]
def predict(session, im):
    data = (im.astype('float32')/127.5 - 1).transpose(2,0,1)[None]
    return session.run(None,{session.get_inputs()[0].name:data})[0][0]

def detect(im):
    h,w = im.shape[:2]
    ratio = min(1600/max(h,w), max(1,736/min(h,w)))
    W,H = [max(32,round(v*ratio/32)*32) for v in (w,h)]
    prob = predict(det,cv.resize(im,(W,H)))[0]
    mask = cv.dilate((prob>.3).astype('uint8'), np.ones((2,2),'uint8'))
    contours = cv.findContours(mask,cv.RETR_EXTERNAL,cv.CHAIN_APPROX_SIMPLE)[0]
    boxes=[]
    for c in sorted(contours,key=cv.contourArea,reverse=True)[:500]:
        x,y,a,b=cv.boundingRect(c)
        if min(a,b)<3 or cv.mean(prob[y:y+b,x:x+a],mask[y:y+b,x:x+a])[0]<.49: continue
        pad=.78*a*b/(a+b)
        x0,y0,x1,y1=[round(t) for t in (max(0,x-pad)*w/W,max(0,y-pad)*h/H,min(W,x+a+pad)*w/W,min(H,y+b+pad)*h/H)]
        boxes.append([x0,y0,x1,y1])
    return boxes

def read(im, debug=False):
    h,w = im.shape[:2]
    rw = max(12,min(2048, round(w*48/h)))
    inp=np.full((48,max(320,rw),3),127,np.uint8)
    inp[:,:rw]=cv.resize(im,(rw,48))
    pred=predict(rec,inp)
    ids=pred.argmax(1)
    events=[]
    for i,k in enumerate(ids):
        if k and (i==0 or ids[i-1]!=k):
            top=np.argpartition(-pred[i],6)[:6]
            candidates=sorted([(keys[j],round(float(pred[i,j]),5)) for j in top if j],key=lambda z:-z[1])[:4]
            events.append(dict(char=keys[k],score=candidates[0][1],alt=candidates,cx=round((i+.5)*inp.shape[1]/len(ids)*w/rw)))
    if debug: print(im.shape,rw,pred.shape,[(e['char'],round(e['score'],2),e['cx']) for e in events])
    return events

# Use the projection valleys near adjacent CTC emissions as cut candidates.
def ink(im):
    gray=cv.cvtColor(im,cv.COLOR_BGR2GRAY)
    if gray.mean()<110: gray=255-gray
    flat=cv.divide(gray,cv.GaussianBlur(gray,(0,0),max(3,min(22,len(gray)/8))),scale=255)
    level,mask=cv.threshold(flat,0,255,cv.THRESH_BINARY_INV+cv.THRESH_OTSU)
    if level>230: mask=(flat<230).astype('uint8')*255
    return mask

def segments(im,events):
    h,w=im.shape[:2]
    mask=ink(im)
    # Remove isolated specks before grouping components along the reading axis.
    _,labels,stats,_=cv.connectedComponentsWithStats(mask)
    mask[stats[labels,cv.CC_STAT_AREA]<max(2,h*h/12000)]=0
    proj=(mask>0).sum(0)
    cuts=[0]
    for i,(a,b) in enumerate(zip(events,events[1:])):
        delta=b['cx']-a['cx']
        mid=(b['cx']+a['cx'])/2
        lo=max(cuts[-1]+1,int(mid-delta*.39))
        hi=min(w-(len(events)-i-1),int(mid+delta*.39))
        if hi<=lo: lo=hi=max(cuts[-1]+1,min(w-(len(events)-i-1),hi))
        xi=np.arange(lo,hi+1)
        cost=proj[xi]/h+0.45*((xi-mid)/max(1,delta))**2
        cuts.append(int(xi[np.argmin(cost)]))
    cuts.append(w)
    for i,e in enumerate(events):
        a,b=cuts[i:i+2]
        patch=mask[:,a:b]
        x,y,ww,hh=cv.boundingRect(patch)
        if not ww: x,y,ww,hh=0,0,b-a,h
        yield e,(a+x,y,a+x+ww,y+hh),patch[y:y+hh,x:x+ww]

def skeleton(binary):
    # Zhang-Suen two sub-iterations, with explicit zero border
    m=np.pad((binary>0).astype('uint8'),1)
    def ring():
        return (m[:-2,1:-1],m[:-2,2:],m[1:-1,2:],m[2:,2:],m[2:,1:-1],m[2:,:-2],m[1:-1,:-2],m[:-2,:-2])
    center=m[1:-1,1:-1]
    for _ in range(64):
        before=center.sum()
        for second in (False,True):
            n=ring()
            count=sum(n)
            turns=sum((1-a)*b for a,b in zip(n,n[1:]+n[:1]))
            u,_,r,_,d,_,l,_=n
            keep=(u*r*l+r*d*l) if second else (u*r*d+r*d*l)
            center[(count>=2)&(count<=6)&(turns==1)&(keep==0)]=0
        if center.sum()==before: break
    n=ring()
    turns=sum((1-a)*b for a,b in zip(n,n[1:]+n[:1]))
    return center*255,((sum(n)==1)&(center>0)), ((turns>=3)&(center>0))

def thumb(im):
    return 'data:image/png;base64,'+base64.b64encode(cv.imencode('.png',im)[1]).decode()

def inspect(patch):
    h,w=patch.shape
    scale=96/max(w,h)
    mask=(cv.resize(patch,(max(1,round(w*scale)),max(1,round(h*scale))))>127).astype('uint8')*255
    mask=np.pad(mask,5)
    count,labels,stats,_=cv.connectedComponentsWithStats(mask)
    palette=np.array([[66,62,53],[193,65,40],[47,110,112],[176,120,43],[107,90,143]],'uint8')
    rgb=palette[(labels-1)%len(palette)]
    rgb[labels==0]=[250,248,242]
    pieces=int(sum(stats[1:,-1]>3))
    sk,ends,junctions=skeleton(mask)
    skel=np.full_like(rgb,[250,248,242])
    skel[mask>0]=[227,222,211]
    skel[sk>0]=[30,30,26]
    for pts,col in [(ends,[200,62,38]),(junctions,[34,121,127])]:
        for y,x in np.argwhere(pts)[:80]: cv.circle(skel,(int(x),int(y)),2,col,-1)
    # Orientation histogram, relative thickness and shape statistics for style retrieval.
    blur=cv.GaussianBlur(mask,(5,5),1.1)
    gx,gy=[cv.Sobel(blur,cv.CV_32F,*pair) for pair in [(1,0),(0,1)]]
    mag,ang=cv.cartToPolar(gx,gy)
    hist=np.histogram(ang%np.pi,12,(0,np.pi),weights=mag)[0]
    dist=cv.distanceTransform(mask,cv.DIST_L2,5)[sk>0]
    moments=cv.moments(mask,True)
    detail=[min(2,w/h),patch.mean()/255*4,(np.median(dist) if dist.size else 0)/5,
            math.sqrt(pieces)/3,moments['mu11']/(math.sqrt(moments['mu20']*moments['mu02'])+1)]
    feat=np.r_[hist/(hist.sum()+1)*8,detail]
    glyph=cv.resize(mask,(16,16),interpolation=cv.INTER_AREA)
    return dict(signature=base64.b64encode(glyph.tobytes()).decode(),parts=pieces,ends=int(ends.sum()),forks=cv.connectedComponents(junctions.astype('uint8'))[0]-1,
                binary=thumb(255-mask),components=thumb(rgb[:,:,::-1]),skeleton=thumb(skel[:,:,::-1])),feat

with open(ROOT/'models/dict.txt',encoding='utf8') as f:
    freq={w:int(n) for w,n,*_ in map(str.split,f) if 2<=len(w)<=6}
with open('/usr/share/dict/words',encoding='utf8',errors='ignore') as f:
    english={w.strip().lower() for w in f}
english.update('a i the in to is are you of on and for at'.split())

def context(line,i,char):
    s=line[:i]+char+line[i+1:]
    if char.isascii() and char.isalpha():
        for m in re.finditer("[a-zA-Z]+",s):
            if m.start()<=i<m.end() and m[0].lower() in english: return m[0],1.5
    words=[s[k:k+n] for n in range(2,min(6,len(s))+1) for k in range(max(0,i-n+1),min(i+1,len(s)-n+1)) if s[k:k+n] in freq]
    if words:
        word=max(words,key=lambda w:(len(w),freq[w]))
        return word,min(2.6,.4*len(word)+.15*math.log1p(freq[word]))
    return '',0

def local_vote(roi,box,e):
    l,t,u,v=box
    if not re.fullmatch('[一-鿿]',e['char']) or v-t<12: return
    pad=max(2,round(.12*(v-t)))
    tile=cv.copyMakeBorder(roi[t:v,l:u],pad,pad,pad,pad,cv.BORDER_CONSTANT,value=(255,)*3)
    result=read(tile)
    if len(result)!=1: return
    c=result[0]
    e['single']=[c['char'],c['score']]
    if c['char']!=e['char'] and c['score']>.7 and re.fullmatch('[一-鿿]',c['char']):
        if c['char'] not in [ch for ch,p in e['alt']]:
            e['alt'].append((c['char'],0))
        e['conflict']=True

def verify(events):
    line=''.join(e['char'] for e in events)
    for i,e in enumerate(events):
        raw=e['char']
        word,bonus=context(line,i,raw)
        e.update(word=word,raw=raw)
        # Only allow a close visual competitor to override a weak prediction.
        if e['score']<.92 and not word:
            best=math.log(max(.00001,e['score']))
            for ch,p in e['alt'][1:]:
                match,b=context(line,i,ch)
                vote=e.get('single',['',0])
                extra=vote[1]*.20 if vote[0]==ch else 0
                score=math.log(max(p+extra,.00001))+b
                if match and (e['score']<.8 or len(match)>=4) and p+extra>=.09 and score>best and ch!=' ':
                    best=score
                    e.update(char=ch,word=match)
        e['review']=e['score']<.88 or e['char']!=raw or bool(e.get('conflict'))

    checked=''.join(e['char'] for e in events)
    for i,e in enumerate(events):
        e['word']=context(checked,i,e['char'])[0]

def combine(row):
    # Closely spaced detector regions on a common baseline share a CTC pass.
    merged=[]
    for x,y,r,b in sorted(row):
        if merged:
            a,c,d,f=merged[-1]
            h=min(f-c,b-y)
            if x-d<h*.22 and abs(y-c)<h*.24 and abs(b-f)<h*.24 and r-a<30*h:
                merged[-1]=[a,min(y,c),max(d,r),max(f,b)]
                continue
        merged.append([x,y,r,b])
    return merged

def rows(boxes):
    groups=[]
    for x,y,r,b in sorted(boxes,key=lambda v:v[1]+v[3]):
        if groups and abs((y+b)/2-groups[-1][0])<.43*min(b-y,groups[-1][1]):
            groups[-1][2].append([x,y,r,b])
        else: groups.append([(y+b)/2,b-y,[[x,y,r,b]]])
    return [combine(row) for _,_,row in groups]

def analyze(data):
    start=time.perf_counter()
    source=Image.open(BytesIO(data))
    if source.width*source.height>45000000: raise ValueError('图片过大，请裁剪到 4500 万像素以内')
    source=ImageOps.exif_transpose(source)
    source.thumbnail((3000,3000))
    rgba=source.convert('RGBA')
    white=Image.new('RGB',rgba.size,'white')
    white.paste(rgba,mask=rgba.getchannel('A'))
    im=cv.cvtColor(np.asarray(white),cv.COLOR_RGB2BGR)
    h,w=im.shape[:2]
    boxes=detect(im)
    if not boxes and w>=h*.6 and w/h<30: boxes=[[0,0,w,h]]
    found=time.perf_counter()
    lines,features=[],[]
    n=0
    for row in rows(boxes):
        line=[]
        for x,y,r,b in row:
            roi=im[y:b,x:r]
            if (x==0 or r==w) and len(row)==1 and len(boxes)>1 and 2<w/h<12:
                pad=max(1,round(roi.shape[0]*.18))
                events=read(cv.copyMakeBorder(roi,pad,pad,pad,pad,cv.BORDER_CONSTANT,value=(255,)*3))
                for e in events: e['cx']-=pad
            else: events=read(roi)
            if not events or len(events)>=r-x or np.mean([e['score'] for e in events])<.38: continue
            if not np.any(ink(roi)): continue
            if line: line.append(dict(char=' ',raw=' ',score=1,alt=[],review=False,word=''))
            for e,(l,t,u,v),mask in segments(roi,events):
                e.pop('cx')
                if e['char'].strip():
                    n+=1
                    if n>1500: raise ValueError('单次支持 1500 字，请分区裁剪后识别')
                    if n<=80 or (n<=300 and e['score']<.88): local_vote(roi,(l,t,u,v),e)
                    detail,vector=inspect(mask)
                    e.update(detail,box=[x+l,y+t,u-l,v-t])
                    if e['char'].isalnum() and len(mask)>.28*(b-y):
                        features.append(vector)
                line.append(e)
            verify(events)
        if any(e.get("box") for e in line): lines.append(line)
    style=[]
    if features:
        style=np.r_[np.mean(features,axis=0),np.std(features,axis=0)].round(5).tolist()
    review=audit(im,lines,read)
    return dict(**review,lines=lines,width=w,height=h,count=n,style=style,samples=len(features),
                detectMs=round((found-start)*1000),ms=round((time.perf_counter()-start)*1000))


def region(data):
    """Read a user-drawn horizontal crop without relying on the line detector."""
    source=Image.open(BytesIO(data))
    if source.width*source.height>10000000: raise ValueError('选区过大')
    im=cv.cvtColor(np.asarray(source.convert('RGB')),cv.COLOR_RGB2BGR)
    if min(im.shape[:2])<5: return {'options':[]}
    mask=ink(im)
    x,y,w,h=cv.boundingRect(mask)
    if not w or not h:return {'options':[]}
    options={}
    for roi in [im, im[y:y+h,x:x+w],cv.cvtColor(255-mask[y:y+h,x:x+w],cv.COLOR_GRAY2BGR)]:
        p=max(3,round(len(roi)*.13))
        items=read(cv.copyMakeBorder(roi,p,p,p,p,cv.BORDER_CONSTANT,value=(255,)*3))
        text=''.join(e['char'] for e in items).strip()
        if text:
            score=round(sum(e['score'] for e in items)/len(items),4)
            options[text]=max(score,options.get(text,0))
    return {'options':sorted(options,key=options.get,reverse=True)}
