'use strict';
const $ = selector => document.querySelector(selector);
const packet = JSON.parse($('#tato-packet').textContent);
const { plan, changes, lastMessage } = packet;
const initial = JSON.parse($('#tato-feedback').textContent);
const topics = plan.topics;
const core = topics.filter(topic => topic.core);
const extras = topics.filter(topic => !topic.core);
const narrow = matchMedia('(max-width:760px)');
const ids = topics.map(topic => topic.id);
const language = plan.language;
const t = (english, portuguese) => language === 'pt-BR' ? portuguese : english;
const esc = value => String(value ?? '').replace(/[&<>"']/g, c => ({
  '&':'&amp;', '<':'&lt;', '>':'&gt;', '"':'&quot;', "'":'&#39;'
})[c]);
const num = value => String(value).padStart(2, '0');
const decisions = {
  agree: t('Agree', 'Concordo'), disagree: t('Disagree', 'Discordo'),
  discuss: t('Discuss', 'Discutir'), defer: t('Decide later', 'Adiar'),
  alternative: t('I prefer the alternative', 'Prefiro a alternativa')
};
const labels = {
  agree: t('Agreed', 'Aprovado'), disagree: t('Disagreed', 'Rejeitado'),
  discuss: t('Discuss', 'Discutir'), defer: t('Deferred', 'Adiado'),
  alternative: t('Alternative', 'Alternativa'), '': t('Open', 'Em aberto')
};
const icons = {
  vision:'M2 12Q12-3 22 12Q12 27 2 12ZM15 12a3 3 0 1 1-6 0a3 3 0 1 1 6 0',
  loop:'M3 11V9a5 5 0 0 1 5-5h11m-4-3 4 3-4 4M21 13v2a5 5 0 0 1-5 5H5m4 3-4-3 4-4',
  controls:'M6 6h12q2 0 3 5l1 6q-1 5-6-1H8q-5 6-6 1l1-6q1-5 3-5zM6 11h4m-2-2v4m7-1h.1M18 10h.1',
  playtest:'M5 22V3m0 1c6-4 8 3 15 0v10c-7 3-9-4-15 0',
  world:'M12 6C8 3 5 3 2 4v15c3-1 6-1 10 2c4-3 7-3 10-2V4c-3-1-6-1-10 2v15',
  systems:'M4 20v-5h4v-4h5V7h4V3h4v17z',
  art:'M12 3a9 9 0 1 0 0 18c4 0-3-6 4-6c8 0 6-12-4-12zM7 12h.1M9 8h.1M13 7h.1M17 10h.1',
  motion:'m10 4 2.3 6.7L19 13l-6.7 2.3L10 22l-2.3-6.7L1 13l6.7-2.3zM19 1v6m-3-3h6m-2 13v4m-2-2h4',
  audio:'M9 17V5l12-2v12M9 9l12-2M9 17a3.5 3 0 1 1-7 0a3.5 3 0 1 1 7 0m12-2a3.5 3 0 1 1-7 0a3.5 3 0 1 1 7 0',
  ui:'M4 4h16a1 1 0 0 1 1 1v14a1 1 0 0 1-1 1H4a1 1 0 0 1-1-1V5a1 1 0 0 1 1-1zM3 9h18M9 9v11',
  assets:'m12 2 9 5v10l-9 5-9-5V7zM3 7l9 5 9-5M12 12v10M8 5l9 5',
  tools:'M21 4l-5 5-2-2 5-5a6 6 0 0 0-8 7l-8 8q-3 5 2 5l9-9a6 6 0 0 0 7-9z',
  agree:'m4.5 12 5 5 10-10',
  disagree:'m6 6 12 12M18 6 6 18',
  discuss:'M21 11a9 8 0 0 1-9 8l-4-.6-5 2.2 1.4-5.3A9 8 0 1 1 21 11Z',
  defer:'M21 12a9 9 0 1 1-18 0a9 9 0 1 1 18 0M12 7v5l3 2',
  arrow:'M4 12h16m-7-7 7 7-7 7', back:'M20 12H4m7-7-7 7 7 7',
  go:'m9 6 6 6-6 6', menu:'M3 6h18M3 12h18M3 18h18',
  save:'M12 2v13m-5-5 5 5 5-5M4 15v4q0 2 2 2h12q2 0 2-2v-4',
  share:'m2 10 20-8-8 20-3-9zM11 13 22 2',
  why:'M9 17h6m-5 4h4M9 14C3 10 5 2 12 2s9 8 3 12',
  branch:'M5 2v13q0 5 5 5h10m-4-4 4 4-4 3M5 12l6-6h9m-4-4 4 4-4 4',
  target:'M21 12a9 9 0 1 1-18 0a9 9 0 1 1 18 0M16 12a4 4 0 1 1-8 0a4 4 0 1 1 8 0M12 12h.1',
  help:'M22 12a10 10 0 1 1-20 0a10 10 0 1 1 20 0M9 9a3 3 0 1 1 5 2l-2 2v1m0 3h.01',
  note:'M13 5H4v16h16v-9m1-7-3-3-10 10-1 4 4-1z',
  copy:'M8 8h13v13H8zM3 15V3h12',
  list:'M9 6h12M9 12h12M9 18h12M3 6h.5M3 12h.5M3 18h.5',
  local:'M12 2 4 5v6q0 7 8 11 8-4 8-11V5zM8.5 11l2.5 2.5 5-5'
};
function icon(name) {
  if (name === 'alternative') name = 'branch';
  return `<svg viewBox="0 0 24 24" class="i" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="${Object.hasOwn(icons, name) ? icons[name] : icons.note}"/></svg>`;
}

let feedback = initial;
const styles = plan.styles || [];
const buildLabels = {
  blocks:t('Blocks first','Blocos primeiro'),
  graphics:t('Graphics from the start','Com arte desde o início'),
  undecided:t('Choose the first look','Escolha o visual inicial')
};
const sources = {
  generate:t('Ask AI for examples','Pedir exemplos à IA'),
  provide:t('I’ll send references','Vou enviar referências'),
  description:t('Use my description','Usar minha descrição')
};
const needsLook = () => styles.length > 0 && feedback.firstBuild === 'graphics' && feedback.style === 'undecided';
const waitingForArt = () => needsLook() || ['generate','provide'].includes(feedback.style);
const needsBuild = () => feedback.firstBuild === 'undecided';
const firstEdit = ids.find(id => Object.hasOwn(changes, id));
let current = ids.includes(document.documentElement.dataset.start) ? document.documentElement.dataset.start : firstEdit || ids[0];
let filter = 'all';
let storage = true;
let dirty = false;
let timer;
const fileId = document.documentElement.dataset.copy || 'original';
const storageKey = ['tato-studio', location.pathname, initial.project, initial.revision, initial.round, fileId].join(':');
function validDraft(d) {
  return d?.version === 1 && d.project === initial.project && d.revision === initial.revision &&
    [undefined, ...Object.keys(buildLabels)].includes(d.firstBuild) &&
    [undefined, 'undecided', ...Object.keys(sources), ...styles.map(item => item.id)].includes(d.style) &&
    d.round === initial.round && d.answers && typeof d.answers === 'object' && !Array.isArray(d.answers) &&
    ['', 'revise', 'prototype'].includes(d.next) && typeof d.message === 'string' &&
    Object.entries(d.answers).every(([id,a]) => ids.includes(id) && typeof a?.note === 'string' &&
      typeof a.decision === 'string' && Object.hasOwn(labels, a.decision));
}
try {
  const draft = JSON.parse(localStorage.getItem(storageKey) || 'null');
  if (validDraft(draft)) { feedback = draft; dirty = true; }
} catch { storage = false; }
feedback.firstBuild ??= 'undecided';
feedback.style ??= 'undecided';
const answer = id => feedback.answers[id] || {decision:'', note:''};
const missing = () => core.filter(topic => answer(topic.id).decision !== 'agree');
const count = () => topics.filter(topic => answer(topic.id).decision).length;
const statusLabel = id => labels[answer(id).decision];
const reviewLabel = t('Review & share', 'Revisar e enviar');
const saveLabel = t('Save HTML', 'Salvar HTML');
const round = t('Round', 'Rodada') + ' ' + num(initial.round);
function notify(text) {
  $('#toast').textContent = text;
  $('#toast').classList.add('visible');
  clearTimeout(timer);
  timer = setTimeout(() => $('#toast').classList.remove('visible'), 4400);
}
function saveState() {
  const label = !storage ? t('Save a copy to keep edits', 'Salve uma cópia para manter as edições') :
    dirty ? t('Draft on this device', 'Rascunho neste dispositivo') :
    fileId === 'original' ? t('Offline review', 'Revisão offline') : t('Saved copy', 'Cópia salva');
  $('#save-state').innerHTML = icon('local') + label;
}
function changed() {
  // A topic edit clears the handoff. An overall message can accompany it.
  dirty = true;
  try { localStorage.setItem(storageKey, JSON.stringify(feedback)); }
  catch { storage = false; }
  saveState();
}
function badge(id) {
  const status = answer(id).decision;
  return `<span class="badge ${status}">${status ? icon(status) : ''}${statusLabel(id)}</span>`;
}
function renderSide() {
  const n = core.length - missing().length;
  const group = (core, label) => {
    const list = topics.filter(topic => topic.core === core);
    if (!list.length) return '';
    return `<section><h2>${label}</h2>${list.map(({id,label}) => {
      const {decision,note} = answer(id);
      const updated = !decision && Object.hasOwn(changes, id);
      const status = updated ? t('Updated proposal','Proposta revisada') : statusLabel(id);
      return `<button class="nav-item" data-do="topic" data-key="${id}" aria-current="${id === current ? 'page' : 'false'}">
        ${icon(id)}<span>${esc(label)}</span><span class="marker ${updated ? 'updated' : decision} ${note ? 'noted' : ''}" title="${status}">
        ${decision ? icon(decision) : ''}<span class="sr">${status}</span></span></button>`;
    }).join('')}</section>`;
  };
  $('#side').innerHTML = `<div class="side-top"><div class="side-heading"><b>${t('Agreements','Aprovações')}</b><span>${n} / ${core.length}</span>
      <button class="icon-button close-menu" data-do="menu" aria-label="${t('Close menu','Fechar menu')}">${icon('disagree')}</button></div>
      <progress max="${core.length}" value="${n}" aria-label="${t('First playtest agreements','Aprovações do primeiro teste')}"></progress></div>
    <nav aria-label="${t('Design topics','Tópicos do projeto')}">
      ${group(true,t('First playtest','Primeiro teste'))}
      ${group(false,t('Full game · optional','Jogo completo · opcional'))}
      <section class="nav-foot"><button class="nav-item" data-do="review" aria-current="${current === 'review' ? 'page' : 'false'}">${icon('list')}${t('Your review','Sua revisão')}</button></section>
    </nav>
    <button class="help" data-do="help">${icon('help')}${t('How to share feedback','Como enviar comentários')}</button>`;
}

function cover(index) {
  if (index) return `<section class="pitch strip"><h1>${esc(plan.title)}</h1>
    <button data-do="pitch">${t('Idea & loop','Ideia e ciclo')} ${icon('loop')}</button></section>`;
  const idea = Array.from(plan.idea);
  const long = plan.coverLine || idea.length > 200 || plan.idea.split('\n').length > 4;
  const short = plan.coverLine || idea.slice(0,175).join('').replace(/\s+/g, ' ').trim() + '…';
  const pitch = long ? esc(short) + ` <button data-do="pitch">${t('Read full idea','Ler ideia completa')}</button>` : esc(plan.idea);
  return `<section class="pitch"><div class="sky">${$('#art').innerHTML}</div>
    <div class="story"><div class="overline"><span class="dot"></span>${esc(plan.theme?.name || t('Your game idea', 'Sua ideia'))}<i></i>${round}</div>
    <h1>${esc(plan.title)}</h1><p>${pitch}</p></div></section>
    <div class="beats"><span>${icon('loop')}${t('Core loop','Ciclo de jogo')}</span>
    <ol>${plan.loop.map((part, i) => `<li>${i ? icon('arrow') : ''}${esc(part)}</li>`).join('')}</ol></div>`;
}
function prior(topic) {
  const previous = changes[topic.id];
  if (!previous && !topic.reply) return '';
  return `<aside class="iteration"><strong>${t('Updated proposal','Proposta revisada')}</strong>
    ${topic.reply ? `<p>${esc(topic.reply)}</p>` : ''}
    ${previous ? `<details><summary>${t('Compare the last round','Comparar com a rodada anterior')}</summary>
    <p>${esc(previous.proposal)}</p>
    ${previous.answer ? `<p><b>${labels[previous.answer.decision]}</b> ${esc(previous.answer.note)}</p>` : ''}</details>` : ''}</aside>`;
}
function section(name, title, text) {
  return `<section class="point ${name}"><span class="symbol">${icon(name)}</span>
    <div><h3>${title}</h3><p>${esc(text)}</p></div></section>`;
}
function directions(topic) {
  const colors = (topic.palette || []).map(color => `<li>
    <span style="background:${color.hex}"></span>
    <b>${esc(color.role)}</b><code>${color.hex}</code></li>`).join('');
  const refs = (topic.references || []).map(ref =>
    `<p><strong>${esc(ref.name)}</strong> · ${esc(ref.lesson)}</p>`).join('');
  return (colors ? `<ul class="palette">${colors}</ul>` : '') +
    (refs ? `<section class="point references"><span class="symbol">${icon('world')}</span>
      <div><h3>${t('References','Referências')}</h3>${refs}</div></section>` : '');
}
function steps(index) {
  const end = index === topics.length - 1;
  const lastCore = topics[index] === core[core.length - 1] && !end;
  return `<div class="steps"><button class="button secondary" data-do="prev" ${index===0?'disabled':''}
    aria-label="${t('Previous topic','Tópico anterior')}">${icon('back')}</button>
    <button class="button primary" data-do="${lastCore ? 'review' : 'next'}">${end || lastCore ? reviewLabel : t('Next topic','Próximo tópico')}${icon('arrow')}</button></div>
    ${lastCore ? `<button class="text-button explore" data-do="next">${t('Explore optional topics','Ver tópicos opcionais')}${icon('arrow')}</button>` : ''}`;
}
function counter(topic) {
  const group = topic.core ? core : extras;
  const label = topic.core ? t('First playtest','Primeiro teste') : t('Optional','Opcional');
  return `<div class="topic-kicker"><span>${label} · ${group.indexOf(topic)+1}/${group.length}</span>${esc(topic.label)}</div>`;
}
function topicPage() {
  const index = ids.indexOf(current);
  const topic = topics[index];
  const {note,decision} = answer(current);
  return `${cover(index)}${!index || current === 'art' ? `<button class="look-link" data-do="look">
    ${icon('art')}<span>${needsBuild() ? t('Play with blocks or start with graphics?', 'Testar com blocos ou começar com arte?') : buildLabels[feedback.firstBuild]}</span>
    <b>${styles.length ? t('Compare images','Comparar imagens') : t('Style options','Opções de estilo')} ${icon('go')}</b></button>` : ''}
    <div class="columns"><article class="proposal">
    ${counter(topic)}
    <h2>${esc(topic.question)}</h2>
    ${topic.fromPlayer && (index || topic.fromPlayer !== plan.idea) ? `<details class="quote" ${narrow.matches ? '' : 'open'}>
      <summary>${t('In your words','Nas suas palavras')}</summary><blockquote>${esc(topic.fromPlayer)}</blockquote></details>` : ''}
    ${prior(topic)}
    <p class="recommendation">${esc(topic.proposal)}</p>
    ${directions(topic)}
    <details class="reasoning" ${!narrow.matches || decision === 'alternative' ? 'open' : ''}>
      <summary>${t('See the alternative, reasons & test','Ver alternativa, motivos e teste')}</summary>
      ${section('branch',t('Another direction','Outra direção'),topic.alternative)}
      ${section('why',t('Why try it','Por que experimentar'),topic.why)}
      ${section('target',t('How to test it','Como testar'),topic.test)}
    </details>
    </article>
    <aside class="decision card" aria-label="${t('Your response','Sua resposta')}">
      <div class="answer-heading"><h2>${t('Your take','Sua opinião')}</h2>
      <button data-do="clear" class="text-button" ${decision?'':'hidden'}>${t('Clear choice','Limpar escolha')}</button></div>
      <div class="choices" role="group" aria-label="${t('Choose a response','Escolha uma resposta')}">
        ${Object.entries(decisions).map(([key,label]) => `<button class="choice ${key}" data-do="decide" data-key="${key}" aria-pressed="${decision===key}">${icon(key)}${label}</button>`).join('')}
      </div>
      <label for="note">${t('Your note','Seu comentário')} <span>${t('Optional','Opcional')}</span></label>
      <textarea id="note" maxlength="8000" rows="4" placeholder="${t('What would you change, keep or ask?','O que quer mudar, manter ou perguntar?')}">${esc(note)}</textarea>
      ${steps(index)}
    </aside></div>`;
}

function rows() {
  return topics.filter(({id, core}) => filter === 'all' ||
    (filter === 'updated' && Object.hasOwn(changes, id)) ||
    (filter === 'focus' && core && answer(id).decision !== 'agree') ||
    (filter === 'notes' && answer(id).note.trim()) ||
    (filter === 'other' && answer(id).decision !== 'agree'))
    .map(({id, label, proposal, alternative}) => `<button class="row" data-do="topic" data-key="${id}">
      <div class="line"><b>${esc(label)}</b>${badge(id)}${icon('go')}</div>
      <p>${esc(answer(id).decision === 'alternative' ? alternative : proposal)}</p>
      ${answer(id).note ? `<blockquote>${esc(answer(id).note)}</blockquote>` : ''}</button>`).join('') ||
      `<p class="empty">${t('No matching topics.','Nenhum tópico nesta seleção.')}</p>`;
}
function lookPanel() {
  const option = (key, detail) => `<button class="build-option" data-do="build" data-key="${key}" aria-pressed="${feedback.firstBuild===key}">
    <span>${icon(key==='blocks'?'assets':'art')}${buildLabels[key]} ${icon('agree')}</span>${detail}</button>`;
  const board = styles.map(item=>`<article class="style-card">
    <button class="enlarge" data-do="enlarge" data-key="${esc(item.id)}" aria-label="${t('Enlarge','Ampliar')} ${esc(item.label)}">
      <img src="${esc(item.image)}" alt="${esc(item.label)}"><span aria-hidden="true">⤢</span></button>
    <button class="swatch" data-do="style" data-key="${esc(item.id)}" aria-pressed="${feedback.style===item.id}">
      ${icon('agree')} ${esc(item.label)}</button><p>${esc(item.description)}</p></article>`).join('');
  return `<section class="look-panel card" id="look" tabindex="-1" aria-labelledby="look-title">
    <h2 id="look-title">${t('What should the first build look like?', 'Como deve ser a primeira versão jogável?')}</h2>
    <div class="build-grid">${option('blocks', t('Test movement, collisions and rules with simple shapes. The first version has no finished art. Add it after you play.',
      'Teste movimento, colisões e regras com formas simples. A primeira versão vem sem arte final. A arte entra depois do teste.'))}
    ${option('graphics', t('Skip the block preview. Play a small scene with characters, scenery and effects in your chosen style. Art takes longer to revise.',
      'Pule o teste com blocos. Jogue uma cena pequena com personagens, cenário e efeitos no estilo escolhido. Ajustar a arte leva mais tempo.'))}</div>
    <h3>${t('Which look fits your game?', 'Qual visual combina com seu jogo?')}</h3>
    <p class="subtle">${board ? t('Open an image to enlarge it. Select its name to choose that direction. These are concepts for the game.',
      'Abra uma imagem para ampliá-la. Selecione o nome para escolher o estilo. São estudos visuais do jogo.') :
      t('Images make styles easier to compare. Would you like your AI to draw a few versions of the same scene?', 'Imagens ajudam a comparar estilos. Quer que a IA crie algumas versões da mesma cena?')}</p>
    ${board ? `<div class="style-grid">${board}</div>` : ''}
    <div class="style-options">${Object.entries(sources).map(([key,label]) =>
      `<button class="swatch" data-do="style" data-key="${key}" aria-pressed="${feedback.style===key}">${icon('agree')} ${label}</button>`).join('')}</div>
    <p class="subtle" id="style-help" role="status">${needsLook() ? t('Select a picture by name or choose “Use my description” to request a build with graphics.',
      'Selecione uma imagem pelo nome ou escolha “Usar minha descrição” para pedir uma versão com arte.') :
      waitingForArt() ? t('Send your review in chat. Choose a look together before asking for a build. This offline page cannot create images or send files.',
      'Envie sua revisão no chat. Escolham o visual antes de pedir a primeira versão. Esta página offline não gera imagens nem envia arquivos.') :
      t('You can also describe a mix in the notes. Click a choice again to clear it.', 'Você também pode descrever uma mistura nas notas. Clique de novo para desfazer a escolha.')}</p>
    </section>`;
}
function handoff() {
  const open = missing();
  const blocked = open.length > 0 || needsBuild() || waitingForArt();
  const nextLabel = feedback.firstBuild==='graphics' ? t('Request a build with art','Pedir versão com arte') :
    feedback.firstBuild==='blocks' ? t('Request a block test','Pedir teste com blocos') : t('Request a first build','Pedir primeira versão');
  return `<h2>${t('What happens next?','E agora?')}</h2>
    <div class="handoff">
      <button class="secondary button" data-do="handoff" data-key="revise" aria-pressed="${feedback.next === 'revise'}">${icon('discuss')}${t('Revise together','Revisar em conjunto')}</button>
      <button class="secondary button" data-do="handoff" data-key="prototype" aria-pressed="${feedback.next === 'prototype'}" ${blocked?'disabled':''}>${icon('playtest')}${nextLabel}</button>
    </div>
    ${needsBuild() || waitingForArt() ? `<button class="text-button" data-do="look">${needsBuild()?buildLabels.undecided:t('Review images first','Revisar imagens primeiro')} ${icon('go')}</button>` : ''}
    <p class="subtle">${open.length ? t('You can share now. Agree on the first-playtest topics to request a build here.',
      'Já é possível enviar. Para pedir um protótipo, aprove os tópicos do primeiro teste.') :
      needsLook() ? t('Choose a look or use your description before requesting graphics.', 'Escolha o visual ou use sua descrição antes de pedir uma versão com arte.') :
      waitingForArt() ? t('Return this review to the assistant to continue with images.', 'Envie esta revisão ao assistente para continuar com imagens.') :
      t('You can share feedback at any time. Save and send your request in chat.', 'Você pode comentar a qualquer hora. Salve e envie o pedido no chat.')}</p>
    ${blocked ? `<div class="pending">${open.map(topic =>
      `<button class="text-button" data-do="topic" data-key="${topic.id}">${esc(topic.label)}${icon('go')}</button>`).join('')}</div>` : ''}`;
}
function reviewPage() {
  const agreed = topics.filter(topic => answer(topic.id).decision === 'agree').length;
  const filters = {all:t('All','Tudo'), focus:t('Open for playtest','Pendentes do teste'),
    other:t('Unresolved','Pendentes'), notes:t('Notes','Comentários')};
  if (firstEdit) filters.updated = t('Updated','Revisados');
  return `<div class="summary-heading">
    <div class="topic-kicker">${esc(plan.title)} · ${round}</div>
    <h1>${t('Your review','Sua revisão')}</h1>
    <p>${agreed} ${t('agreed','aprovados')} · ${count() - agreed} ${t('to revisit','a rever')} · ${topics.length - count()} ${t('open','em aberto')}</p>
    </div>${lookPanel()}<div class="columns summary">
    <section><div class="filters">${Object.entries(filters).map(([key, label]) =>
      `<button class="filter" aria-pressed="${filter===key}" data-do="filter" data-key="${key}">${label}</button>`).join('')}</div>
      <div id="rows">${rows()}</div></section>
    <aside class="card decision handover">
      ${handoff()}
      ${lastMessage ? `<details><summary>${t('Your last message','Sua última mensagem')}</summary><p>${esc(lastMessage)}</p></details>` : ''}
      <label for="message">${t('Anything else?','Algo mais?')}</label>
      <textarea id="message" rows="3" maxlength="8000" placeholder="${t('Anything missing or misunderstood?','Faltou algo? O que devemos rever?')}">${esc(feedback.message)}</textarea>
      <h3>${t('Return your feedback','Envie sua revisão')}</h3>
      <p class="subtle">${t('Send the saved HTML or the smaller JSON file in your chat, or paste your feedback. Nothing is sent automatically.',
        'Envie o HTML salvo ou o arquivo JSON menor no chat. Você também pode colar sua revisão. Nada é enviado automaticamente.')}</p>
      <div class="returns">
        <button class="button accent" data-do="save">${icon('save')}${saveLabel}</button>
        <button class="button secondary" data-do="export">${icon('save')}${t('Export JSON','Exportar JSON')}</button>
        <button class="button text-button" data-do="copy">${icon('copy')}${t('Copy for chat','Copiar para o chat')}</button>
      </div>
    </aside></div>`;
}
function render() {
  renderSide();
  $('#workspace').innerHTML = current === 'review' ? reviewPage() : topicPage();
}
narrow.addEventListener('change', () => {
  for (const item of document.querySelectorAll('.quote, .reasoning')) {
    item.open = !narrow.matches || (item.matches('.reasoning') && answer(current).decision === 'alternative');
  }
});
function navigate(id) {
  current = id;
  if (id === 'review') filter = 'all';
  closeMenu();
  render();
  $('#workspace').focus({preventScroll:true});
  window.scrollTo({top:0, behavior:'instant'});
  const active = $('.nav-item[aria-current="page"]');
  if (active && !compact.matches) active.scrollIntoView({block:'nearest'});
}
function choose(decision) {
  const updated = {...answer(current),decision};
  if (updated.decision || updated.note) feedback.answers[current] = updated;
  else delete feedback.answers[current];
  feedback.next = '';
  changed();
  renderSide();
  for (const choice of document.querySelectorAll('.choice')) {
    choice.setAttribute('aria-pressed', String(choice.dataset.key === decision));
  }
  $('[data-do="clear"]').hidden = !decision;
  if (decision === 'alternative') $('.reasoning').open = true;
}
function onInput(event) {
  const field = event.target;
  if (field.id === 'message') feedback.message = field.value;
  else if (field.id === 'note') {
    const old = answer(current);
    const updated = {...old, note:field.value};
    if (updated.decision || updated.note) feedback.answers[current] = updated;
    else delete feedback.answers[current];
    if (Boolean(old.note) !== Boolean(field.value)) renderSide();
    feedback.next = '';
  } else return;
  changed();
}

function dialog(title, body) {
  const el = $('#help');
  el.innerHTML = `<div class="dialog-heading"><h2 id="dialog-title">${title}</h2>
    <button data-do="close" class="icon-button" aria-label="${t('Close','Fechar')}">${icon('disagree')}</button></div>${body}`;
  el.showModal();
}
function help() {
  dialog(t('Share your review','Envie sua revisão'), `<ol>
    <li>${t('Agree, disagree, discuss, defer or choose the alternative. A note by itself is fine.',
      'Concorde, discorde, discuta, adie ou escolha a alternativa. Se quiser, deixe só um comentário.')}</li>
    <li>${t('Open Review & share to check your decisions. Choose whether to revise together or request a first playable prototype.',
      'Abra Revisar e enviar para conferir suas decisões. Escolha se quer revisar em conjunto ou pedir um protótipo jogável.')}</li>
    <li>${t('Save HTML downloads a new copy with your notes. Reopen the download to continue, or attach it in chat. You can also export JSON or copy the feedback.',
      'Salvar HTML baixa uma nova cópia com seus comentários. Reabra o arquivo para continuar ou anexe-o no chat. Você também pode exportar JSON ou copiar a revisão.')}</li>
    </ol><p class="subtle">${t('This page works offline. A browser draft can be lost if you move the file or clear site data. Only a downloaded copy travels with you.',
      'Esta página funciona offline. O rascunho do navegador pode se perder ao mover o arquivo ou limpar os dados. Guarde uma cópia baixada.')}</p>
    <button class="button primary" data-do="close">${t('Got it','Entendi')}</button>`);
}
function download(jsonOnly) {
  const stamp = new Date().toISOString().replace(/\D/g,'').slice(0,17);
  const slug = plan.title.replace(/[^\p{L}\p{N}]+/gu,'-').slice(0,60) || 'Tato';
  let content;
  if (jsonOnly) content = JSON.stringify(feedback,null,2);
  else {
    // Rebuild the view from plain data when the copy opens, never from
    // transient form values or markup contributed by a reviewer.
    const root = document.documentElement.cloneNode(true);
    root.dataset.copy = stamp;
    root.dataset.start = current === 'review' ? ids[0] : current;
    root.classList.remove('menu-open');
    for (const name of ['side','workspace','help','toast']) root.querySelector('#'+name).replaceChildren();
    root.querySelector('#toast').classList.remove('visible');
    root.querySelector('#help').removeAttribute('open');
    root.querySelector('#shade').hidden = true;
    root.querySelector('#tato-feedback').textContent = JSON.stringify(feedback)
      .replace(/</g, '\\u003c').replace(/>/g, '\\u003e').replace(/&/g, '\\u0026');
    content = '<!doctype html>\n' + root.outerHTML;
  }
  const file = new Blob([content],{type:jsonOnly ? 'application/json' : 'text/html;charset=utf-8'});
  const url = URL.createObjectURL(file);
  const anchor = document.createElement('a');
  anchor.href = url;
  anchor.download = `${slug}-review-${num(initial.round)}-${stamp}.${jsonOnly ? 'json' : 'html'}`;
  document.body.append(anchor);
  anchor.click();
  anchor.remove();
  setTimeout(() => URL.revokeObjectURL(url), 60000);
  notify(t('Download requested. Attach the new file in your chat.', 'Download solicitado. Anexe o novo arquivo no chat.'));
}
async function copy() {
  const text = JSON.stringify(feedback,null,2);
  try {
    await navigator.clipboard.writeText(text);
    notify(t('Feedback copied. Paste it into your chat.', 'Revisão copiada. Cole no chat.'));
  } catch {
    dialog(t('Copy this feedback','Copie esta revisão'), `<textarea id="copy" readonly rows="10">${esc(text)}</textarea>`);
    $('#copy').select();
  }
}
const compact = window.matchMedia('(max-width: 1000px)');
function menu(open) {
  document.documentElement.classList.toggle('menu-open', open);
  $('#menu').setAttribute('aria-expanded',String(open));
  $('#shade').hidden = !open;
  $('#workspace').inert = open;
  $('.top').inert = open;
  if (open) $('.close-menu').focus();
}
function closeMenu() { menu(false); }
compact.addEventListener('change',closeMenu);
document.addEventListener('input', onInput);
document.addEventListener('click',event=>{
  const button = event.target.closest('[data-do]');
  if (!button) return;
  const action = button.dataset.do, key = button.dataset.key;
  const index = ids.indexOf(current);
  if (action === 'topic') navigate(key);
  else if (action === 'next') navigate(ids[index+1] || 'review');
  else if (action === 'prev' && index > 0) navigate(ids[index-1]);
  else if (action === 'review') navigate('review');
  else if (action === 'look') {
    if (current !== 'review') navigate('review');
    $('#look').focus({preventScroll:true});
    $('#look').scrollIntoView({block:'start'});
  }
  else if (action === 'enlarge') {
    const item = styles.find(s => s.id === key);
    dialog(esc(item.label), `<img class="full-style" src="${esc(item.image)}" alt="${esc(item.label)}"><p>${esc(item.description)}</p>`);
  }
  else if (action === 'build' || action === 'style') {
    const field = action === 'build' ? 'firstBuild' : 'style';
    feedback[field] = feedback[field] === key ? 'undecided' : key;
    feedback.next = '';
    changed();
    render();
    $(`[data-do="${action}"][data-key="${CSS.escape(key)}"]`).focus({preventScroll:true});
  }
  else if (action === 'decide') choose(key);
  else if (action === 'clear') { choose(''); $('.choice').focus(); }
  else if (action === 'handoff') {
    if (key === 'prototype' && (missing().length || needsBuild() || waitingForArt())) return;
    feedback.next = feedback.next === key ? '' : key;
    for (const choice of document.querySelectorAll('.handoff button'))
      choice.setAttribute('aria-pressed', String(feedback.next === choice.dataset.key));
    changed();
  }
  else if (action === 'filter') {
    filter = key;
    for (const choice of document.querySelectorAll('.filter'))
      choice.setAttribute('aria-pressed', String(filter === choice.dataset.key));
    $('#rows').innerHTML = rows();
  }
  else if (action === 'save' || action === 'export') download(action === 'export');
  else if (action === 'copy') copy();
  else if (action === 'help') { closeMenu(); help(); }
  else if (action === 'pitch') dialog(t('Your game idea','Sua ideia'),
    `<p class="full-pitch">${esc(plan.idea)}</p><strong>${plan.loop.map(esc).join(' → ')}</strong>`);
  else if (action === 'close') $('#help').close();
  else if (action === 'menu') {
    menu($('#shade').hidden);
    if ($('#shade').hidden) $('#menu').focus();
  }
});
document.addEventListener('keydown',event=>{
  if ((event.ctrlKey || event.metaKey) && event.key.toLowerCase() === 's') {
    event.preventDefault();
    download(false);
  }
  if (event.key === 'Escape' && !$('#shade').hidden) {
    closeMenu();
    $('#menu').focus();
  }
});
$('#save').innerHTML = icon('save') + `<span>${saveLabel}</span>`;
$('#save').setAttribute('aria-label',saveLabel);
$('#save').title = saveLabel+' (Ctrl+S)';
$('#menu').innerHTML = icon('menu');
$('#menu').setAttribute('aria-label',t('Open topics','Abrir tópicos'));
$('#share').innerHTML = icon('share') + `<span>${reviewLabel}</span>`;
$('#share').setAttribute('aria-label',reviewLabel);
if (feedback.next === 'prototype' && (missing().length || needsBuild() || waitingForArt())) feedback.next = '';
closeMenu();
render();
saveState();
