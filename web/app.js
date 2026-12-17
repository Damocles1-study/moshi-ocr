'use strict';
const $=s=>document.querySelector(s), all=s=>Array.from(document.querySelectorAll(s));
const shapes={
 ne:'M5 19 19 5M6 5h13v13',right:'M3 12h18m-7-7 7 7-7 7',down:'M12 2v20M6 16l6 6 6-6',
 plus:'M3 12h18M12 3v18',lock:'M5 10h14v11H5zM8 10V7a4 4 0 1 1 8 0v3m-4 5v2',
 copy:'M8 8h12v13H8zM4 16H3V3h12v1',
 scan:'M8 3H4a1 1 0 0 0-1 1v4m13-5h4a1 1 0 0 1 1 1v4M3 16v4a1 1 0 0 0 1 1h4m8 0h4a1 1 0 0 0 1-1v-4M2 12h20M8 8h8M8 16h5',
 play:'M23 12A11 11 0 1 1 1 12a11 11 0 0 1 22 0M10 8.5l5.5 3.5-5.5 3.5z'};
all('[data-icon]').forEach(i=>i.innerHTML='<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-linecap="round" stroke-linejoin="round" stroke-width="'+(i.dataset.icon==='play'?1.3:1.6)+'"><path d="'+shapes[i.dataset.icon]+'"/></svg>');
const safe=v=>String(v).replace(/[&<>"']/g,c=>({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[c]));
let timer;
function toast(text){
 clearTimeout(timer);$('#toast').textContent=text;$('#toast').classList.add('show');
 timer=setTimeout(()=>$('#toast').classList.remove('show'),2900);
}
function ask(title,desc,action){
 const d=$('#confirm');d.querySelector('h3').textContent=title;d.querySelector('p').textContent=desc;
 d.returnValue='';d.onclose=()=>{if(d.returnValue==='yes')action()};d.showModal();
}
function route(){
 const loc=location.hash.slice(1), page=['studio','archive'].includes(loc)?loc:'home';
 all('main').forEach(el=>el.hidden=el.id!==page);
 all('nav a').forEach(a=>a.classList.toggle('active',a.hash==='#'+(loc==='method'?'method':page)));
 $('#film').close();
 if(page==='archive')archive();
 if(page==='studio'&&result)showMatches();
 if(loc==='method')$('#method').scrollIntoView();else window.scrollTo({top:0,behavior:'instant'});
}
window.addEventListener('hashchange',route);
all('.dot').forEach(b=>b.onclick=()=>toast(b.dataset.tip));
let demo;
function scene(step,el){
 if(!demo)return;
 const img=k=>'<img src="'+demo[k]+'" alt="字形拆解">';
 el.innerHTML='<div class="scene"><div class="eyebrow">0'+(step+1)+'　 /　 墨识</div>'+[
 img('binary')+'<b>分离纸张与墨迹</b>',
 '<div class="row">'+img('components')+' → '+img('skeleton')+'</div><b>'+demo.parts+' 个连通区域，提取字形骨架</b>',
 '<strong>见<span>字</span>如面。</strong><b>单字与整行都读作「字」</b>',
 '<div class="row">'+img('binary')+'<strong>字</strong></div><b>将校正的字形留在本机</b>'
 ][step]+'</div>';
}
fetch('/demo.json').then(r=>r.json()).then(d=>{demo=d;scene(0,$('.stage'))});
all('.steps button').forEach((b,i)=>b.onclick=()=>{
 all('.steps button').forEach(btn=>btn.classList.toggle('active',btn===b));scene(i,$('.stage'))
});
const slider=$('.transport input');
let start=0,frame=-1,anim,playing=false;
function seek(t){
 slider.value=t;
 let step=Math.min(3,Math.floor(t/4000));
 if(step!==frame){frame=step;scene(step,$('.frame'))}
 $('.transport span').textContent=String(Math.floor(t/1000)).padStart(2,'0')+' / 16 s';
}
function playback(on){
 playing=on;cancelAnimationFrame(anim);
 if(on&&+slider.value>=16000)seek(0);
 start=performance.now()-Number(slider.value);
 $('#pause').textContent=on?'暂停':+slider.value>=16000?'重播':'播放';
 for(const a of $('.frame').getAnimations({subtree:true}))on?a.play():a.pause();
 function tick(){
  let t=performance.now()-start;seek(t);
  if(t>=16000)playback(false);else anim=requestAnimationFrame(tick);
 }
 if(on)anim=requestAnimationFrame(tick);
}
slider.oninput=()=>{seek(+slider.value);playback(false)};
$('#watch').onclick=()=>{$('#film').showModal();frame=-1;seek(0);playback(true)};
$('#pause').onclick=()=>playback(!playing);
$('.close').onclick=()=>$('#film').close();
$('#film').onclose=()=>playback(false);
$('#film a').onclick=()=>$('#film').close();

const load=key=>JSON.parse(localStorage.getItem('moshi-'+key)||'[]');
let profiles=load('profiles'), memory=load('memory');
function persist(){
 try{
  localStorage.setItem('moshi-profiles',JSON.stringify(profiles));
  localStorage.setItem('moshi-memory',JSON.stringify(memory));
 }catch{toast('存储空间不足，记录仅本次有效')}
}
let result,items=[],selected=0,scale=1,imageURL,showBoxes=true,dirty=false;
const out=$('#output');
function view(name){for(let k of ['empty','busy','result'])$('#'+k).hidden=name!==k}
function clear(){
 resetProof();
 if(imageURL)URL.revokeObjectURL(imageURL);
 result=null;items=[];out.value='';dirty=false;
 $('#original').removeAttribute('src');$('#busy img').removeAttribute('src');
 for(const s of ['#marks','#tokens','#inspector','#matches'])$(s).replaceChildren();
 $('#reset').hidden=true;view('empty');
}
$('#reset').onclick=()=>dirty?ask('更换图片？','当前文字尚未导出。已保存的校字记录和笔迹档案会保留。',clear):clear();
$('#browse').onclick=()=>$('#file').click();
$('#file').onchange=e=>{recognize(e.target.files[0]);e.target.value=''};
const drop=$('#drop');
window.ondragover=e=>{e.preventDefault();if(!$('#studio').hidden)drop.classList.add('hover')};
window.ondragleave=()=>drop.classList.remove('hover');
window.ondrop=e=>{e.preventDefault();drop.classList.remove('hover');if(!$('#studio').hidden)receive(e.dataTransfer.files[0])};
window.onpaste=e=>{if(!$('#studio').hidden&&e.clipboardData.files.length){e.preventDefault();receive(e.clipboardData.files[0])}};
function receive(file){
 if(!file||!$('#busy').hidden)return;
 if(result)ask('识别新图片？','当前图片与文字将被替换。',()=>recognize(file));else recognize(file)
}
all('[data-src]').forEach(b=>b.onclick=async()=>{
 try{await recognize(await (await fetch('/'+b.dataset.src+'.png')).blob())}catch{toast('样张读取失败')}
});
async function recognize(blob){
 if(!blob||!$('#busy').hidden)return;
 if(blob.size>25*1024**2)return toast('图片超过 25 MB，请先裁剪');
 clear();view('busy');imageURL=URL.createObjectURL(blob);
 $('#busy img').src=imageURL;$('#original').src=imageURL;
 try{
  const response=await fetch('/recognize',{method:'POST',headers:{'X-Moshi':'local'},body:blob});
  const data=await response.json();
  if(!response.ok)throw Error(data.error);
  if(!data.count)toast('未检测到清晰文字，可以框选重读或手动输入');
  await $('#original').decode();
  result=data;view('result');$('#reset').hidden=false;build();
 }catch(e){console.error(e);clear();toast(e.message||'识别未完成，请尝试其他图片')}
}
function memoryVote(e){
 const similar=memory.filter(m=>m.from===e.raw);
 if(!similar.length)return;
 const target=atob(e.signature);
 let distance=.15;
 for(const m of similar){
  const a=atob(m.signature);
  let sum=0,base=0;
  for(let i=0;i<a.length;i++){const x=target.charCodeAt(i),y=a.charCodeAt(i);sum+=(x-y)**2;base+=x*x+y*y}
  let diff=sum/(base+1);
  if(diff<distance){distance=diff;e.suggest=m.to}
 }
 if(e.suggest){
  if(!distance){e.char=e.suggest;e.recalled=true}
  e.review=true;
 }
}
function build(){
 const marks=$('#marks'),tokens=$('#tokens');
 scale=1;$('#sheet').style.width='100%';showBoxes=true;toggleBoxes();
 result.lines.forEach((line,j)=>{
  if(j)tokens.append(document.createElement('br'));
  line.forEach(e=>{
   if(!e.box){tokens.append('　');return}
   e.original=e.char;memoryVote(e);
   const idx=items.push(e)-1;
   const [x,y,w,h]=e.box,b=document.createElement('button'),t=document.createElement('button');
   b.style.cssText='left:'+100*x/result.width+'%;top:'+100*y/result.height+'%;width:'+100*w/result.width+'%;height:'+100*h/result.height+'%';
   b.className='mark';t.className='token';
   b.onclick=()=>{select(idx);$('#inspector').scrollIntoView({block:'nearest'})};t.onclick=()=>select(idx);
   marks.append(b);tokens.append(t)
  })
 });
 edits=result.suggestions.map(p=>({...p}));renderProof();
 out.value=transcript();refreshFormat();
 $('#metrics').textContent=result.count+' 字 · '+(result.ms/1000).toFixed(2)+' 秒';
 $('.trace').hidden=!items.length;
 if(items.length)select(Math.max(0,items.findIndex(e=>e.review)));
 showMatches();
}

function flags(){return items.filter(e=>e.review&&!e.confirmed&&!replaced(e))}
function select(idx){
 selected=idx;
 const e=items[idx];
 all('.token').forEach((t,i)=>{
  const b=$('#marks').children[i],v=items[i];
  t.textContent=v.char;b.setAttribute('aria-label',v.char+' 的原图位置');
  for(const el of [b,t]){el.classList.toggle('on',i===idx);el.classList.toggle('flag',v.review&&!v.confirmed)}
 });
 const cnt=flags().length;
 $('#doubts').textContent=cnt?cnt+' 处待复核　下一处 →':'暂无待复核标记';
 $('#doubts').disabled=!cnt;
 for(const [parent,child] of [['#tokens',$('#tokens').children[0]?all('.token')[idx]:null],['.viewport',$('#marks').children[idx]]]){
  const panel=$(parent),a=panel.getBoundingClientRect(),b=child.getBoundingClientRect();
  if(b.top<a.top||b.bottom>a.bottom)panel.scrollTop+=b.top-a.top-panel.clientHeight/2;
  if(b.left<a.left||b.right>a.right)panel.scrollLeft+=b.left-a.left-panel.clientWidth/2;
 }
 const [x,y,w,h]=e.box;
 const candidates=[...new Set([e.suggest,e.single?.[0],...e.alt.filter(v=>v[1]>.00001).map(v=>v[0])].filter(v=>v?.trim()))];
 const reason=e.confirmed?'已人工确认':e.recalled?'来自校字记忆':e.original!==e.raw?'词典建议改为「'+safe(e.original)+'」':e.conflict?'单字与整行结果不同':e.score<.88?'模型分数偏低':'';
 const pct=s=>s>.999?'＞99.9%':(100*s).toFixed(1)+'%';
 $('#inspector').innerHTML='<div><div class="tiles">'+['原图','二值化','连通区域','骨架'].map((s,i)=>'<div class="tile"><div>'+(i?'<img alt="'+s+'" src="'+e[['','binary','components','skeleton'][i]]+'">':'<canvas></canvas>')+'</div>'+s+'</div>').join('')+'</div><small>'+e.parts+' 个连通区域 · '+e.ends+' 个端点（红） · '+e.forks+' 处交叉（青）</small><small>连通区域不代表实际笔顺。行内坐标由模型和墨迹估算。</small></div>'+
 '<div><p><b>行内初判「'+safe(e.raw)+'」</b>　模型分数 '+pct(e.score)+(e.single?'　单字复读「'+safe(e.single[0])+'」':'')+'</p>'+
 '<p>语境复核　'+(e.word?'词典命中「'+safe(e.word)+'」':/[a-zA-Z一-鿿]/.test(e.raw)?'未命中词组，保留视觉判断':'标点或符号，未参与词典匹配')+'</p>'+
 (reason?'<p class="reason">'+reason+'</p>':'')+
 (e.suggest?'<p>'+(e.recalled?'已套用相同字形的校正':'相似字形曾改为')+'「'+safe(e.suggest)+'」</p>':'')+
 '<div class="candidates">候选字 '+candidates.map(c=>'<button>'+safe(c)+'</button>').join('')+'</div>'+
 '<form id="correct"><input required aria-label="校正单字" value="'+safe(e.char)+'"><button class="pill dark small">确认此字</button></form><small>改字后会在本机记住字形。直接编辑整段文字不会写入记忆。</small></div>';
 const canvas=$('#inspector canvas'),img=$('#original');
 canvas.width=w;canvas.height=h;canvas.getContext('2d').drawImage(img,x*img.naturalWidth/result.width,y*img.naturalHeight/result.height,w*img.naturalWidth/result.width,h*img.naturalHeight/result.height,0,0,w,h);
 all('.candidates button').forEach(b=>b.onclick=()=>$('#correct input').value=b.textContent);
 $('#correct').onsubmit=ev=>{ev.preventDefault();correct(e,$('#correct input').value.trim())};
}
function correct(e,to){
 if(Array.from(to).length!==1)return toast('请输入一个字符');
 if(to!==e.char){
  if(replaced(e))return toast('此字已在稿面复核中修改，请先恢复对应区域');
  const ref=transcript(),old=e.char;
  e.char=to;
  const changed=preserveDraft(ref,transcript());
  if(changed===null){e.char=old;return toast('附近文字已编辑，请先还原识别稿再校正此字')}
  historySteps=[];out.value=changed;dirty=true;refreshFormat();renderProof();
  memory=memory.filter(m=>m.signature!==e.signature||m.from!==e.raw);
  if(to!==e.original)memory.unshift({signature:e.signature,from:e.raw,to});
  memory=memory.slice(0,500);persist();
  e.recalled=false;e.suggest=null;
 }
 e.confirmed=true;select(selected);toast('已确认「'+to+'」');
}
$('#doubts').onclick=()=>{
 let i=items.findIndex((e,i)=>i>selected&&e.review&&!e.confirmed&&!replaced(e));
 select(i<0?items.indexOf(flags()[0]):i);
};
function formatMath(text){
 return text.split('\n').map(line=>{
  // Only touch standalone, single-line relations between simple operands.
  if(!/^\s*[+−-]?(?:[a-zA-Z]|\d+(?:\.\d+)?)(?:\s*[+×÷=<>≤≥≠−*/-]\s*(?:[a-zA-Z]|\d+(?:\.\d+)?))+\s*$/.test(line)
      || !/[=<>≤≥≠]/.test(line))return line;
  return line.trim().replace(/([a-zA-Z0-9])\s*([+×÷=<>≤≥≠−*/-])\s*/g,
    (_,left,op)=>left+' '+(op==='-'?'−':op)+' ');
 }).join('\n')
}
function refreshFormat(){refreshProof();$('#format').hidden=formatMath(out.value)===out.value}
$('#format').onclick=()=>{remember();out.value=formatMath(out.value);dirty=true;refreshFormat();toast('已调整算式空格和减号')};
out.oninput=()=>{dirty=true;refreshFormat()};
$('#undo').onclick=()=>ask('还原识别稿？','会撤销文本框内的编辑，保留单字与稿面复核结果。',()=>{remember();out.value=transcript();refreshFormat();dirty=false});
function toggleBoxes(){$('#regions').hidden=$('#marks').hidden=!showBoxes;$('#boxes').textContent=showBoxes?'隐藏字框':'显示字框'}
$('#boxes').onclick=()=>{showBoxes=!showBoxes;toggleBoxes()};
for(const [k,d] of [['#plus',.5],['#minus',-.5]])$(k).onclick=()=>{
 scale=Math.max(.5,Math.min(4,scale+d));$('#sheet').style.width=scale*100+'%';if(items.length)select(selected)
};
const bridge=window.webkit?.messageHandlers?.native;
$('#copy').onclick=async()=>{
 try{
  if(bridge)bridge.postMessage({action:'copy',text:out.value});else await navigator.clipboard.writeText(out.value);
  toast('文字已复制')
 }catch{out.focus();out.select();toast('文字已选中，请按 ⌘ C 复制')}
};
function saveFile(name,text){
 if(bridge)return bridge.postMessage({action:'save',name,text});
 const a=document.createElement('a');a.href=URL.createObjectURL(new Blob([text],{type:name.endsWith('.docx')?'application/vnd.openxmlformats-officedocument.wordprocessingml.document':'text/plain;charset=utf-8'}));a.download=name;a.click();
 setTimeout(()=>URL.revokeObjectURL(a.href),2000)
}
$('#download').onclick=()=>saveFile('墨识文字.txt',out.value);
$('#report').onclick=()=>{
 const report={mode,edits,model:'PP-OCRv6 small',text:out.value,alignment:'estimated pixels, xywh',...result};
 delete report.style;
 saveFile('墨识分析.json',JSON.stringify(report,(key,value)=>['signature','skeleton','binary','components'].includes(key)?undefined:value,2))
};
function showMatches(){
 const list=$('#matches');
 const valid=result.samples>=5;
 $('#save').hidden=!valid;
 const ranking=new Map();
 for(const p of profiles){
  let distance=Math.hypot(...p.style.map((x,i)=>x-result.style[i]));
  if(!ranking.has(p.name)||ranking.get(p.name)>distance)ranking.set(p.name,distance)
 }
 const top=Array.from(ranking).sort((a,b)=>a[1]-b[1]).slice(0,3);
 list.innerHTML=!valid?'<p>可用字符不足 5 个，请提供更长的手稿。</p>':
 '<p>从 '+result.samples+' 个字符提取边缘方向、相对粗细、宽高比等特征。'+(top.length?'下列为最接近的样本，特征距离越小越相似。':'存入一份样本后，即可与新手稿进行比对。')+'</p>'+
 top.map(([name,d],i)=>'<div class="entry"><small>0'+(i+1)+'</small><b>'+safe(name)+'</b><span>距离 '+d.toFixed(3)+'</span></div>').join('')+
 '<small>样本内容和拍摄条件会影响距离，结果仅供风格检索，不能据此确认身份。</small>';
}
$('#save').onsubmit=ev=>{
 ev.preventDefault();
 const name=$('#save input').value.trim();if(!name)return toast('请填写名称');
 if(profiles.some(p=>p.name===name&&p.style.every((s,i)=>s===result.style[i])))return toast('此名称下已存在这份样本');
 profiles.unshift({name,style:result.style,count:result.samples,date:new Date().toLocaleDateString('zh-CN')});
 persist();showMatches();$('#save').reset();toast('已存入笔迹档案')
};
function archive(){
 const row=(text,id)=>'<div class="entry">'+text+'<button data-id="'+id+'">删除</button></div>';
 $('#entries').innerHTML=profiles.length?profiles.map((p,i)=>row('<b>'+safe(p.name)+'</b><small>'+p.count+' 个有效字符　'+safe(p.date)+'</small>',i)).join(''):'<p>暂无样本。在工作台识别一张手稿，为它命名并保存。<a href="#studio">进入工作台 ↗</a></p>';
 $('#memory').innerHTML=memory.length?memory.map((m,i)=>row('<b>'+safe(m.from)+'　→　'+safe(m.to)+'</b>',i)).join(''):'<p>暂无记录。复核单字时，改过的字会保存在这里。</p>';
 $('#forget').hidden=!memory.length;
 for(const [id,coll] of [['#memory',memory],['#entries',profiles]]){
  all(id+' [data-id]').forEach(b=>b.onclick=()=>ask('删除这条记录？','删除后无法恢复。',()=>{coll.splice(+b.dataset.id,1);persist();archive()}))
 }
}
$('#forget').onclick=()=>ask('清空校字记忆？','所有单字校正记录将永久删除。',()=>{memory=[];persist();archive()});
setupProof();
route();
