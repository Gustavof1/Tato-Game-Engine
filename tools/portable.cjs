// Run trusted game checks against the same Wasm as the offline playtest.
// Node only supplies files named by the Python packager. No host filesystem
// is mounted, and each command starts with fresh in-memory game state.
"use strict";
const fs = require("node:fs");
const path = require("node:path");

async function inspect() {
  const [folder, option, ...args] = process.argv.slice(2);
  const createTato = require(path.join(folder, "portable.js"));
  const engine = await createTato({
    noInitialRun: true,
    wasmBinary: fs.readFileSync(path.join(folder, "portable.wasm"))
  });
  const names = JSON.parse(fs.readFileSync(path.join(folder, "inputs.json"), "utf8"));
  for (const name of names) {
    engine.FS.mkdirTree("/" + path.posix.dirname(name));
    engine.FS.writeFile("/" + name, fs.readFileSync(name));
  }
  process.exitCode = engine.callMain([option, ...args]);
}

inspect().catch(error => {
  console.error(error.message);
  process.exitCode = 1;
});
