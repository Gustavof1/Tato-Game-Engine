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
  // Poll every paint to catch brief jump cues. Read the ordinary rendered UI on animation frames and tap its center.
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
    assert.ok(requests.every(s=>!s.includes('/skyspool/') && !s.includes('/sunwake/')), 'game must be lazy');
    await tap('.launch');
    await wait('[data-phase=ready][data-rendered=pro]');
    await tap('[data-cut=pro]');
    if (!touch) assert.equal(await page.evaluate(()=>document.activeElement.id),'play');
    assert.equal(await page.locator('#cut iframe').count(),1);
    assert.equal(await page.locator('#cut video:visible').count(),0);
    assert.ok(await page.locator('#cut').evaluate(n=>n.scrollWidth<=n.clientWidth+1));
    await tap('#audio');
    assert.equal(await page.getAttribute('#audio','aria-pressed'),'false');
    await space();
    await wait('[data-phase=running]');
    await change('blocks','1');
    await wait('[data-rendered=blocks]');
    await change('low','2');
    await wait('[data-rendered=low]');
    await change('pro','3');
    await wait('[data-rendered=pro]');
    await page.waitForFunction(()=>document.querySelector('#count').innerText.includes('1 / 18'));
    assert.ok(Number(await page.innerText('#score')) >= 150);
    if(touch) await contact('#roll');
    else await page.keyboard.press('Space');
    await page.waitForSelector('#roll[aria-disabled=true]');
    await tap('#motion');
    await wait('[data-paused=true]');
    await change('low','2');
    await tap('#motion');
    await wait('[data-rendered=low][data-paused=false]');
    await wait('[data-cue=true]');
    await page.waitForTimeout(110);
    if (touch) await contact('#roll');
    else await space();
    await page.waitForFunction(()=>document.querySelector('#skill').textContent.includes('1 / 6'));
    if(!touch) {
      await page.keyboard.down('ArrowLeft');
      await page.waitForSelector('[data-steer=A].held');
      await page.keyboard.up('ArrowLeft');
      await page.keyboard.press('r');
      await wait('[data-phase=ready]');
      if(await page.isVisible('#expand')){
        await tap('#expand');
        await page.waitForFunction(()=>document.fullscreenElement);
        await tap('#expand');
        await page.waitForFunction(()=>!document.fullscreenElement);
      }
    }
    await tap('#remix');
    assert.match(await page.inputValue('#pitch'),/Sunwake\.zip/);
    assert.equal(await page.inputValue('#visual'),'graphics');
    await page.fill('#pitch','');
    await page.fill('#style','');
    await tap('#skyspool');
    assert.equal(await page.locator('#cut iframe').count(),0);
    assert.equal(await page.locator('#cut video:visible').count(),1);
    await tap('[data-cut=sunset]');
    await tap('#play');
    await wait('[data-phase=ready][data-rendered=sunset]');
    assert.equal(await page.getAttribute('#audio','aria-pressed'),'false');
    await tap('#audio');
    await space();
    await wait('[data-safe=true]');
    await page.waitForTimeout(160);
    await space();
    await wait('[data-jump=airborne]');
    await change('blocks','1');
    await wait('[data-rendered=blocks]');
    await change('moon','3');
    await wait('[data-rendered=moon]');
    await wait('[data-jump=grounded][data-phase=running]');
    assert.ok(Number(await page.innerText('#score'))>0);
    await wait('[data-safe=true]');
    await page.waitForTimeout(165);
    await space();
    await wait('[data-wing=true]');
    await wait('[data-wing=false][data-phase=running]');
    await page.waitForFunction(()=>document.querySelector('#bonus').dataset.event==='rescue');
    await wait('[data-phase=lost]');
    assert.ok(await page.isVisible('#result'));
    await space();
    await wait('[data-phase=running]');
    assert.equal(Number(await page.innerText('#score')),0);
    await tap('#leave');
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
    console.log('Passed both games, six looks, stunt gate, wing rescue, pause, scoring, retry, sound, remixes and tools',touch?'PT touch':'EN keyboard');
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
