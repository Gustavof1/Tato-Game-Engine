// Web exports use a binary data file. Install it before the game can start,
// independently of the save restore. No base64 copy is needed on a phone.
(() => {
  "use strict";
  const files = /*@@FILES@@*/[];
  // Both exporters publish game.wasm, regardless of the build target name.
  Module.locateFile = (name, prefix) => prefix + (name === "portable.wasm" ? "game.wasm" : name);
  const key = "tato-content";
  Module.preRun.push(() => {
    Module.addRunDependency(key);
    fetch("content.data")
      .then(response => {
        if (!response.ok) throw new Error("Could not download content.data (" + response.status + ").");
        return response.arrayBuffer();
      })
      .then(buffer => {
        let offset = 0;
        for (const [name, size] of files) {
          Module.FS.mkdirTree("/" + name.slice(0, name.lastIndexOf("/")));
          Module.FS.writeFile("/" + name, new Uint8Array(buffer, offset, size));
          offset += size;
        }
        if (offset !== buffer.byteLength) throw new Error("Game data size mismatch. Reload to try again.");
      })
      .catch(error => Module.gameEnded("Game data failed to load. " + error.message))
      .finally(() => Module.removeRunDependency(key));
  });
})();
