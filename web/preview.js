// The playtest is one self-contained HTML file, even on file://. Use the
// SDK's instantiateWasm hook so the same compiled engine can run offline.
(() => {
  "use strict";
  const element = document.getElementById("tato-bundle");
  const bundle = JSON.parse(element.textContent);
  element.remove();

  function bytes(base64) {
    if (Uint8Array.fromBase64) return Uint8Array.fromBase64(base64);
    const raw = atob(base64), data = new Uint8Array(raw.length);
    for (let i = 0; i < raw.length; ++i) data[i] = raw.charCodeAt(i);
    return data;
  }

  Module.instantiateWasm = (imports, ready) => {
    WebAssembly.instantiate(bytes(bundle.wasm), imports)
      .then(({ instance, module }) => ready(instance, module))
      .catch(error => Module.gameEnded(String(error)));
    bundle.wasm = null;
    return {};
  };
  Module.preRun.push(() => {
    for (const [name, data] of bundle.files) {
      Module.FS.mkdirTree("/" + name.slice(0, name.lastIndexOf("/")));
      Module.FS.writeFile("/" + name, bytes(data));
    }
    bundle.files = [];
  });
})();
