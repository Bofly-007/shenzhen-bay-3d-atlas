const assert=require('node:assert/strict');
const fs=require('node:fs');
const path=require('node:path');
const {pathToFileURL}=require('node:url');
const {gunzipSync}=require('node:zlib');
const {chromium}=require(process.env.PLAYWRIGHT_CORE||'playwright-core');
const dir=path.resolve(__dirname,'../dist/houhai-photos');
const model='深圳湾_全景建筑';
const views={
  curve:[-582,0,608,1,2.1,.05,172],
  avenue:[-1167,2,-597,.10,3.3,1,287],
  bridge:[-1333,2,-600,.86,1.4,.52,162],
  homes:[-1619,38,-502,-.42,.91,1,174],
  mall:[-498,26,9,-.88,2.66,.26,240],
  hotel:[-367,148,105,.14,.36,1,253],
  towers:[-1065,151,161,.82,.73,.65,423],
  eco:[205,48,-1260,.53,.8,1,169],
  seafront:[-840,113,183,1,.56,.13,759],
  yuehai:[-1092,87,-225,.82,.72,.75,1470]
};
const errors=[];
const folder=path.join(dir,'views');
fs.mkdirSync(folder,{recursive:true});
const pause=page=>page.evaluate(()=>new Promise(ok=>requestAnimationFrame(()=>requestAnimationFrame(()=>requestAnimationFrame(()=>ok(true))))));
async function load(browser,version,mobile=false){
  const page=await browser.newPage({viewport:mobile?{width:390,height:844}:{width:1140,height:760},hasTouch:mobile});
  page.on('pageerror',e=>{errors.push(e.message);console.error(e.message)});
  page.on('request',r=>{if(/^https?:/.test(r.url()))errors.push(r.url())});
  const file=path.join(dir,version,model+'.html');
  const match=fs.readFileSync(file,'utf8').match(/<script id="model-data"[^>]*>([a-zA-Z0-9+/=]+)<\/script>/);
  assert(match&&gunzipSync(Buffer.from(match[1],'base64')).equals(fs.readFileSync(path.join(dir,version,model+'.glb'))));
  await page.goto(pathToFileURL(file).href+'?capture=1',{timeout:110000});
  await page.waitForFunction(()=>window.houhaiViewer?.ready||window.houhaiViewer?.error,null,{timeout:110000});
  assert.equal(await page.evaluate(()=>window.houhaiViewer.stats().inventory),5585);
  await pause(page);
  return page;
}
async function capture(page,name){
  await pause(page);
  const n=await page.evaluate(()=>{
    const c=document.createElement('canvas');c.width=140;c.height=100;
    const ctx=c.getContext('2d');ctx.drawImage(window.houhaiViewer.renderer.domElement,0,0,140,100);
    const data=ctx.getImageData(0,0,140,100);
    return new Set(new Uint32Array(data.data.buffer)).size;
  });
  assert(n>90,name+' blank '+n);
  await page.screenshot({path:path.join(folder,name+'.png'),timeout:60000});
  console.log(name,n);
}
function camera([x,y,z,dx,dy,dz,h]){
  const v=window.houhaiViewer,c=v.camera,r=v.controls;
  v.clean(true);
  r.target.set(x,y,z);
  c.position.set(dx,dy,dz).normalize().multiplyScalar(7500).add(r.target);
  c.left=-h*.75;c.right=h*.75;c.top=h*.5;c.bottom=-h*.5;c.zoom=1;c.lookAt(r.target);c.updateProjectionMatrix();
  r.update();r.dispatchEvent({type:'change'});
  return [...c.projectionMatrix.elements,...c.position.toArray(),...c.quaternion.toArray()];
}
(async()=>{
  const browser=await chromium.launch({headless:true,executablePath:process.env.EDGE_PATH||'C:/Program Files (x86)/Microsoft/Edge/Application/msedge.exe',args:['--enable-webgl','--use-angle=swiftshader','--enable-unsafe-swiftshader']});
  try{
    let baseline={};
    for(const version of ['next','base']){
      const page=await load(browser,version);
      for(const [key,site] of Object.entries(views)){
        const params=await page.evaluate(camera,site);
        if(version==='next')baseline[key]=params;
        else assert.deepEqual(baseline[key],params);
        await capture(page,key+'-'+version);
      }
      if(version==='next'){
        await page.evaluate(()=>{window.houhaiViewer.clean(false);window.houhaiViewer.viewTo('all',true)});
        await page.click('#reviewToggle');
        await page.selectOption('#parcelChoice','avenue');
        await capture(page,'desktop');
        await page.click('#parcelClose');
        for(const k of ['I0324','B2917','B2919','B2908','B2667','B2390']){
          await page.evaluate(k=>window.houhaiViewer.findBuilding(k),k);
          await pause(page);
          assert.equal(await page.textContent('#metricCode'),k);
        }
      }
      await page.close();
    }
    const phone=await load(browser,'next',true);
    await phone.click('#reviewToggle');await phone.click('#parcelJump');
    assert.equal(await phone.evaluate(()=>window.houhaiViewer.view),'review-curve');
    await capture(phone,'phone');
    await phone.click('#reviewToggle');await phone.selectOption('#parcelChoice','avenue');
    await capture(phone,'phone-avenue');
    await phone.evaluate(()=>window.houhaiViewer.findBuilding('I0323'));
    assert.equal(await phone.textContent('#metricCode'),'I0323');
    await phone.close();
    assert.deepEqual(errors,[]);
    console.log('PASS same cameras, picks, road views, mobile and desktop scenes');
  }finally{await browser.close()}
})().catch(e=>{console.error(e);process.exitCode=1});
