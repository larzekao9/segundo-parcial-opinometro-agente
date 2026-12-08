import {chat} from '../services/api.js';
import {node} from './dom.js';
import {flowStart, flowShow, flowFail} from './flow.js';

const RUTAS = {
  ANALIZAR_RESENA: 'Ruta: analizar reseña (herramienta: modelo del 1er parcial)',
  CONSULTA_DOCUMENTAL: 'Ruta: consulta documental (prompt chaining sobre el manual)',
  ACLARACION: 'Ruta: aclaración (falta información)',
  FUERA_DE_ALCANCE: 'Ruta: fuera de alcance',
  ERROR: 'Ruta: error controlado',
};

// Markdown mínimo y seguro: se construye con nodos DOM (nunca innerHTML).
function inline(parent, text) {
  text.split(/(\*\*[^*]+\*\*)/g).forEach((part) => {
    if (!part) return;
    if (part.startsWith('**') && part.endsWith('**') && part.length > 4) parent.append(node('strong', part.slice(2, -2)));
    else parent.append(document.createTextNode(part));
  });
}

function renderMarkdown(text) {
  const wrap = node('div', '', 'chat-body');
  let list = null;
  text.split('\n').forEach((raw) => {
    const line = raw.trim();
    const item = line.match(/^(\d+)[.)]\s+(.*)$/) || line.match(/^[-*]\s+(.*)$/);
    if (item) {
      const ordered = /^\d/.test(line);
      if (!list || list.tagName !== (ordered ? 'OL' : 'UL')) { list = node(ordered ? 'ol' : 'ul', '', 'chat-list'); wrap.append(list); }
      const li = node('li'); inline(li, item[item.length - 1]); list.append(li);
      return;
    }
    list = null;
    if (!line) return;
    const p = node('p'); inline(p, line); wrap.append(p);
  });
  return wrap;
}

function sentimentBadge(text) {
  const m = text.match(/^\s*Sentimiento:\s*(Positivo|Negativo)\s*(?:\(([^)]*)\))?/i);
  if (!m) return null;
  const positive = m[1].toLowerCase() === 'positivo';
  const badge = node('div', '', `sentiment-badge ${positive ? 'pos' : 'neg'}`);
  badge.append(node('span', positive ? '☺' : '☹', 'sb-face'), node('strong', m[1]));
  if (m[2]) badge.append(node('span', m[2], 'sb-conf'));
  return {badge, rest: text.slice(m[0].length).replace(/^[\s.]+/, '')};
}

function addMessage(log, role, text, extra) {
  const row = node('div', '', `chat-row ${role}`);
  row.append(node('span', role === 'user' ? 'Tú' : '✳', 'chat-avatar'));
  const box = node('div', '', `chat-msg ${role}`);
  const found = role === 'bot' ? sentimentBadge(text) : null;
  if (found) { box.append(found.badge); if (found.rest) box.append(renderMarkdown(found.rest)); }
  else box.append(renderMarkdown(text));
  if (extra) box.append(extra);
  row.append(box); log.append(row);
  log.scrollTo({top: log.scrollHeight, behavior: 'smooth'});
  return row;
}

function typingRow(log) {
  const row = node('div', '', 'chat-row bot typing');
  row.append(node('span', '✳', 'chat-avatar'));
  const box = node('div', '', 'chat-msg bot');
  const dots = node('div', '', 'typing-dots'); dots.append(node('i'), node('i'), node('i'));
  box.append(dots, node('span', 'El agente está pensando…', 'typing-text'));
  row.append(box); log.append(row); log.scrollTo({top: log.scrollHeight, behavior: 'smooth'});
  return row;
}

function traceDetails(data) {
  const details = node('details', '', 'chat-trace');
  const summary = node('summary');
  summary.append(node('span', '⚙', 'trace-icon'), node('span', RUTAS[data.ruta] || data.ruta, 'trace-route'),
    node('span', `${(data.ms / 1000).toFixed(1)} s`, 'trace-time'));
  details.append(summary);
  const steps = data.traza.map((e) => { const {ts, evento, ...rest} = e; return `${evento}: ${JSON.stringify(rest)}`; });
  details.append(node('pre', steps.join('\n')));
  return details;
}

export function initChat() {
  const form = document.querySelector('#chat-form');
  const input = document.querySelector('#chat-input');
  const log = document.querySelector('#chat-log');
  const send = document.querySelector('#chat-send');
  const status = document.querySelector('#chat-status');
  if (!form) return;
  addMessage(log, 'bot', 'Hola. Puedo analizar el sentimiento de una reseña o consultar el manual de atención al huésped.');
  const autosize = () => { input.style.height = 'auto'; input.style.height = `${Math.min(input.scrollHeight, 160)}px`; };
  input.addEventListener('input', autosize);
  const chips = node('div', '', 'chat-suggestions');
  ["Analiza esta reseña: 'El hotel estaba sucio y NO lo recomiendo para nada'", 'Analiza esta reseña: \'Personal encantador y habitación impecable\'', '¿Cómo respondo a una queja por ruido?'].forEach((t) => {
    const b = node('button', t.length > 48 ? `${t.slice(0, 46)}…` : t, 'chat-chip'); b.type = 'button'; b.title = t;
    b.addEventListener('click', () => { input.value = t; autosize(); input.focus(); }); chips.append(b);
  });
  log.after(chips);
  const submit = async () => {
    const message = input.value.trim();
    if (!message || send.disabled) return;
    addMessage(log, 'user', message); input.value = ''; autosize();
    send.disabled = true; status.textContent = 'El agente está pensando… (puede tardar unos segundos)';
    flowStart();
    const typing = typingRow(log);
    try {
      const data = await chat(message);
      flowShow(data); typing.remove();
      addMessage(log, 'bot', data.respuesta, traceDetails(data)); status.textContent = '';
    } catch (error) {
      flowFail(error.message); typing.remove();
      addMessage(log, 'bot', error.message); status.textContent = '';
    } finally { send.disabled = false; input.focus(); }
  };
  form.addEventListener('submit', (event) => { event.preventDefault(); submit(); });
  input.addEventListener('keydown', (event) => {
    if (event.key === 'Enter' && !event.shiftKey && !event.isComposing) { event.preventDefault(); submit(); }
  });
}
