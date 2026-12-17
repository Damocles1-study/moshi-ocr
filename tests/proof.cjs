const {chromium}=require('playwright');
const assert=require('node:assert/strict');
const fs=require('node:fs');
(async()=>{
 const browser=await chromium.launch({channel:'chrome'});
 try{
  const p=await browser.newPage({viewport:{width:1440,height:1050}});
  const errors=[];
  p.setDefaultTimeout(8000);
  p.on('pageerror',e=>errors.push(e.message));
  p.on('request',r=>{if(/^https?:/.test(r.url())&&!r.url().startsWith('http://127.0.0.1:18761/'))errors.push(r.url())});
  await p.goto('http://127.0.0.1:18761/#studio');
  const click=s=>p.locator(s).first().click();
  const output=()=>p.inputValue('#output');
  await click('[data-src=draft]');await p.waitForSelector('.resolve');
  const original=await output();
  assert.equal(await p.locator('.issue').count(),2);
  await click('.resolve');await click('.issue:nth-child(2) .resolve');
  await click('[data-mode=article]');
  const cleaned=await output();
  assert(cleaned.startsWith('春日随记\n\n　　今天放晴，我沿着小路向前走，看见河边的柳树长出了新芽。\n\n　　我把今天的风景'));
  const exportEvent=p.waitForEvent('download');
  await click('#word');
  const download=await exportEvent;
  assert(download.suggestedFilename().endsWith('.docx'));
  assert.equal(fs.readFileSync(await download.path()).subarray(0,2).toString(),'PK');
  await click('#back');await click('#back');await click('#back');
  assert.equal(await output(),original);
  await p.fill('#output',original+'（手工添加）');
  await click('.resolve');
  assert((await output()).endsWith('（手工添加）'));
  await click('.resolve');
  assert.equal(await output(),original+'（手工添加）');
  await click('#reset');await click('[value=yes]');await p.waitForSelector('#empty');
  await p.setInputFiles('#file','tests/pair.png');await p.waitForSelector('.issue');
  await click('.resolve');await p.waitForSelector('#patch');
  assert.equal(await p.inputValue('#replacement'),'妈');await click('#patch button.pill');
  assert.equal(await output(),'妈');
  await click('.resolve');assert.equal(await output(),'女马');
  await click('#reset');await click('[value=yes]');await p.waitForSelector('#empty');
  await click('[data-src=note]');await p.waitForSelector('#correct');
  const note=await output();
  await click('#crop');
  const b=await p.locator('#original').boundingBox();
  const move=(x,y)=>p.mouse.move(b.x+b.width*x/1536,b.y+b.height*y/1024);
  await move(80,340);await p.mouse.down();await move(265,457);await p.mouse.up();
  await p.waitForSelector('#patch');assert((await p.textContent('#choices')).includes('今天'));
  await p.fill('#replacement','明天');await click('#patch button.pill');
  assert.equal(await output(),note.replace('今天','明天'));
  await click('#back');assert.equal(await output(),note);
  await click('[data-mode=flow]');assert((await output()).includes('见字如面。今天'));
  for(const width of [390,860,1366]){
   await p.setViewportSize({width,height:840});
   assert(await p.evaluate(()=>document.body.scrollWidth<=innerWidth));
  }
  assert.deepEqual(errors,[]);
  console.log('PASS · cross-outs, layout, Word, undo, free edits, merge, crop, flow, widths');
 }finally{await browser.close()}
})()
