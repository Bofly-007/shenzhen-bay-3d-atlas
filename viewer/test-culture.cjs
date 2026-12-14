const assert=require('node:assert/strict');
const fs=require('node:fs');
const path=require('node:path');
const {pathToFileURL}=require('node:url');
const {gunzipSync}=require('node:zlib');
const {chromium}=require(process.env.PLAYWRIGHT_CORE||'playwright-core');
const dir=path.resolve(__dirname,'../dist/culture');
const model='深圳湾_全景建筑';
const views={
  overview:[-578,12,467,1,3.95,.235,294],
  east:[-583,17,461,1,.39,.21,184],
  south:[-626,15,525,-.64,.64,-1,73],
  north:[-579,20,398,1,.28,.23,76],
  west:[-603,15,465,-1,.43,-.12,163],
  pool:[-545,7,494,1,1.24,.16,128],
  bridge:[-548,5,316,.68,1.18,.15,65],
  terrace:[-606,20,539,.45,.56,1,49]
};
const errors=[];
const folder=path.join(dir,'views');
fs.mkdirSync(folder,{recursive:true});
const pause=page=>page.evaluate(()=>new Promise(ok=>requestAnimationFrame(()=>requestAnimationFrame(()=>requestAnimationFrame(()=>ok(true))))));
async function load(browser,version,mobile=false){
  const page=await browser.newPage({viewport:mobile?{width:390,height:844}:{width:1140,height:760},hasTouch:mobile});
  page.on('console',msg=>{if(msg.type()==='error'){errors.push(msg.text().slice(0,500));console.error(msg.text().slice(0,500))}});
  page.on('pageerror',e=>{errors.push(e.message);console.error(e.message)});
  page.on('request',r=>{if(/^https?:/.test(r.url()))errors.push(r.url())});
  const input=dir;
  const file=path.join(input,version,model+'.html');
  const match=fs.readFileSync(file,'utf8').match(/<script id="model-data"[^>]*>([a-zA-Z0-9+/=]+)<\/script>/);
  assert(match&&gunzipSync(Buffer.from(match[1],'base64')).equals(fs.readFileSync(path.join(input,version,model+'.glb'))));
  await page.goto(pathToFileURL(file).href+'?capture=1',{timeout:110000});
  await page.waitForFunction(()=>window.houhaiViewer?.ready||window.houhaiViewer?.error,null,{timeout:110000});
  assert.equal(await page.evaluate(()=>window.houhaiViewer.stats().inventory),5590);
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
    for(const version of process.argv.includes('--quick')?['next']:['next','base']){
      const page=await load(browser,version);
      for(const [key,site] of Object.entries(views)){
        await page.evaluate(key=>{
          const show=['south','west','north','terrace'].includes(key)?'Shenzhen Bay Culture Park':null;
          window.houhaiViewer.scene.traverse(n=>{
            if(!n.isMesh)return;
            if(n.userData.compareHidden){n.visible=true;delete n.userData.compareHidden}
            if(!show||!n.visible)return;
            for(let p=n;p;p=p.parent){
              const name=(p.userData.name||p.name).replaceAll('_',' ');
              if(name===show)return;
              if(['Buildings','Landmarks','Projects'].includes(name)){
                n.visible=false;n.userData.compareHidden=true;return;
              }
            }
          });
        },key);
        const params=await page.evaluate(camera,site);
        if(version==='next')baseline[key]=params;
        else assert.deepEqual(baseline[key],params);
        await capture(page,key+'-'+version);
      }
      if(version==='next'){
        await page.evaluate(()=>{window.houhaiViewer.clean(false);window.houhaiViewer.viewTo('all',true)});
        await page.click('#reviewToggle');
        for(const id of ['culturePark','cultureNorth','cultureSouth','culturePool','skywalk']){
          await page.selectOption('#parcelChoice',id);
          await page.waitForFunction(key=>window.houhaiViewer.view==='review-'+key,id);
          assert.equal(await page.isChecked('#solo'),['cultureNorth','cultureSouth'].includes(id));
          await capture(page,'review-'+id);
        }
        await page.click('#parcelClose');
        await page.evaluate(()=>window.houhaiViewer.findBuilding('B0596'));
        assert.equal(await page.textContent('#metricCode'),'B0596');
        await capture(page,'search');
      }
      await page.close();
    }
    const phone=await load(browser,'next',true);
    await phone.click('#reviewToggle');
    await phone.selectOption('#parcelChoice','cultureSouth');
    await phone.waitForFunction(()=>window.houhaiViewer.view==='review-cultureSouth');
    await capture(phone,'mobile');
    await phone.evaluate(()=>window.houhaiViewer.findBuilding('B0596'));
    assert.equal(await phone.textContent('#metricCode'),'B0596');
    await phone.close();
    assert.deepEqual(errors,[]);
    console.log('PASS cameras, park, bridge, search, desktop and mobile');
  }finally{await browser.close()}
})().catch(e=>{console.error(e);process.exitCode=1});
