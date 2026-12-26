// One stage, two Tato games. Keep playback in the host and gameplay in Lua.
'use strict';
(() => {
  const $ = selector => document.querySelector(selector);
  const pt = document.documentElement.lang === 'pt-BR';
  const t = (en, br) => pt ? br : en;
  const section = $('#first-look'), panel = $('#cut'), play = $('#play');
  const motion = $('#motion'), expand = $('#expand'), leave = $('#leave');
  const notice = $('#notice'), action = $('#action'), result = $('#result');
  const sounds = arcadeSounds($('#audio'));
  const games = [...document.querySelectorAll('.games button')];
  const looks = [...panel.querySelectorAll('[data-cut]')];
  const films = [...panel.querySelectorAll('video')];
  const quiet = matchMedia('(prefers-reduced-motion: reduce)');
  const mode = () => panel.dataset.mode;
  const flying = () => section.dataset.game === 'sunwake';
  const title = () => flying() ? 'Sunwake' : 'Skyspool';
  const active = () => mode()==='game' && state?.phase==='running' && !paused;
  const send = message => frame?.contentWindow?.postMessage(message, location.origin);
  let film = $('video:not([hidden])'), automatic = !quiet.matches && !navigator.connection?.saveData;
  let visible = false, frame, state, paused = false, timeout, popup, personalBest = 0;
  const held = new Map();
  const bestKey = () => 'tato-best-' + section.dataset.game;
  const label = () => {
    const live = mode()==='game', stopped = live ? paused : film.paused;
    motion.textContent = stopped ? '▶' : 'Ⅱ';
    motion.setAttribute('aria-label', live ?
      (stopped ? t('Resume game','Retomar jogo') : t('Pause game','Pausar jogo')) :
      (stopped ? t('Play clip','Reproduzir vídeo') : t('Pause clip','Pausar vídeo')));
  };
  function reel() {
    if (mode()==='reel' && automatic && visible && !document.hidden) film.play().catch(label);
    else film.pause();
    label();
  }
  function sync() {
    const box = panel.getBoundingClientRect();
    visible = Math.min(innerHeight,box.bottom) - Math.max(0,box.top) > box.height*.12;
    if (mode()==='game' && (!visible || document.hidden)) pause(true);
    reel();
  }
  if ('IntersectionObserver' in window) {
    new IntersectionObserver(sync,{threshold:[0,.12,.5]}).observe(panel);
  } else sync();
  for (const clip of films) {
    for (const event of ['pause','play','error']) clip.addEventListener(event,label);
  }
  quiet.addEventListener('change', () => { if (quiet.matches) { automatic=false; reel(); } });
  document.addEventListener('visibilitychange',sync);

  function status(message, button, description='') {
    notice.hidden = !message;
    notice.textContent = message;
    result.hidden = !description;
    result.textContent = description;
    action.hidden = !button;
    action.lastElementChild.textContent = button;
    play.setAttribute('aria-label', button || (flying()?t('Barrel roll','Girar'):t('Jump','Pular')));
  }
  function render() {
    label();
    if (mode() !== 'game') return;
    const s = state;
    const done = s.phase==='lost' || s.phase==='won';
    panel.dataset.phase = s.phase;
    panel.dataset.safe = String(Boolean(s.safe));
    panel.dataset.cue = String(Boolean(s.cue));
    panel.dataset.wing = String(Boolean(s.wing));
    panel.dataset.jump = s.airborne ? 'airborne' : 'grounded';
    panel.dataset.paused = String(paused);
    panel.dataset.done = String(done && !paused);
    $('#rudder').hidden = !flying() || !active();
    $('#readout').hidden = s.phase==='ready' || done;
    $('#roll').setAttribute('aria-disabled',String(Boolean(s.roll)));
    $('#roll').textContent = s.cue ? t('Roll now!','Gire já!') : t('Roll ⟳','Girar ⟳');
    $('#skill').textContent = flying() ? t('◆ Stunts ','◆ Acrobacias ')+s.aces+' / 6' :
      s.wing ? t('✦ Wing ready','✦ Asa pronta') : t('Wing ','Asa ')+Math.min(1,s.streak)+' / 2';
    $('#score').textContent = String(s.score).padStart(4,'0');
    $('#count').textContent = flying() ? '◎ '+s.gates+' / '+s.total : '★ '+s.stars+' / '+s.totalStars;
    $('#distance i').style.width = (s.progress*100)+'%';
    if (!active()) $('#bonus').hidden = true;
    if (paused) {
      const name = $('.takes [aria-pressed=true] .look-name').textContent;
      return status(s.look === panel.dataset.skin ? t('Paused','Pausa') : t('Next look · ','Próximo visual · ')+name,
        t('Resume','Continuar'));
    }
    if (s.phase==='ready') {
      return status(flying()?t('Hold ← or → to steer','Segure ← ou → para virar'):t('Tap again for a double jump','Toque de novo para pular no ar'),
        flying()?t('Take off','Decolar'):t('Run','Correr'));
    }
    if (done) {
      const won = s.phase==='won';
      const count = flying() ? s.gates+' / '+s.total+t(' rings',' arcos')+' · '+s.aces+'/6 '+t('stunts','acrobacias') :
        s.stars+' / '+s.totalStars+t(' stars',' estrelas') + (s.rescues ? ' · '+t('Saves ','Resgates ')+s.rescues : '');
      const earned = flying() ? (s.gates===s.total ? t('Perfect flight!','Voo perfeito!') : t('Finish line!','Chegada!')) :
        (won ? t('Valley crossed!','Travessia completa!') : t('Island ','Ilha ')+s.island+' / '+s.totalIslands);
      return status(earned, won?t('Play again','Jogar de novo'):t('Retry','Tentar de novo'),
        count+'\n'+s.score+' pts  ·  '+t('Best ','Recorde ')+personalBest);
    }
    const tip = !flying() && s.safe ? (s.airborne ? t('Jump again!', 'Mais um pulo!') : t('Jump!', 'Pule!')) : '';
    status(tip,'');
  }
  function feedback(s) {
    const previous = state;
    if (s.phase==='lost'||s.phase==='won') {
      personalBest = Math.max(personalBest, s.score);
      try { localStorage.setItem(bestKey(),String(personalBest)); } catch {}
      releaseAll();
    }
    if (s.event==='move') {
      $('#distance i').style.width = (s.progress*100)+'%';
      if (previous && previous.roll!==s.roll) $('#roll').setAttribute('aria-disabled',String(s.roll));
      return;
    }
    if (!paused) sounds.cue(s.event);
    const badge = {ace:t('Inverted!','De cabeça para baixo!'),clean:t('Perfect arc!','Salto perfeito!'),
      charged:t('Wing earned!','Ganhou uma asa!'),rescue:t('Wing save!','A asa te salvou!'),
      perfect:t('Bullseye!','Na mosca!'),trick:t('Barrel roll!','Giro!'),gate:t('Clean pass!','Belo voo!'),
      miss:flying()?t('Missed','Passou fora'):'',star:s.combo>=4 && s.combo%4===0?s.combo+t(' in a row!',' em série!'):''}[s.event];
    if (badge && !paused) {
      const bonus = $('#bonus');
      const points = s.score-(previous?.score||0);
      bonus.textContent = badge+(points>0?'  +'+points:'');
      bonus.dataset.event=s.event;
      bonus.hidden=false;
      clearTimeout(popup);
      popup=setTimeout(()=>bonus.hidden=true,['charged','rescue','ace'].includes(s.event)?950:620);
    }
  }

  // Each physical key and each pointer owns its hold. Releasing a finger
  // cannot release a keyboard key still held in the same direction.
  function release(id) {
    if (!held.has(id)) return;
    const side=held.get(id);
    held.delete(id);
    if (![...held.values()].includes(side)) {
      send(side+'-');
      $('[data-steer='+side+']').classList.remove('held');
    }
  }
  function releaseAll(){ for (const id of [...held.keys()]) release(id); }
  function hold(id,side) {
    if (held.get(id)===side) return;
    release(id);
    if (side) {
      held.set(id,side);
      send(side+'+');
      $('[data-steer='+side+']').classList.add('held');
    }
  }
  const sendLook = () => send(String(1+looks.findIndex(button=>panel.dataset.skin===button.dataset.cut)));
  function pause(value) {
    if (mode()!=='game'||paused===value) return;
    releaseAll();
    paused=value;
    send(paused?'pause':'resume');
    if (!paused && state.look!==panel.dataset.skin) sendLook();
    render();
  }
  motion.onclick=()=>{
    if (mode()==='game') { pause(!paused); play.focus({preventScroll:true}); }
    else { automatic=film.paused; reel(); }
  };
  window.addEventListener('blur',releaseAll);
  panel.addEventListener('focusout',e=>{ if (!panel.contains(e.relatedTarget)) releaseAll(); });

  function select(key, fresh=false) {
    if (!fresh && key===panel.dataset.skin) {
      // Clicking the current look should still leave Space ready to jump.
      if (mode()==='game') play.focus({preventScroll:true});
      return;
    }
    const started=!fresh && film.readyState>=2, time=film.currentTime;
    film.pause();
    film.hidden=true;
    film=$('[data-reel='+(flying()?'flight':'leap')+'][data-look="'+key+'"]');
    panel.dataset.skin=key;
    looks.forEach(b=>b.setAttribute('aria-pressed', String(b.dataset.cut===key)));
    if (mode()==='game') {
      if (!paused) sendLook(); else render();
      play.focus({preventScroll:true});
    } else {
      film.hidden=false;
      if (started && mode()==='reel') {
        if (!film.readyState) { film.preload='auto'; film.load(); }
        film.currentTime=time;
      }
      reel();
    }
  }
  looks.forEach(button=>button.onclick=()=>select(button.dataset.cut));
  function close(failed=false) {
    releaseAll();
    clearTimeout(timeout);
    clearTimeout(popup);
    frame?.remove();
    state=frame=null;
    paused=false;
    panel.dataset.mode='reel';
    for (const k of ['phase','jump','rendered','paused','safe','done','wing','cue']) delete panel.dataset[k];
    film.hidden=play.disabled=motion.hidden=false;
    $('#readout').hidden=$('#audio').hidden=$('#bonus').hidden=$('#rudder').hidden=leave.hidden=true;
    status(failed?t('Check WebGL 2 and your connection.','Verifique o WebGL 2 e a conexão.'):'',
      failed?t('Retry','Tentar de novo'):t('Play ','Jogar ')+title());
    reel();
  }
  function chooseGame(game) {
    if (game!==section.dataset.game) close();
    section.dataset.game=game;
    games.forEach(item=>item.setAttribute('aria-pressed',String(item.dataset.game===game)));
    panel.setAttribute('aria-label',title());
    const skins=flying()?['blocks','low','pro']:['blocks','sunset','moon'];
    looks.forEach((b,i)=>{
      b.dataset.cut=skins[i];
      b.querySelector('.look-name').textContent=b.dataset[flying()?'flight':'fox'];
    });
    const path=panel.dataset.player.replace('skyspool/player.html','')+game+'/';
    $('#download-game').href=path+title()+'.zip';
    $('#demo-credits').href=path+'credits.txt';
    personalBest=0;
    try { personalBest=Number(localStorage.getItem(bestKey()))||0; } catch {}
    select(skins[2],true);
    status('',t('Play ','Jogar ')+title());
  }
  games.forEach(tab=>tab.onclick=()=>{
    if (tab.dataset.game!==section.dataset.game) chooseGame(tab.dataset.game);
    history.replaceState(null,'','#'+tab.id);
  });
  function route() {
    const target=games.find(tab=>location.hash==='#'+tab.id);
    if (target && target.dataset.game!==section.dataset.game) chooseGame(target.dataset.game);
  }
  if (location.hash==='#skyspool') chooseGame('skyspool');
  else chooseGame('sunwake');
  window.addEventListener('hashchange',route);
  leave.onclick=()=>{close(); play.focus({preventScroll:true});};

  function launch() {
    if (mode()!=='reel') return;
    const bounds=panel.getBoundingClientRect();
    if (bounds.top<0 || bounds.bottom>innerHeight) panel.scrollIntoView({block:'center',behavior:'instant'});
    panel.dataset.mode='loading';
    film.pause();
    motion.hidden=true;
    leave.hidden=false;
    play.disabled=true;
    sounds.start();
    status(t('Loading ','Carregando ')+title()+'…','');
    frame=document.createElement('iframe');
    frame.setAttribute('title',title()+' · Tato');
    frame.tabIndex=-1;
    frame.src=panel.dataset.player+'?game='+section.dataset.game+'&v=3';
    frame.onerror=()=>close(true);
    timeout=setTimeout(()=>close(true),45000);
    $('#mount').append(frame);
  }
  window.addEventListener('message',event=>{
    if (!frame || event.origin!==location.origin || event.source!==frame.contentWindow) return;
    const next=event.data?.arcade;
    if (!next) return;
    if (next.phase==='error') return close(true);
    feedback(next);
    state=next;
    if (mode()==='loading') {
      clearTimeout(timeout);
      panel.dataset.mode='game';
      film.hidden=true;
      $('#audio').hidden=motion.hidden=play.disabled=false;
      sync();
      if (visible) play.focus({preventScroll:true});
    }
    // If several number keys arrived in one tick, the final choice wins.
    if (!paused && panel.dataset.skin!==state.look) sendLook();
    panel.dataset.rendered=state.look;
    if (state.event!=='move') render();
  });
  $('.launch').addEventListener('click',event=>{
    event.preventDefault();
    section.scrollIntoView({block:'center',behavior:'instant'});
    if (mode()==='reel') launch();
    if (mode()==='game') play.focus({preventScroll:true});
  });

  function press() {
    if (mode()==='reel') launch();
    else if (mode()==='game') {
      if (paused) pause(false); else send('Space');
      play.focus({preventScroll:true});
    }
  }
  play.onclick=event=>{
    // While flying, a physical pointer steers on press. Keyboard and
    // accessibility activation still use the regular click action.
    if (active() && flying() && event.detail>0) return;
    press();
  };
  play.addEventListener('touchstart',event=>{
    if (!active() || flying() || event.touches.length!==1) return;
    event.preventDefault();
    press();
  },{passive:false});
  function steer(e) {
    const box=play.getBoundingClientRect();
    const side = e.currentTarget.dataset.steer || (e.clientX<box.left+box.width/2 ? 'A' : 'D');
    hold(e.pointerId,side);
  }
  for (const node of [play,...document.querySelectorAll('[data-steer]')]) {
    node.addEventListener('pointerdown',event=>{
      if (!active() || !flying() || event.button!==0) return;
      event.preventDefault();
      node.setPointerCapture(event.pointerId);
      play.focus({preventScroll:true});
      steer(event);
    });
    node.addEventListener('pointermove',event=>{ if (held.has(event.pointerId)) steer(event); });
    for (const type of ['pointerup','pointercancel','lostpointercapture']) node.addEventListener(type,e=>release(e.pointerId));
  }
  $('#roll').onclick=press;
  const steerKey={KeyA:'A',ArrowLeft:'A',KeyD:'D',ArrowRight:'D'};
  panel.addEventListener('keydown',event=>{
    if (event.altKey||event.ctrlKey||event.metaKey) return;
    if (['1','2','3'].includes(event.key)) {
      event.preventDefault();
      if (!event.repeat) select(looks[Number(event.key)-1].dataset.cut);
    } else if (active() && flying() && steerKey[event.code]) {
      event.preventDefault();
      hold(event.code,steerKey[event.code]);
    } else if (mode()==='game' && event.code==='Space' && event.target===play) {
      event.preventDefault();
      if (!event.repeat) press();
    } else if (mode()==='game' && event.code==='KeyR') {
      releaseAll();
      if (paused) pause(false);
      send('R');
    } else if (event.key==='Escape' && !document.fullscreenElement && mode()==='game') {
      pause(true);
    }
  });
  window.addEventListener('keyup',e=>release(e.code));
  expand.hidden=!document.fullscreenEnabled;
  expand.onclick=async()=>{
    try {
      if (document.fullscreenElement) await document.exitFullscreen();
      else await panel.requestFullscreen();
      play.focus({preventScroll:true});
    } catch { expand.hidden=true; }
  };
  document.addEventListener('fullscreenchange',()=>expand.setAttribute('aria-label',
    document.fullscreenElement?t('Exit full screen','Sair da tela cheia'):t('Full screen','Tela cheia')));
})();
