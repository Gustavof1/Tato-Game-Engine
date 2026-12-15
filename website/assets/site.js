'use strict';

(() => {
  const one = selector => document.querySelector(selector);
  const pt = document.documentElement.lang === 'pt-BR';
  const menu = one('.menu');
  const nav = one('#navigation');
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
  const chapters = [...document.querySelectorAll('.steps details')];
  const illustrations = document.querySelectorAll('.frames img');
  const captions = pt ? [
    ['Revisão do jogo', 'Uma proposta temática no Tato Design Studio'],
    ['Primeiro teste', 'Um salto entre blocos na demo do navegador'],
    ['Cenário final', 'O mesmo salto com a arte ligada']
  ] : [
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
        !confirm(pt ? 'Substituir seu rascunho por este exemplo?' : 'Replace your draft with this example?')) return;
    [idea.value, style.value] = [pitch, look];
    reset();
    idea.focus();
  }));
  form.addEventListener('input', reset);
  form.addEventListener('submit', event => {
    event.preventDefault();
    if (!idea.value.trim()) {
      idea.setCustomValidity(pt ? 'Descreva algo que gostaria de fazer no jogo.' : 'Describe one thing you want to do in your game.');
      idea.reportValidity();
      return;
    }
    const sections = pt ? [
      'Ajude-me a criar um jogo com a Tato Game Engine. Trabalhe em português do Brasil.',
      'Minha ideia\n' + idea.value.trim(),
      style.value.trim() ? 'Estilo e clima\n' + style.value.trim() : '',
      'Se tiver acesso a https://github.com/Gustavof1/Tato-Game-Engine, leia AGENTS.md e comece em uma pasta separada. Sem acesso à engine privada, podemos planejar o jogo aqui na conversa.',
      'Primeiro, faça uma revisão interativa do jogo em HTML. Use a capa, as cores e a linguagem do estilo que descrevi. Mostre uma situação de jogo, os controles, o que testar primeiro e uma alternativa. Quero concordar, discordar e deixar comentários.',
      'Espere minha resposta antes de programar. Depois que concordarmos e a engine estiver disponível, crie e teste um protótipo jogável com formas simples. Quero experimentá-lo antes da produção de arte e som.'
    ] : [
      'Help me design a game with Tato Game Engine.',
      'My idea\n' + idea.value.trim(),
      style.value.trim() ? 'Look and feel\n' + style.value.trim() : '',
      'If you have access to https://github.com/Gustavof1/Tato-Game-Engine, read AGENTS.md and start in a separate game folder. If you cannot access the private engine, we can still design the game together in chat.',
      'First, give me an interactive HTML game design review. Match its cover, tone and colors to the style I described. Include a moment of play, controls, what to test first and a meaningful alternative. Let me agree, disagree and leave notes.',
      'Wait for my feedback before building. Once we agree and the engine is available, build and test a small playable prototype with simple shapes. Let me try it before producing final art and sound.'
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
