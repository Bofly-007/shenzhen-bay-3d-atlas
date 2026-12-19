// The atlas is an unanimated, world-space glTF. Keep the source meshes intact
// for visibility, labels, ray tests and bounds. Work only on the opaque draw
// list after Three has selected and sorted it for the current camera.
function installAtlasRender(scene, model) {
  const identity = model.matrixWorld.clone().identity();
  const sets = new Map();
  const blockSize = 48 * 3;
  const padding = .25; // metres, conservative guard for float32 shader transforms

  function blocks(geometry) {
    const idx = geometry.index.array, p = geometry.attributes.position.array;
    const bounds = new Float32Array(6 * Math.ceil(idx.length / blockSize));
    let offset = 0;
    for (let start = 0; start < idx.length; start += blockSize) {
      let x0 = Infinity, y0 = Infinity, z0 = Infinity;
      let x1 = -Infinity, y1 = -Infinity, z1 = -Infinity;
      const end = Math.min(idx.length, start + blockSize);
      for (let i = start; i < end; ++i) {
        const j = 3 * idx[i], x = p[j], y = p[j + 1], z = p[j + 2];
        x0 = Math.min(x0, x); y0 = Math.min(y0, y); z0 = Math.min(z0, z);
        x1 = Math.max(x1, x); y1 = Math.max(y1, y); z1 = Math.max(z1, z);
      }
      bounds[offset++] = x0; bounds[offset++] = y0; bounds[offset++] = z0;
      bounds[offset++] = x1; bounds[offset++] = y1; bounds[offset++] = z1;
    }
    return bounds;
  }

  // Small parts share vertex storage. Source views still address their own
  // original vertices with their original indices. Shadows use the same
  // packed attributes with fixed ranges, independent of camera visibility.
  function pack(meshes) {
    if (meshes.length < 2) return;
    const source = meshes[0].geometry;
    const geometry = new source.constructor(), shadow = new source.constructor();
    let vertices = 0, count = 0;
    for (const mesh of meshes) {
      vertices += mesh.geometry.attributes.position.count;
      count += mesh.geometry.index.count;
    }
    for (const key of ['position', 'normal']) {
      const array = new Float32Array(vertices * 3);
      const attr = new source.attributes[key].constructor(array, 3);
      geometry.setAttribute(key, attr);
      shadow.setAttribute(key, attr);
      let base = 0;
      for (const mesh of meshes) {
        const a = mesh.geometry.attributes[key];
        attr.array.set(a.array, base);
        const end = base + a.array.length;
        a.array = attr.array.subarray(base, end);
        base = end;
      }
    }
    const Index = vertices < 65535 ? Uint16Array : Uint32Array;
    const fixed = new Index(count);
    geometry.setIndex(new source.index.constructor(new Index(count), 1));
    const batch = {geometry, shadow:{geometry:shadow}, order:[], frame:0};
    let base = 0, start = 0;
    for (const mesh of meshes) {
      const index = mesh.geometry.index.array;
      for (let i = 0; i < index.length; ++i) fixed[start+i] = base + index[i];
      mesh.atlasPart = {batch, start, count:index.length, indices:fixed.subarray(start,start+index.length)};
      start += index.length;
      base += mesh.geometry.attributes.position.count;
    }
    shadow.setIndex(new source.index.constructor(fixed, 1));
  }

  // GLTFLoader has already resolved the fixed transforms. The camera, lights
  // and the measurement box are outside this subtree and remain dynamic.
  model.traverse(mesh => {
    mesh.matrixAutoUpdate = false;
    mesh.matrixWorldAutoUpdate = false;
    if (!mesh.isMesh || mesh.isSkinnedMesh || mesh.isInstancedMesh || !mesh.matrixWorld.equals(identity)) return;
    const g = mesh.geometry, m = mesh.material, a = g.attributes;
    if (!m.isMeshStandardMaterial || m.transparent || m.transmission || m.wireframe ||
        !g.index || g.groups.length || g.drawRange.start || g.drawRange.count !== Infinity ||
        Object.keys(g.morphAttributes).length || !a.normal || Object.keys(a).length !== 2 ||
        ![a.position,a.normal].every(v => v.itemSize === 3 && v.array instanceof Float32Array && !v.isInterleavedBufferAttribute)) return;
    if (g.index.count <= 750 * 3) {
      if (!sets.has(m)) sets.set(m, []);
      sets.get(m).push(mesh);
    } else {
      if (!g.boundingBox) g.computeBoundingBox();
      const b = g.boundingBox;
      if (Math.max(b.max.x-b.min.x,b.max.z-b.min.z) > 80)
        mesh.atlasBlocks = blocks(g);
    }
  });
  for (const meshes of sets.values()) pack(meshes);
  sets.clear();
  installBuildingFocus(scene,model,blockSize);

  // Pool the derived list. Never change Three's source render list, geometric
  // drawRange or layer state. A hidden or isolated mesh cannot enter the batch.
  const pool = [], result = [], dirty = [];
  let frame = 0, used = 0;
  function submit(item, geometry, start, count) {
    let out = pool[used];
    if (!out) pool[used] = out = {group:{start:0, count:0, materialIndex:0}};
    ++used;
    out.object = item.object;
    out.material = item.material;
    out.geometry = geometry;
    out.group.start = start;
    out.group.count = count;
    result.push(out);
    return out;
  }
  function outside(bounds, i, planes) {
    for (let n = 0; n < planes.length; ++n) {
      const plane = planes[n], v = plane.normal;
      if (v.x*bounds[i+(v.x>0?3:0)] + v.y*bounds[i+(v.y>0?4:1)] +
          v.z*bounds[i+(v.z>0?5:2)] + plane.constant < -padding) return true;
    }
    return false;
  }
  function ranges(item, bounds, planes) {
    const g = item.geometry, limit = g.index.count;
    let start = -1, end = 0;
    for (let i = 0, k = 0; i < bounds.length; i += 6, k += blockSize) {
      if (outside(bounds, i, planes)) continue;
      // Drawing a few intervening off-screen blocks is cheaper than another
      // draw call. Visible triangles always stay in their original order.
      if (start !== -1 && k-end > blockSize * 6) {
        submit(item, g, start, end-start);
        start = -1;
      }
      if (start === -1) start = k;
      end = Math.min(k + blockSize, limit);
    }
    if (start !== -1) submit(item, g, start, end-start);
  }
  scene.atlasOpaque = function (list, frustum, objects, camera) {
    ++frame;
    used = result.length = dirty.length = 0;
    const faded = scene.atlasFocus && scene.occluders(camera);
    let previous = null, draw;
    for (let i = 0; i < list.length; ++i) {
      const item = list[i], mesh = item.object, part = mesh.atlasPart;
      if (faded?.has(mesh)) continue;
      if (!part) {
        previous = null;
        if (mesh.atlasBlocks) ranges(item, mesh.atlasBlocks, frustum.planes);
        else result.push(item);
        continue;
      }
      const batch = part.batch;
      if (batch.frame !== frame) {
        batch.frame = frame;
        batch.size = batch.parts = 0;
        batch.changed = false;
        dirty.push(batch);
      }
      // Preserve even coplanar depth ties. Only upload indices when visibility
      // or the sorted sequence changed, never for an unchanged pan/zoom order.
      const slot = batch.parts++;
      if (batch.order[slot] !== part) {
        batch.order[slot] = part;
        batch.changed = true;
      }
      if (batch.changed) batch.geometry.index.array.set(part.indices, batch.size);
      if (previous !== batch) draw = submit(item, batch.geometry, batch.size, 0);
      draw.group.count += part.count;
      batch.size += part.count;
      previous = batch;
    }
    for (const batch of dirty) {
      batch.order.length = batch.parts;
      if (batch.changed) batch.geometry.index.needsUpdate = true;
      objects.update(batch);
    }
    return result;
  };
}
