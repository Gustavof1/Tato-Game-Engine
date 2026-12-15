'use strict';

// A small, independent browser illustration. Tato itself builds desktop games.
// Positions use the scene's 1000 × 640 design space, even when the art is off.
(() => {
  const el = id => document.getElementById(id);
  const hero = el('home'), panel = el('play-panel'), actor = el('actor');
  const jump = el('jump'), score = el('score'), power = el('power');
  const coins = [...document.querySelectorAll('.coins i')];
  const reduced = matchMedia('(prefers-reduced-motion:reduce)');
  const origin = {x:210, y:448}, finish = {min:632, max:954, y:339.2};
  const pt = document.documentElement.lang === 'pt-BR';
  const intro = score.textContent;
  let state = 'preview', charging = 0, frame = 0, retryTimer = 0, audio, enabled = false;
  let input = null;
  const fx = el('sound');
  if (window.AudioContext) fx.hidden = false;
  el('play').hidden = false;

  function sound(hz, duration=.085, offset=0) {
    if (!enabled || !audio) return;
    const start = audio.currentTime + offset;
    const tone = audio.createOscillator(), volume = audio.createGain();
    tone.type = 'triangle';
    tone.frequency.value = hz;
    volume.gain.setValueAtTime(.075, start);
    volume.gain.exponentialRampToValueAtTime(.001, start + duration);
    tone.connect(volume).connect(audio.destination);
    tone.start(start);
    tone.stop(start + duration + .01);
  }
  fx.addEventListener('click', () => {
    enabled = !enabled;
    fx.setAttribute('aria-pressed', String(enabled));
    fx.title = pt ? (enabled ? 'Desligar som' : 'Ligar som') : (enabled ? 'Turn sound off' : 'Turn sound on');
    if (enabled) {
      audio ||= new AudioContext();
      audio.resume();
      sound(660);
      sound(880, .15, .09);
    }
  });

  function position(x, y) {
    actor.style.left = x / 10 + '%';
    actor.style.top = y / 6.4 + '%';
  }
  function clear() {
    cancelAnimationFrame(frame);
    clearTimeout(retryTimer);
    input = null;
    coins.forEach(c => c.classList.remove('taken'));
    el('dust').replaceChildren();
    jump.classList.remove('pressed');
    actor.firstElementChild.style.transform = '';
    power.style.left = '0%';
    position(origin.x, origin.y);
    state = 'ready';
  }
  function enter(active) {
    clear();
    state = active ? 'ready' : 'preview';
    // Keep the page's main heading available to screen readers in play mode.
    el('intro').classList.toggle('intro-hidden', active);
    panel.hidden = !active;
    hero.classList.toggle('playing', active);
    hero.classList.remove('blocks');
    el('art').setAttribute('aria-pressed','true');
    score.textContent = intro;
    (active ? jump : el('play')).focus({preventScroll:true});
    if (active && hero.getBoundingClientRect().top < -70) hero.scrollIntoView({block:'start'});
  }
  el('play').addEventListener('click', () => enter(true));
  el('exit').addEventListener('click', () => {
    enter(false);
    if (location.hash === '#demo') history.replaceState(null, '', location.pathname + location.search);
  });
  function followDemoLink() {
    if (location.hash !== '#demo') return;
    enter(true);
    hero.scrollIntoView({block:'start'});
  }
  window.addEventListener('hashchange', followDemoLink);
  followDemoLink();
  el('art').addEventListener('click', event => {
    const bare = hero.classList.toggle('blocks');
    el('art').setAttribute('aria-pressed', String(!bare));
    if (event.detail > 0) jump.focus({preventScroll:true});
  });
  function burst(x, y) {
    if (reduced.matches || hero.classList.contains('blocks')) return;
    for (let i=0; i<14; i++) {
      const particle = document.createElement('i');
      particle.style.left = x / 10 + '%';
      particle.style.top = y / 6.4 + '%';
      particle.style.background = ['#ff6332','#ffcf36','#fff9ea','#00d09c'][i%4];
      el('dust').append(particle);
      const dx = (i%2 ? 1 : -1) * (23 + i * 6);
      const height = 35 + i%4 * 18;
      particle.animate([
        {transform:'translate(0,0)'},
        {transform:`translate(${dx/2}px,${-height}px) rotate(90deg)`},
        {transform:`translate(${dx}px,18px) rotate(270deg)`,opacity:0}
      ], {duration:550+i%3*80, easing:'ease-out'}).onfinish = () => particle.remove();
    }
  }
  function fly(strength) {
    clear();
    state = 'jumping';
    power.style.left = strength * 100 + '%';
    const landing = 310 + 805 * strength;
    const start = performance.now();
    const flight = reduced.matches ? 330 : 835;
    let collected = 0, previousX = origin.x;
    score.textContent = pt ? 'No ar…' : 'In the air…';
    sound(330,.16);
    sound(520,.12,.06);

    function tick(now) {
      const u = Math.max(0, (now - start) / flight);
      const x = origin.x + (landing - origin.x) * u;
      // Constant vertical acceleration. At u = 1 the avatar crosses the
      // finishing platform's height on its way down, regardless of strength.
      const y = origin.y + (finish.y - origin.y) * u - 600 * u * (1 - u);
      position(x, y);
      // Test the swept path so low frame rates cannot skip a coin.
      const targets = [[340,185.6],[480,128],[620,134.4]];
      targets.forEach(([cx, cy], i) => {
        if (coins[i].classList.contains('taken') || x < cx - 49 || previousX > cx + 49) return;
        const at = Math.min(u, Math.max(0, (cx - origin.x) / (landing - origin.x)));
        const feet = origin.y + (finish.y - origin.y) * at - 600 * at * (1 - at);
        if (feet >= cy - 26 && feet <= cy + 181) {
          coins[i].classList.add('taken');
          sound([698,880,1046][i]);
          collected++;
        }
      });
      previousX = x;
      const success = landing >= finish.min && landing <= finish.max;
      if (u >= 1 && success) {
        state = 'won';
        position(landing, finish.y);
        burst(landing, finish.y);
        score.textContent = pt
          ? (collected === 3 ? 'Salto perfeito!' : 'Conseguiu!') + ' ' + collected + '/3 moedas. De novo?'
          : (collected === 3 ? 'Perfect jump!' : 'You made it!') + ' ' + collected + '/3 coins. Jump again?';
        [523,659,784,1046].forEach((hz, i) => sound(hz,.2,i*.095));
      } else if (u >= 1 && (y > 720 || x > 1070 || (x < 400 && y > origin.y))) {
        state = 'miss';
        const short = landing < finish.min;
        score.textContent = pt
          ? (short ? 'Quase! Segure um pouco mais.' : 'Passou da ilha! Solte mais cedo.')
          : (short ? 'A little short. Hold longer and try again.' : 'Too far! Release a little sooner.');
        sound(155,.24);
        retryTimer = setTimeout(clear, 280);
      } else frame = requestAnimationFrame(tick);
    }
    frame = requestAnimationFrame(tick);
  }
  function charge(time) {
    return 1 - Math.abs(1 - (Math.max(0, time - charging) / 1300) % 2);
  }
  function begin(source) {
    if (!['ready','won','miss'].includes(state)) return;
    clear();
    input = source;
    state = 'charging';
    charging = performance.now();
    jump.classList.add('pressed');
    score.textContent = pt ? 'Solte dentro da faixa listrada!' : 'Release inside the striped zone!';
    function tick(now) {
      const strength = charge(now);
      power.style.left = strength * 100 + '%';
      if (!reduced.matches) actor.firstElementChild.style.transform = `scale(${1+.09*strength},${1-.15*strength})`;
      frame = requestAnimationFrame(tick);
    }
    frame = requestAnimationFrame(tick);
  }
  function release(source) {
    if (state === 'charging' && input === source) fly(charge(performance.now()));
  }
  function cancel() {
    if (state !== 'charging') return;
    clear();
    score.textContent = intro;
  }
  jump.addEventListener('pointerdown', event => {
    if (event.button !== 0 || !event.isPrimary) return;
    jump.setPointerCapture(event.pointerId);
    begin(event.pointerId);
  });
  jump.addEventListener('pointerup', e => release(e.pointerId));
  jump.addEventListener('pointercancel', cancel);
  jump.addEventListener('contextmenu', event => event.preventDefault());
  jump.addEventListener('click', event => {
    if (event.detail === 0 && state === 'ready') fly(.6);
  });
  el('assist').addEventListener('click', () => {
    if (state !== 'jumping') fly(.6);
  });
  window.addEventListener('blur', cancel);
  window.addEventListener('keydown', event => {
    if (state === 'preview') return;
    if (event.key === 'Escape' && !event.defaultPrevented && hero.contains(event.target)) el('exit').click();
    if (event.target === jump && (event.code === 'Space' || event.code === 'Enter')) {
      event.preventDefault();
      if (!event.repeat) begin(event.code);
    }
  });
  window.addEventListener('keyup', event => release(event.code));
})();
