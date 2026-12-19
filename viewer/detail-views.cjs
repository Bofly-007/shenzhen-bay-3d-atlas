// Capture repeatable orthographic views in the actual offline atlas.
const {chromium}=require(process.env.PLAYWRIGHT_CORE||'playwright-core');
const path=require('node:path'),fs=require('node:fs'),{pathToFileURL}=require('node:url');
const root=path.resolve(__dirname,'..'), tag=process.argv[2]||'after';
const file=path.resolve(process.argv[3]||'全景建筑版/深圳湾_全景建筑.html');
const out=path.resolve(root,'dist/detail_area',tag);
fs.mkdirSync(out,{recursive:true});
const forms={
 stand:[-1038,6,2220,-.68,1.2,.6,257],
 tent:[3049,10,2590,.27,.89,1,110],
 fan:[3872,12,1644,.6,1.23,.7,138],
 atrium:[2721,12,2289,-.48,.92,1,143],
 arc:[5031,3,1871,.42,1.18,1,120],
 ring:[-2286,13,-1144,.54,1.2,1,140],
 court:[3755,5,796,-.32,1.6,1,148],
};
const views={
 first:[-195,0,1440,1,16.4,.162,295],
 second:[-352,0,2193,-1,16.4,-.015,330],
 gemdale:[-199,15,1505,.75,1.31,.42,340],
 digital:[-340,20,2150,-.2,1.37,1,400],
 canopy:[-316,4,2160,.11,3,1,194],
 office:[-219,25,1641,-.34,.81,1,166],
 street:[-760,6,1894,-.23,1.15,1,344],
 highway:[145,12,1095,.37,1.25,1,430],
 block:[-2515,22,260,1,1.22,.4,186],
 roof:[3380,17,1920,-.37,1.32,1,365],
 cocoon:[-230,35,283,-.65,1,1,505]
};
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
