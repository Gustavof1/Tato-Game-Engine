// Optional browser regression check. See docs/DESIGN.md for setup.
const assert = require('node:assert/strict');
const { chromium } = require('playwright');
const { pathToFileURL } = require('node:url');
const path = require('node:path');
const fs = require('node:fs');
const { execFileSync } = require('node:child_process');

async function run() {
  const input = path.resolve(process.argv[2] || 'out/Tato-Design.html');
  const out = path.resolve('out');
  fs.mkdirSync(out, {recursive:true});
  const folder = fs.mkdtempSync(path.join(out, 'browser-review-'));
  const browser = await chromium.launch({ channel: process.env.TATO_BROWSER || 'chrome' });
  const errors = [];
  const urls = [];
  const open = async (file, blockStorage) => {
    const page = await browser.newPage({ acceptDownloads: true });
    page.setDefaultTimeout(5000);
    page.on('request', request => { if (/^https?:/.test(request.url())) urls.push(request.url()); });
    page.on('pageerror', error => errors.push(error.message));
    if (blockStorage) await page.addInitScript(() => {
      Object.defineProperty(window, 'localStorage', {get() { throw new Error('No storage'); }});
      Object.defineProperty(navigator, 'clipboard', {value: undefined});
    });
    await page.goto(pathToFileURL(file).href);
    return page;
  };
  try {
    // Use a four-core-topic plan, such as the included example.
    const note = 'I prefer a calm start. </script><img src=x onerror="window.unwanted=1"> & "yes" 🌕\nOlá!';
    const page = await open(input, false);
    const { plan } = JSON.parse(await page.locator('#tato-packet').textContent());
    const click = selector => page.locator(selector).first().click();
    const save = async (trigger, name) => {
      const event = page.waitForEvent('download');
      await trigger();
      await (await event).saveAs(path.join(folder, name));
    };
    await click('[data-do="decide"][data-key="agree"]');
    await page.fill('#note', note);
    await page.reload();
    assert.equal(await page.inputValue('#note'), note);
    await click('#share');
    assert.equal(await page.isDisabled('[data-key="prototype"]'), true);
    assert.equal(await page.locator('.pending button').count(), plan.topics.filter(t => t.core).length - 1);
    for (const id of ['controls','loop','playtest']) {
      await click('.nav-item[data-key="'+id+'"]');
      await click('.choice.agree');
    }
    assert.equal(await page.locator('.steps .primary').getAttribute('data-do'), 'review');
    await click('[data-do="next"]');
    assert.equal(await page.locator('.pitch.strip').count(), 1);
    await click('.choice.discuss');
    await click('[data-do="clear"]');
    await click('.nav-item[data-key="art"]');
    assert.ok(await page.locator('.palette li').count() >= 2);
    assert.ok(await page.locator('.references p').count() >= 1);
    await click('.choice.alternative');
    const alternative = await page.innerText('.point.branch p');
    await click('.nav-item[data-key="world"]');
    await click('.choice.defer');
    await click('.nav-item[data-key="motion"]');
    await click('.choice.disagree');
    await page.fill('#note', 'No camera shake.');
    await click('#share');
    assert.equal(await page.innerText('.row[data-key="art"] p'), alternative);
    await click('[data-do="filter"][data-key="notes"]');
    assert.equal(await page.locator('.row').count(), 2);
    await click('[data-do="filter"][data-key="all"]');
    await page.fill('#message', 'Try it in blocks first.');
    assert.equal(await page.isDisabled('[data-key="prototype"]'), true);
    await click('[data-do="build"][data-key="graphics"]');
    await click('[data-do="style"][data-key="generate"]');
    assert.equal(await page.isDisabled('[data-key="prototype"]'), true);
    await click('[data-do="style"][data-key="description"]');
    await click('[data-key="prototype"]');
    await click('[data-do="build"][data-key="blocks"]');
    assert.equal(await page.getAttribute('[data-key="prototype"]','aria-pressed'), 'false');
    await click('[data-key="prototype"]');
    assert.equal(await page.getAttribute('[data-key="prototype"]','aria-pressed'), 'true');
    await save(() => page.keyboard.press('Control+s'), 'review.html');
    await save(() => click('[data-do="export"]'), 'review.json');
    const json = JSON.parse(fs.readFileSync(path.join(folder, 'review.json'), 'utf8'));
    assert.equal(json.answers.vision.note, note);
    assert.equal(json.answers.art.decision, 'alternative');
    assert.equal(json.next, 'prototype');
    assert.equal(json.firstBuild, 'blocks');
    assert.equal(json.style, 'description');
    const copy = await open(path.join(folder,'review.html'), true);
    assert.equal(await copy.inputValue('#note'), note);
    assert.equal(await copy.evaluate(() => window.unwanted), undefined);
    await copy.click('#share');
    await copy.click('[data-do="copy"]');
    assert.deepEqual(JSON.parse(await copy.inputValue('#copy')), json);
    await copy.keyboard.press('Escape');
    const widths = [320,390,575,576,760,761,768,1000,1024,1280,1440];
    for (const width of widths) {
      await copy.setViewportSize({width,height:820});
      const scrollWidth = await copy.evaluate(() => document.documentElement.scrollWidth);
      assert.equal(scrollWidth, width, 'Overflow in summary at ' + width);
      if (width <= 1000) await copy.click('#menu');
      await copy.click('.nav-item[data-key="controls"]');
      assert.equal(await copy.evaluate(() => document.documentElement.scrollWidth), width,
        'Overflow in topic at ' + width);
      await copy.click('.choice.discuss');
      await copy.click('#share');
      assert.equal(await copy.isDisabled('[data-key="prototype"]'), true);
      assert.equal(await copy.getAttribute('[data-key="prototype"]','aria-pressed'), 'false');
    }
    // Run both sides of a real handoff. Compare the browser's downloaded
    // page to its JSON, then send back just one revised topic.
    const studio = path.resolve(__dirname, '../.agents/skills/tato-game-engine/scripts/tato_design.py');
    const cli = (...args) => execFileSync(process.env.PYTHON || 'python', [studio, ...args],
      { cwd:folder, encoding:'utf8', stdio:['ignore','pipe','pipe'] });
    fs.mkdirSync(path.join(folder, 'design'));
    const writePlan = () => fs.writeFileSync(path.join(folder,'design/plan.json'), JSON.stringify(plan));
    writePlan();
    const result = JSON.parse(cli('import', 'review.html'));
    assert.deepEqual(result.answers, json.answers);
    assert.equal(result.next, 'prototype');
    assert.equal(result.firstBuild, 'blocks');
    assert.equal(result.style, 'description');
    const fresh = path.join(folder, 'new-assistant');
    fs.mkdirSync(fresh);
    const resumed = execFileSync(process.env.PYTHON || 'python', [studio, 'resume', '../review.html'],
      { cwd:fresh, encoding:'utf8', stdio:['ignore','pipe','pipe'] });
    assert.deepEqual(JSON.parse(resumed), result);
    assert.deepEqual(JSON.parse(fs.readFileSync(path.join(fresh,'design/plan.json'),'utf8')), plan);
    const controls = plan.topics.find(t => t.id === 'controls');
    const oldProposal = controls.proposal;
    controls.proposal = 'Test a single tap to move. 🌕';
    controls.reply = 'Revised for touch controls.';
    writePlan();
    cli('build');
    const revised = await open(path.join(folder,'design/Game-Design.html'), true);
    assert.equal(await revised.innerText('.recommendation'), controls.proposal);
    await revised.click('.iteration summary');
    assert.ok((await revised.innerText('.iteration details')).includes(oldProposal));
    await revised.click('#share');
    await revised.click('[data-do="filter"][data-key="updated"]');
    assert.equal(await revised.locator('.row').count(), 1);
    assert.equal(await revised.isDisabled('[data-key="prototype"]'), true);
    const current = JSON.parse(cli('status'));
    assert.equal(current.next, 'undecided');
    assert.deepEqual(current.needsAgreement, ['controls']);
    assert.equal(current.answers.vision.note, note);
    assert.deepEqual(errors, []);
    assert.deepEqual(urls, []);
    plan.title = 'Constellation Station';
    plan.coverLine = 'A short idea with a picture.';
    writePlan();
    cli('build');
    const cover = await open(path.join(folder,'design/Game-Design.html'), true);
    await cover.click('.nav-item[data-key="vision"]');
    await cover.click('[data-do="pitch"]');
    assert.equal(await cover.locator('.full-pitch').textContent(), plan.idea);
    await cover.keyboard.press('Escape');
    for (const width of widths) {
      await cover.setViewportSize({width,height:820});
      const overlap = await cover.evaluate(() => {
        const art = document.querySelector('.sky').getBoundingClientRect();
        return Array.from(document.querySelectorAll('.story h1,.story p,.story .overline')).some(item => {
          const box = item.getBoundingClientRect();
          return box.right > art.left + 1 && box.top < art.bottom - 1 && box.bottom > art.top + 1;
        });
      });
      assert.equal(overlap, false, 'Artwork overlaps the idea at ' + width);
    }
    assert.deepEqual(errors, []);
    assert.deepEqual(urls, []);
    // Even an offline review sent to a new agent must keep the chosen picture.
    const png = 'iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAQAAAC1HAwCAAAAC0lEQVR42mNk+A8AAQUBAScY42YAAAAASUVORK5CYII=';
    fs.writeFileSync(path.join(folder,'ink.png'), Buffer.from(png,'base64'));
    cli('style', 'ink', 'ink.png', '--label','Ink', '--description','Dark outlines');
    cli('build');
    const illustrated = await open(path.join(folder,'design/Game-Design.html'),true);
    await illustrated.click('.nav-item[data-key="controls"]');
    await illustrated.click('.choice.agree');
    await illustrated.click('.nav-item[data-key="vision"]');
    await illustrated.setViewportSize({width:320,height:780});
    await illustrated.click('.look-link');
    await illustrated.click('[data-do="enlarge"]');
    assert.equal(await illustrated.locator('#help img').evaluate(img=>img.naturalWidth),1);
    await illustrated.keyboard.press('Escape');
    await illustrated.click('[data-do="build"][data-key="graphics"]');
    const choice = illustrated.locator('[data-do="style"][data-key="ink"]');
    await choice.click();
    await choice.click();
    assert.ok(await illustrated.isDisabled('[data-key="prototype"]'));
    await choice.click();
    assert.equal(await illustrated.evaluate(()=>document.activeElement.dataset.key), 'ink');
    assert.ok(await illustrated.evaluate(()=>document.documentElement.scrollWidth <= innerWidth));
    await illustrated.click('[data-key="prototype"]');
    const download = illustrated.waitForEvent('download');
    await illustrated.keyboard.press('Control+s');
    await (await download).saveAs(path.join(folder,'art.html'));
    const picked = JSON.parse(cli('import','art.html'));
    assert.equal(picked.firstBuild,'graphics');
    assert.equal(picked.style,'ink');
    assert.equal(picked.next,'prototype');
    assert.deepEqual(errors, []);
    assert.deepEqual(urls, []);
    console.log('Verified drafts, HTML, JSON, clipboard fallback, image handoff, revisions and', widths.length, 'viewport widths.');
    console.log('Returned feedback fixtures in',folder);
  } finally {
    await browser.close();
  }
}
run().catch(error => { console.error(error); process.exitCode = 1; });
