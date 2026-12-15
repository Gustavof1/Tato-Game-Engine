// Optional checks for the static site. See docs/WEBSITE.md.
const assert = require('node:assert/strict');
const fs = require('node:fs');
const http = require('node:http');
const path = require('node:path');
const { chromium } = require('playwright');

const root = path.resolve(__dirname, '../website');
const types = { '.html':'text/html', '.xml':'application/xml', '.css':'text/css', '.js':'text/javascript',
  '.woff2':'font/woff2', '.svg':'image/svg+xml', '.webp':'image/webp', '.png':'image/png' };

// Serve at the same project prefix as Pages so broken relative paths fail locally.
function serve(request, response) {
  const url = new URL(request.url, 'http://localhost');
  const name = url.pathname.replace(/^\/tato-engine\//, '') + (url.pathname.endsWith('/') ? 'index.html' : '');
  const file = path.resolve(root, name);
  if (!file.startsWith(root + path.sep) || !fs.existsSync(file) || !fs.statSync(file).isFile()) {
    response.writeHead(404).end();
    return;
  }
  response.writeHead(200, {'Content-Type': types[path.extname(name)] || 'text/plain'});
  fs.createReadStream(file).pipe(response);
}

async function check(browser, base, pt=false) {
  const home = pt ? base + 'pt-br/' : base;
  const guide = pt ? 'guia/' : 'guide/';
  const errors = [];
  const page = await browser.newPage({acceptDownloads:true,reducedMotion:'reduce'});
  page.setDefaultTimeout(7000);
  page.on('pageerror', e => errors.push(e.message));
  page.on('response', response => {
    if (response.status() >= 400) errors.push(response.status() + ' ' + response.url());
  });
  page.on('request', request => {
    if (/^https?:/.test(request.url()) && (!request.url().startsWith(base) || request.method() !== 'GET')) {
      errors.push('Unexpected request ' + request.url());
    }
  });
  await page.goto(home);
  await page.evaluate(() => document.fonts.ready);
  assert.equal(await page.title(), pt ? 'Crie jogos com IA | Tato Game Engine' : 'Make Games with AI | Tato Game Engine');
  assert.equal(await page.locator('h1').count(), 1);
  const jump = page.locator('#jump');
  const status = page.locator('#score');
  for (const width of [320,360,390,480,580,581,768,820,821,1024,1280,1440,1920]) {
    await page.setViewportSize({width,height:850});
    const layout = await page.evaluate(() => {
      const box = selector => document.querySelector(selector).getBoundingClientRect();
      return {width:document.documentElement.scrollWidth, title:box('.intro h1').right, hero:box('.hero').bottom,
        art:box('#actor').left, coins:box('.coins i:nth-child(2)').top, button:box('.intro .actions').bottom};
    });
    assert.equal(layout.width, width, 'Horizontal overflow at ' + width);
    assert.ok(layout.hero > layout.button);
    assert.ok(width <= 820 ? layout.button < layout.coins : layout.title < layout.art, 'Overlapping hero at ' + width);
  }
  await page.click('#play');
  for (const width of [320,360,390,580,768,820,821,1024,1440]) {
    await page.setViewportSize({width,height:850});
    const gap = await page.evaluate(() => {
      const box = selector => document.querySelector(selector).getBoundingClientRect();
      return window.innerWidth <= 820 ? box('.coins i:nth-child(2)').top - box('#play-panel').bottom
        : box('#actor').left - box('#play-panel').right;
    });
    assert.ok(gap > 0, 'Demo controls overlap the game at ' + width);
  }
  await page.click('#art');
  assert.equal(await page.locator('#art').getAttribute('aria-pressed'),'false');
  await jump.focus();
  await page.keyboard.down('Space');
  await page.waitForTimeout(770);
  await page.keyboard.up('Space');
  await page.waitForFunction(() => document.querySelector('#score').textContent.includes('3/3'));
  assert.equal(await page.locator('.coins .taken').count(),3);
  await jump.click();
  await page.waitForFunction(() => /short|Quase/.test(document.querySelector('#score').textContent));
  await page.click('#art');
  await page.click('#assist');
  await page.waitForFunction(() => document.querySelector('#score').textContent.includes('3/3'));
  assert.ok((await status.innerText()).includes(pt ? 'perfeito' : 'Perfect'));
  await page.keyboard.press('Escape');
  assert.equal(await page.locator('#play').isVisible(),true);

  await page.setViewportSize({width:390,height:850});
  await page.focus('.menu');
  await page.keyboard.press('Enter');
  assert.equal(await page.evaluate(() => document.activeElement.getAttribute('href')), '#how');
  await page.keyboard.press('Tab');
  assert.equal(await page.evaluate(() => document.activeElement.getAttribute('href')), '#features');
  await page.keyboard.press('Escape');
  assert.equal(await page.locator('.menu').getAttribute('aria-expanded'), 'false');
  await page.click('.menu');
  await page.click('#navigation a[href="#how"]');
  assert.equal(await page.locator('#navigation').isVisible(), false);
  const steps = page.locator('.steps summary');
  for (const i of [1,2,0]) {
    await steps.nth(i).click();
    const image = page.locator('.frames img').nth(i);
    await image.scrollIntoViewIfNeeded();
    await page.waitForFunction(n => document.querySelectorAll('.frames img')[n].naturalWidth>0, i);
    assert.equal(await image.isVisible(),true);
  }
  await page.click('[data-idea="1"]');
  assert.match(await page.inputValue('#pitch'), pt ? /barcos/ : /boats/);
  const note = 'Tiny boats 🌙 <img src=x> & "lighthouses"';
  await page.fill('#pitch',note);
  await page.fill('#style','Paper collage');
  await page.click('#maker [type=submit]');
  const prompt = await page.inputValue('#output');
  assert.ok(prompt.includes(note) && prompt.includes('Paper collage') && prompt.includes('AGENTS.md'));
  assert.ok(prompt.includes(pt ? 'português do Brasil' : 'Help me design'));
  assert.equal(await page.locator('.prompt-card img').count(),0);
  await page.evaluate(() => Object.defineProperty(navigator,'clipboard',{value:undefined}));
  await page.click('#copy');
  assert.equal(await page.evaluate(() => window.getSelection().toString()),prompt);
  const event = page.waitForEvent('download');
  await page.click('#save');
  const download = await event;
  assert.equal(fs.readFileSync(await download.path(),'utf8').trim(),prompt);
  await page.fill('#style','Changed');
  assert.equal(await page.locator('.ready').isVisible(),false);
  await page.click('.answers summary');
  assert.equal(await page.locator('.answers details[open]').count(),1);
  await page.click('.footer-bar a[href="' + guide + '"]');
  await page.waitForURL(home + guide);
  assert.equal(await page.evaluate(() => document.documentElement.scrollWidth),390);
  await page.click('a[href="../#demo"]');
  await page.waitForURL(home + '#demo');
  await jump.waitFor({state:'visible'});
  await page.click('#exit');
  assert.equal(await page.locator('.intro').isVisible(),true);
  await page.click('.menu');
  await page.click('.language');
  await page.waitForURL(pt ? base : base + 'pt-br/');
  assert.equal(await page.locator('html').getAttribute('lang'),pt ? 'en' : 'pt-BR');
  assert.deepEqual(errors, []);
  await page.close();
  console.log('Passed 13 widths, jump, miss, replay, art, keyboard, menu, gallery, prompt, clipboard fallback, download, FAQ, guide and language switch at',home);
}

async function main() {
  const server = http.createServer(serve);
  const browser = await chromium.launch({channel:process.env.TATO_BROWSER || 'chrome'});
  try {
    let base = 'https://gustavof1.github.io/tato-engine/';
    if (!process.argv.includes('--live')) {
      await new Promise(resolve=>server.listen(0,'127.0.0.1',resolve));
      base = 'http://127.0.0.1:' + server.address().port + '/tato-engine/';
    }
    await check(browser, base);
    await check(browser, base, true);
  } finally {
    await browser.close();
    server.close();
  }
}
main().catch(error=>{console.error(error);process.exitCode=1;});
