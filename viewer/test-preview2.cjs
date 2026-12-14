const path=require('node:path');
const assert=require('node:assert/strict');
const { _electron }=require(process.env.PLAYWRIGHT_CORE||'playwright-core');
(async()=>{
  const executablePath=path.resolve(__dirname,'../dist/SZ_3D-2.0-preview/SZ_3D-2.0-preview.exe');
  const app=await _electron.launch({executablePath,args:['--enable-unsafe-swiftshader'],timeout:60000});
  try{
    const page=await app.firstWindow({timeout:60000});
    await page.waitForFunction(()=>window.houhaiViewer?.ready||window.houhaiViewer?.error,null,{timeout:150000});
    const data=await page.evaluate(()=>[window.houhaiViewer.stats().inventory,window.houhaiViewer.review.state.total]);
    assert.deepEqual(data,[5590,409]);
    const version=await app.evaluate(({app})=>[app.getVersion(),app.getPath('userData')]);
    assert.equal(path.basename(version[1]),'SZ_3D-preview-2');
    await page.click('#reviewToggle');
    await page.selectOption('#parcelChoice','culturePark');
    await page.click('#parcelJump');
    await page.waitForFunction(()=>window.houhaiViewer.view==='review-culturePark');
    await page.selectOption('#parcelChoice','curve');
    await page.waitForFunction(()=>window.houhaiViewer.view==='review-curve');
    await page.selectOption('#parcelChoice','skywalk');
    await page.waitForFunction(()=>window.houhaiViewer.view==='review-skywalk');
    await page.click('#parcelClose');
    await page.evaluate(()=>window.houhaiViewer.findBuilding('I0614'));
    assert.equal(await page.textContent('#metricCode'),'I0614');
    console.log('Windows portable preview PASS',version[0],data);
  }finally{await app.close()}
})().catch(error=>{console.error(error);process.exitCode=1});
