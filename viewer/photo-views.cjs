// Capture repeatable orthographic views in the actual offline atlas.
const {chromium}=require(process.env.PLAYWRIGHT_CORE||'playwright-core');
const path=require('node:path'),fs=require('node:fs'),{pathToFileURL}=require('node:url');
const root=path.resolve(__dirname,'..'), tag=process.argv[2]||'after';
const file=path.resolve(process.argv[3]||'全景建筑版/深圳湾_全景建筑.html');
const out=path.resolve(root,process.env.ATLAS_CAPTURE_ROOT||'dist/photo',tag);
fs.mkdirSync(out,{recursive:true});
const forms={};const views=process.env.ATLAS_CAPTURE_VIEWS?JSON.parse(fs.readFileSync(process.env.ATLAS_CAPTURE_VIEWS,'utf8')):{
  east:[-828,118,-1039,1,.32,-.27,383],
  bay:[-846,75,-1084,1,1.7,-.15,290],
  crown:[-880,305,-1158,-.78,.6,1,106],
  street:[-818,22,-1018,.35,.72,-1,140],
  garden:[-826,15,-1060,.1,4.5,-1,180],
  tower:[-1331,107,684,.76,.58,1,236],
  mall:[-1520,49,143,.05,2.53,1,435],
  base:[-1172,65,838,.03,1.72,1,442],
  campus:[-1098,25,1379,.23,1.5,1,388],
  center:[-1116,80,-311,1,.78,.63,407],
  north:[-914,76,252,.86,1.4,.5,354],
  ali:[-832,38,-759,.87,.68,.34,154],
  roads:[297,0,520,0,16,1,521],
  top:[310,0,500,1,11,.01,371],
  viaduct:[325,4,525,.82,.52,1,262],
  green:[2360,2,410,.026,6.91,1,589],
  verge:[2360,3,410,.55,.48,1,259]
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
     const jpeg=await p.evaluate(async ([x,y,n,dx,dy,dz,h,theme])=>{
       const a=houhaiViewer,c=a.camera,r=a.controls;
       if(theme!==undefined && a.lighting.theme!==theme)document.querySelector('[data-light="'+theme+'"]').click();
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
