// Refresh just the two aerials in the delivered metric bundle. Keep its
// catalogue, lighting, startup view and model data byte-for-byte intact.
const fs=require('node:fs'), path=require('node:path');
module.exports=function patchLens(page){
  function hook(anchor,next){
    if(page.includes(next))return;
    const at=page.indexOf(anchor);
    if(at<0||page.indexOf(anchor,at+anchor.length)!==-1)throw Error('Unexpected lens anchor: '+anchor);
    page=page.slice(0,at)+next+page.slice(at+anchor.length);
  }
  const source=fs.readFileSync(path.join(__dirname,'atlas-lens.js'),'utf8').replace(/^export /m,'');
  const script='<script id="atlas-lens-source">\n'+source+'\n</script>';
  const existing=/<script id="atlas-lens-source">[\s\S]*?<\/script>/;
  if(existing.test(page))page=page.replace(existing,()=>script);
  else hook('<script id="model-data"',script+'\n<script id="model-data"');
  if(!page.includes('zt=class extends Os{constructor(e=50,t=1,n=.1,r=2e3)'))throw Error('Unknown perspective camera');
  hook('function ge(D){let{box:j','const atlasLens=createAtlasLens(n,X,zt,He);Yr.lens=atlasLens;function ge(D){let{box:j');
  hook('De=Ee/Ue;D==="all"','De=Ee/Ue;const shot=atlasLens.pose(D,De);if(shot)return shot;D==="all"');
  hook('function xe(D,j,ie){J=ie','function xe(D,j,ie,inv=0){atlasLens.inverse=inv;J=ie');
  hook('xe(ie.c,ie.d,ie.extent)','xe(ie.c,ie.d,ie.extent,ie.inverse)');
  hook('startExtent:J/n.zoom,to:ie','startExtent:J/n.zoom,startInv:atlasLens.inverse,to:ie');
  hook('xe(De,Ve,je),de>=1','xe(De,Ve,je,y.startInv*(1-Ee)+(Ue.inverse||0)*Ee),de>=1');
  hook('t.render(e,n),it(j,ie)','t.render(e,atlasLens.update()),it(j,ie)');
  hook('function it(D,j){let ie=[]','function it(D,j){const n=atlasLens.active;let ie=[]');
  hook('y:1-2*Pe.clientY/i.clientHeight},n)','y:1-2*Pe.clientY/i.clientHeight},atlasLens.active)');
  return page;
};
