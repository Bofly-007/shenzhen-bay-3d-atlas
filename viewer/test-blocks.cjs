const {chromium,_electron}=require(process.env.PLAYWRIGHT_CORE||'playwright-core');
const path=require('node:path'), fs=require('node:fs'), assert=require('node:assert/strict');
const {pathToFileURL}=require('node:url'), {gunzipSync}=require('node:zlib');
const district=process.argv.includes('--district');
const neighbourhoods=process.argv.includes('--neighbourhoods');
const cocoon=process.argv.includes('--cocoon');
const courts=process.argv.includes('--courts');
const trails=process.argv.includes('--trails');
const shahe=process.argv.includes('--shahe');
const greens=process.argv.includes('--greens');
const survey=process.argv.includes('--survey');
const surveyViews=["bankBay","bankAerial","bankEntry","ctSouth","ctArrival","ctPlatform","huiPlan","huiA","huiCourt","huiOffice","huiMain","huiSouth","riverCourse","riverLake","riverNorth","riverRange","riverTennis","riverClub","shiPlan","shiHomes","shiCourt","shiCampus","shiBlocks","shiStreet"];
const estuary=process.argv.includes('--estuary');
const estuaryViews=["axisPlan","axisStation","axisArts","axisWood","axisGlass","axisLawn","icGroup","icTower","icCourt","icRoof","icJD","icHub","hqEastPlan","hqPhones","hqRing","hqRow","hqWavePlot","hqPhoneLow","vaultWest","vaultHigh","vaultLow","cmbSteps","cmbSide","cmbRoof","ctSteps","ctArcade","ctEastGate","ocLake","ocVillas","ocStage","ocMall","ocCreek","ocMedical"];
const ribbon=process.argv.includes('--ribbon');
const ribbonViews=["ctFlow","ctFold","ctSilk","opTone","opCourtEast","dcPlaza","twinFields","westFields","eastFields","citicPark","citicSouth","mangroveCourt","ctPortal","ctNorth","ctStreet","banks","bankRoofs","bankAtrium","bankRoad","bankSouth","opLot"];
const contours=process.argv.includes('--contours');
const contourViews=["ctBack","ctWest","ctFace","ctApproach","ctView","ctRoof","opWave","opRear","opGround","octPlot","octField","octCourt"];
const forecourts=process.argv.includes('--forecourts');
const forecourtViews=["cWing","cGallery","cArc","zteSite","zteYard","zteEast","zteSecond","zteMain","zteLink"];
const greenViews=["greenRiver","greenPonds","greenFair","greenSW","greenCampus","greenCover","greenBay","greenPark","greenOCT","greenEast","greenReeds","greenShore","waveNorth","wavePlaza","waveEast"];
const sites=survey||estuary||ribbon||contours||forecourts||greens||shahe||trails||courts||cocoon||neighbourhoods||process.argv.includes('--sites');
assert(!(sites&&district),'Choose one of --sites and --district');
const trailViews=["trailOverview","trailStarSouth","trailStarNorth","trailDouble","trailNorthLawn","trailSouthWalk","trailGroves","trailArc","trailFan","trailSeaLawn"];
const shaheViews=["shaheOverview","shaheIslands","shaheClub","shaheFairways","shaheSouth","shaheWest","shaheHomes","shaheSports","shaheFields","westPlan","westCivic","westNorth","tunnelWest","tunnelEast","tunnelAxis"];
const siteViews=survey?surveyViews:estuary?estuaryViews:ribbon?ribbonViews:contours?contourViews:forecourts?forecourtViews:greens?greenViews:shahe?shaheViews:trails?trailViews:courts?["inlet","houhaiHomes","t2Pond","parkLawn","inletWood","village","haiyi","yude","azure","bihai","t2Terraces"]:cocoon?['bayInterchange','cocoonEast','cocoonRoof','cocoonBowl','cocoonFunnel','cocoonGarden','cocoonPond']:neighbourhoods?["polySouth","yuehaiBlocks","polyCampus","guanhaitai","canalBank","retailNorth","yuehaiFields","yuehaiHall","shallowBay","longyu","ecoHomes","donghai"]:['waveArea','wave','waveFront','cec','cCourt','cReverse','springFields','springOver','springTennis','springFootball','aero','aeroCourts','aeroReverse','aeroWest'];
const siteCodes=survey?["B2445","B2446","B2861","B2862","B3021","H0410","H0310","H0311","B2761","B3011","B2694","B2542","B2543","B2886","B2665","B3013","B3014","B1411","B2555","B2791","B2792","B2793","B2794","B2946","B2224","B0657","B0651","B0654","B0655","B0656","B0661","B0668","B0687","B0689","B0730","B0760","B2486"]:estuary?["B2749","B2544","B0825","B0826","B0823","H0302","I0104","H0301","B2541","H0511","H0562","B2768","H0400","B2445","B2446","B2861","B2862","H0410","B1462","B1171","B1094","B1529"]:ribbon?['H0311','I0140','B0708','B0623','B0621','B0620','B2728','B3012','B2131','B2483','B3001','B3021','B3018','B2748','B2445','H0400','H0410']:contours?['H0310','H0311','H0410','I0140','B0713','B0714','B0715','B0716','OC101','OC102','OC103','OC104']:forecourts?['H0310','H0311','H0410','B2769','B2768','H0101']:greens?['H0101','B2944','B2962','SH001','B0643','I0621']:shahe?['B0643','B0625','SH001','SH101','WP001','B0710','I0621']:trails?['B0600','B0471','I0621']:courts?['B0831','B0709','B1444','B1720','B2459','G0654','G0984','B0270']:cocoon?['I0622','I0621']:neighbourhoods?['B2177','B0475','B2020','B2807','B0478','B0617','B2195','B1399','B2414','B2389','B2863']:['H0101','B2541','H0410','H0310','G0626','I0621','I0622','B1946','B0496','B0497','B2872','B2873','B2680','B2039','B1980'];
const search=survey?'招商银行全球总部 西南配楼':estuary?'碳云智能总部 办公研发塔':ribbon?'OPPO 国际总部':contours?'OPPO 国际总部':forecourts?'深超总 C 塔 C2 西塔':greens?'中兴通讯总部 深圳潮':courts?'后海村-3栋':neighbourhoods?'粤海街道文体中心':sites?'春茧北区 · 足球场西侧院落楼':district?'世界之窗 · 环形剧场':'漾日湾畔 · 弧形住宅中段';
const target=survey?'B2861':estuary?'B2749':ribbon?'I0140':contours?'I0140':forecourts?'H0311':greens?'H0101':courts?'B0270':neighbourhoods?'B2863':sites?'I0621':district?'B0740':'I0617';
const dir=path.resolve(__dirname,'../全景建筑版'), dest=path.resolve(__dirname,survey?'../dist/survey':estuary?'../dist/estuary':ribbon?'../dist/ribbon':contours?'../dist/prism':forecourts?'../dist/forecourts':greens?'../dist/greens':shahe?'../dist/shahe':trails?'../dist/trails':courts?'../dist/courts':cocoon?'../dist/cocoon':neighbourhoods?'../dist/neighbourhoods':sites?'../dist/sites':district?'../dist/district':'../dist/blocks');
const model='深圳湾_全景建筑', file=path.join(dir,model+'.html');
const glb=fs.readFileSync(path.join(dir,model+'.glb'));
const payload=fs.readFileSync(file,'utf8').match(/<script id="model-data"[^>]*>([A-Za-z0-9+/=]+)<\/script>/)[1];
assert(gunzipSync(Buffer.from(payload,'base64')).equals(glb));
const errors=[];
const before=process.argv.includes('--before');
const reframed=["axisGlass","icTower","icCourt","icRoof","icJD","icHub","vaultHigh","vaultLow"];
const cameras=before&&(ribbon||estuary||survey)&&process.argv.includes('--extra')?JSON.parse(fs.readFileSync(path.join(dest,'old-cameras.json'))):{};
const pause=page=>page.evaluate(()=>new Promise(r=>requestAnimationFrame(()=>requestAnimationFrame(()=>r(true)))));
async function capture(page,name){
  await pause(page);
  if(process.env.ATLAS_INSTALL_EXE){
    // Desktop compositing can be paused with the window behind the editor.
    const encoded=await page.evaluate(()=>{
      const api=window.houhaiViewer;
      const canvas=document.createElement('canvas');
      canvas.width=1000;canvas.height=670;
      const ctx=canvas.getContext('2d');
      api.renderer.render(api.scene,api.camera);
      ctx.drawImage(api.renderer.domElement,0,0,1000,670);
      if(new Set(new Uint32Array(ctx.getImageData(0,0,1000,670).data.buffer)).size<100)throw Error('blank preview');
      return canvas.toDataURL('image/jpeg',.91).split(',')[1];
    });
    fs.writeFileSync(path.join(dest,name+'.jpg'),Buffer.from(encoded,'base64'));
  }else await page.screenshot({path:path.join(dest,name+'.jpg'),quality:91,timeout:50000});
}
async function check(page,mode){
  page.on('pageerror',e=>errors.push(e.message));
  let url=pathToFileURL(file).href+'?capture=1', server;
  page.on('request',r=>{if(/^https?:/.test(r.url())&&r.url()!==url)errors.push(r.url())});
  if(before){
    const previous=require('node:child_process').execFileSync('git',['cat-file','--filters',(survey?'7e38eb1':estuary?'c53d3bc':ribbon?'763bafe':contours?'48c06d1':forecourts?'d79bc23':greens?'83c653c':shahe?'7960520':trails?'3e73e1f':courts?'25b156a':cocoon?'7072f1a':neighbourhoods?'c168b0a':sites?'3b1e3be':district?'4283025':'054a4a8')+':全景建筑版/'+model+'.html'],{cwd:dir+'/..',encoding:'utf8',maxBuffer:160*1024*1024});
    const tag=/<script id="model-data"[^>]*>[A-Za-z0-9+/=]+<\/script>/;
    const html=fs.readFileSync(file,'utf8').replace(tag,()=>previous.match(tag)[0]);
    // Stream the large reference page directly, avoiding an extra base64
    // copy through the browser debugging protocol.
    const body=Buffer.from(html);
    server=require('node:http').createServer((req,res)=>{
      if(req.url!=='/atlas?capture=1'){res.writeHead(204);res.end();return}
      res.writeHead(200,{'Content-Type':'text/html;charset=utf-8','Content-Length':body.length});
      res.end(body);
    });
    await new Promise(resolve=>server.listen(0,'127.0.0.1',resolve));
    url='http://127.0.0.1:'+server.address().port+'/atlas?capture=1';
  }
  try{
    if(['desktop','mobile'].includes(mode))await page.goto(url,{timeout:100000});
  }finally{server?.close()}
  await page.waitForFunction(()=>window.houhaiViewer?.ready||window.houhaiViewer?.error,null,{timeout:140000});
  const info=await page.evaluate(()=>[window.houhaiViewer.error,window.houhaiViewer.stats().inventory,window.houhaiViewer.review.state.total]);
  console.log(mode,info,errors);
  const expected=before?(survey||estuary||ribbon?5661:contours||forecourts||greens?5657:shahe||trails||courts||neighbourhoods||cocoon?5598:sites||district?5596:5590):JSON.parse(glb.subarray(20,20+glb.readUInt32LE(12)).toString()).extras.cityIndex.length;
  assert(!info[0]);assert.equal(info[1],expected);assert.equal(info[2],409);
  if(mode==='portable'){
    // Unlike the installed package, the portable preview embeds gzip data in its HTML.
    const html=path.join(path.dirname(process.env.ATLAS_INSTALL_EXE),'resources','app','app','index.html');
    const bytes=fs.readFileSync(html,'utf8').match(/<script id="model-data"[^>]*>([A-Za-z0-9+/=]+)<\/script>/)[1];
    const sha256=data=>require('node:crypto').createHash('sha256').update(data).digest('hex');
    assert.equal(sha256(gunzipSync(Buffer.from(bytes,'base64'))),sha256(glb));
  }
  if(mode==='installed'){
    const hash=await page.evaluate(async()=>{
      const data=await fetch('./model.glb.gz');
      const model=await new Response(data.body.pipeThrough(new DecompressionStream('gzip'))).arrayBuffer();
      return Array.from(new Uint8Array(await crypto.subtle.digest('SHA-256',model))).map(x=>x.toString(16).padStart(2,'0')).join('');
    });
    assert.equal(hash,require('node:crypto').createHash('sha256').update(glb).digest('hex'));
  }
  async function site(id){
    await page.evaluate(key=>{
      const api=window.houhaiViewer.review;
      const el=document.getElementById('parcelChoice');
      if(![...el.options].some(o=>o.value===key)){
        const group=document.getElementById('parcelCategory');
        group.value='重点地块';
        group.dispatchEvent(new Event('change'));
      }
      const index=[...el.options].findIndex(o=>o.value===key);
      if(index<0)throw Error('Unknown review site '+key);
      api.choose(index);
    },id);
    await page.waitForFunction(key=>window.houhaiViewer.view==='review-'+key,id,{timeout:10000});
  }
  if(contours&&mode==='desktop'&&!before)await page.waitForFunction(()=>window.houhaiViewer.review);
  if(sites&&!before){
    for(const stage of [0,1,2]){
      const actual=await page.evaluate(stage=>{
        const viewer=window.houhaiViewer;
        viewer.review.setStage(stage);
        const names=['Spring field base map','North pitch','B2541','Tower C'];
        const nodes=Object.fromEntries(names.map(name=>[name,[]]));
        viewer.scene.traverse(node=>{
          const name=(node.userData.name||node.name).replaceAll('_',' ');
          if(!names.includes(name))return;
          let visible=true;
          for(let curr=node;curr;curr=curr.parent)visible=visible&&curr.visible;
          nodes[name].push({visible,referenceOnly:!!node.userData.referenceOnly});
        });
        return {stage:viewer.review.state.stage,nodes};
      },stage);
      assert.equal(actual.stage,stage);
      if(estuary){
        const flags=await page.evaluate(()=>{
          const seen=[];
          window.houhaiViewer.scene.traverse(node=>{
            if(['Super Campus','Super headquarters gardens','iCarbonX reflecting court','iCarbonX four garden bridges'].includes((node.userData.name||node.name).replaceAll('_',' ')))seen.push(node.visible);
          });
          return seen;
        });
        assert.deepEqual(flags,Array(4).fill(stage===2));
      }
      if(shahe){
        const visible=await page.evaluate(()=>{
          const flags=[];
          window.houhaiViewer.scene.traverse(node=>{
            if((node.userData.name||node.name).replaceAll('_',' ')==='Shenwan west study') flags.push(node.visible);
          });
          return flags;
        });
        assert.deepEqual(visible,[stage===2,stage===2]);
      }
      for(const [name,matches] of Object.entries(actual.nodes)){
        assert.equal(matches.length,1,name+' must have one node');
        const reference=name==='Spring field base map';
        assert.equal(matches[0].referenceOnly,reference,name+' reference flag');
        assert.equal(matches[0].visible,reference?stage===0:stage>=1,name+' at stage '+stage);
      }
    }
  }
  if(cocoon&&!before){
    const stadium=await page.evaluate(()=>{
      const v=window.houhaiViewer,colors={},landmarks=[];
      v.scene.traverse(n=>{
        if((n.userData.name||n.name).replaceAll('_',' ')==='Shenzhen Bay Sports Center')landmarks.push(n.id);
        if(n.isMesh)for(const m of [n.material].flat())if(['Road surface','Bridge deck'].includes(m.name))colors[m.name]=m.color.getHex();
      });
      return {colors,count:landmarks.length};
    });
    assert.equal(stadium.count,1);
    assert(stadium.colors['Road surface']);
    assert.equal(stadium.colors['Road surface'],stadium.colors['Bridge deck']);
  }
  await page.click('#reviewToggle',{timeout:65000});
  await site(sites?siteViews[0]:district?'szuPhysics':'tencentRoof');
  if(!before)await capture(page,mode+(survey?'-survey':estuary?'-estuary':ribbon?'-ribbon':contours?'-contours':forecourts?'-forecourts':greens?'-greens':shahe?'-shahe':trails?'-trails':courts?'-inlet':cocoon?'-ramp':neighbourhoods?'-canal':sites?'-wave':district?'-campus':'-tencent'));
  await page.evaluate(()=>window.houhaiViewer.review.open(false));
  if(mode==='desktop'){
    await page.evaluate(()=>window.houhaiViewer.clean(true));
    for(const key of sites?siteViews:district?['szuPhysics', 'szuWest', 'szuArc', 'szuEast', 'yinghaiPair', 'yinghaiGarden', 'hqAStudy', 'hqCStudy', 'hqCluster', 'worldPark', 'ringTheatre', 'baishiVillage', 'baishiHomes', 'coastalHomes', 'labDistrict', 'riverGroves', 'octHomes', 'hospitalPark']:["tencentRoof","software","canghai","zhili","yuehai","northLib","dorms","riverside","window","overseas","dajiaCourt","springWest","steelMuseum","oppoForm","oppoCourt","bayBFront","bayBAngle","greenAxis","greenCoast"]){
      if(before&&survey&&process.argv.includes('--extra')&&!['huiMain','huiSouth','huiA'].includes(key))continue;
      if(before&&estuary&&process.argv.includes('--extra')&&process.env.ATLAS_VIEW_ONLY&&key!==process.env.ATLAS_VIEW_ONLY)continue;
      if(before&&estuary&&process.argv.includes('--extra')&&!reframed.includes(key))continue;
      if(before&&ribbon&&process.argv.includes('--extra')&&Object.hasOwn(cameras,key))continue;
      await site(key);
      await capture(page,(before?'old-':'')+key);
      cameras[key]=await page.evaluate(()=>{
        const c=window.houhaiViewer.camera;
        return [...c.projectionMatrix.elements,...c.position.toArray(),...c.quaternion.toArray()];
      });
      console.log(key);
    }
    const cameraFile=path.join(dest,(before?'old-':'')+'cameras.json');
    fs.writeFileSync(cameraFile,JSON.stringify(cameras));
    if(before)return;
    if(survey||estuary||ribbon||contours)await page.evaluate(()=>window.houhaiViewer.renderer.setPixelRatio(.62));
    if(district){
      await page.evaluate(()=>window.houhaiViewer.review.setStage(0));
      await site('yinghaiPair');
      assert.equal(await page.evaluate(()=>window.houhaiViewer.review.state.stage),1);
      await site('hqAStudy');
      assert.equal(await page.evaluate(()=>window.houhaiViewer.review.state.stage),2);
    }
    await site(survey?'huiPlan':estuary?'axisStation':ribbon?'opTone':contours?'opWave':forecourts?'cGallery':greens?'greenRiver':shahe?'shaheClub':trails?'trailStarSouth':courts?'village':cocoon?'bayInterchange':neighbourhoods?'yuehaiFields':sites?'springOver':district?'hqCluster':'riverside');
    await page.evaluate(()=>window.houhaiViewer.review.light(2));
    await capture(page,survey?'huiPlan-night':estuary?'axisStation-night':ribbon?'opTone-night':contours?'opWave-night':forecourts?'cGallery-night':greens?'greenRiver-night':shahe?'shaheClub-night':trails?'trailStarSouth-night':courts?'village-night':cocoon?'bridge-night':neighbourhoods?'fields-night':sites?'springOver-night':'residential-night');
    await page.evaluate(()=>{window.houhaiViewer.review.light(0);window.houhaiViewer.clean(false)});
    await page.click('#reviewToggle');
    await page.selectOption('#parcelCategory','所有候选');
    await page.selectOption('#parcelChoice','Q146');
    assert.match(await page.textContent('#parcelFact'),/弧形住宅/);
    await page.click('#parcelClose');
  }
  const ids=sites?(process.env.ATLAS_INSTALL_EXE?courts?['B0831','B1720','G0984','B0270']:survey||estuary||ribbon||contours||forecourts||greens||shahe||trails||cocoon?siteCodes:neighbourhoods?['B2177','B2020','B1399','B2195','B2863']:['H0101','B2541','H0310','G0626','I0621','B0496']:siteCodes):district?['B2253','I0316','B2050','B2824','I0104','H0301','P0004','H0310','H0311','B0732','B0741','B2287','B0740']:['B2918','B2906','B2185','B1550','B2064','B0472','I0140','P0005','I0620','G0029','I0617'];
  for(const id of ids){
    if(sites&&id==='G0626')await page.evaluate(()=>window.houhaiViewer.review.setStage(2));
    await page.evaluate(k=>window.houhaiViewer.findBuilding(k),id);
    await pause(page);
    assert.equal(await page.textContent('#metricCode'),id);
    if(ribbon&&id==='I0140')assert.match(await page.textContent('#metricExterior'),/深蓝灰/);
    if(ribbon&&id==='B3021')assert.match(await page.textContent('#metricExterior'),/三角折面/);
    if(contours&&/^(B071[3-6]|OC10[1-4])$/.test(id)){
      assert.match(await page.textContent('#metricTitle'),/华侨城中学高中部/);
      assert.match(await page.textContent('#metricHeight'),/估高/);
    }
    if(contours&&id==='H0311')assert.match(await page.textContent('#metricExterior'),/背面开间/);
    if(contours&&id==='I0140')assert.match(await page.textContent('#metricExterior'),/连体曲面/);
    if(forecourts&&['H0311','H0410','B2769','B2768'].includes(id)){
      const check={H0311:'连续弧檐',H0410:'西南侧',B2769:'挑出段',B2768:'屋顶格架'};
      assert((await page.textContent('#metricExterior')).includes(check[id]),id);
    }
    if(greens&&id==='H0101'){
      assert.match(await page.textContent('#metricTitle'),/深圳潮/);
      assert.match(await page.textContent('#metricHeight'),/59\.9/);
      assert.match(await page.textContent('#metricPanel'),/金属支撑/);
    }
    if(courts&&['B0270','G0984','B0831'].includes(id)){
      assert.match(await page.textContent('#metricHeight'),/估高/);
      assert.match(await page.textContent('#metricHeight'),new RegExp(({B0270:24,G0984:21,B0831:42})[id]+' m'));
    }
    if(neighbourhoods&&id==='B1399')assert.match(await page.textContent('#metricTitle'),/商业基座/);
    if(neighbourhoods&&id==='B2195')assert.match(await page.textContent('#metricTitle'),/1号楼/);
    if(sites&&id==='G0626')assert.equal(await page.evaluate(()=>window.houhaiViewer.review.state.stage),0);
    assert(await page.textContent('#evidenceGrade'));
    if(id===target || (id===(sites?'H0310':district?'I0104':'B2185')&&mode==='desktop'))await capture(page,mode+id);
  }
  if(mode==='desktop'){
    await page.click('#lookupToggle',{timeout:6000});
    await page.fill('#lookupText',search);
    const candidates=page.locator('#lookupResults button').filter({hasText:search});
    const button=(survey||estuary||ribbon||contours?candidates.filter({hasText:target}):candidates).first();
    await button.click({timeout:6500});
    await pause(page);
    assert.equal(await page.textContent('#metricCode'),target);
    if((survey||estuary||ribbon||contours)&&await page.isVisible('#lookupBox'))await page.click('#lookupToggle');
    await capture(page,'lookup');
    await page.click('#metricClose',{timeout:5000});
    assert(await page.isHidden('#metricPanel'));
    await page.click('#pickBuilding',{timeout:5000});
    const box=await page.locator('#scene canvas').boundingBox();
    const click=await page.evaluate(coords=>{
      const v=window.houhaiViewer;
      const p=v.camera.position.clone().set(...coords).project(v.camera);
      return [(p.x+1)/2,(1-p.y)/2];
    },survey?[1925,68,-507]:estuary?[2512,160,-911]:ribbon||contours?[1823,120,-1089]:forecourts?[2112,282,-886]:greens?[2969,39,-521]:courts?[-2086,23.6,862]:neighbourhoods?[-18,79,-850]:sites?[-13,12.8,-432]:district?[2444,12,-2079]:[-1275,79,-405]);
    await page.mouse.click(box.x+box.width*click[0],box.y+box.height*click[1]);
    await pause(page);
    assert(await page.isVisible('#metricPanel'));
    assert.equal(await page.textContent('#metricCode'),target);
    if(forecourts||contours||ribbon||estuary||survey){
      for(const [id,view,point,label] of survey?[
        ['B2445','bankAerial',[1925,108,-591],'招商银行全球总部 西北配楼'],
        ['B2446','bankAerial',[2019,108,-594],'招商银行全球总部 东北配楼'],
        ['B2862','bankAerial',[2019,80,-511],'招商银行全球总部 东南配楼'],
        ['H0410','ctSouth',[2203,13,-823],'深超总 C 塔·四角裙房与开放庭院'],
        ['B3011','huiPlan',[1866,115,-849],'深铁万科瑧湾汇 A栋'],
        ['B3014','huiPlan',[1967,154,-953],'深湾汇云中心 H栋'],
        ['B2761','huiMain',[1991,352,-868],'汇云中心'],
        ['B0661','shiHomes',[1406,32,-1981],'白石洲 · 西侧弧形住宅'],
        ['B0657','riverClub',[1232,22,-1907],'大沙河东岸 · 练习区南楼']
      ]:estuary?[
        ['B2544','icRoof',[2461,155,-949],'碳云智能总部 住宅及配套塔'],
        ['B0826','icJD',[2789,180,-901],'京东深圳总部 东塔'],
        ['B2445','cmbRoof',[1935,102,-607],'招商银行全球总部 西北配楼'],
        ['B2862','cmbRoof',[2008,72,-523],'招商银行全球总部 东南配楼'],
        ['H0400','vaultHigh',[1819,29,-611],'中信金融中心 中庭裙房与弧形网格天幕'],
        ['H0410','ctSteps',[2203,13,-823],'深超总 C 塔·四角裙房与开放庭院'],
        ['B2541','hqRing',[2727,126,-592],'中国电子深圳湾总部 · 北区西塔（1A）']
      ]:ribbon?[
        ['H0311','ctPortal',[2113,62,-902],'深超总 C 塔 C2 西塔'],
        ['B0708','twinFields',[1596,22.8,-955],'深湾小学 · 教学楼'],
        ['B0623','twinFields',[1448,20,-951],'深圳外国语学校国际部 · 北侧教学楼'],
        ['B3021','banks',[1973,249,-672],'招商银行全球总部 主塔'],
        ['B3018','banks',[1814,216,-679],'中信金融中心 T1 主塔'],
        ['B2445','bankRoad',[1935,108,-594],'招商银行全球总部 西北配楼']
      ]:contours?[
        ['H0311','ctBack',[2084,54,-865],'深超总 C 塔 C2 西塔'],
        ['OC103','octField',[1802,13.8,-1463],'华侨城中学高中部 · 白色球场顶棚'],
        ['B0715','octCourt',[1920.7,28.2,-1438.05],'华侨城中学高中部 · 中庭方楼'],
        ['OC102','octCourt',[1982,48,-1450],'华侨城中学高中部 · 北侧东段']
      ]:[
        ['H0311','cWing',[2092,66,-851],'深超总 C 塔 C2 西塔'],
        ['B2769','zteSite',[2906,210,-689],'中兴通讯总部 主塔'],
        ['B2768','zteSite',[2904,82,-602],'中兴通讯总部 第二栋'],
        ['H0410','cWing',[2125,16.3,-814],'深超总 C 塔·四角裙房与开放庭院']
      ]){
        await page.click('#metricClose');
        await page.click('#lookupToggle');
        await page.fill('#lookupText',label);
        await page.locator('#lookupResults button').filter({hasText:label}).first().click({timeout:8000});
        await pause(page);
        assert.equal(await page.textContent('#metricCode'),id);
        if(await page.isVisible('#lookupBox'))await page.click('#lookupToggle');
        await page.click('#metricClose');
        await site(view);
        await pause(page);
        if(await page.getAttribute('#pickBuilding','aria-pressed')!=='true')await page.click('#pickBuilding');
        // Hide the clickable name label so this tests a mesh pick.
        await page.evaluate(()=>window.houhaiViewer.clean(true));
        await pause(page);
        const hit=await page.evaluate(coords=>{
          const v=window.houhaiViewer;
          const pos=v.camera.position.clone().set(...coords).project(v.camera);
          return [(pos.x+1)/2,(1-pos.y)/2];
        },point);
        const canvas=await page.locator('#scene canvas').boundingBox();
        const x=Math.round(canvas.x+canvas.width*hit[0]),y=Math.round(canvas.y+canvas.height*hit[1]);
        assert.equal(await page.evaluate(([x,y])=>document.elementFromPoint(x,y)?.tagName,[x,y]),'CANVAS');
        await page.mouse.click(x,y);
        await page.evaluate(()=>window.houhaiViewer.clean(false));
        await pause(page);
        assert(await page.isVisible('#metricPanel'),id+' pick at '+x+','+y);
        assert.equal(await page.textContent('#metricCode'),id);
        console.log('Lookup and pick',id,view);
      }
    }
  }
  assert.deepEqual(errors,[]);
}
(async()=>{
 fs.mkdirSync(dest,{recursive:true});
 if(process.env.ATLAS_INSTALL_EXE){
   const app=await _electron.launch({executablePath:process.env.ATLAS_INSTALL_EXE,args:['--enable-unsafe-swiftshader'],timeout:70000});
   try{await check(await app.firstWindow({timeout:65000}),process.argv.includes('--portable')?'portable':'installed')}finally{await app.close()}
 }else{
   const browser=await chromium.launch({headless:true,executablePath:process.env.EDGE_PATH||'C:/Program Files (x86)/Microsoft/Edge/Application/msedge.exe',args:['--enable-webgl','--use-angle=swiftshader','--enable-unsafe-swiftshader']});
   try{
     for(const mode of before?['desktop']:process.argv.includes('--mobile-only')?['mobile']:['desktop','mobile']){
       const page=await browser.newPage({viewport:mode==='desktop'?{width:1140,height:760}:{width:390,height:844},hasTouch:mode==='mobile'});
       await check(page,mode);await page.close();
     }
   }finally{await browser.close()}
 }
 console.log('PASS');
})().catch(e=>{console.error(e,errors);process.exitCode=1});
