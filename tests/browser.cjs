// Run against an empty Playwright profile and the local development server.
const assert = require('node:assert/strict');
const fs = require('node:fs');
const {chromium} = require('playwright');
(async()=>{
 const app=await chromium.launch({channel:'chrome'});
 try{
 const ctx=await app.newContext({permissions:['clipboard-read','clipboard-write']});
 const p=await ctx.newPage();
 const errors=[];
 p.on('pageerror', e=>errors.push(e.message));
 p.on('request',r=>{if(!r.url().startsWith('http://127.0.0.1:18761/')&&!/^(blob|data):/.test(r.url()))errors.push(r.url())});
 p.setDefaultTimeout(6000);
 await p.goto('http://127.0.0.1:18761/');
 for(let [width,height] of [[390,844],[1024,768],[1280,720],[1440,900]]){
  await p.setViewportSize({width,height});
  assert(await p.evaluate(()=>document.body.scrollWidth<=innerWidth));
 }
 const click=s=>p.locator(s).first().click();
 await click('#watch');await click('#pause');await click('#film .close');
 await click('.pitch a');
 await p.setInputFiles('#file','web/note.png');
 await p.waitForSelector('#correct');
 assert.equal(await p.locator('.mark').count(),50);
 assert.equal(await p.locator('.tile').count(),4);
 await click('#plus');await click('#minus');await click('#boxes');await click('#boxes');
 // Simulate permission-free copy without changing the user's clipboard.
 await p.evaluate(()=>{navigator.clipboard.writeText=async t=>window.lastCopied=t});
 await click('#copy');
 const original=await p.inputValue('#output');
 assert.equal(await p.evaluate(()=>window.lastCopied),original);
 for(const [button,json] of [['#download',false],['#report',true]]){
  const event=p.waitForEvent('download');await click(button);
  const content=fs.readFileSync(await (await event).path(),'utf8');
  assert.equal(json?JSON.parse(content).text:content,original);
 }
 await p.fill('#correct input','现');await click('#correct button');
 assert((await p.inputValue('#output')).startsWith('现字'));
 await p.fill('#save input','练习');await click('#save button');
 await click('[href="#archive"]');await p.waitForSelector('#entries .entry');
 await p.reload();await p.waitForSelector('#memory .entry');await click('.nav .pill');
 await click('[data-src=note]');await p.waitForSelector('#correct');
 assert((await p.inputValue('#output')).startsWith('现字'));
 assert((await p.textContent('#matches')).includes('0.000'));
 await click('#reset');await click('[data-src=poem]');await p.waitForSelector('#correct');
 assert((await p.textContent('#matches')).includes('练习'));
 await click('[href="#archive"]');await click('#entries button');await click('[value=yes]');
 await click('#forget');await click('[value=yes]');
 await p.locator('#archive .entry').first().waitFor({state:'detached'});
 await click('.nav .pill');await click('#reset');await click('[data-src=math]');await p.waitForSelector('#correct');
 await click('#format');
 assert((await p.inputValue('#output')).includes('9 − 3 = 6'));
 assert((await p.inputValue('#output')).includes('8 ÷ 2 = 4'));
 await click('#undo');await click('[value=yes]');await p.waitForSelector('#format');
 await click('#reset');await p.setInputFiles('#file',{name:'bad.png',mimeType:'image/png',buffer:Buffer.from('bad')});
 await p.waitForSelector('#empty');assert((await p.textContent('#toast')).includes('无法'));
 assert.deepEqual(errors,[]);
 console.log('PASS · layout, demo, upload, inspection, copy handler, TXT/JSON, memory, profiles, invalid input, no remote requests');
 }finally{await app.close()}
})()
