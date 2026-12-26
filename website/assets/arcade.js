// Skyspool loads only on request. The three captures double as a preview
// on devices that cannot start Tato's WebGL 2 renderer.
'use strict';
(() => {
  const $ = selector => document.querySelector(selector);
  const pt = document.documentElement.lang === 'pt-BR';
  const t = (en, br) => pt ? br : en;
  const panel = $('#cut'), play = $('#play'), motion = $('#motion');
  const action = $('#action'), notice = $('#notice'), score = $('#score');
  const leave = $('#leave'), expand = $('#expand');
  const looks = [...panel.querySelectorAll('[data-cut]')];
  const films = [...panel.querySelectorAll('video')];
  const quiet = matchMedia('(prefers-reduced-motion: reduce)');
  const mode = () => panel.dataset.mode;
  let film = $('video:not([hidden])');
  let automatic = !quiet.matches && !navigator.connection?.saveData;
  let visible = true, frame = null, timeout, state, paused = false;
  const send = message => frame?.contentWindow?.postMessage(message, location.origin);
  function label() {
    const live = mode() === 'game', stopped = live ? paused : film.paused;
    motion.textContent = stopped ? '▶' : 'Ⅱ';
    motion.setAttribute('aria-label', live ?
      (stopped ? t('Resume game','Retomar jogo') : t('Pause game','Pausar jogo')) :
      (stopped ? t('Play clip','Reproduzir vídeo') : t('Pause clip','Pausar vídeo')));
  }
  function reel() {
    if (mode() === 'reel' && automatic && visible && !document.hidden) film.play().catch(label);
    else film.pause();
    label();
  }
  function status(message, button) {
    notice.hidden = !message;
    notice.textContent = message;
    action.hidden = !button;
    action.lastElementChild.textContent = button;
    play.setAttribute('aria-label', button || t('Jump','Pular'));
  }
  function render() {
    label();
    if (mode() !== 'game') return;
    score.textContent = '★ ' + state.streak;
    score.setAttribute('aria-label', t('Streak ','Sequência ') + state.streak);
    panel.dataset.phase = state.phase;
    panel.dataset.safe = String(state.safe);
    panel.dataset.jump = state.airborne ? 'airborne' : 'grounded';
    if (paused) {
      const next = looks.find(button => button.dataset.cut === panel.dataset.skin);
      const pending = state.look !== panel.dataset.skin;
      return status(pending ? t('Next look · ','Próximo visual · ') + next.querySelector('.look-name').textContent :
        t('Paused','Em pausa'),t('Resume','Continuar'));
    }
    if (state.phase === 'ready') return status(t('Jump in the gold zone','Pule na faixa dourada'),t('Run','Correr'));
    if (state.phase === 'running') {
      if (state.airborne) return status('', '');
      return status(state.safe ? t('Jump now!', 'Pule agora!') : t('Wait for gold…', 'Espere o dourado…'), '');
    }
    const result = {
      won:t('Star caught!', 'Pegou a estrela!'), early:t('Too early!', 'Cedo demais!'),
      late:t('Too late!', 'Tarde demais!'), missed:t('Star missed!', 'Escapou!')
    }[state.phase];
    status(result, state.phase === 'won' ? t('Go again','Mais uma') : t('Retry','Tentar de novo'));
  }
  function pause(value) {
    if (mode() !== 'game' || paused === value) return;
    paused = value;
    send(paused ? 'pause' : 'resume');
    if (!paused && panel.dataset.skin !== state.look) sendLook();
    render();
  }
  function inView() {
    const box = panel.getBoundingClientRect();
    return Math.min(innerHeight, box.bottom) - Math.max(0,box.top) > box.height * .12;
  }
  function sync() {
    if (mode() === 'game' && (!visible || document.hidden)) pause(true);
    reel();
  }
  if ('IntersectionObserver' in window) {
    new IntersectionObserver(() => {
      visible = inView();
      sync();
    }, {threshold:[0,0.12,0.5]}).observe(panel);
  }
  document.addEventListener('visibilitychange', sync);
  quiet.addEventListener('change', () => { if (quiet.matches) { automatic=false; reel(); } });
  motion.onclick = () => {
    if (mode() === 'game') {
      pause(!paused);
      play.focus({preventScroll:true});
    } else {
      automatic = film.paused;
      reel();
    }
  };
  for (const clip of films) {
    for (const event of ['pause','play','error']) clip.addEventListener(event, label);
  }
  // The films share one playhead. In the game, change the visible sprite
  // group with a normal Tato input instead of replacing the canvas.
  function select(button) {
    if (panel.dataset.skin === button.dataset.cut) return;
    const key = button.dataset.cut, wasPlaying = film.readyState >= 2;
    const time = film.currentTime;
    panel.dataset.skin = key;
    film.pause();
    film.hidden = true;
    film = $('[data-look="' + key + '"]');
    looks.forEach(item => item.setAttribute('aria-pressed', String(button === item)));
    if (mode() === 'game') {
      if (!paused) send(String(looks.indexOf(button)+1));
      else render();
      play.focus({preventScroll:true});
    } else {
      film.hidden = false;
      if (wasPlaying && mode() === 'reel') {
        if (!film.readyState) { film.preload = 'auto'; film.load(); }
        film.currentTime = time;
      }
      reel();
    }
  }
  looks.forEach(button => { button.onclick = () => select(button); });
  function close(failed = false) {
    clearTimeout(timeout);
    frame?.remove();
    frame = null;
    panel.dataset.mode = 'reel';
    for (const name of ['phase','safe','jump','rendered']) delete panel.dataset[name];
    film.hidden = false;
    motion.hidden = false;
    score.hidden = leave.hidden = true;
    paused = false;
    state = null;
    play.disabled = false;
    status(failed ? t('Could not start. Check WebGL 2 and your connection.', 'Verifique o WebGL 2 e a conexão.') : '',
           failed ? t('Retry','Tentar de novo') : t('Play Skyspool','Jogar Skyspool'));
    reel();
    play.focus({preventScroll:true});
  }
  leave.onclick = () => close();
  function launch() {
    if (mode() !== 'reel') return;
    const bounds = panel.getBoundingClientRect();
    if (bounds.top < 0 || bounds.bottom > innerHeight) panel.scrollIntoView({block:'center',behavior:'instant'});
    panel.dataset.mode = 'loading';
    film.pause();
    motion.hidden = true;
    leave.hidden = false;
    play.disabled = true;
    status(t('Loading Skyspool…','Carregando Skyspool…'), '');
    frame = document.createElement('iframe');
    frame.setAttribute('title','Skyspool · Tato');
    frame.tabIndex = -1;
    frame.src = panel.dataset.player;
    frame.onerror = () => close(true);
    timeout = setTimeout(() => close(true), 40000);
    $('#mount').append(frame);
  }
  window.addEventListener('message', event => {
    if (!frame || event.origin !== location.origin || event.source !== frame.contentWindow) return;
    const update = event.data?.skyspool;
    if (!update) return;
    if (update.phase === 'error') return close(true);
    state = update;
    if (mode() === 'loading') {
      clearTimeout(timeout);
      panel.dataset.mode = 'game';
      film.hidden = true;
      motion.hidden = score.hidden = play.disabled = false;
      visible = inView();
      if (visible) play.focus({preventScroll:true});
      sync();
    }
    // A few rapid number keys can reach the same simulation tick. If
    // Tato processed an earlier one, reapply the player's final choice.
    if (!paused && panel.dataset.skin !== state.look) sendLook();
    panel.dataset.rendered = update.look;
    render();
  });
  function sendLook() {
    send(String(1 + looks.findIndex(button => panel.dataset.skin === button.dataset.cut)));
  }
  $('.launch').addEventListener('click', event => {
    event.preventDefault();
    panel.scrollIntoView({block:'center',behavior:'instant'});
    visible = inView();
    launch();
    if (mode() === 'game') play.focus({preventScroll:true});
  });
  function press() {
    if (mode() === 'reel') launch();
    else if (mode() === 'game') {
      if (paused) pause(false);
      else send('Space');
      play.focus({preventScroll:true});
    }
  }
  play.onclick = press;
  // A delayed synthetic click eats most of the jump window on some
  // touchscreens. Use the first contact during a run. Leave ordinary
  // taps, scrolling and keyboard activation intact everywhere else.
  play.addEventListener('touchstart', event => {
    if (mode() !== 'game' || paused || state.phase !== 'running' || event.touches.length !== 1) return;
    event.preventDefault();
    press();
  }, {passive:false});
  panel.addEventListener('keydown', event => {
    if (event.altKey || event.ctrlKey || event.metaKey) return;
    if (['1','2','3'].includes(event.key)) {
      event.preventDefault();
      if (!event.repeat) select(looks[Number(event.key)-1]);
    } else if (mode() === 'game' && event.code === 'Space' && event.target === play) {
      event.preventDefault();
      if (!event.repeat) press();
    } else if (mode() === 'game' && event.key.toLowerCase() === 'r') {
      if (paused) pause(false);
      send('R');
    } else if (event.key === 'Escape' && !document.fullscreenElement && mode() === 'game') {
      pause(true);
    }
  });
  // Expand the full panel so the style buttons remain available on touch.
  expand.hidden = !document.fullscreenEnabled;
  expand.onclick = async () => {
    try {
      if (document.fullscreenElement) await document.exitFullscreen();
      else await panel.requestFullscreen();
      play.focus({preventScroll:true});
    } catch { expand.hidden = true; }
  };
  document.addEventListener('fullscreenchange', () => expand.setAttribute('aria-label',
    document.fullscreenElement ? t('Exit full screen','Sair da tela cheia') : t('Full screen','Tela cheia')));
  if (!('IntersectionObserver' in window)) reel();
})();
