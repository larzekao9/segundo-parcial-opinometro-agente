// Diagrama del flujo del agente: se enciende con la traza real que devuelve /agent/chat.
const NS = 'http://www.w3.org/2000/svg';
const W = 140, H = 66;

const NODES = {
  usuario: {x: 10, y: 190, t: 'Usuario', d: 'Mensaje en lenguaje natural'},
  harness: {x: 180, y: 190, t: 'Harness', d: 'Valida · máx. 6 pasos · log'},
  router: {x: 350, y: 190, t: 'Router', d: 'Patrón 7 · el LLM elige ruta'},
  tool: {x: 530, y: 30, t: 'Herramienta', d: 'Tool use · modelo 1er parcial'},
  llm_a: {x: 700, y: 30, t: 'LLM redacta', d: 'Respuesta sugerida'},
  consulta: {x: 530, y: 140, t: '1 · Consulta', d: 'LLM formula la búsqueda'},
  recupera: {x: 700, y: 140, t: '2 · Recuperar', d: 'Manual de atención'},
  cita: {x: 870, y: 140, t: '3 · Redactar', d: 'LLM responde y cita'},
  aclaracion: {x: 530, y: 250, t: 'Aclaración', d: 'Pide el dato faltante'},
  rechazo: {x: 530, y: 345, t: 'Rechazo', d: 'Fuera de alcance'},
};
const EDGES = [
  ['usuario', 'harness'], ['harness', 'router'], ['router', 'tool'], ['router', 'consulta'],
  ['router', 'aclaracion'], ['router', 'rechazo'], ['tool', 'llm_a'], ['consulta', 'recupera'], ['recupera', 'cita'],
];
const FIRST = {ANALIZAR_RESENA: 'tool', CONSULTA_DOCUMENTAL: 'consulta', ACLARACION: 'aclaracion', FUERA_DE_ALCANCE: 'rechazo'};

let svg, nodeEls = {}, edgeEls = {}, answerBar, stepsList, stateLabel, token = 0, visited = new Set();

function el(tag, attrs = {}, text) {
  const e = document.createElementNS(NS, tag);
  for (const [k, v] of Object.entries(attrs)) e.setAttribute(k, v);
  if (text !== undefined) e.textContent = text;
  return e;
}
const cut = (s, n = 26) => (String(s).length > n ? `${String(s).slice(0, n - 1)}…` : String(s));

function build(host) {
  svg = el('svg', {viewBox: '0 0 1030 500', role: 'img', 'aria-label': 'Diagrama del flujo del agente', class: 'flow-svg'});
  svg.append(el('rect', {x: 518, y: 126, width: 504, height: 90, rx: 10, class: 'flow-group'}));
  svg.append(el('text', {x: 530, y: 120, class: 'flow-group-label'}, 'PATRÓN 4 · PROMPT CHAINING'));
  EDGES.forEach(([a, b]) => {
    const x1 = NODES[a].x + W, y1 = NODES[a].y + H / 2, x2 = NODES[b].x, y2 = NODES[b].y + H / 2;
    const p = el('path', {d: `M${x1} ${y1} C${x1 + 18} ${y1}, ${x2 - 18} ${y2}, ${x2} ${y2}`, class: 'flow-edge', 'marker-end': 'url(#flow-arrow)'});
    edgeEls[`${a}-${b}`] = p; svg.append(p);
  });
  const defs = el('defs');
  const marker = el('marker', {id: 'flow-arrow', viewBox: '0 0 8 8', refX: 7, refY: 4, markerWidth: 7, markerHeight: 7, orient: 'auto'});
  marker.append(el('path', {d: 'M0 0 L8 4 L0 8 z', class: 'flow-arrow'}));
  defs.append(marker); svg.prepend(defs);
  for (const [id, n] of Object.entries(NODES)) {
    const g = el('g', {class: 'fnode', transform: `translate(${n.x} ${n.y})`});
    g.append(el('rect', {width: W, height: H, rx: 8}), el('text', {x: 12, y: 21, class: 'ft'}, n.t),
      el('text', {x: 12, y: 38, class: 'fd'}, n.d), el('text', {x: 12, y: 56, class: 'fv'}, ''));
    nodeEls[id] = g; svg.append(g);
  }
  answerBar = el('g', {class: 'fnode fanswer', transform: 'translate(10 436)'});
  answerBar.append(el('rect', {width: 1010, height: 48, rx: 8}), el('text', {x: 14, y: 21, class: 'ft'}, 'Respuesta final'),
    el('text', {x: 14, y: 38, class: 'fv'}, 'Texto + ruta + traza de ejecución'));
  svg.append(answerBar);
  host.append(svg);
}

function setNode(id, state, value) {
  const g = id === 'respuesta' ? answerBar : nodeEls[id];
  if (!g) return;
  g.classList.remove('active', 'done', 'error');
  if (state) g.classList.add(state);
  if (value !== undefined) g.querySelector('.fv').textContent = cut(value, id === 'respuesta' ? 110 : 24);
  if (state) visited.add(id);
  refreshEdges();
}
function refreshEdges() {
  for (const [key, path] of Object.entries(edgeEls)) {
    const [a, b] = key.split('-');
    const on = visited.has(a) && visited.has(b);
    path.classList.toggle('on', on);
    path.classList.toggle('bad', on && nodeEls[b].classList.contains('error'));
  }
}

export function flowReset() {
  token++; visited = new Set();
  Object.values(nodeEls).forEach((g) => { g.classList.remove('active', 'done', 'error'); g.querySelector('.fv').textContent = ''; });
  answerBar.classList.remove('active', 'done', 'error'); answerBar.querySelector('.fv').textContent = 'Texto + ruta + traza de ejecución';
  refreshEdges(); stepsList.replaceChildren(); stateLabel.textContent = 'ESPERANDO MENSAJE';
}

export function flowStart() {
  flowReset();
  ['usuario', 'harness'].forEach((id) => setNode(id, 'done'));
  setNode('router', 'active', 'decidiendo…');
  stateLabel.textContent = 'EL AGENTE ESTÁ DECIDIENDO…';
}

export function flowFail(message) {
  token++; setNode('respuesta', 'error', message); stateLabel.textContent = 'ERROR';
}

// Convierte cada evento de la traza en cambios de nodos y una línea explicativa.
function describe(e, ctx) {
  switch (e.evento) {
    case 'mensaje_usuario':
      return {text: 'El harness valida el mensaje (no vacío, longitud, límite de pasos) y lo registra.', apply: () => { setNode('usuario', 'done'); setNode('harness', 'done'); }};
    case 'ruta':
      return {text: `Router (LLM): intención ${e.intencion}. ${e.motivo || ''}`, apply: () => {
        setNode('router', 'done', e.intencion);
        const first = FIRST[e.intencion];
        if (first === 'aclaracion' || first === 'rechazo') setNode(first, 'done');
        else setNode(first, 'active');
      }};
    case 'tool_solicitada':
      return {text: `Tool use: el LLM pide la herramienta ${e.herramienta} con argumentos ${JSON.stringify(e.args)}; el harness los valida antes de ejecutar.`, apply: () => setNode('tool', 'active', 'ejecutando…')};
    case 'tool_ok': {
      const r = e.resultado;
      return {text: `Herramienta ${e.herramienta}: ${r.sentimiento} (${(r.confianza * 100).toFixed(1)} %) · estado ${e.status}.`, apply: () => { setNode('tool', 'done', `${r.sentimiento} ${(r.confianza * 100).toFixed(1)} %`); setNode('llm_a', 'active'); }};
    }
    case 'tool_error':
      return {text: `La herramienta falló (${e.tipo}): ${e.detalle}. El harness captura el error y activa la respuesta de contingencia.`, apply: () => setNode('tool', 'error', e.tipo)};
    case 'llm_consulta':
      return {text: `Chaining 1: el LLM formula la consulta «${e.consulta}».`, apply: () => { setNode('consulta', 'done', e.consulta); setNode('recupera', 'active'); }};
    case 'recuperacion': {
      const top = e.fragmentos[0];
      return {text: `Chaining 2: se recupera del manual «${top ? top.titulo : 'nada relevante'}» (puntaje ${top ? top.puntaje : 0}).`, apply: () => { setNode('recupera', 'done', top ? `${top.titulo} ${top.puntaje}` : 'sin resultados'); setNode('cita', 'active'); }};
    }
    case 'llm_redaccion':
      if (e.fuentes) return {text: `Chaining 3: el LLM redacta con esos fragmentos y cita: ${e.fuentes.join(', ')}.`, apply: () => setNode('cita', 'done', e.fuentes.join(', '))};
      return {text: 'El LLM redacta la lectura y una respuesta sugerida usando el resultado real del modelo.', apply: () => setNode('llm_a', 'done', 'respuesta lista')};
    case 'respuesta_final':
      return {text: `Respuesta entregada por la ruta ${e.ruta} en ${(e.ms / 1000).toFixed(1)} s.`, apply: () => setNode('respuesta', 'done', `Ruta ${e.ruta} · ${(e.ms / 1000).toFixed(1)} s`)};
    default:
      return null;
  }
}

export function flowShow(data) {
  const mine = ++token; visited = new Set();
  Object.values(nodeEls).forEach((g) => { g.classList.remove('active', 'done', 'error'); g.querySelector('.fv').textContent = ''; });
  answerBar.classList.remove('active', 'done', 'error'); refreshEdges(); stepsList.replaceChildren();
  const reduce = window.matchMedia('(prefers-reduced-motion: reduce)').matches || document.documentElement.classList.contains('motion-paused');
  const steps = data.traza.map((e) => describe(e, {})).filter(Boolean);
  stateLabel.textContent = 'REPRODUCIENDO LA TRAZA…';
  steps.forEach((s, i) => {
    const run = () => {
      if (mine !== token) return;
      s.apply();
      const li = document.createElement('li'); li.textContent = s.text; stepsList.append(li);
      if (i === steps.length - 1) stateLabel.textContent = `RUTA: ${data.ruta}`;
    };
    if (reduce) run(); else setTimeout(run, i * 650);
  });
}

export function initFlow() {
  const host = document.querySelector('#flow-diagram');
  if (!host) return;
  stepsList = document.querySelector('#flow-steps');
  stateLabel = document.querySelector('#flow-state');
  build(host);
}
