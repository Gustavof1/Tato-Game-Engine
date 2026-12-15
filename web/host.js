// Emscripten reads this object before loading the content and Wasm bundles.
// Launch on a real gesture so miniaudio can start Web Audio on mobile too.
var Module = (() => {
  "use strict";
  const byId = id => document.getElementById(id);
  const config = JSON.parse(byId("controls").textContent);
  const canvas = byId("canvas"), cover = byId("cover"), start = byId("start");
  const status = byId("status"), touch = byId("touch"), full = byId("full");
  const forced = new URLSearchParams(location.search).get("touch");
  const mobile = forced === "1" || (forced !== "0" && (navigator.maxTouchPoints > 0 ||
    matchMedia("(pointer: coarse)").matches));
  const touchControls = mobile && Boolean(config.move || config.look || config.buttons.length);
  let running = false, ended = false;

  function gameEnded(message) {
    if (ended) return;
    ended = true;
    running = false;
    cover.hidden = false;
    touch.hidden = full.hidden = true;
    status.textContent = message || "Thanks for playing!";
    if (message) console.error(message);
    start.disabled = false;
    start.textContent = "Reload game";
    start.onclick = () => location.reload();
  }

  // Every active pointer owns its own keys. Releasing one finger must
  // not interrupt another action, even if they happen to share a binding.
  const fingers = new Map();
  let activeKeys = new Set();
  function send(key, down) {
    if (!Module.ccall("tato_key", "number", ["string", "number"], [key, +down])) {
      console.warn("Unknown SDL key in web/controls.json", key);
    }
  }
  function updateKeys() {
    if (!running) return;
    const keys = new Set([...fingers.values()].flatMap(entry => entry.keys));
    for (const key of activeKeys) if (!keys.has(key)) send(key, false);
    for (const key of keys) if (!activeKeys.has(key)) send(key, true);
    activeKeys = keys;
  }
  function release(id) {
    const entry = fingers.get(id);
    if (!entry) return;
    fingers.delete(id);
    if (![...fingers.values()].some(other => other.node === entry.node)) {
      entry.node.classList.remove("active");
      if (entry.thumb) entry.thumb.style.transform = "";
    }
    updateKeys();
  }
  function reset() {
    for (const id of [...fingers.keys()]) release(id);
  }
  function bind(node, names, pad = false) {
    if (!names) {
      node.hidden = true;
      return;
    }
    const thumb = node.querySelector("i");
    function sample(event) {
      const entry = fingers.get(event.pointerId);
      if (!entry || entry.node !== node) return;
      if (pad) {
        const r = node.getBoundingClientRect();
        const dx = (event.clientX - r.left) / r.width * 2 - 1;
        const dy = (event.clientY - r.top) / r.height * 2 - 1;
        const scale = 0.29 * r.width / Math.max(1, Math.hypot(dx, dy));
        thumb.style.transform = "translate(" + dx * scale + "px," + dy * scale + "px)";
        const threshold = Math.max(.18, .38 * Math.hypot(dx, dy));
        entry.keys = names.filter((_, i) => [-dx, dx, -dy, dy][i] > threshold);
      }
      updateKeys();
    }
    node.addEventListener("pointerdown", event => {
      event.preventDefault();
      if (!running || (pad && [...fingers.values()].some(entry => entry.node === node))) return;
      canvas.focus({preventScroll: true});
      node.setPointerCapture(event.pointerId);
      node.classList.add("active");
      fingers.set(event.pointerId, {node, thumb, keys: names});
      sample(event);
    });
    if (pad) node.addEventListener("pointermove", sample);
    for (const type of ["pointerup", "pointercancel", "lostpointercapture"]) {
      node.addEventListener(type, event => release(event.pointerId));
    }
  }
  bind(byId("move"), config.move, true);
  bind(byId("look"), config.look, true);
  for (const {label, key} of config.buttons) {
    const node = document.createElement("button");
    node.type = "button";
    node.textContent = label;
    bind(node, [key]);
    byId("buttons").append(node);
  }
  window.addEventListener("blur", reset);
  document.addEventListener("visibilitychange", reset);
  byId("game").addEventListener("contextmenu", event => event.preventDefault());
  canvas.addEventListener("webglcontextlost", () => gameEnded("Graphics context lost. Reload to continue."));
  full.onclick = async () => {
    try {
      if (document.fullscreenElement) await document.exitFullscreen();
      else await byId("game").requestFullscreen();
    } catch {
      // Embedded hosts and some phones can disallow fullscreen.
      full.hidden = true;
    }
    canvas.focus({preventScroll: true});
  };

  // Present a useful recovery action for a missing file on a static host.
  window.addEventListener("error", event => {
    if (event.target instanceof HTMLScriptElement) gameEnded("A required script failed to load.");
    else if (event.message) gameEnded(event.message);
  }, true);
  window.addEventListener("unhandledrejection", event => gameEnded(String(event.reason)));
  if (!config.preview && location.protocol === "file:") gameEnded("Serve this folder over HTTP or HTTPS.");
  else if (!window.WebAssembly || !window.WebGL2RenderingContext) {
    gameEnded("Use a browser with WebAssembly and WebGL 2 enabled.");
  }

  function restore() {
    const fs = Module.FS;
    // A shared playtest must never touch a player's regular saves. This
    // also works in browsers that deny persistent storage on file URLs.
    if (config.preview) {
      fs.mkdir("/saves");
      return;
    }
    // IDBFS names its database after the mount point. Use a separate
    // database for each game even when they share a hosting origin.
    const path = "/tato-" + config.id;
    fs.mkdir(path);
    fs.symlink(path, "/saves");
    Module.addRunDependency("restore-saves");
    function done(error) {
      if (error) {
        byId("save-note").textContent = "Browser storage unavailable. Saves may last only for this session.";
      }
      Module.removeRunDependency("restore-saves");
    }
    try {
      fs.mount(Module.IDBFS, {autoPersist: true}, path);
      fs.syncfs(true, done);
    } catch (error) {
      done(error);
    }
  }

  return {
    canvas,
    touchControls,
    noInitialRun: true,
    preRun: [restore],
    gameEnded,
    onAbort: reason => gameEnded("The game stopped. " + String(reason || "")),
    onRuntimeInitialized() {
      if (ended) return;
      status.textContent = touchControls
        ? "Touch controls ready. Turn sideways for a larger view." : "Ready to play.";
      start.disabled = false;
      start.onclick = () => {
        if (running || ended) return;
        running = true;
        cover.hidden = true;
        touch.hidden = !touchControls;
        byId("game").classList.toggle("touch", !touch.hidden);
        full.hidden = !document.fullscreenEnabled;
        canvas.focus({preventScroll: true});
        Module.callMain([]);
      };
    }
  };
})();
