const fs=require('node:fs');
const path=require('node:path');
// Apply identically to the existing Android shell and to offline HTML. Keep
// each hook unique and fail the build if the bundled Three version changes.
function patchRender(page){
  const script='<script id="atlasRenderSource">\n'+['atlas-render.js','atlas-focus.js'].map(file=>fs.readFileSync(path.join(__dirname,file),'utf8')).join('\n')+'\n</script>';
  const prior=/<script id="atlasRenderSource">[\s\S]*?<\/script>/;
  function hook(anchor,updated){
    if(page.includes(updated))return;
    const at=page.indexOf(anchor);
    if(at<0||page.indexOf(anchor,at+anchor.length)!==-1)throw Error('Unexpected renderer anchor '+anchor);
    page=page.slice(0,at)+updated+page.slice(at+anchor.length);
  }
  const names=fs.readFileSync(path.join(__dirname,'atlas-names.js'),'utf8').trimEnd();
  const namesStart=page.indexOf('/* Offline names use the same catalogue');
  const namesEnd=page.indexOf('/* Populate the offline catalogue',namesStart);
  if(namesStart<0||namesEnd<0)throw Error('Unknown catalogue structure');
  page=page.slice(0,namesStart)+names+'\n\n'+page.slice(namesEnd);
  if(prior.test(page))page=page.replace(prior,()=>script);
  else hook('<script id="model-data"',script+'\n<script id="model-data"');
  hook('if(Object.assign(Yr,{findBuilding:', 'installAtlasRender(e,f);if(Object.assign(Yr,{findBuilding:');
  hook('at.intersectsObject(_))){let ae=X.update(_),me=_.material',
       'at.intersectsObject(_))){let ae=_.atlasPart?_.geometry:X.update(_),me=_.material');
  hook('let H=e.update(P),W=P.material','let H=e.update(P.atlasPart?.batch.shadow||P),W=P.material');
  hook('i.renderBufferDirect(O,null,H,Q,P,null)','i.renderBufferDirect(O,null,H,Q,P,P.atlasPart||null)');
  if(!page.includes('E.atlasOpaque(C,at,X,N)'))hook('C.length>0&&Ve(C,E,N)','C.length>0&&Ve(E.atlasOpaque?E.atlasOpaque(C,at,X):C,E,N)');
  hook('E.atlasOpaque(C,at,X)', 'E.atlasOpaque(C,at,X,N)');
  hook('ae.length>0&&Ve(ae,E,N),Oe.buffers.depth.setTest(!0)',
       'ae.length>0&&Ve(ae,E,N),E.atlasFocus&&E.atlasFocus(S,X,Ve,E,N),Oe.buffers.depth.setTest(!0)');
  return page;
}
module.exports=patchRender;
if(require.main===module){
  const [input,output]=process.argv.slice(2);
  const result=patchRender(fs.readFileSync(input,'utf8'));
  if(patchRender(result)!==result)throw Error('Renderer hooks are not idempotent');
  fs.writeFileSync(output,result);
}
