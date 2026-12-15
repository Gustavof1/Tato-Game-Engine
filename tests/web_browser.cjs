// Run a package locally in Chromium. The test installs an isolated Lua probe
// in browser memory only. No source, build output or real game save is changed.
const assert = require("node:assert/strict");
const fs = require("node:fs");
const http = require("node:http");
const path = require("node:path");
const { pathToFileURL } = require("node:url");
const { chromium, firefox, webkit } = require("playwright");
const channel = process.argv[3];
const engine = channel === "firefox" ? firefox : channel === "webkit" ? webkit : chromium;

const root = path.resolve(process.argv[2] || "build-web/site");
const offline = path.extname(root).toLowerCase() === ".html";
const types = {".wasm":"application/wasm", ".html":"text/html", ".js":"text/javascript", ".css":"text/css"};
function serve(req, res) {
  const url = new URL(req.url, "http://localhost");
  // Use a path prefix like a hosted project directory.
  const file = path.resolve(root, url.pathname.slice("/project/".length) || "index.html");
  if (!url.pathname.startsWith("/project/") || !file.startsWith(root + path.sep) ||
      !fs.existsSync(file) || !fs.statSync(file).isFile()) return res.writeHead(404).end();
  res.writeHead(200, {"Content-Type":types[path.extname(file)] || "application/octet-stream"});
  fs.createReadStream(file).pipe(res);
}

async function check(browser, base, phone) {
  const page = await browser.newPage({
    viewport: phone ? {width:844,height:390} : {width:1280,height:720},
    hasTouch: phone, isMobile: phone && engine !== firefox
  });
  page.setDefaultTimeout(30000);
  const failures = [];
  if (offline) {
    // WebKit's offline mode also blocks the local file navigation.
    // Intercept and fail every network attempt while allowing file URLs.
    await page.route(/^https?:/, route => {
      failures.push("Unexpected network request " + route.request().url());
      return route.abort();
    });
  }
  page.on("pageerror", error => failures.push(error.message));
  page.on("response", response => {
    if (response.status() >= 400) failures.push(response.url());
  });
  page.on("console", message => {
    if (message.type() === "error" && !message.text().startsWith("INFO:")) failures.push(message.text());
  });
  const ready = async () => {
    await page.locator("#start:enabled").waitFor();
    assert.equal(await page.locator("#start").textContent(), "Start game", failures.join("\n"));
    assert.equal(await page.locator("#start").evaluate(button => typeof button.onclick),
                 "function", "Start became available before the game was ready");
  };
  // Desktop Firefox and WebKit may report zero hardware touch points even
  // when the automation API can issue touch events. Request the same pads.
  await page.goto(base + (phone && engine !== chromium ? "?touch=1" : ""));
  await ready();
  // Read the game's own configuration. Some kits only have Reset, and a
  // blank project has no touch UI. Button labels may be translated.
  const bindings = JSON.parse(await page.locator("#controls").textContent());
  assert.equal(Boolean(bindings.preview), offline);
  if (offline) {
    assert.equal(await page.locator('#save-note a[download="Credits.txt"]').count(), 1);
    assert.equal(await page.evaluate(() => ["/tests", "/design", "/.git"].some(
      name => Module.FS.analyzePath(name).exists)), false);
  }
  const padName = bindings.move ? "move" : bindings.look ? "look" : null;
  const buttons = bindings.buttons;
  const pads = phone && Boolean(padName || buttons.length);
  const dual = phone && padName && buttons.length > 0 && engine === chromium;
  const rightKey = phone && padName ? bindings[padName][1] : "D";
  const actionKey = dual ? buttons[0].key : "Space";
  const tapKey = phone && buttons.length ? buttons.at(-1).key : "R";
  const probe = `
local previous = ""
function start()
    assert(tato.touch_controls() == ${pads})
    assert(tato.save("browser", "persistent"))
end
function update()
    local right = tato.down(${JSON.stringify(rightKey)})
    local sample = right and "right" or "idle"
    if right and tato.down(${JSON.stringify(actionKey)}) then sample = "right+action" end
    if not right and tato.pressed(${JSON.stringify(tapKey)}) then sample = "tap" end
    if sample ~= previous then
        local file = assert(io.open("/probe", "a"))
        file:write(sample, "\\n")
        file:close()
        previous = sample
    end
end`;
  await page.evaluate(script => {
    // Preserve the package's real scene, graphics, audio, physics and host.
    const fs = Module.FS;
    // Observe the SDK's automatic write. Forcing syncfs from the test
    // would hide a missing or broken autoPersist setting in the host.
    if (Module.IDBFS) Module.IDBFS.onAutoPersistStateChanged = active => {
      if (!active) window.probeStored = true;
    };
    const scene = JSON.parse(fs.readFile("/assets/scene.json", {encoding:"utf8"}));
    scene.script = "assets/scripts/probe.lua";
    fs.writeFile("/assets/scene.json", JSON.stringify(scene));
    fs.writeFile("/assets/scripts/probe.lua", script);
  }, probe);
  const sample = async expected => {
    await page.waitForFunction(value => {
      const fs = Module.FS;
      return fs.analyzePath("/probe").exists &&
        fs.readFile("/probe", {encoding:"utf8"}).trim().endsWith(value);
    }, expected);
  };
  if (phone) await page.tap("#start");
  else await page.click("#start");
  await sample("idle");
  assert.equal(await page.locator("#cover").isHidden(), true);
  assert.equal(await page.locator("#touch").isVisible(), pads);
  assert.deepEqual(await page.evaluate(() => {
    const gl = Module.canvas.getContext("webgl2");
    return [gl.drawingBufferWidth, gl.drawingBufferHeight, gl.getError()];
  }), [1280, 720, 0]);

  if (phone && padName) {
    const pad = await page.locator("#" + padName).boundingBox();
    const right = {x:pad.x + .85 * pad.width, y:pad.y + .5 * pad.height, id:1};
    if (dual) {
      const button = await page.locator("#buttons button").first().boundingBox();
      const action = {x:button.x + .5 * button.width, y:button.y + .5 * button.height, id:2};
      const session = await page.context().newCDPSession(page);
      const touch = (type, touchPoints) => session.send("Input.dispatchTouchEvent", {type, touchPoints});
      await touch("touchStart", [right]);
      await sample("right");
      await touch("touchStart", [right, action]);
      await sample("right+action");
      await touch("touchCancel", []);
    } else {
      // Only Chromium exposes multi-pointer dispatch through CDP. Other
      // engines exercise the same host using a pad and a physical key.
      await page.mouse.move(right.x, right.y);
      await page.mouse.down();
      await sample("right");
      await page.keyboard.down("Space");
      await sample("right+action");
      await page.keyboard.up("Space");
      await page.mouse.up();
    }
    await sample("idle");
    await page.setViewportSize({width:390,height:844});
    const screen = await page.locator("#canvas").boundingBox();
    const controls = await page.locator("#" + padName).boundingBox();
    assert.ok(controls.y >= screen.y + screen.height && controls.y + controls.height <= 844);
  } else {
    await page.keyboard.down("d");
    await sample("right");
    await page.keyboard.down("Space");
    await sample("right+action");
    await page.keyboard.up("Space");
    await page.keyboard.up("d");
    await sample("idle");
  }
  if (phone && buttons.length) await page.locator("#buttons button").last().tap();
  else await page.keyboard.press("r");
  await page.waitForFunction(() => Module.FS.readFile("/probe", {encoding:"utf8"}).includes("tap"));
  if (!offline) await page.waitForFunction(() => window.probeStored);
  assert.ok(await page.evaluate(() => Module.FS.analyzePath("/saves/slot-browser.dat").exists));
  await page.reload();
  await ready();
  if (offline) {
    assert.equal(await page.evaluate(() => Module.FS.analyzePath("/saves/slot-browser.dat").exists), false);
  } else {
    const saved = await page.evaluate(() => Module.FS.readFile("/saves/slot-browser.dat", {encoding:"utf8"}));
    assert.ok(saved.endsWith("persistent"), saved);
  }
  await page.click("#start");
  await page.waitForFunction(() => document.title.length && Module.canvas.getContext("webgl2"));
  await page.waitForTimeout(600);
  assert.equal(await page.locator("#cover").isHidden(), true, await page.locator("#status").textContent());
  assert.deepEqual(failures, []);
  await page.close();
  const mode = dual ? "two-finger input, cancellation, portrait" :
    phone && padName ? "pad and portrait" : "keyboard and key edges";
  console.log("OK", channel || "chromium", mode, "• WebGL 2 • reload •",
              offline ? "offline, session saves" : "saved slot");
}

(async () => {
  const server = offline ? null : http.createServer(serve);
  if (server) await new Promise(resolve => server.listen(0, "127.0.0.1", resolve));
  let browser;
  try {
    browser = await engine.launch(engine === chromium
      ? {channel, args:["--enable-unsafe-swiftshader"]} : {});
    const base = offline ? pathToFileURL(root).href : "http://127.0.0.1:" + server.address().port + "/project/";
    await check(browser, base, false);
    await check(browser, base, true);
  } finally {
    await browser?.close();
    server?.close();
  }
})().catch(error => { console.error(error); process.exitCode = 1; });
