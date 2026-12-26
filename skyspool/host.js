// Keep SDL input and the WebGL context in this frame. The accessible
// controls and prompts live on the parent page, in the reader's language.
'use strict';
(async () => {
  // Both cartridges share one cached engine. Select from known games only.
  const game = new URLSearchParams(location.search).get('game') === 'sunwake' ? 'Sunwake' : 'Skyspool';
  const prefix = game.toUpperCase() + ' ';
  const report = detail => parent.postMessage({arcade:detail}, location.origin);
  const failed = reason => {
    console.error(game, reason);
    report({phase:'error'});
  };
  const read = async file => {
    const response = await fetch('../' + game.toLowerCase() + '/' + file + '?v=3');
    if (!response.ok) throw new Error(file + ' ' + response.status);
    return response;
  };
  try {
    const [files, zip] = await Promise.all([
      read('files.json').then(r => r.json()), read(game + '.zip').then(r => r.arrayBuffer())
    ]);
    const engine = await createTato({
      canvas:document.querySelector('canvas'), noInitialRun:true,
      gameEnded:failed, onAbort:failed,
      print(line) {
        if (line.startsWith(prefix)) report(JSON.parse(line.slice(prefix.length)));
      },
      printErr(line) {
        if (!line.startsWith('INFO:')) console.warn(line);
      },
      preRun:[module => {
        for (const [name, start, size] of files) {
          module.FS.mkdirTree('/' + name.slice(0, name.lastIndexOf('/')));
          module.FS.writeFile('/' + name, new Uint8Array(zip, start, size));
        }
      }]
    });
    let paused = false;
    window.addEventListener('message', event => {
      if (event.origin !== location.origin || event.source !== parent) return;
      const cmd = event.data;
      if (cmd === 'pause' || cmd === 'resume') {
        if (paused !== (cmd === 'pause')) {
          paused = !paused;
          if (paused) engine.pauseMainLoop();
          else engine.resumeMainLoop();
        }
      } else if (['A+','A-','D+','D-'].includes(cmd)) {
        engine.ccall('tato_key','number',['string','number'],[cmd[0], Number(cmd[1] === '+')]);
      } else if (['Space','1','2','3','R'].includes(cmd)) {
        // Tato preserves a press even when both edges fall between ticks.
        for (const down of [1,0]) engine.ccall('tato_key','number',['string','number'],[cmd,down]);
      }
    });
    engine.callMain([]);
  } catch (error) { failed(error); }
})();
