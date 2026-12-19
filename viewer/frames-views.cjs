// Capture repeatable orthographic views in the actual offline atlas.
const {chromium}=require(process.env.PLAYWRIGHT_CORE||'playwright-core');
const path=require('node:path'),fs=require('node:fs'),{pathToFileURL}=require('node:url');
const root=path.resolve(__dirname,'..'), tag=process.argv[2]||'after';
const file=path.resolve(process.argv[3]||'全景建筑版/深圳湾_全景建筑.html');
const out=path.resolve(root,'dist/frames',tag);
fs.mkdirSync(out,{recursive:true});
const forms={};const views={
  houhai:[-800,32,-369,1,4,-.22,1060],
  south:[-958,90,-950,.9,1.6,.43,392],
  central:[-940,72,-306,.89,1.33,.31,328],
  north:[-714,94,244,.78,1.18,.52,340],
  ali:[-832,38,-759,.87,.68,.34,148],
  kapok:[-379,39,304,.94,.47,.56,122],
  lenovo:[-1039,146,1,.95,1.73,.59,192],
  base:[-1110,58,821,.19,2.2,.98,578],
  campus:[-1152,22,1387,.25,2.5,1,468],
  research:[-737,30,1315,-.48,1.3,1,358],
  mall:[-1530,51,143,.14,1.68,1,465],
  hotel:[-846,55,-520,1,1.53,.21,250],
  towers:[-575,72,122,1.2,.61,.7,275],
  bay:[-841,82,-1064,1,.64,.45,319]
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
   console.log(tag,await p.evaluate(()=>houhaiViewer.stats().triangles),errors);
   if(errors.length)throw Error(errors.join('\n'));
 }finally{await b.close()}
})().catch(e=>{console.error(e);process.exitCode=1});
