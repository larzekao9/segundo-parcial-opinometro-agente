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

function addMessage(log, role, text, extra) {
  const box = node('div', '', `chat-msg ${role}`);
  box.append(node('p', text));
  if (extra) box.append(extra);
  log.append(box); log.scrollTop = log.scrollHeight;
}

function traceDetails(data) {
  const details = node('details', '', 'chat-trace');
  details.append(node('summary', `${RUTAS[data.ruta] || data.ruta} · ${(data.ms / 1000).toFixed(1)} s`));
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
  const submit = async () => {
    const message = input.value.trim();
    if (!message || send.disabled) return;
    addMessage(log, 'user', message); input.value = '';
    send.disabled = true; status.textContent = 'El agente está pensando… (puede tardar unos segundos)';
    flowStart();
    try {
      const data = await chat(message);
      flowShow(data);
      addMessage(log, 'bot', data.respuesta, traceDetails(data)); status.textContent = '';
    } catch (error) {
      flowFail(error.message);
      addMessage(log, 'bot', error.message); status.textContent = '';
    } finally { send.disabled = false; input.focus(); }
  };
  form.addEventListener('submit', (event) => { event.preventDefault(); submit(); });
  input.addEventListener('keydown', (event) => {
    if (event.key === 'Enter' && (event.ctrlKey || event.metaKey)) { event.preventDefault(); submit(); }
  });
}
