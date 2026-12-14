const assert=require('node:assert/strict');
const fs=require('node:fs');
const path=require('node:path');
const {pathToFileURL}=require('node:url');
const {gunzipSync}=require('node:zlib');
const {chromium}=require(process.env.PLAYWRIGHT_CORE||'playwright-core');
const dir=path.resolve(__dirname,'../dist/excellence');
const model='深圳湾_全景建筑';
const corner=process.argv.includes('--corner');
const palette=process.argv.includes('--palette');
const views=palette?{
  slope:[-804,104,-298,.46,.21,1,243],
  join:[-801,116,-276,-.26,.045,1,72],
  city:[-831,81,-197,.7,.77,1,673],
  bay:[-776,65,1100,.85,.45,1,534],
  yuehai:[80,88,-1580,.26,.65,1,578],
  lex:[-724,75,18,1.14,.085,-1,169],
  crown:[-610,120,-130,1,.07,-.59,77],
  lenovo:[-1029,103,2,-.24,.47,1,224],
}:corner?{
  crown:[-610,120,-130,1,.07,-.59,77],
  lex:[-724,75,18,1.14,.085,-1,169],
  lexSE:[-724,75,18,.40,.085,1,169],
  lexSW:[-724,75,18,-.99,.085,.93,169],
  lexNW:[-724,75,18,-.60,.085,-1,169],
  lexEast:[-724,75,18,.969,.025,.247,166],
  lexNorth:[-724,75,18,.249,.025,-.969,166],
  lexWest:[-724,75,18,-.965,.025,-.262,166],
  lexSouth:[-724,75,18,-.50,.025,.866,166],
  overhead:[-615,133,-128,1,2.3,-.18,80],
  cornerSide:[-615,119,-128,1,.23,.12,88],
  atrium:[-614,77,-129,1,.19,-.57,174],
  lobby:[-733,30,25,-.78,.15,1,76],
  city:[-831,81,-197,.7,.77,1,673]
}:{
  atrium:[-614,77,-129,1,.19,-.57,174],
  crown:[-611,121,-130,1,.12,-.57,78],
  block:[-950,15,86,.33,3.15,-1,320],
  slope:[-804,104,-298,.46,.21,1,243],
  fold:[-806,64,-293,1,.28,.34,153],
  lex:[-724,77,18,.74,.26,-1,178],
  lobby:[-712,32,9,.69,.26,-1,79],
  lenovo:[-1029,103,2,-.24,.47,1,224],
  city:[-831,81,-197,.7,.77,1,673]
};
const errors=[];
const comparisonRoot=corner?path.resolve(dir,'../corner'):dir;
const folder=path.join(palette?path.resolve(dir,'../original-palette'):comparisonRoot,'views');
fs.mkdirSync(folder,{recursive:true});
const pause=page=>page.evaluate(()=>new Promise(ok=>requestAnimationFrame(()=>requestAnimationFrame(()=>requestAnimationFrame(()=>ok(true))))));
async function load(browser,version,mobile=false){
  const page=await browser.newPage({viewport:mobile?{width:390,height:844}:{width:1140,height:760},hasTouch:mobile});
  page.on('console',msg=>{if(msg.type()==='error'){errors.push(msg.text().slice(0,500));console.error(msg.text().slice(0,500))}});
  page.on('pageerror',e=>{errors.push(e.message);console.error(e.message)});
  page.on('request',r=>{if(/^https?:/.test(r.url()))errors.push(r.url())});
  const input=version==='previous'?path.resolve(dir,'../original-palette'):version==='base'?comparisonRoot:dir;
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
    for(const version of palette?['next','base','previous']:['next','base']){
      const page=await load(browser,version);
      for(const [key,site] of Object.entries(views)){
        await page.evaluate(key=>{
          const show=['slope','fold','join'].includes(key)?'Excellence Houhai Financial Center':
            (key.startsWith('lex')||key==='lobby')?'Lexin Headquarters Building':
            ['atrium','crown','overhead','cornerSide'].includes(key)?'I0614':null;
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
        await page.selectOption('#parcelChoice','excellence');
        assert(await page.isChecked('#solo'));
        const treated=await page.evaluate(()=>{
          let count=0;
          window.houhaiViewer.scene.traverse(o=>{if(o.material?.userData?.atlasGlazing)count++});
          return count;
        });
        assert.equal(treated,0,'Unexpected extra sky tint on glass');
        assert(!/atlasSkyBlend|atlasGlassY/.test(await page.textContent('#atlas2Source')));
        for(const t of [1,2,0]){await page.click('[data-light="'+t+'"]');await pause(page);}
        await capture(page,'desktop');
        await page.selectOption('#parcelChoice','lexinTower');
        assert(await page.isChecked('#solo'));
        await page.selectOption('#parcelChoice','atrium');
        assert(await page.isChecked('#solo'));
        if(corner)await capture(page,'desktop-atrium');
        await page.selectOption('#parcelChoice','skywalk');
        assert(!(await page.isChecked('#solo')));
        if(corner||palette){
          await page.selectOption('#parcelCategory','乐信大厦四面');
          for(const side of ['East','North','West','South']){
            const id='lexinTower'+side;
            await page.selectOption('#parcelChoice',id);
            await pause(page);
            assert.equal(await page.evaluate(()=>window.houhaiViewer.view),'review-'+id);
            assert(await page.isChecked('#solo'));
          }
          await capture(page,'desktop-lex-south');
        }
        await page.click('#parcelClose');
        for(const k of ['B2912','B2036','B0477','B2908','B2881','I0614','B2848','B1485']){
          await page.evaluate(k=>window.houhaiViewer.findBuilding(k),k);
          await pause(page);
          assert.equal(await page.textContent('#metricCode'),k);
        }
      }
      await page.close();
    }
    const phone=await load(browser,'next',true);
    await phone.click('#reviewToggle');await phone.selectOption('#parcelChoice','excellence');
    assert.equal(await phone.evaluate(()=>window.houhaiViewer.view),'review-excellence');
    await capture(phone,'phone');
    await phone.click('#reviewToggle');await phone.selectOption('#parcelChoice','lexinTower');
    await capture(phone,'phone-lexin');
    if(corner||palette){
      await phone.click('#reviewToggle');await phone.selectOption('#parcelChoice','atrium');
      assert(await phone.isChecked('#solo'));
      await capture(phone,'phone-atrium');
      await phone.click('#reviewToggle');await phone.selectOption('#parcelCategory','乐信大厦四面');
      assert.equal(await phone.evaluate(()=>window.houhaiViewer.view),'review-lexinTowerEast');
      await capture(phone,'phone-lex-east');
    }
    await phone.evaluate(()=>window.houhaiViewer.findBuilding('B0477'));
    assert.equal(await phone.textContent('#metricCode'),'B0477');
    await phone.close();
    assert.deepEqual(errors,[]);
    console.log('PASS same cameras, picks, road views, mobile and desktop scenes');
  }finally{await browser.close()}
})().catch(e=>{console.error(e);process.exitCode=1});
