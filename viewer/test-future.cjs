// End-to-end tests of the delivered offline panorama. Pass --all for a complete ID sweep.
'use strict';
const fs=require('node:fs'),path=require('node:path'),assert=require('node:assert/strict');
const {pathToFileURL}=require('node:url');
const {chromium}=require(process.env.PLAYWRIGHT_CORE||'playwright-core');
const root=path.join(__dirname,'..');
const file=path.resolve(process.env.ATLAS_HTML||path.join(root,'全景建筑版/深圳湾_全景建筑.html'));
const glb=path.resolve(process.env.ATLAS_GLB||file.replace(/\.html$/,'.glb'));
const out=path.resolve(process.env.ATLAS_TEST_OUT||path.join(root,'dist/future/test'));
fs.mkdirSync(out,{recursive:true});
function index(){
  const fd=fs.openSync(glb,'r');
  try{
    const header=Buffer.alloc(20);fs.readSync(fd,header);
    const doc=Buffer.alloc(header.readUInt32LE(12));fs.readSync(fd,doc);
    return JSON.parse(doc).extras.cityIndex;
  }finally{fs.closeSync(fd)}
}
const records=index(),archive=records.filter(r=>r[11]==='仅底图参照'),active=records.filter(r=>r[11]!=='仅底图参照');
const problems=[];
(async()=>{
  const browser=await chromium.launch({executablePath:process.env.ATLAS_BROWSER||'C:/Program Files (x86)/Microsoft/Edge/Application/msedge.exe',
    args:['--enable-webgl','--ignore-gpu-blocklist','--enable-unsafe-swiftshader']});
  try{
    const page=await browser.newPage({viewport:{width:1200,height:800},reducedMotion:'reduce',hasTouch:true});
    page.on('pageerror',e=>problems.push(e.message));
    page.on('request',r=>{if(/^https?:/.test(r.url()))problems.push(r.url())});
    page.on('console',m=>{if(m.type()==='error')problems.push(m.text().slice(0,350))});
    const settle=()=>page.evaluate(()=>new Promise(resolve=>requestAnimationFrame(()=>requestAnimationFrame(()=>resolve(true)))));
    const snap=async name=>{
      await settle();await page.screenshot({path:path.join(out,name+'.jpg'),quality:92,timeout:75000});
    };
    await page.goto(pathToFileURL(file).href+'?capture=1',{timeout:165000});
    await page.waitForFunction(()=>window.houhaiViewer?.frames>0||window.houhaiViewer?.error,null,{timeout:160000});
    const startup=await page.evaluate(()=>{
      const a=houhaiViewer;if(a.error)throw Error(a.error);
      const s=a.stats(),hidden=[];
      a.scene.traverse(n=>{if(!n.visible&&(n.userData.referenceOnly||n.userData.atlasStage))
          hidden.push(n.userData.name||n.name)});
      return {view:a.view,inventory:s.inventory,meshes:s.meshes,lights:document.querySelectorAll('[data-light]').length,
        checked:document.querySelector('#showlabels').checked,labels:document.querySelectorAll('#labels button:not([hidden])').length,
        layers:[...document.querySelectorAll('#layers input')].map(el=>el.id),hidden,buildings:s.buildings,projects:s.projects};
    });
    console.log('Scene',startup);
    assert.equal(startup.inventory,active.length);
    assert(startup.projects&&startup.buildings&&!startup.checked&&!startup.labels&&startup.lights===3&&startup.view==='all');
    assert.deepEqual(startup.layers,['showlabels']);
    assert(!startup.hidden.some(n=>!['Illustrative offices','Spring field base map'].includes(n)));
    assert.equal(await page.locator('#reviewToggle,#parcelReview,#compactRender,#solo,[data-stage],#showconcept,#showprojects,#showbuildings').count(),0);
    await snap('全景');
    await page.click('#layer');await page.check('#showlabels');await settle();
    assert(await page.locator('.atlas-name:visible').count()>0);
    await page.uncheck('#showlabels');await page.click('#layer');
    const selected=()=>page.evaluate(()=>[document.querySelector('#metricCode').textContent,houhaiViewer.scene.atlasSelection]);
    await page.click('#lookupToggle');await page.fill('#lookupText','B2929');
    await page.locator('#lookupResults button').filter({hasText:'B2929'}).first().click();
    assert.equal((await selected())[0],'B2929');
    await settle();await page.click('#pickBuilding');await page.mouse.click(600,400);
    assert.equal(await page.getAttribute('#pickBuilding','aria-pressed'),'false');
    assert.equal((await selected())[0],'B2929');
    await page.selectOption('#places','building-B2937');
    assert.equal((await selected())[0],'B2937');
    await page.selectOption('#places','building-B2929');
    assert.equal((await selected())[0],'B2929');
    // Sightline through T07 towards T08. Compare the same scene with just the
    // focus composite disabled. Nothing outside the target should be altered.
    await page.evaluate(()=>{
      const a=houhaiViewer,c=a.camera,r=a.controls;
      c.position.set(-95.7,22,-11.8).normalize().multiplyScalar(14000).add(r.target);
      c.lookAt(r.target);r.update();a.clean(true);
      window.drawFocus=a.scene.atlasFocus;a.scene.atlasFocus=null;
    });
    await snap('遮挡原景');
    await page.evaluate(()=>{
      const a=houhaiViewer,c=a.renderer.domElement;
      const s=document.createElement('canvas');s.width=c.width;s.height=c.height;const g=s.getContext('2d');
      window.pixels=()=>{g.drawImage(c,0,0);return g.getImageData(0,0,c.width,c.height).data};
      window.before=pixels();a.scene.atlasFocus=window.drawFocus;a.clean(true);
    });
    await snap('选楼透视');
    const change=await page.evaluate(()=>{
      const p=pixels();let count=0,outside=0;
      for(let i=0;i<p.length;i+=4){
        if(Math.abs(p[i]-before[i])+Math.abs(p[i+1]-before[i+1])+Math.abs(p[i+2]-before[i+2])<9)continue;
        count++;
        if(Math.abs(i/4%1200-600)>240)outside++;
      }
      houhaiViewer.clean(false);
      return {count,outside,faded:houhaiViewer.scene.atlasSelection.faded};
    });
    console.log('Occluded view',change);assert(change.count>25000&&change.outside===0&&change.faded>0);
    for(const theme of [1,2,0]){
      await page.click('[data-light="'+theme+'"]');await settle();
      assert.equal(await page.evaluate(()=>houhaiViewer.lighting.theme),theme);
      assert((await selected())[1].triangles>0);
      if(theme===2)await snap('夜景选择');
    }
    await page.evaluate(()=>{
      const a=houhaiViewer,c=a.camera,r=a.controls;
      c.position.set(.1,4,.1).normalize().multiplyScalar(14000).add(r.target);
      c.lookAt(r.target);r.update();
    });
    await settle();
    assert.equal(await page.evaluate(()=>houhaiViewer.scene.atlasSelection.faded),0);
    await page.click('#metricClose');await settle();
    assert.equal((await selected())[1].triangles,0);
    for(const id of ['B0001','G0002','B2903','B0604','B2769','H0702','H0704','B1307']){
      if(!active.some(r=>r[0]===id))continue;
      assert(await page.evaluate(id=>houhaiViewer.findBuilding(id),id));
      const [code,target]=await selected();assert.equal(code,id);assert(target.triangles>0,id);
      if(['B1307','H0702','H0704'].includes(id))await snap(id);
    }
    await page.click('[data-view="super"]');await settle();assert.equal((await selected())[1].triangles,0);
    await snap('深超总');
    await page.evaluate(()=>houhaiViewer.viewTo('hq-zte'));await snap('中兴总部');
    await page.setViewportSize({width:390,height:844});await page.click('#reset');await page.tap('[data-light="1"]');
    await snap('手机全景');
    await page.selectOption('#places','building-B2929');await snap('手机选楼');
    assert.equal((await selected())[0],'B2929');
    await page.tap('#metricClose');await page.tap('#layer');await page.tap('#showlabels');await settle();
    assert(await page.locator('.atlas-name:visible').count()>0);
    await page.tap('#showlabels');await page.tap('#layer');
    const verification={startup,change,archived:archive.map(r=>r[0])};
    if(process.argv.includes('--all')){
      const sweep=await page.evaluate(ids=>ids.map(id=>{
        const found=!!houhaiViewer.findBuilding(id),d=houhaiViewer.scene.atlasSelection;
        return [id,found,document.querySelector('#metricCode').textContent,d.triangles,d.ranges];
      }),records.map(r=>r[0]));
      const skipped=new Set(verification.archived);
      const invalid=sweep.filter(([id,found,code,n])=>skipped.has(id)?found:(!found||code!==id||n===0));
      verification.sweep={checked:sweep.length,active:active.length,invalid};
      fs.writeFileSync(path.join(out,'sweep.json'),JSON.stringify(sweep));
      console.log('ID check',verification.sweep);assert.deepEqual(invalid,[]);
    }
    await page.evaluate(()=>houhaiViewer.viewTo('all'));await settle();
    assert.equal(await page.evaluate(()=>houhaiViewer.renderer.getContext().getError()),0);
    assert.deepEqual(problems,[]);
    fs.writeFileSync(path.join(out,'checks.json'),JSON.stringify(verification,null,2));
    console.log('Passed');
  }finally{await browser.close()}
})().catch(error=>{console.error(error,problems);process.exitCode=1});
