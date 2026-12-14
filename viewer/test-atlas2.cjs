'use strict';
const assert=require('node:assert/strict');
const fs=require('node:fs');
const path=require('node:path');
const {pathToFileURL}=require('node:url');
const {gunzipSync}=require('node:zlib');
const {chromium}=require(process.env.PLAYWRIGHT_CORE||'playwright-core');
const root=path.resolve(__dirname,'..');
const source=path.resolve(process.argv[2]||'dist/v2/preview');
const old=path.resolve(process.argv[3]||'../备份-1.0.2-20261213/全景建筑版');
const out=path.resolve(root,'dist/v2/views');
fs.mkdirSync(out,{recursive:true});
const html='深圳湾_全景建筑.html';
const next=fs.readFileSync(path.join(source,html),'utf8');
const buf=next.match(/<script id="model-data"[^>]*>([A-Za-z0-9+/=]+)<\/script>/);
assert(buf&&gunzipSync(Buffer.from(buf[1],'base64')).equals(fs.readFileSync(path.join(source,'深圳湾_全景建筑.glb'))));
assert.equal((next.match(/id="atlas2Controls"/g)||[]).length,1);
const errors=[];
const settle=async page=>page.evaluate(()=>new Promise(resolve=>requestAnimationFrame(()=>requestAnimationFrame(()=>requestAnimationFrame(()=>resolve(true))))));
async function load(browser,folder,mobile=false){
  const page=await browser.newPage({viewport:mobile?{width:390,height:844}:{width:1200,height:790},hasTouch:mobile});
  page.on('pageerror',e=>{errors.push(String(e));console.error('page error',e.message)});
  page.on('request',r=>{if(/^https?:/.test(r.url()))errors.push('Remote resource '+r.url())});
  await page.goto(pathToFileURL(path.join(folder,html)).href+'?capture=1',{timeout:140000});
  await page.waitForFunction(()=>window.houhaiViewer?.ready||window.houhaiViewer?.error,null,{timeout:140000});
  const stats=await page.evaluate(()=>{const a=window.houhaiViewer;if(a.error)throw Error(a.error);return [a.view,a.stats().inventory,a.review?.state]});
  console.log('ready',stats);
  assert.equal(stats[0],'all');
  await settle(page);
  return page;
}
async function snap(page,name){
  await settle(page);
  await page.screenshot({path:path.join(out,name+'.png'),timeout:80000});
  const pixels=await page.evaluate(()=>{
    const el=window.houhaiViewer.renderer.domElement,s=document.createElement('canvas');
    s.width=120;s.height=80;
    const c=s.getContext('2d');c.drawImage(el,0,0,s.width,s.height);
    const bytes=c.getImageData(0,0,s.width,s.height).data;
    const colors=new Set();let checksum=0;
    for(let i=0;i<bytes.length;i+=4){
      colors.add((bytes[i]<<16)|(bytes[i+1]<<8)|bytes[i+2]);
      checksum=(Math.imul(checksum,31)+bytes[i]+bytes[i+1]+bytes[i+2])|0;
    }
    return [colors.size,checksum];
  });
  assert(pixels[0]>60,name+' is blank');
  console.log(name,pixels);
  return pixels[1];
}
function camera(site){
  const a=window.houhaiViewer,c=a.camera,r=a.controls;
  const [x,y,z,dx,dy,dz,height]=site;
  a.clean(true);r.target.set(x,y,z);
  c.position.set(dx,dy,dz).normalize().multiplyScalar(7500).add(r.target);
  const width=height*innerWidth/innerHeight;
  c.left=-width/2;c.right=width/2;c.top=height/2;c.bottom=-height/2;c.zoom=1;
  c.lookAt(r.target);c.updateProjectionMatrix();
  r.update();r.dispatchEvent({type:'change'});
  return [...c.projectionMatrix.elements,...c.position.toArray(),...c.quaternion.toArray()];
}
async function compare(page,suffix){
  const cameras=[];
  for(const [name,site] of Object.entries({antiya:[2088,49,-1247,-.57,1.62,-1,182],
                                           court:[-834,0,1159,-.055,5,1,70],
                                           inner:[-845,0,1054,.08,7,1,105]})){
    cameras.push(await page.evaluate(camera,site));
    await snap(page,name+suffix);
  }
  await page.evaluate(()=>window.houhaiViewer.clean(false));
  return cameras;
}
(async()=>{
  const browser=await chromium.launch({headless:true,executablePath:process.env.EDGE_PATH||'C:/Program Files (x86)/Microsoft/Edge/Application/msedge.exe',
    args:['--enable-webgl','--use-angle=swiftshader','--enable-unsafe-swiftshader']});
  try{
    const page=await load(browser,source);
    assert.equal(await page.evaluate(()=>window.houhaiViewer.stats().inventory),5585);
    const base=await snap(page,'all');
    await page.click('#reviewToggle');
    await page.click('#parcelJump');
    await snap(page,'review');
    await page.click('[data-stage="0"]');
    assert(await page.evaluate(()=>{let found=false;window.houhaiViewer.scene.traverse(n=>{if(n.userData?.atlasStage===2&&!n.visible)found=true});return found}));
    await page.click('[data-stage="1"]');
    assert.equal(await page.evaluate(()=>window.houhaiViewer.review.state.stage),1);
    await page.click('#parcelClose');
    await page.evaluate(()=>window.houhaiViewer.findBuilding('I0175'));
    assert.equal(await page.textContent('#metricCode'),'I0175');
    assert.equal(await page.evaluate(()=>window.houhaiViewer.review.state.stage),2);
    await page.evaluate(()=>window.houhaiViewer.findBuilding('B3024'));
    assert((await page.textContent('#metricTitle')).includes('金迪世纪大厦'));
    await page.click('#reviewToggle');
    await page.selectOption('#parcelCategory','所有候选');
    assert.equal(await page.locator('#parcelChoice option').count(),409);
    await page.click('#parcelNext');
    assert.equal(await page.inputValue('#parcelChoice'),'Q002');
    await page.selectOption('#parcelCategory','道路与水系');
    await page.selectOption('#parcelCategory','重点地块');
    await page.click('#parcelClose');
    await page.evaluate(()=>window.houhaiViewer.viewTo('hq-waterfront',true));
    const day=await snap(page,'day');
    await page.evaluate(()=>window.houhaiViewer.review.light(1));
    const dusk=await snap(page,'dusk');
    await page.evaluate(()=>window.houhaiViewer.review.light(2));
    const night=await snap(page,'night');
    assert.equal(new Set([day,dusk,night,base]).size,4);
    await page.evaluate(()=>window.houhaiViewer.review.light(0));
    await page.evaluate(()=>window.houhaiViewer.viewTo('all',true));
    await settle(page);
    const after=await compare(page,'2');
    await page.close();
    const prev=await load(browser,old);
    const before=await compare(prev,'1');
    assert.deepEqual(after,before);
    await prev.close();
    const phone=await load(browser,source,true);
    await snap(phone,'mobile');
    assert(await phone.locator('.atlas-name:visible').count()<=5);
    assert(await phone.evaluate(()=>window.houhaiViewer.camera.position.x>window.houhaiViewer.controls.target.x));
    await phone.click('#reviewToggle');
    await snap(phone,'mobile-review');
    await phone.check('#compactRender');
    assert.equal(await phone.evaluate(()=>window.houhaiViewer.renderer.shadowMap.enabled),false);
    await phone.selectOption('#parcelCategory','疑似裸土');
    assert(await phone.locator('#parcelReview').isHidden());
    await snap(phone,'mobile-located');
    await phone.evaluate(()=>window.houhaiViewer.findBuilding('B2929'));
    assert.equal(await phone.textContent('#metricCode'),'B2929');
    await snap(phone,'mobile-t08');
    await phone.close();
    assert.deepEqual(errors,[]);
    console.log('PASS desktop, mobile, offline geometry and three identical camera pairs');
  }finally{await browser.close()}
})().catch(e=>{console.error(e);process.exitCode=1});
