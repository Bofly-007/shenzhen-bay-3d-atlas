/* Fixed future scene. Lighting and the per-building source notes stay independent. */
function installAtlas2({scene,model,renderer,sun,fill,dirty,extra,api}) {
  const $=id=>document.getElementById(id);
  const panel=$('atlas2Controls'),materials=new Map();
  $('showlabels').checked=false;
  const hemi=scene.children.find(obj=>obj.isHemisphereLight);
  const sunlight=sun.color.clone(),sky=scene.background.clone(),fillColor=fill.color.clone();
  const defaults=[sun.intensity,fill.intensity,hemi?.intensity,scene.environmentIntensity];
  let theme=0;
  model.traverse(node=>{
    // Omit superseded base-map structures and the two unaffiliated office studies.
    if(node.userData.referenceOnly || (node.userData.name||node.name)==='Illustrative offices')
      node.visible=false;
    else if(node.userData.atlasStage)node.visible=node.userData.atlasStage<=2;
    if(!node.isMesh)return;
    for(const mat of [node.material].flat()){
      if(!mat.emissive||materials.has(mat))continue;
      if(/window|glass|glaz|lobby|lantern|illumin|lamp|light strip|curtain/i.test(mat.name))
        materials.set(mat,[mat.emissive.clone(),mat.emissiveIntensity]);
    }
  });
  function light(value){
    theme=Number(value);
    const dusk=theme===1,night=theme===2;
    scene.background.copy(sky);
    sun.color.copy(sunlight);fill.color.copy(fillColor);
    if(dusk||night){
      scene.background.set(night?'#1b3044':'#f5dfc5');
      sun.color.set(night?'#9ebcfe':'#ffbb78');
      fill.color.set(night?'#6f98c8':'#e0eafa');
    }
    const info=night?[.27,.15,.20,.075]:dusk?[1.47,.34,.78,.17]:defaults;
    sun.intensity=info[0];fill.intensity=info[1];if(hemi)hemi.intensity=info[2];scene.environmentIntensity=info[3];
    sun.userData.atlasTime=theme;
    let index=0;
    for(const [m,[color,power]] of materials){
      m.emissive.copy(color);m.emissiveIntensity=power;
      if(theme){
        m.emissive.set(index%4===1?'#8dd4eb':'#ffd38a');
        if(/^Bay2 (lamp|light)$/.test(m.name)){
          m.emissive.set(m.name.endsWith('lamp')?'#ffe3ad':'#b0e9ff');
          m.emissiveIntensity=night?.84:.23;
        }else m.emissiveIntensity=(night?.26:.055)*[1,.65,.09,.4,.13][index++%5];
      }
    }
    panel.querySelectorAll('[data-light]').forEach(el=>el.setAttribute('aria-pressed',String(+el.dataset.light===theme)));
    document.body.dataset.time=['day','dusk','night'][theme];
    renderer.shadowMap.needsUpdate=true;
    dirty();
  }
  const grade=document.createElement('small');
  grade.id='evidenceGrade';
  const code=$('metricCode');
  code.after(grade);
  const refreshGrade=()=>{
    const id=code.textContent.trim();
    grade.textContent=extra.evidenceGrades?.[id]||'';
    grade.hidden=!grade.textContent;
  };
  new MutationObserver(refreshGrade).observe(code,{childList:true,subtree:true,characterData:true});
  refreshGrade();
  panel.querySelectorAll('[data-light]').forEach(el=>el.onclick=()=>light(el.dataset.light));
  renderer.shadowMap.needsUpdate=true;
  api.lighting={light,get theme(){return theme}};
}
