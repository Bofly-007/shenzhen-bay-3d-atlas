// Keep the normal scene, depth-tested street context and all shadow casters.
// A depth-only pass resolves the front surface of the focus
// object alone. Its final colour is blended over the existing scene at that
// surface only. Visible faces blend with themselves, occluded faces retain a
// faint image of the foreground. Windows never accumulate layers of opacity.
function installBuildingFocus(scene,model,blockSize) {
  const sources=[],details=new Map(),materials=new Map();
  const depth=[],colour=[],ghostMask=[],ghostColour=[],faded=new Set();
  const targets=new Set(),samples=[],ray=scene.focusRay;
  let priorDirection=null;
  const name=node=>node.userData.name||node.name;
  const visible=node=>{for(let n=node;n;n=n.parent)if(!n.visible)return false;return true};
  for(const root of model.children){
    if(!['Buildings','Landmarks','Projects'].includes(name(root)))continue;
    root.traverse(obj=>{
      const id=/^Details? ([BG]\d{4})$/.exec(name(obj))?.[1];
      if(id)details.set(id,obj);
      if(obj.isMesh&&obj.geometry.index&&visible(obj))sources.push(obj);
    });
  }
  function variants(src){
    if(!materials.has(src)){
      const mask=src.clone(),paint=src.clone();
      mask.colorWrite=false;
      mask.depthWrite=true;
      mask.transparent=false;
      paint.transparent=true;
      paint.forceSinglePass=true;
      paint.opacity=.87;
      paint.depthWrite=false;
      paint.depthFunc=4; // THREE.EqualDepth, only the closest selected surface
      const ghost=paint.clone();
      ghost.opacity=.18;
      materials.set(src,{mask,paint,ghost});
    }
    return materials.get(src);
  }
  function include(object,start=0,count=object.geometry.index.count,blocker=false){
    if(!count||object.material.transparent)return;
    const part=object.atlasPart;
    const geometry=part?part.batch.shadow.geometry:object.geometry;
    const group={start:(part?.start||0)+start,count,materialIndex:0};
    const {mask,paint,ghost}=variants(object.material);
    (blocker?ghostMask:depth).push({object,geometry,group,material:mask});
    (blocker?ghostColour:colour).push({object,geometry,group,material:blocker?ghost:paint});
  }

  // Some thousands of anonymous buildings share sector meshes. Do this work
  // once at selection time, never per frame. Keep the original triangle order
  // and fixed packed buffer offsets. Respect courtyard holes and stacked floors.
  function contains(ring,x,y){
    let inside=false;
    for(let i=0,j=ring.length-1;i<ring.length;j=i++){
      const [a,b]=ring[i],[c,d]=ring[j],u=c-a,v=d-b;
      const t=Math.max(0,Math.min(1,((x-a)*u+(y-b)*v)/(u*u+v*v||1)));
      // The inventory rounds coordinates to decimetres.
      if((a+u*t-x)**2+(b+v*t-y)**2<.12**2)return true;
      if((b>y)!==(d>y)&&x<a+(y-b)*u/v)inside=!inside;
    }
    return inside;
  }
  function fromFootprint(row,loops){
    if(!loops?.length)return;
    const [,,,,,top,base,west,south,east,north]=row;
    for(const mesh of sources){
      const g=mesh.geometry;
      if(!g.boundingBox)g.computeBoundingBox();
      const {min,max}=g.boundingBox;
      if(max.x<west-.2||min.x>east+.2||-min.z<south-.2||-max.z>north+.2||
          max.y<base-.2||min.y>top+1.5)continue;
      const p=g.attributes.position.array,idx=g.index.array,blocks=mesh.atlasBlocks;
      let first=-1;
      for(let i=0;i<idx.length;i+=3){
        if(blocks&&i%blockSize===0){
          const k=6*i/blockSize;
          if(blocks[k+3]<west-.2||blocks[k]>east+.2||-blocks[k+2]<south-.2||
             -blocks[k+5]>north+.2||blocks[k+4]<base-.3||blocks[k+1]>top+1.5){
            if(first>=0){include(mesh,first,i-first);first=-1}
            i+=blockSize-3;
            continue;
          }
        }
        const a=3*idx[i],b=3*idx[i+1],c=3*idx[i+2];
        const x=(p[a]+p[b]+p[c])/3,y=-(p[a+2]+p[b+2]+p[c+2])/3;
        const inside=x>=west-.2&&x<=east+.2&&y>=south-.2&&y<=north+.2&&
          Math.max(p[a+1],p[b+1],p[c+1])<=top+1.5&&Math.min(p[a+1],p[b+1],p[c+1])>=base-.3&&
          contains(loops[0],x,y)&&!loops.some((ring,j)=>j&&contains(ring,x,y));
        if(inside&&first<0)first=i;
        if(!inside&&first>=0){include(mesh,first,i-first);first=-1}
      }
      if(first>=0)include(mesh,first,idx.length-first);
    }
  }
  scene.selectBuilding=(nodes,row,loops)=>{
    depth.length=colour.length=ghostMask.length=ghostColour.length=samples.length=0;
    priorDirection=null;targets.clear();faded.clear();
    const selected=new Set();
    const add=node=>node.traverseVisible(obj=>{
      if(!obj.isMesh||!obj.geometry.index||selected.has(obj))return;
      selected.add(obj);include(obj);
    });
    for(const node of nodes)if(visible(node))add(node);
    if(!colour.length&&row)fromFootprint(row,loops);
    else if(row&&details.has(row[0]))add(details.get(row[0]));
    scene.atlasSelection={id:row?.[0],names:nodes.map(name),ranges:colour.length,
        triangles:colour.reduce((total,d)=>total+d.group.count/3,0)};
  };
  // Orthographic sightlines run parallel. Follow actual points on the chosen
  // faces, testing front-facing occluder triangles after a cheap bounds check.
  // Positions and buffers are in world coordinates, including the packed views.
  function sampleFaces(){
    const step=scene.atlasSelection.triangles/24;
    let k=step/2;
    for(const {object,geometry,group} of depth){
      targets.add(object);
      const index=geometry.index.array,p=geometry.attributes.position;
      const v=model.position.clone();
      while(k<group.count/3){
        const i=group.start+3*Math.floor(k);
        const centre=model.position.clone().set(0,0,0);
        for(let j=0;j<3;j++)centre.add(v.fromBufferAttribute(p,index[i+j]));
        samples.push(centre.multiplyScalar(1/3));
        k+=step;
      }
      k-=group.count/3;
    }
  }
  scene.occluders=camera=>{
    if(!depth.length||!ray)return null;
    const toEye=camera.getWorldDirection(model.position.clone()).negate();
    if(priorDirection&&priorDirection.distanceToSquared(toEye)<1e-10)return faded;
    priorDirection=toEye;
    if(!samples.length)sampleFaces();
    faded.clear();ghostMask.length=ghostColour.length=0;
    const forward=toEye.clone().negate(),origin=toEye.clone(),hits=[];
    ray.near=0;ray.far=13999;
    for(const {n,box,parts} of scene.focusCandidates){
      if(!visible(n)||parts.some(m=>targets.has(m)))continue;
      for(const point of samples){
        ray.set(point,toEye);
        if(!ray.ray.intersectsBox(box)||box.containsPoint(point))continue;
        ray.set(origin.copy(point).addScaledVector(toEye,14000),forward);
        hits.length=0;
        for(const part of parts){
          if(!visible(part))continue;
          part.raycast(ray,hits);
          if(hits.length)break;
        }
        if(!hits.length)continue;
        for(const part of parts)if(visible(part)&&!faded.has(part)){
          faded.add(part);include(part,0,part.geometry.index.count,true);
        }
        break;
      }
    }
    scene.atlasSelection.faded=faded.size;
    return faded;
  };
  function prepare(objects,items){
    for(const {object,material} of items){
      // Lighting presets can change while the camera stays on the same tower.
      if(material.emissive){
        material.emissive.copy(object.material.emissive);
        material.emissiveIntensity=object.material.emissiveIntensity;
      }
      if(object.atlasPart)objects.update(object.atlasPart.batch.shadow);
    }
  }
  scene.atlasFocus=(renderer,objects,draw,world,camera)=>{
    if(!colour.length||world.overrideMaterial)return;
    // Only the foremost layer of an occluding building blends with the
    // street. The depth test protects closer neighbours and the target.
    if(ghostMask.length){
      prepare(objects,ghostColour);
      draw(ghostMask,world,camera);
      draw(ghostColour,world,camera);
    }
    prepare(objects,colour);
    renderer.state.buffers.depth.setMask(true);
    renderer.clearDepth();
    draw(depth,world,camera);
    draw(colour,world,camera);
  };
}
