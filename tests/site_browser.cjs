// Optional checks for the static site. See docs/WEBSITE.md.
const assert = require('node:assert/strict');
const fs = require('node:fs');
const http = require('node:http');
const path = require('node:path');
const { chromium, firefox, webkit } = require('playwright');

const root = path.resolve(__dirname, '../website');
const types = { '.html':'text/html', '.xml':'application/xml', '.css':'text/css', '.js':'text/javascript', '.mp4':'video/mp4',
  '.json':'application/json', '.wasm':'application/wasm', '.zip':'application/zip',
  '.woff2':'font/woff2', '.svg':'image/svg+xml', '.webp':'image/webp', '.png':'image/png' };

// Serve at the same project prefix as Pages so broken relative paths fail locally.
function serve(request, response) {
  const url = new URL(request.url, 'http://localhost');
  const name = url.pathname.replace(/^\/Tato-Game-Engine\//, '') + (url.pathname.endsWith('/') ? 'index.html' : '');
  const file = path.resolve(root, name);
  if (!file.startsWith(root + path.sep) || !fs.existsSync(file) || !fs.statSync(file).isFile()) {
    response.writeHead(404).end();
    return;
  }
  const headers = {'Content-Type':types[path.extname(name)] || 'text/plain'};
  // Chrome disables seeking on streamed MP4s without byte ranges.
  // Serve the same partial responses as the static deployment.
  if (name.endsWith('.mp4')) {
    const size = fs.statSync(file).size;
    headers['Accept-Ranges'] = 'bytes';
    headers['Content-Length'] = size;
    const range = /^bytes=(\d+)-(\d*)$/.exec(request.headers.range || '');
    if (range) {
      const start = Number(range[1]);
      const end = Math.min(size - 1, range[2] ? Number(range[2]) : size - 1);
      if (start > end) return response.writeHead(416, {'Content-Range':'bytes */'+size}).end();
      headers['Content-Range'] = `bytes ${start}-${end}/${size}`;
      headers['Content-Length'] = end - start + 1;
      response.writeHead(206, headers);
      fs.createReadStream(file, {start,end}).pipe(response);
      return;
    }
  }
  response.writeHead(200, headers);
  fs.createReadStream(file).pipe(response);
}

async function check(browser, base, pt=false) {
  const home = pt ? base + 'pt-br/' : base;
  const guide = pt ? 'guia/' : 'guide/';
  const errors = [];
  const page = await browser.newPage({acceptDownloads:true,reducedMotion:'reduce'});
  page.setDefaultTimeout(15000);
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
  assert.equal(await page.locator('#play').count(), 1);
  assert.equal(await page.locator('#cut iframe').count(), 0);
  const cards = page.locator('.scene-card');
  assert.equal(await page.locator('#toolkit details').count(), 6);
  for (const [game,keys] of [['sunwake',['low','blocks','pro']],['skyspool',['sunset','blocks','moon']]]) {
    await page.click('#'+game);
    for (const key of keys) {
      await page.locator('[data-cut="'+key+'"]').click();
      assert.equal(await page.locator('#cut video:visible').getAttribute('data-look'), key);
      assert.equal(await page.locator('#cut video:visible').count(), 1);
    }
  }
  // Reduced motion starts on a still. After manual play, switching looks
  // should show the same instant, even while the comparison is paused.
  const film = page.locator('#cut video:visible');
  assert.equal(await film.evaluate(v=>v.paused), true);
  if (await film.evaluate(v=>v.canPlayType('video/mp4; codecs="avc1.42E01E"'))) {
    await page.click('#motion');
    const frame = () => page.waitForFunction(() => {
      const v = document.querySelector('#cut video:not([hidden])');
      return v.readyState >= 2 && !v.seeking && v.currentTime > 0.1;
    });
    await frame();
    await page.click('#motion');
    const time = await film.evaluate(v=>v.currentTime);
    await page.click('[data-cut="sunset"]');
    await frame();
    assert.ok(await film.evaluate((v,t)=>v.paused && Math.abs(v.currentTime-t)<0.05,time));
  }
  assert.equal(await cards.count(), 6);
  const widths = [320,360,390,480,580,581,650,768,820,821,910,1024,1041,1200,1280,1440,1600,1920,2560];
  for (const width of widths) {
    await page.setViewportSize({width,height:850});
    const layout = await page.evaluate(() => {
      const box = selector => document.querySelector(selector).getBoundingClientRect();
      const title = document.createRange();
      title.selectNodeContents(document.querySelector('.intro h1'));
      return {width:document.documentElement.scrollWidth, title:title.getBoundingClientRect().right,
        hero:box('.hero').bottom, art:box('.coast').top, button:box('.intro .actions').bottom,
        text:box('.intro p').right};
    });
    assert.equal(layout.width, width, 'Horizontal overflow at ' + width);
    assert.ok(layout.hero > layout.button);
    assert.ok(width <= 820 ? layout.button <= layout.art : layout.title < width * .545 &&
      layout.text < width * .41, 'Overlapping hero at ' + width + ': ' + JSON.stringify(layout));
  }
  for (let i=0; i<6; i++) {
    const w = i % 2 ? 375 : 1280;
    await page.setViewportSize({width:w,height:740});
    const card = cards.nth(i);
    await card.click();
    assert.equal(await page.locator('#compare').isVisible(), true);
    assert.equal(await page.innerText('#world-title'), await card.locator('strong').innerText());
    for (const [control, image] of [['concept', 'artwork'], ['prototype', 'graybox']]) {
      await page.click('#' + control);
      await page.waitForFunction(id => document.getElementById(id).naturalWidth === 1280, image);
      assert.equal(await page.locator('#' + image).isVisible(), true);
      assert.equal(await page.getAttribute('#' + control, 'aria-pressed'), 'true');
      assert.equal(await page.evaluate(() => document.documentElement.scrollWidth), w);
    }
    await page.keyboard.press('Escape');
    assert.equal(await page.locator('#compare').isVisible(), false);
  }
  await page.setViewportSize({width:390,height:850});
  await page.focus('.menu');
  await page.keyboard.press('Enter');
  assert.equal(await page.evaluate(() => document.activeElement.getAttribute('href')), '#how');
  await page.keyboard.press('Tab');
  assert.equal(await page.evaluate(() => document.activeElement.getAttribute('href')), '#styles');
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
  const full = 'x'.repeat(360);
  await page.fill('#style',full);
  await page.click('[data-kit="chase"]');
  await page.click('#choose');
  assert.equal(await page.inputValue('#style'), full);
  assert.equal(await page.locator('#style + [role=status]').isVisible(), true);
  await page.click('#maker [type=submit]');
  assert.ok((await page.inputValue('#output')).includes(full));
  await page.fill('#style','Paper collage');
  await page.click('[data-kit="isometric"]');
  await page.click('#choose');
  assert.equal(await page.inputValue('#pitch'), note);
  assert.match(await page.inputValue('#style'), /Paper collage.*poly/i);
  await page.click('#maker [type=submit]');
  const prompt = await page.inputValue('#output');
  assert.ok(prompt.includes(pt ? 'sem arte final' : 'without finished art'));
  assert.ok(prompt.includes(note) && prompt.includes('Paper collage') && prompt.includes('AGENTS.md'));
  assert.ok(prompt.includes('Game-Design.html') && prompt.includes('Play.html'));
  assert.ok(prompt.includes(pt ? 'português do Brasil' : 'Help me design'));
  assert.ok(prompt.includes('Linux') && prompt.includes('Windows') && /mobile|celular/.test(prompt));
  assert.equal(await page.locator('.prompt-card img').count(),0);
  await page.evaluate(() => Object.defineProperty(navigator,'clipboard',{value:undefined}));
  await page.click('#copy');
  // Check the actual selection in the textarea. Window.getSelection()
  // varies between browser engines and can normalize line endings.
  assert.equal(await page.locator('#output').evaluate(field =>
    field.value.slice(field.selectionStart, field.selectionEnd)), prompt);
  const event = page.waitForEvent('download');
  await page.click('#save');
  const download = await event;
  assert.equal(fs.readFileSync(await download.path(),'utf8').replace(/\r\n/g,'\n').trim(),prompt);
  for (const [build, choice, first, example] of [
    ['graphics','generate',pt?'Pule o teste':'Skip the block',pt?'duas ou três':'two or three'],
    ['blocks','provide',pt?'Quero testar':'Start with a block',pt?'Vou enviar':'I will share'],
    ['graphics','description',pt?'Pule o teste':'Skip the block',pt?'minha descrição':'my written']
  ]) {
    await page.selectOption('#visual', build);
    await page.selectOption('#images', choice);
    assert.equal(await page.isVisible('.ready'),false);
    await page.click('#maker [type=submit]');
    const custom = await page.inputValue('#output');
    assert.ok(custom.includes(first) && custom.includes(example));
    if (build === 'graphics') assert(!custom.includes(pt?'Quero testar as regras':'Start with a block'));
  }
  await page.uncheck('input[value="web"]');
  assert.equal(await page.locator('.ready').isVisible(),false);
  await page.click('#maker [type=submit]');
  assert.ok(!/mobile|celular/.test(await page.inputValue('#output')));
  await page.fill('#style','Changed');
  assert.equal(await page.locator('.ready').isVisible(),false);
  await page.fill('#pitch',pt?'Corrida 3D com texturas e sem música':'3D racing with textures and no music');
  const tools = await page.innerText('#pick-list');
  assert.match(tools,/Blender/);
  assert.match(tools,/Material Maker/);
  assert.doesNotMatch(tools,/Audacity/);
  await page.locator('#pick-list button',{hasText:'Blender'}).click();
  await page.selectOption('#images','local');
  await page.selectOption('#model','flux-schnell');
  await page.click('#maker [type=submit]');
  const custom = await page.inputValue('#output');
  assert.match(custom,/FLUX\.1 \[schnell\]/);
  assert.match(custom,/Material Maker/);
  assert.doesNotMatch(custom,/Blender/);
  await page.fill('#pitch',pt?'Labirintos no celular':'Mobile maze');
  assert.match(await page.innerText('#pick-list'),/Maze/);
  assert.match(await page.innerText('#pick-list'),/Tato · UI/);
  assert.equal(await page.evaluate(() => document.documentElement.scrollWidth),390);
  await page.click('.answers summary');
  assert.equal(await page.locator('.answers details[open]').count(),1);
  await page.click('.footer-bar a[href="' + guide + '"]');
  await page.waitForURL(home + guide);
  assert.equal(await page.evaluate(() => document.documentElement.scrollWidth),390);
  await page.click('.footer-bar a[href="../#styles"]');
  await page.waitForURL(home + '#styles');
  await cards.first().waitFor({state:'visible'});
  await page.click('.menu');
  await page.click('.language');
  await page.waitForURL(pt ? base : base + 'pt-br/');
  assert.equal(await page.locator('html').getAttribute('lang'),pt ? 'en' : 'pt-BR');
  assert.deepEqual(errors, []);
  if (process.argv.includes('--social')) {
    // Reuse the real hero assets and typography for the share card.
    await page.setViewportSize({width:1200,height:630});
    await page.goto(home);
    await page.addStyleTag({content:`
      .hero{height:630px;border:0}
      .site-header{padding-top:64px;padding-bottom:0}
      .site-header nav,.header-actions,.intro .actions{display:none}
      .brand{transform:scale(1.25);transform-origin:left}
      .hero-body{padding-top:76px}
      .intro h1{font-size:94px}
      .intro p{font:800 27px/1.15 "DM Sans",sans-serif;white-space:nowrap;margin-top:43px}
    `});
    await page.evaluate(() => {
      document.querySelector('.intro p').textContent = 'Windows  ·  Linux  ·  Web';
      return document.fonts.ready;
    });
    await page.screenshot({path:path.join(root, 'assets/img/' + (pt ? 'social-pt.png' : 'social.png'))});
  }
  await page.close();
  console.log('Passed 19 widths, six starter comparisons, keyboard, menu, platform choices, prompt, clipboard fallback, download, FAQ, guide and language switch at',home);
}

async function main() {
  const server = http.createServer(serve);
  const channel = process.env.TATO_BROWSER || 'chrome';
  const engine = channel === 'firefox' ? firefox : channel === 'webkit' ? webkit : chromium;
  const browser = await engine.launch(engine === chromium ? {channel} : {});
  try {
    let base = 'https://gustavof1.github.io/Tato-Game-Engine/';
    if (!process.argv.includes('--live')) {
      await new Promise(resolve=>server.listen(0,'127.0.0.1',resolve));
      base = 'http://127.0.0.1:' + server.address().port + '/Tato-Game-Engine/';
    }
    await check(browser, base);
    await check(browser, base, true);
  } finally {
    await browser.close();
    server.close();
  }
}
module.exports = {serve};
if (require.main === module) main().catch(error=>{console.error(error);process.exitCode=1;});
