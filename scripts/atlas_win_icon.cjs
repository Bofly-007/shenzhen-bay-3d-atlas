// Run on the staged unsigned application before electron-builder --prepackaged.
// Use resedit 3 to set the desktop executable's native icon and version.
const fs = require('node:fs');
const path = require('node:path');
const assert = require('node:assert/strict');
const {NtExecutable,NtExecutableResource} = require('pe-library');
const {Resource,Data} = require('resedit');
const project=path.resolve(process.argv[2]);
const app=path.join(project,'app/SZ_3D.exe');
const {version}=JSON.parse(fs.readFileSync(path.join(project,'setup/package.json')));
const [major,minor,patch]=version.split('.').map(Number);
const icon=Data.IconFile.from(fs.readFileSync(path.join(project,'app/resources/SZ_3D-atlas.ico')));
const exe=NtExecutable.from(fs.readFileSync(app));
const res=NtExecutableResource.from(exe);
const groups=Resource.IconGroupEntry.fromEntries(res.entries);
assert(groups.length);
for(const group of groups){
  Resource.IconGroupEntry.replaceIconsForResource(res.entries,group.id,group.lang,icon.icons.map(item=>item.data));
}
for(const info of Resource.VersionInfo.fromEntries(res.entries)){
  info.setFileVersion(major,minor,patch,0,1033);
  info.setProductVersion(major,minor,patch,0,1033);
  info.setStringValues({lang:1033,codepage:1200},{
    FileVersion:version,ProductVersion:version,ProductName:'SZ_3D',FileDescription:'SZ_3D',OriginalFilename:'SZ_3D.exe'
  });
  info.outputToResourceEntries(res.entries);
}
res.outputResource(exe);
const data=Buffer.from(exe.generate());
const check=NtExecutableResource.from(NtExecutable.from(data));
for(const group of Resource.IconGroupEntry.fromEntries(check.entries)){
  assert.equal(group.icons.length,icon.icons.length);
}
fs.writeFileSync(app,data);
