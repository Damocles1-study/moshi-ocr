// Original OCR events are stable anchors. Reversible range edits refer to [start,end).
const proofNames={strike:'疑似划除',merge:'偏旁合读',split:'疑似粘连',missing:'疑似漏字',manual:'框选修订'};
let edits=[],historySteps=[],mode='lines',drawing=false,dragPoint=null,activeProposal=null;
const asText=line=>line.map(e=>e.char).join('');
const oldText=p=>asText((result.lines[p.row]||[]).slice(p.start,p.end));
const applied=()=>edits.filter(p=>p.applied);
const replaced=e=>applied().some(p=>(result.lines[p.row]||[]).slice(p.start,p.end).includes(e));
function conflict(p,q){
 if(p===q||p.row!==q.row||p.separate||q.separate)return false;
 return (p.start<q.end&&q.start<p.end)||(p.start===p.end&&q.start===q.end&&p.start===q.start);
}
function physicalRows(){
 const rows=[];
 for(let i=0;i<=result.lines.length;i++){
  const here=applied().filter(p=>p.row===i);
  here.filter(p=>p.separate).sort((a,b)=>a.box[1]-b.box[1]).forEach(p=>rows.push({text:p.text,box:p.box}));
  if(!result.lines[i])continue;
  const chars=result.lines[i].map(e=>e.char);
  for(const p of here.filter(p=>!p.separate).sort((a,b)=>b.start-a.start||b.end-a.end)){
   chars.splice(p.start,p.end-p.start,p.text);
  }
  const text=chars.join('').trim();
  if(text)rows.push({text,box:result.layout[i].box});
 }
 return rows;
}
function compose(rows,style,em){
 if(style==='lines')return rows.map(r=>r.text).join('\n');
 const left=Math.min(...rows.map(r=>r.box[0]));
 const right=Math.max(...rows.map(r=>r.box[0]+r.box[2]));
 const special=s=>/^(?:[-•*●]|\d+[、.)]|[一二三四五六七八九十]+、)/u.test(s)||/[=≤≥≠]/.test(s);
 let text='',lastTitle=false;
 rows.forEach(({text:s,box:[x,y,w,h]},i)=>{
  const prev=rows[i-1];
  const title=!i&&s.length<=28&&w<(right-left)*.78&&Math.abs((2*x+w-left-right)/2)<2.6*em&&!/[。！？，.!?,]$/.test(s);
  const alone=special(s);
  const gap=prev?y-prev.box[1]-prev.box[3]:0;
  const paragraph=style==='article'&&(!i||lastTitle||gap>1.38*em||x-left>1.15*em||
    (/[。！？.!?][”’」]?$/u.test(prev.text)&&prev.box[0]+prev.box[2]<right-em*1.8));
  if(i){
   if(alone||special(prev.text))text+='\n';
   else if(paragraph)text+='\n\n';
   else if(/[a-z0-9.,;!?]$/i.test(prev.text)&&/^[a-z0-9]/i.test(s))text+=' ';
  }
  if(paragraph&&!title&&!alone&&/^[\u3400-\u9fff“「《]/.test(s))text+='　　';
  text+=s;
  lastTitle=title;
 });
 return text;
}
function transcript(){return compose(physicalRows(),mode,result.em)}
function remember(){
 historySteps.push({text:out.value,mode,edits:edits.map(e=>({...e}))});
 if(historySteps.length>25)historySteps.shift();
}
function refreshProof(){
 $('#back').disabled=!historySteps.length;
 $('#total').textContent=Array.from(out.value.replace(/\s/g,'')).length+' 字';
 all('[data-mode]').forEach(b=>b.setAttribute('aria-pressed',String(b.dataset.mode===mode)));
}
function changeLayout(next){
 if(next===mode)return;
 const run=()=>{remember();mode=next;out.value=transcript();dirty=true;refreshFormat()};
 if(out.value!==transcript())ask('重新排版？','将从已复核的字框重排正文。自由输入的改动可以用「撤回」找回。',run);
 else run();
}
// Keep unrelated free edits. Refuse ambiguous replacements, e.g. repeated clauses.
function preserveDraft(before,after){
 const draft=out.value;
 if(before===draft)return after;
 if(before===after)return draft;
 let l=0,r=0;
 while(l<Math.min(before.length,after.length)&&before[l]===after[l])l++;
 while(r<Math.min(before.length,after.length)-l&&before[before.length-1-r]===after[after.length-1-r])r++;
 const start=Math.max(0,l-6),near=before.slice(start,before.length-r+6),a=draft.indexOf(near);
 if(a<0||!near||draft.lastIndexOf(near)!==a)return null;
 const at=a+l-start;
 return draft.slice(0,at)+after.slice(l,after.length-r)+draft.slice(at+before.length-r-l);
}
function applyProposal(p,text){
 const on=!p.applied;
 if(on&&applied().some(q=>conflict(p,q)))return toast('选区与已有修改重叠，请先恢复对应修改');
 const before=transcript();
 remember();
 if(!edits.includes(p))edits.push(p);
 if(on)p.text=text;
 p.applied=on;p.dismissed=false;
 const updated=preserveDraft(before,transcript());
 if(updated===null){
  edits=historySteps.pop().edits;renderProof();
  return toast('附近正文已编辑，请用框选重读写到光标处或先还原正文');
 }
 out.value=updated;dirty=true;refreshFormat();renderProof();
 toast(on?'修改已写入正文，可随时恢复':'已恢复原文');
}
function drawCrop(box,canvas){
 const [x,y,w,h]=box,img=$('#original');
 canvas.width=w;canvas.height=h;
 const ctx=canvas.getContext('2d');
 ctx.fillStyle='white';ctx.fillRect(0,0,w,h);
 ctx.drawImage(img,x*img.naturalWidth/result.width,y*img.naturalHeight/result.height,
  w*img.naturalWidth/result.width,h*img.naturalHeight/result.height,0,0,w,h);
}
function positionBox(target,[x,y,w,h]){
 target.style.cssText='left:'+100*x/result.width+'%;top:'+100*y/result.height+'%;width:'+100*w/result.width+'%;height:'+100*h/result.height+'%';
}
function renderProof(){
 const area=$('#issues'),regions=$('#regions');
 area.replaceChildren();regions.replaceChildren();
 const count=edits.filter(e=>!e.dismissed&&!e.applied).length;
 $('#issueCount').textContent=edits.length?count+' 处待确认 · '+applied().length+' 处已应用':'未发现明显异常，仍可框选复查';
 $('#toggleProof').hidden=!edits.length;
 $('#toggleProof').textContent=area.hidden?'展开':'收起';
 edits.forEach(p=>{
  const row=document.createElement('div');
  row.className='issue'+(p.applied?' done':p.dismissed?' dismissed':'');
  row.innerHTML='<button class="peek"><canvas></canvas><span><b>'+proofNames[p.kind]+'</b><small>'+safe(oldText(p)||'未识别')+' → '+safe(p.text||'排除')+'</small></span></button><span class="why">'+safe(p.reason)+'</span><button class="leave">'+(p.applied?'已应用':p.dismissed?'重新检查':'忽略')+'</button><button class="resolve">'+(p.applied?'恢复':p.kind==='strike'?'排除':'校对')+'</button>';
  drawCrop(p.box,row.querySelector('canvas'));
  row.querySelector('.peek').onclick=()=>openPatch(p);
  const leave=row.querySelector('.leave');
  leave.disabled=!!p.applied;
  leave.onclick=()=>{p.dismissed=!p.dismissed;renderProof()};
  row.querySelector('.resolve').onclick=()=>p.applied||p.kind==='strike'?applyProposal(p,p.text):openPatch(p);
  area.append(row);
  if(!p.dismissed){
   const ring=document.createElement('div');
   ring.className='zone '+p.kind+(p.applied?' accepted':'');
   positionBox(ring,p.box);regions.append(ring);
  }
 });
 const set=new Set(applied().flatMap(p=>(result.lines[p.row]||[]).slice(p.start,p.end)));
 all('.token').forEach((token,i)=>token.classList.toggle('changed',set.has(items[i])));
 const pending=flags().length;
 $('#doubts').disabled=!pending;
 $('#doubts').textContent=pending?pending+' 处待复核　下一处 →':'暂无待复核标记';
 refreshProof();
}
function openPatch(p,options=[]){
 activeProposal=p;
 const dialog=$('#patch');
 dialog.querySelector('h3').textContent=proofNames[p.kind];
 drawCrop(p.box,dialog.querySelector('canvas'));
 $('#evidence').textContent=p.reason;
 const old=oldText(p);
 $('#where').textContent=old?'原图识别为「'+old+'」':p.separate?'在第 '+(p.row+1)+' 行位置新增一行':'补入第 '+(p.row+1)+' 行，第 '+(p.start+1)+' 个字符前';
 $('#destination').value='region';$('#where').hidden=false;
 $('#replacement').value=p.text;
 $('#choices').replaceChildren();
 for(const s of new Set([p.text,...options].filter(Boolean))){
  const b=document.createElement('button');
  b.textContent=s;b.onclick=()=>$('#replacement').value=s;$('#choices').append(b);
 }
 $('#omit').hidden=!old||p.applied;
 $('#patchForm button.pill').textContent=p.applied?'恢复原文':'应用修改';
 $('#replacement').disabled=$('#destination').disabled=!!p.applied;
 dialog.showModal();
}
function drawingMode(on){
 drawing=on;dragPoint=null;
 $('#crop').setAttribute('aria-pressed',String(on));
 $('#sheet').classList.toggle('drawing',on);$('#rubber').hidden=true;
 $('#guide').textContent=on?'拖出一个单行矩形，可覆盖一个字、偏旁或一段文字。Esc 取消。':'点击字框查看拆解 · 框选单行可重读、合并或补字';
}
function coords(ev){
 const r=$('#sheet').getBoundingClientRect();
 return [Math.max(0,Math.min(result.width,Math.round((ev.clientX-r.x)*result.width/r.width))),
         Math.max(0,Math.min(result.height,Math.round((ev.clientY-r.y)*result.height/r.height)))];
}
function rectTo(ev){
 const [x,y]=coords(ev),[a,b]=dragPoint;
 return [Math.min(x,a),Math.min(y,b),Math.abs(x-a),Math.abs(y-b)];
}
function anchor(box){
 const [x,y,w,h]=box;
 const [cx,cy]=[x+w/2,y+h/2];
 let row=0,start=0,end=0,separate=true;
 for(const {box:[a,b,u,v]} of result.layout){
  if(Math.abs(cy-b-v/2)<Math.max(v,result.em)*.57){
   const line=result.lines[row];
   const indices=line.map((e,i)=>e.box?[i,e.box[0]+e.box[2]/2]:null).filter(Boolean);
   const hits=indices.filter(([i,m])=>x<=m&&m<=x+w);
   start=hits.length?hits[0][0]:indices.find(([i,m])=>m>cx)?.[0]??line.length;
   end=hits.length?hits.at(-1)[0]+1:start;
   separate=false;break;
  }
  if(cy<b+v/2)break;
  row++;
 }
 return {kind:'manual',row,start,end,separate,box,reason:'按字框中心估计替换范围。核对原文后再应用，也可指定正文光标位置。'};
}
async function reread(box){
 const source=result;
 const canvas=document.createElement('canvas');
 drawCrop(box,canvas);
 $('#crop').disabled=true;$('#guide').textContent='正在用三种裁剪方式复读…';
 try{
  const blob=await new Promise(resolve=>canvas.toBlob(resolve));
  const response=await fetch('/region',{method:'POST',headers:{'X-Moshi':'local'},body:blob});
  const data=await response.json();
  if(!response.ok)throw Error(data.error);
  if(source!==result)return;
  const p=anchor(box);
  p.text=data.options[0]||oldText(p);
  if(!data.options.length)p.reason='未读到明确文字。可手动填写或排除这处文字。';
  openPatch(p,data.options);
 }catch(e){toast(e.message)}
 finally{$('#crop').disabled=false;drawingMode(false)}
}
function resetProof(){
 edits=[];historySteps=[];mode='lines';activeProposal=null;
 $('#issues').replaceChildren();$('#regions').replaceChildren();$('#issues').hidden=false;
 drawingMode(false);
}
function setupProof(){
 $('#toggleProof').onclick=()=>{$('#issues').hidden=!$('#issues').hidden;renderProof()};
 $('#patch .close').onclick=()=>$('#patch').close();
 $('#crop').onclick=()=>drawingMode(!drawing);
 window.addEventListener('keydown',ev=>{if(ev.key==='Escape'&&drawing)drawingMode(false)});
 const sheet=$('#sheet');
 sheet.onpointerdown=ev=>{
  if(!drawing||ev.button!==0||!result)return;
  ev.preventDefault();dragPoint=coords(ev);sheet.setPointerCapture(ev.pointerId);
 };
 sheet.onpointermove=ev=>{
  if(!dragPoint)return;
  positionBox($('#rubber'),rectTo(ev));$('#rubber').hidden=false;
 };
 sheet.onpointercancel=()=>drawingMode(false);
 sheet.onpointerup=ev=>{
  if(!dragPoint)return;
  const box=rectTo(ev);drawingMode(false);
  if(Math.min(box[2],box[3])<5)return toast('选区太小，请放大后再试');
  reread(box);
 };
 $('#destination').onchange=()=>$('#where').hidden=$('#destination').value==='caret';
 $('#omit').onclick=()=>{$('#destination').value='region';$('#replacement').value='';$('#patchForm').requestSubmit()};
 $('#patchForm').onsubmit=ev=>{
  ev.preventDefault();
  const p=activeProposal,text=$('#replacement').value;
  if(!text&&!oldText(p)&&!p.applied)return;
  $('#patch').close();$('#where').hidden=false;
  if($('#destination').value==='caret'){
   remember();out.setRangeText(text,out.selectionStart,out.selectionEnd,'end');
   dirty=true;refreshFormat();out.focus();return;
  }
  applyProposal(p,text);
 };
 all('[data-mode]').forEach(b=>b.onclick=()=>changeLayout(b.dataset.mode));
 $('#back').onclick=()=>{
  const prev=historySteps.pop();if(!prev)return;
  out.value=prev.text;mode=prev.mode;edits=prev.edits;dirty=true;
  renderProof();refreshFormat();
 };
 $('#word').onclick=async()=>{
  if(!out.value.trim())return toast('正文暂无文字');
  try{
   const r=await fetch('/word',{method:'POST',headers:{'X-Moshi':'local'},body:out.value});
   if(!r.ok)throw Error('导出失败，请检查文稿长度');
   const data=new Uint8Array(await r.arrayBuffer());
   if(bridge){
    let binary='';
    for(let offset=0;offset<data.length;offset+=8192)binary+=String.fromCharCode(...data.subarray(offset,offset+8192));
    bridge.postMessage({action:'save',encoding:'base64',name:'墨识文稿.docx',text:btoa(binary)});
   }else saveFile('墨识文稿.docx',data);
  }catch(e){toast(e.message)}
 };
}
