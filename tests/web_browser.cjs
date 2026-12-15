// Run a package locally in Chromium. The test installs an isolated Lua probe
// in browser memory only. No source, build output or real game save is changed.
const assert = require("node:assert/strict");
const fs = require("node:fs");
const http = require("node:http");
const path = require("node:path");
const { chromium } = require("playwright");

const root = path.resolve(process.argv[2] || "build-web/site");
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
    hasTouch: phone, isMobile: phone
  });
  page.setDefaultTimeout(18000);
  const failures = [];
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
  };
  await page.goto(base);
  await ready();
  const probe = `
local previous = ""
local tick = 0
function start()
    assert(tato.touch_controls() == ${phone})
    assert(tato.save("browser", "persistent"))
end
function update()
    tick = tick + 1
    local sample = (tato.down("D") and "right" or "idle") .. (tato.down("Space") and "+jump" or "")
    if tato.pressed("R") then sample = "restart" end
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
    Module.IDBFS.onAutoPersistStateChanged = active => {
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
  assert.equal(await page.locator("#touch").isVisible(), phone);
  assert.deepEqual(await page.evaluate(() => {
    const gl = Module.canvas.getContext("webgl2");
    return [gl.drawingBufferWidth, gl.drawingBufferHeight, gl.getError()];
  }), [1280, 720, 0]);

  if (phone) {
    const session = await page.context().newCDPSession(page);
    const pad = await page.locator("#move").boundingBox();
    const jump = await page.getByRole("button", {name:"Jump"}).boundingBox();
    const right = {x:pad.x + .85 * pad.width, y:pad.y + .5 * pad.height, id:1};
    const action = {x:jump.x + .5 * jump.width, y:jump.y + .5 * jump.height, id:2};
    const touch = (type, touchPoints) => session.send("Input.dispatchTouchEvent", {type, touchPoints});
    await touch("touchStart", [right]);
    await sample("right");
    await touch("touchStart", [right, action]);
    await sample("right+jump");
    await touch("touchCancel", []);
    await sample("idle");
    await page.setViewportSize({width:390,height:844});
    const screen = await page.locator("#canvas").boundingBox();
    const controls = await page.locator("#move").boundingBox();
    assert.ok(controls.y >= screen.y + screen.height && controls.y + controls.height <= 844);
    await page.getByRole("button", {name:"Reset"}).tap();
  } else {
    await page.keyboard.down("d");
    await sample("right");
    await page.keyboard.down("Space");
    await sample("right+jump");
    await page.keyboard.up("Space");
    await page.keyboard.up("d");
    await sample("idle");
    await page.keyboard.press("r");
  }
  await page.waitForFunction(() => Module.FS.readFile("/probe", {encoding:"utf8"}).includes("restart"));
  await page.waitForFunction(() => window.probeStored);
  await page.reload();
  await ready();
  const saved = await page.evaluate(() => Module.FS.readFile("/saves/slot-browser.dat", {encoding:"utf8"}));
  assert.ok(saved.endsWith("persistent"), saved);
  await page.click("#start");
  await page.waitForFunction(() => document.title.length && Module.canvas.getContext("webgl2"));
  await page.waitForTimeout(600);
  assert.equal(await page.locator("#cover").isHidden(), true, await page.locator("#status").textContent());
  assert.deepEqual(failures, []);
  await page.close();
  console.log("OK", phone ? "two-finger input, cancellation, portrait" : "keyboard and key edges",
              "• WebGL 2 • reload • saved slot");
}

(async () => {
  const server = http.createServer(serve);
  await new Promise(resolve => server.listen(0, "127.0.0.1", resolve));
  let browser;
  try {
    browser = await chromium.launch({channel:process.argv[3] || undefined, args:["--enable-unsafe-swiftshader"]});
    const base = "http://127.0.0.1:" + server.address().port + "/project/";
    await check(browser, base, false);
    await check(browser, base, true);
  } finally {
    await browser?.close();
    server.close();
  }
})().catch(error => { console.error(error); process.exitCode = 1; });
