// The two 4K day aerials were traced through a perspective image plane, in
// glTF coordinates. The controls keep their orthographic target-plane scale;
// only the draw, label and pick cameras need the perspective transform.
export function createAtlasLens(camera,target,PerspectiveCamera,vector) {
  const aerials={
    houhai:{aim:[-337,84,122],dir:[.85,.56,1],height:817,distance:2640},
    super:{aim:[2240,151,-628],dir:[.676,.614,1],height:948,distance:2900}
  };
  const eye=new PerspectiveCamera(),offset=vector();
  return {
    inverse:0, active:camera,
    pose(key,aspect){
      const a=aerials[key];
      if(!a)return null;
      // Fit the original 16:9 image on desktop. On a phone keep the central
      // landmarks and part of the foreground instead of shrinking the city.
      const widthFactor=Math.min(16/9,Math.max(key==='houhai'?1.50:1.37,aspect+.55));
      return {c:vector(...a.aim),d:vector(...a.dir).normalize(),
        extent:a.height*Math.max(1,widthFactor/aspect),inverse:1/a.distance};
    },
    update(){
      if(!this.inverse)return this.active=camera;
      // Blend reciprocal distance into/out of the parallel map, keeping the
      // zoom and the centre of rotation continuous through the transition.
      const span=camera.top-camera.bottom;
      const distance=Math.max(Math.min(1/this.inverse,1e6),span/camera.zoom*.87);
      eye.aspect=(camera.right-camera.left)/span;
      eye.fov=2*Math.atan(span/(2*distance))*180/Math.PI;
      eye.near=Math.max(96,distance-8500);eye.far=distance+18000;
      eye.zoom=camera.zoom;
      eye.position.copy(target).addScaledVector(offset.copy(camera.position).sub(target).normalize(),distance);
      eye.quaternion.copy(camera.quaternion);
      // The scale bar, name quota and shadows use metres at the target plane.
      for(const edge of ['left','right','top','bottom'])eye[edge]=camera[edge];
      eye.updateProjectionMatrix();eye.updateMatrixWorld();
      return this.active=eye;
    }
  };
}
