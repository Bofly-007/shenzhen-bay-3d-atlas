// Capture repeatable orthographic views in the actual offline atlas.
const {chromium}=require(process.env.PLAYWRIGHT_CORE||'playwright-core');
const path=require('node:path'),fs=require('node:fs'),{pathToFileURL}=require('node:url');
const root=path.resolve(__dirname,'..'), tag=process.argv[2]||'after';
const file=path.resolve(process.argv[3]||'全景建筑版/深圳湾_全景建筑.html');
const out=path.resolve(root,'dist/repair',tag);
fs.mkdirSync(out,{recursive:true});
const forms={};const views={"byte": [-998, 80, -438, 0.85, 0.68, 1, 205], "eastTower": [-650, 44, -52, -0.65, 1.5, 1, 197], "loop": [-919, 0, 87, 0.14, 10, 1, 225], "golf": [989, 0, 2225, 1, 15, 0, 785], "bridge": [953, 0, 2051, 0.56, 1.75, 1, 177], "oct": [3630, 15, 2490, 0.02, 5.8, 1, 2240], "baishi": [1770, 21, 2892, -0.21, 1.28, 1, 440], "hotel": [2486, 32, 2370, -0.27, 0.93, 1, 286], "creative": [4400, 17, 2560, 0.35, 1.27, 1, 435], "school": [4900, 27, 2495, -0.2, 1.17, 1, 568], "forest": [2309, 0, 1167, 0.06, 10, 1, 351], "traverse": [2285, 0, 897, 1, 11, 0, 635], "haixing": [-1618, 55, 1214, -0.65, 1.2, 1, 354], "football": [-1206, 0, 1688, -0.05, 12, 1, 253], "tech": [-720, 21, 1855, 0.98, 2, 0.05, 478], "tech2": [-704, 20, 1720, -0.35, 1.22, 1, 233], "dining": [-1303, 6, 2016, 0.21, 7, 1, 167], "bay": [3987, 0, 835, 0.17, 2.1, 1, 315]};
(async()=>{
 const b=await chromium.launch({executablePath:process.env.ATLAS_BROWSER||'C:/Program Files (x86)/Microsoft/Edge/Application/msedge.exe',args:['--ignore-gpu-blocklist','--enable-webgl','--enable-unsafe-swiftshader']});
 const errors=[];
 try{
   const p=await b.newPage({viewport:{width:1280,height:660}});
   p.on('pageerror',e=>errors.push(String(e)));
   await p.goto(pathToFileURL(file).href+'?capture=1',{timeout:150000});
   await p.waitForFunction(()=>window.houhaiViewer?.frames>0||window.houhaiViewer?.error,null,{timeout:150000});
   async function take(name,coords){
     const jpeg=await p.evaluate(async ([x,y,n,dx,dy,dz,h])=>{
       const a=houhaiViewer,c=a.camera,r=a.controls;
       a.clean(true);r.target.set(x,y,-n);
       c.position.set(dx,dy,dz).normalize().multiplyScalar(14000).add(r.target);
       const w=h*innerWidth/innerHeight;
       c.left=-w/2;c.right=w/2;c.top=h/2;c.bottom=-h/2;c.zoom=1;
       c.lookAt(r.target);c.updateProjectionMatrix();r.update();r.dispatchEvent({type:'change'});
       await new Promise(done=>requestAnimationFrame(()=>requestAnimationFrame(()=>done(true))));
       if(a.renderer.getContext().getError())throw Error('WebGL error');
       return a.renderer.domElement.toDataURL('image/jpeg',.94).split(',')[1];
     },coords);
     fs.writeFileSync(path.join(out,name+'.jpg'),Buffer.from(jpeg,'base64'));
   }
   if(!process.argv.includes('--first-tile')) for(const [name,coords] of Object.entries(views))await take(name,coords);
   if(process.argv.includes('--forms')||!process.argv.includes('--quick'))for(const [name,coords] of Object.entries(forms))await take(name,coords);
   if(!process.argv.includes('--quick')){
     await p.setViewportSize({width:956,height:956});
     await p.evaluate(()=>new Promise(resolve=>requestAnimationFrame(()=>requestAnimationFrame(()=>resolve(true)))));
     await p.waitForTimeout(350);
     for(let j=0;j<4;j++)for(let i=0;i<8;i++){
       if(process.argv.includes('--first-tile')&&(i||j))continue;
       const x=-2750+(i+.5)*1068.75,n=3100-(j+.5)*1082.5;
       await take(i+'_'+j,[x,0,n,0,16.5,1,1140]);
     }
   }
   console.log(tag,await p.evaluate(()=>houhaiViewer.stats().triangles),errors);
   if(errors.length)throw Error(errors.join('\n'));
 }finally{await b.close()}
})().catch(e=>{console.error(e);process.exitCode=1});
