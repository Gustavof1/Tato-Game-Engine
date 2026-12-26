'use strict';

(() => {
  const one = selector => document.querySelector(selector);
  const pt = document.documentElement.lang === 'pt-BR';
  const menu = one('.menu');
  const nav = one('#navigation');
  // Explicit tab stops keep the expanded menu navigable in WebKit when
  // the browser's default Tab order would skip ordinary links.
  nav.querySelectorAll('a').forEach(link => { link.tabIndex = 0; });
  const showMenu = open => {
    menu.setAttribute('aria-expanded', String(open));
    nav.classList.toggle('open', open);
  };
  menu.hidden = false;
  menu.addEventListener('click', () => {
    const open = !nav.classList.contains('open');
    showMenu(open);
    // The menu follows the links in desktop tab order. Move to the first
    // link when the collapsed menu opens so Tab continues through it.
    if (open) nav.querySelector('a').focus({preventScroll:true});
  });
  document.addEventListener('click', event => {
    if (!menu.contains(event.target)) showMenu(false);
  });
  document.addEventListener('keydown', event => {
    if (event.key === 'Escape' && nav.classList.contains('open')) {
      event.preventDefault();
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
  // Each capture has the same 120 frames. Carry the playhead across
  // choices so a visitor can pause on one moment and compare the art.
  const motion = one('#motion');
  const quiet = matchMedia('(prefers-reduced-motion: reduce)');
  let film = one('video:not([hidden])');
  let automatic = !quiet.matches && !navigator.connection?.saveData;
  let onScreen = false;
  function motionLabel() {
    motion.textContent = film.paused ? '▶' : 'Ⅱ';
    motion.setAttribute('aria-label', film.paused ? (pt ? 'Reproduzir vídeo' : 'Play clip') :
      (pt ? 'Pausar vídeo' : 'Pause clip'));
  }
  function syncFilm() {
    if (automatic && onScreen && !document.hidden) film.play().catch(motionLabel);
    else film.pause();
    motionLabel();
  }
  if ('IntersectionObserver' in window) {
    new IntersectionObserver(entries => {
      onScreen = entries.at(-1).isIntersecting;
      syncFilm();
    }, {threshold:0.2}).observe(one('#cut'));
  } else onScreen = true;
  quiet.addEventListener('change', () => { if (quiet.matches) { automatic=false; syncFilm(); } });
  document.addEventListener('visibilitychange', syncFilm);
  motion.addEventListener('click', () => {
    automatic = film.paused;
    onScreen = true;
    syncFilm();
  });
  const cuts = [...document.querySelectorAll('[data-cut]')];
  for (const button of cuts) {
    const clip = one('[data-look="' + button.dataset.cut + '"]');
    for (const event of ['pause','play','error']) clip.addEventListener(event, motionLabel);
    button.addEventListener('click', () => {
      if (clip === film) return;
      const time = film.currentTime;
      const started = film.readyState >= 2;
      film.pause();
      film.hidden = true;
      film = clip;
      film.hidden = false;
      if (started) {
        // Once the viewer has played the comparison, a paused switch
        // must fetch the matching frame even on preload="none" browsers.
        if (!film.readyState) {
          film.preload = 'auto';
          film.load();
        }
        film.currentTime = time;
      }
      cuts.forEach(item => item.setAttribute('aria-pressed', String(button === item)));
      syncFilm();
    });
  }
  const chapters = [...document.querySelectorAll('.steps details')];
  const illustrations = document.querySelectorAll('.frames img');
  const captions = pt ? [
    ['Revisão do jogo', 'Uma proposta temática no Tato Design Studio'],
    ['Teste opcional', 'Um teste de plataforma com blocos, capturado na Tato'],
    ['Arte conceitual', 'Uma ideia de direção de arte para o salto']
  ] : [
    ['Design review', 'A themed review in Tato Design Studio'],
    ['Optional block test', 'A platformer prototype captured in Tato'],
    ['Concept art', 'One way to illustrate a leap']
  ];
  chapters.forEach((item, i) => item.addEventListener('toggle', () => {
    if (!item.open) return;
    chapters.forEach(other => { if (item !== other) other.open = false; });
    illustrations.forEach((image, n) => { image.hidden = n !== i; });
    one('#caption').textContent = captions[i][0];
    one('#frame-description').textContent = captions[i][1];
  }));

  const examples = pt ? [
    ['Um jogo de saltar entre ilhas. Quero aprender a acertar a distância segurando um único botão.', 'Pixel art ensolarada, saltos leves e um som alegre a cada moeda.'],
    ['Guio barcos pela névoa com sinos. Quero descobrir quem toca outro sino em resposta.', 'Um porto à meia-noite, mapas náuticos antigos e as luzes quentes de um farol.'],
    ['Cuido de um jardim no terraço. Os vizinhos pedem plantas que tragam lembranças de casa.', 'Recortes de papel, tons suaves de verde e o som da chuva no vidro.']
  ] : [
    ['A tiny game where I hop from island to island. I want to learn each jump by holding one button.', 'Sunny pixel art, bouncy movement and a cheerful chime for each coin.'],
    ['I guide boats through fog with bells. I want to figure out who is ringing back.', 'A midnight harbor, old nautical maps and warm lighthouse beams.'],
    ['I run a rooftop garden. Neighbors ask for plants that remind them of home.', 'Paper cutouts, soft greens and the sound of rain on glass.']
  ];
  const idea = one('#pitch');
  const style = one('#style');
  const styleNote = document.createElement('small');
  styleNote.setAttribute('role', 'status');
  styleNote.hidden = true;
  style.after(styleNote);
  const output = one('#output');
  const ready = one('.ready');
  const status = one('#status');
  function reset() {
    ready.hidden = true;
    status.textContent = '';
    idea.setCustomValidity('');
    styleNote.hidden = true;
  }
  form.querySelectorAll('[data-idea]').forEach(button => button.addEventListener('click', () => {
    const [pitch, look] = examples[Number(button.dataset.idea)];
    // An example should never erase a player's own draft without asking.
    if ((idea.value.trim() || style.value.trim()) &&
        !examples.some(([p,s]) => p === idea.value && s === style.value) &&
        !confirm(pt ? 'Substituir seu rascunho por este exemplo?' : 'Replace your draft with this example?')) return;
    [idea.value, style.value] = [pitch, look];
    reset();
    idea.focus();
  }));
  // The gallery deliberately pairs illustrations with engine captures.
  // Ordinary links still lead to the starter guides without JavaScript.
  const compare = one('#compare');
  let selected;
  function showArt(concept) {
    one('#artwork').hidden = !concept;
    one('#graybox').hidden = concept;
    one('#concept').setAttribute('aria-pressed', String(concept));
    one('#prototype').setAttribute('aria-pressed', String(!concept));
  }
  if (compare?.showModal) {
    document.querySelectorAll('.scene-card').forEach(card => card.addEventListener('click', e => {
      if (e.ctrlKey || e.metaKey || e.altKey || e.shiftKey) return;
      e.preventDefault();
      selected = card;
      const title = card.querySelector('strong').textContent;
      const picture = card.querySelector('img');
      one('#world-title').textContent = title;
      one('#world-copy').textContent = card.dataset.description;
      one('#kit-link').href = card.href;
      one('#artwork').src = picture.src.replace('-sm.webp', '.webp');
      one('#artwork').alt = picture.alt;
      one('#graybox').src = card.dataset.preview;
      one('#graybox').alt = (pt ? 'Captura do protótipo na Tato. ' : 'Tato prototype screenshot. ') + title;
      showArt(true);
      compare.showModal();
      compare.scrollTop = 0;
    }));
    one('#concept').addEventListener('click', () => showArt(true));
    one('#prototype').addEventListener('click', () => showArt(false));
    one('#compare .close').addEventListener('click', () => compare.close());
    compare.addEventListener('click', e => {
      const rect = compare.getBoundingClientRect();
      if (e.target === compare && (e.clientX < rect.left || e.clientX > rect.right ||
          e.clientY < rect.top || e.clientY > rect.bottom)) compare.close();
    });
    one('#choose').addEventListener('click', () => {
      // Preserve any custom style notes. Choosing again can combine looks.
      const direction = selected.querySelector('strong').textContent + ' / ' +
        selected.querySelector('small').textContent;
      const combined = style.value.includes(direction) ? style.value :
        [style.value.trim(), direction].filter(Boolean).join(', ');
      const fits = combined.length <= style.maxLength;
      if (fits) style.value = combined;
      compare.close();
      reset();
      const field = !fits || idea.value.trim() ? style : idea;
      if (!fits) {
        // The previous draft is still valid and can be submitted as-is.
        styleNote.textContent = pt ? 'O estilo não coube. Encurte o texto para incluir outro estilo.' :
          'That style didn’t fit. Shorten the text to add another style.';
        styleNote.hidden = false;
      }
      one('#start').scrollIntoView();
      field.focus({preventScroll:true});
    });
  }
  const buildText = pt ? {
    ask: 'Antes de programar, me ajude a escolher entre testar as regras com blocos sem arte final e jogar a primeira versão já com gráficos.',
    blocks: 'Quero testar as regras com blocos e colisões simples, sem arte final. Vamos ajustar a jogabilidade antes do acabamento.',
    graphics: 'Pule o teste com blocos. Quero jogar uma cena com arte, cenário, animação e efeitos no estilo escolhido já na primeira versão.'
  } : {
    ask: 'Before coding, help me choose between a quick block test without finished art and playing with graphics from the start.',
    blocks: 'Start with a block test using simple shapes and collisions, without finished artwork. Let me refine the rules before visual polish.',
    graphics: 'Skip the block preview. Deliver a playable scene with graphics, scenery, animation and effects in my chosen style in the very first build.'
  };
  const imageText = pt ? {
    ask: 'Pergunte se eu quero enviar referências visuais ou se você pode criar exemplos para eu comparar.',
    generate: 'Crie duas ou três imagens da mesma cena em estilos diferentes para eu comparar na revisão. Se não puder criar imagens, explique as opções disponíveis.',
    provide: 'Vou enviar imagens de referência. Pergunte o que quero aproveitar de cada uma.',
    description: 'Use minha descrição como referência visual. Não preciso de imagens de exemplo.'
  } : {
    ask: 'Ask if I have reference images or would like you to draw examples for me to compare.',
    generate: 'Create two or three images of the same moment in different styles for me to compare in the review. If you cannot create images, explain the available options.',
    provide: 'I will share reference images. Ask which parts of each one I want to use.',
    description: 'Follow my written art direction. I do not need example images.'
  };
  const visual = one('#visual'), images = one('#images');
  const visualHint = one('#visual-note').textContent;
  visual.addEventListener('change', () => {
    one('#visual-note').textContent = visual.value === 'ask' ? visualHint : buildText[visual.value];
  });
  form.addEventListener('input', reset);
  form.addEventListener('submit', event => {
    event.preventDefault();
    if (!idea.value.trim()) {
      idea.setCustomValidity(pt ? 'Descreva algo que gostaria de fazer no jogo.' : 'Describe one thing you want to do in your game.');
      idea.reportValidity();
      return;
    }
    const targets = [...form.querySelectorAll('input[name="target"]:checked')].map(input =>
      input.value === 'web' ? (pt ? 'web (incluindo controles por toque no navegador do celular)' :
        'web (including touch controls for mobile browsers)') : input.value);
    const platforms = targets.length ? targets.join(', ') :
      (pt ? 'Vamos escolher as plataformas juntos.' : 'Help me choose the platforms.');
    const sections = pt ? [
      'Ajude-me a criar um jogo com a Tato Game Engine. Trabalhe em português do Brasil.',
      'Minha ideia\n' + idea.value.trim(),
      'Plataformas\n' + platforms,
      style.value.trim() ? 'Estilo e clima\n' + style.value.trim() : '',
      'Use https://github.com/Gustavof1/Tato-Game-Engine, leia AGENTS.md e trabalhe em uma pasta separada. Se não puder editar arquivos, faça o planejamento comigo na conversa.',
      'Primeiro, entregue o Game-Design.html no estilo que descrevi. Mostre uma situação de jogo, os controles, o que testar e uma alternativa. Quero concordar, discordar e deixar comentários.',
      imageText[images.value], buildText[visual.value],
      'Espere minha resposta antes de programar. Quando eu pedir, consulte os guias criativos da Tato e use o script do projeto para criar e testar a versão escolhida. Entregue o Play.html com os controles e verifique as plataformas escolhidas.'
    ] : [
      'Help me design a game with Tato Game Engine.',
      'My idea\n' + idea.value.trim(),
      'Platforms\n' + platforms,
      style.value.trim() ? 'Look and feel\n' + style.value.trim() : '',
      'Use https://github.com/Gustavof1/Tato-Game-Engine, read AGENTS.md and work in a separate game folder. If you cannot edit files, help me plan the game in chat.',
      'First, give me an interactive Game-Design.html in the style I described. Show a moment of play, controls, what to test and an alternative. Let me agree, disagree and leave notes.',
      imageText[images.value], buildText[visual.value],
      'Wait for my feedback before building. When I ask, use the Tato creative guides and project script to build and test my chosen version. Send me Play.html with the controls and check my chosen platforms.'
    ];
    output.value = sections.filter(Boolean).join('\n\n');
    ready.hidden = false;
    status.textContent = pt ? 'Copie o texto e cole em uma nova conversa com seu assistente.' : 'Copy this into a new chat with your assistant.';
    output.focus({preventScroll:true});
    ready.scrollIntoView({block:'nearest'});
  });
  one('#copy').addEventListener('click', async () => {
    try {
      await navigator.clipboard.writeText(output.value);
      status.textContent = pt ? 'Copiado! Cole no seu assistente de IA.' : 'Copied! Paste it into your AI assistant.';
    } catch {
      output.focus();
      output.select();
      status.textContent = pt ? 'O texto está selecionado. Use a opção Copiar do dispositivo.' : 'Your prompt is selected. Use Copy on your device.';
    }
  });
  one('#save').addEventListener('click', () => {
    const url = URL.createObjectURL(new Blob([output.value + '\n'], {type:'text/plain;charset=utf-8'}));
    const a = document.createElement('a');
    a.href = url;
    a.download = pt ? 'minha-ideia-de-jogo.txt' : 'my-tato-game-idea.txt';
    a.click();
    setTimeout(() => URL.revokeObjectURL(url), 30000);
  });
})();
