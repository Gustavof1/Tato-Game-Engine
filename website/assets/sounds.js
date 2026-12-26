// Short, original Web Audio effects triggered by the game's actual events.
// No audio files, remote service, timers or music loop. Create the audio
// graph only after a Play gesture. Silent play keeps the same visual cues.
'use strict';
function arcadeSounds(button) {
  let context, master, air, enabled = true;
  try { enabled = localStorage.getItem('tato-sfx') !== 'off'; } catch {}
  const reflect = () => button.setAttribute('aria-pressed', String(enabled));
  function start() {
    if (!enabled) return;
    try {
      if (!context) {
        context = new AudioContext();
        master = context.createGain();
        master.gain.value = .28;
        master.connect(context.destination);
        const length = context.sampleRate;
        air = context.createBuffer(1, length, length);
        const samples = air.getChannelData(0);
        for (let i=0;i<length;i++) samples[i] = Math.random()*2-1;
      }
      context.resume().catch(()=>{});
    } catch { button.hidden = true; }
  }
  // A pitch sweep for takeoff, filtered air for motion and impact.
  function burst(type, low, high, duration, level) {
    const now = context.currentTime, gain = context.createGain();
    let source, pitch;
    if (type === 'air') {
      source = context.createBufferSource();
      source.buffer = air;
      const filter = context.createBiquadFilter();
      filter.type = 'bandpass';
      source.connect(filter).connect(gain);
      pitch = filter.frequency;
    } else {
      source = context.createOscillator();
      source.type = type;
      source.connect(gain);
      pitch = source.frequency;
    }
    pitch.setValueAtTime(low,now);
    pitch.exponentialRampToValueAtTime(high,now+duration);
    gain.gain.setValueAtTime(.0001,now);
    gain.gain.linearRampToValueAtTime(level,now+Math.min(duration*.17,.04));
    gain.gain.exponentialRampToValueAtTime(.0001,now+duration);
    gain.connect(master);
    source.start(now);
    source.stop(now+duration+.005);
  }
  function cue(event) {
    if (!enabled || context?.state !== 'running') return;
    switch(event) {
      case 'jump': burst('triangle',220,530,.17,.42); break;
      case 'double': burst('air',850,3000,.22,.62); burst('sine',400,940,.16,.38); break;
      case 'star': burst('sine',1390,1810,.13,.26); burst('sine',2440,2440,.10,.1); break;
      case 'land': burst('air',375,90,.11,.6); break;
      case 'clean': burst('air',475,140,.14,.52); break;
      case 'charged': burst('air',450,4700,.46,.85); burst('sine',550,1900,.32,.2); break;
      case 'rescue': burst('air',170,3200,.58,.86); break;
      case 'cue': burst('triangle',470,850,.10,.24); break;
      case 'ace': burst('air',145,4750,.57,.9); burst('triangle',980,180,.38,.29); break;
      case 'fall': burst('triangle',360,70,.43,.39); break;
      case 'start': case 'roll': burst('air',1750,105,.70,.92); break;
      case 'gate': case 'perfect': case 'trick':
        burst('air',410,3000,.24,.78);
        burst('sine',520,event==='trick'?1950:1010,.21,.34); break;
      case 'finish': burst('air',3100,380,.75,1.2); burst('sine',320,1480,.34,.4); break;
    }
  }
  button.onclick = () => {
    enabled = !enabled;
    try { localStorage.setItem('tato-sfx', enabled?'on':'off'); } catch {}
    reflect();
    if (enabled) start();
    if (master) master.gain.setTargetAtTime(enabled ? .28 : 0,context.currentTime,.01);
    cue('star');
    document.getElementById('play').focus({preventScroll:true});
  };
  reflect();
  return {start, cue};
}
