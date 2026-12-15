'use strict';

(() => {
  const one = selector => document.querySelector(selector);
  const menu = one('.menu');
  const nav = one('#navigation');
  const showMenu = open => {
    menu.setAttribute('aria-expanded', String(open));
    nav.classList.toggle('open', open);
  };
  menu.hidden = false;
  menu.addEventListener('click', () => showMenu(!nav.classList.contains('open')));
  document.addEventListener('click', event => {
    if (!menu.contains(event.target)) showMenu(false);
  });
  document.addEventListener('keydown', event => {
    if (event.key === 'Escape' && nav.classList.contains('open')) {
      showMenu(false);
      menu.focus();
    }
  });
  document.addEventListener('focusin', event => {
    if (!nav.contains(event.target) && !menu.contains(event.target)) showMenu(false);
  });
  matchMedia('(max-width:820px)').addEventListener('change', () => showMenu(false));

  const form = one('#maker');
  if (!form) return;
  const chapters = [...document.querySelectorAll('.steps details')];
  const illustrations = document.querySelectorAll('.frames img');
  const captions = [
    ['Design review', 'A themed review in Tato Design Studio'],
    ['First playtest', 'A jump made of blocks in the browser demo'],
    ['Finished scene', 'The same jump with the art switched on']
  ];
  chapters.forEach((item, i) => item.addEventListener('toggle', () => {
    if (!item.open) return;
    chapters.forEach(other => { if (item !== other) other.open = false; });
    illustrations.forEach((image, n) => { image.hidden = n !== i; });
    one('#caption').textContent = captions[i][0];
    one('#frame-description').textContent = captions[i][1];
  }));

  const examples = [
    ['A tiny game where I hop from island to island. I want to learn each jump by holding one button.', 'Sunny pixel art, bouncy movement and a cheerful chime for each coin.'],
    ['I guide boats through fog with bells. I want to figure out who is ringing back.', 'A midnight harbor, old nautical maps and warm lighthouse beams.'],
    ['I run a rooftop garden. Neighbors ask for plants that remind them of home.', 'Paper cutouts, soft greens and the sound of rain on glass.']
  ];
  const idea = one('#pitch');
  const style = one('#style');
  const output = one('#output');
  const ready = one('.ready');
  const status = one('#status');
  function reset() {
    ready.hidden = true;
    status.textContent = '';
    idea.setCustomValidity('');
  }
  form.querySelectorAll('[data-idea]').forEach(button => button.addEventListener('click', () => {
    const [pitch, look] = examples[Number(button.dataset.idea)];
    // An example should never erase a player's own draft without asking.
    if ((idea.value.trim() || style.value.trim()) &&
        !examples.some(([p,s]) => p === idea.value && s === style.value) &&
        !confirm('Replace your draft with this example?')) return;
    [idea.value, style.value] = [pitch, look];
    reset();
    idea.focus();
  }));
  form.addEventListener('input', reset);
  form.addEventListener('submit', event => {
    event.preventDefault();
    if (!idea.value.trim()) {
      idea.setCustomValidity('Describe one thing you want to do in your game.');
      idea.reportValidity();
      return;
    }
    output.value = [
      'Help me design a game with Tato Game Engine.',
      'My idea is ' + idea.value.trim(),
      style.value.trim() ? 'I want this look and feel — ' + style.value.trim() : '',
      'If you have access to https://github.com/Gustavof1/Tato-Game-Engine, read AGENTS.md and start in a separate game folder. If you cannot access the private engine, we can still design the game together in chat.',
      'First, give me an interactive HTML game design review. Match its cover, tone and colors to the style I described. Include a moment of play, controls, what to test first and a meaningful alternative. Let me agree, disagree and leave notes.',
      'Wait for my feedback before building. Once we agree and the engine is available, build and test a small playable prototype with simple shapes. Let me try it before producing final art and sound.'
    ].filter(Boolean).join('\n\n');
    ready.hidden = false;
    status.textContent = 'Copy this into a new chat with your assistant.';
    output.focus({preventScroll:true});
    ready.scrollIntoView({block:'nearest'});
  });
  one('#copy').addEventListener('click', async () => {
    try {
      await navigator.clipboard.writeText(output.value);
      status.textContent = 'Copied! Paste it into your AI assistant.';
    } catch {
      output.focus();
      output.select();
      status.textContent = 'Your prompt is selected. Use Copy on your device.';
    }
  });
  one('#save').addEventListener('click', () => {
    const url = URL.createObjectURL(new Blob([output.value + '\n'], {type:'text/plain;charset=utf-8'}));
    const a = document.createElement('a');
    a.href = url;
    a.download = 'my-tato-game-idea.txt';
    a.click();
    setTimeout(() => URL.revokeObjectURL(url), 30000);
  });
})();
