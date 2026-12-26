// Exercise the real Wasm renderer and controls. No gameplay or fake clock in this test.
const assert = require('node:assert/strict');
const http = require('node:http');
const {chromium, firefox, webkit} = require('playwright');
const {serve} = require('./site_browser.cjs');

async function play(browser, base, touch) {
  const page = await browser.newPage({
    viewport:touch ? {width:390,height:830} : {width:1360,height:820},
    hasTouch:touch, reducedMotion:touch ? 'reduce' : 'no-preference'
  });
  const errors = [], requests = [];
  page.on('pageerror', error => errors.push(error.message));
  page.on('request', request=>requests.push(request.url()));
  page.on('response', response=>{if(response.status()>=400) errors.push(response.url());});
  page.setDefaultTimeout(12000);
  // Locator backoff can consume almost the entire 35-tick jump window.
  // Read the ordinary rendered UI on animation frames and tap its center.
  const wait = selector => page.waitForFunction(s=>document.querySelector('#cut').matches(s),selector);
  const tap = selector => touch ? page.tap(selector) : page.click(selector);
  const contact = async selector => {
    const box = await page.locator(selector).boundingBox();
    await page.touchscreen.tap(box.x + box.width/2,box.y + box.height/2);
  };
  const space = () => touch ? contact('#play') : page.keyboard.press('Space');
  const change = (look,key) => touch ? contact('[data-cut='+look+']') : page.keyboard.press(key);
  try {
    await page.goto(base + (touch ? 'pt-br/' : ''));
    assert.ok(requests.every(s=>!s.includes('/skyspool/')), 'the game should be lazy');
    if(touch){
      await tap('[data-cut=sunset]');
      await tap('#play');
    } else await tap('.launch');
    await wait('[data-phase=ready][data-rendered=' + (touch?'sunset':'moon') + ']');
    await page.locator('#cut').scrollIntoViewIfNeeded();
    assert.ok(await page.locator('#cut').evaluate(n=>n.scrollWidth<=n.clientWidth+1));
    assert.equal(await page.locator('#cut iframe').count(),1);
    assert.equal(await page.locator('#cut video:visible').count(),0);
    assert.equal(await page.locator('#score').innerText(),'★ 0');
    const game = page.frameLocator('#cut iframe');
    await game.locator('canvas').waitFor();
    // A late jump breaks the streak. Pausing in the air should preserve
    // the current pose while the player compares the timing.
    for (let turn=1;turn<=2;turn++) {
      await space();
      await wait('[data-safe=true]');
      await space();
      await wait('[data-jump=airborne]');
      if(turn===1){
        await change('blocks','1');
        await wait('[data-jump=airborne][data-rendered=blocks]');
        await change('sunset','2');
        await wait('[data-jump=airborne][data-rendered=sunset]');
        await change('moon','3');
        await wait('[data-jump=airborne][data-rendered=moon]');
      } else {
        await tap('#motion');
        await page.locator('#motion[aria-label*="'+(touch?'Retomar':'Resume')+'"]').waitFor();
        await page.waitForTimeout(1600);
        assert.equal(await page.getAttribute('#cut','data-jump'),'airborne');
        await tap('#motion');
      }
      await wait('[data-phase=won]');
      assert.equal(await page.locator('#score').innerText(),'★ '+turn);
    }
    await space();
    await wait('[data-phase=late]');
    assert.equal(await page.locator('#score').innerText(),'★ 0');
    if(!touch){
      await page.keyboard.press('r');
      await wait('[data-phase=ready]');
      if(await page.isVisible('#expand')){
        await tap('#expand');
        await page.waitForFunction(()=>document.fullscreenElement);
        await tap('#expand');
        await page.waitForFunction(()=>!document.fullscreenElement);
      }
    }
    await tap('#leave');
    assert.equal(await page.locator('#cut iframe').count(),0);
    assert.equal(await page.locator('#cut video:visible').count(),1);
    await tap('[data-cut=blocks]');
    await tap('#remix');
    assert.equal(await page.inputValue('#visual'),'blocks');
    assert.equal(await page.inputValue('#images'),'generate');
    assert.match(await page.inputValue('#pitch'),/Skyspool\.zip/);
    assert.match(await page.inputValue('#style'),touch?/Blocos/:/Blocks/);
    await tap('#maker [type=submit]');
    assert.match(await page.inputValue('#output'),/Skyspool\.zip/);
    for(let index=1;index<6;index++){
      const before=await page.innerText('#bench-title');
      await page.locator('.disciplines summary').nth(index).click();
      await page.waitForFunction(text=>document.getElementById('bench-title').textContent!==text,before);
    }
    const button=page.locator('#bench-pause');
    await tap('#bench-next');
    await page.locator('.disciplines details:first-child[open]').waitFor();
    await tap('#bench-prev');
    await page.locator('.disciplines details:last-child[open]').waitFor();
    assert.equal(await button.innerText(),touch?'▶':'Ⅱ');
    await button.click();
    assert.equal(await button.innerText(),touch?'Ⅱ':'▶');
    assert.deepEqual(errors,[]);
    console.log('Passed two wins, three looks in one jump, pause, loss, reset, return to clips, remix and tools',touch?'PT touch':'EN keyboard');
  } catch(error) {
    console.error(await page.locator('#cut').evaluate(el=>[el.dataset,el.innerText]), errors);
    throw error;
  } finally { await page.close(); }
}
async function main() {
  const server = http.createServer(serve);
  const channel = process.env.TATO_BROWSER || 'chrome';
  const engine = channel==='firefox'?firefox:channel==='webkit'?webkit:chromium;
  const browser = await engine.launch(engine===chromium ? {channel} : {});
  try {
    let base = 'https://gustavof1.github.io/Tato-Game-Engine/';
    if(!process.argv.includes('--live')){
      await new Promise(resolve=>server.listen(0,'127.0.0.1',resolve));
      base = 'http://127.0.0.1:'+server.address().port+'/Tato-Game-Engine/';
    }
    await play(browser,base,false);
    await play(browser,base,true);
  } finally { await browser.close(); server.close(); }
}
main().catch(error=>{console.error(error);process.exitCode=1;});
