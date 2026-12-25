'use strict';

const main = document.querySelector('#content');
const breadcrumb = document.querySelector('#breadcrumb');
const state = {
  subject: localStorage.getItem('raisa.subject') === 'romanian' ? 'romanian' : 'math', curriculum: { subjects: [] }, catalog: [], lesson: null, route: '',
  practice: null, test: null, testResults: null, timer: null, adminToken: sessionStorage.getItem('raisa.adminToken') || '',
  practiceConfig: {}, testConfig: {},
};
let closeActiveCamera = null;
const hosted = !['127.0.0.1', 'localhost', '[::1]'].includes(location.hostname);
const subjectNames = { math: 'Matematică', romanian: 'Limba și literatura română', mixed: 'Matematică și limba română' };
const difficultyNames = ['Automată', 'Ușoară', 'De bază', 'Medie', 'Dificilă', 'De concurs'];
const testTypes = {
  diagnostic: 'Evaluare inițială', chapter: 'Evaluare pe capitol', mixed: 'Evaluare mixtă', curriculum: 'Evaluare mixtă',
  national: 'Simulare Evaluare Națională', national_assessment: 'Simulare Evaluare Națională', national_assessment_simulation: 'Simulare Evaluare Națională',
  admission: 'Simulare de admitere', admission_simulation: 'Simulare de admitere', olympiad: 'Pregătire pentru olimpiadă', county_olympiad: 'Pregătire pentru olimpiadă',
  revision: 'Recapitulare personalizată', retention: 'Verificarea cunoștințelor după un interval', delayed_retention: 'Test de consolidare',
};

function el(tag, attrs = {}, ...children) {
  const node = document.createElement(tag);
  for (const [key, value] of Object.entries(attrs)) {
    if (value === undefined || value === null || value === false) continue;
    if (key === 'class') node.className = value;
    else if (key === 'text') node.textContent = String(value);
    else if (key === 'on') for (const [event, handler] of Object.entries(value)) node.addEventListener(event, handler);
    else if (key === 'style') Object.assign(node.style, value);
    else if (key in node && !key.startsWith('aria-')) node[key] = value;
    else node.setAttribute(key, value === true ? '' : String(value));
  }
  for (const child of children.flat(Infinity)) {
    if (child === null || child === undefined || child === false) continue;
    node.append(child instanceof Node ? child : document.createTextNode(String(child)));
  }
  return node;
}
function div(cls, ...children) { return el('div', { class: cls }, children); }
function p(text, cls = '') { return el('p', { class: cls }, text); }
function heading(level, title) { return el(`h${level}`, {}, title); }
function button(text, fn, cls = 'btn', attrs = {}) {
  return el('button', { type: 'button', class: cls, ...attrs, on: { click: fn } }, text);
}
function link(text, href, cls = 'btn secondary') { return el('a', { href, class: cls }, text); }
if (hosted) api('/health').then(result => {
  if (result.family_access_required) document.querySelector('.sidebar-bottom')?.append(link('Ieșire din aplicație', '/logout', 'adult-link'));
}).catch(() => {});
function card(...children) { return div('card', children); }
function field(label, input, help) {
  if (!input.id) input.id = `f-${crypto.randomUUID?.() || Math.random().toString(36).slice(2)}`;
  return div('field', el('label', { htmlFor: input.id }, label), input, help ? el('small', {}, help) : null);
}
function select(entries, selected, attrs = {}) {
  const node = el('select', attrs, entries.map(item => {
    const [value, label] = Array.isArray(item) ? item : [item, item];
    return el('option', { value: String(value) }, label);
  }));
  if (selected !== undefined && selected !== null) node.value = String(selected);
  return node;
}
function input(attrs = {}) { return el('input', { type: 'text', ...attrs }); }
function numberInput(value, min, max, step = 1) { return input({ type: 'number', value, min, max, step }); }
function list(items, ordered = false) { return el(ordered ? 'ol' : 'ul', {}, (items || []).map(item => el('li', {}, printable(item)))); }
function printable(value) {
  if (value === null || value === undefined) return '—';
  if (Array.isArray(value)) return value.map(printable).join(' · ');
  if (typeof value === 'object') return Object.entries(value).map(([k, v]) => `${k} → ${printable(v)}`).join('; ');
  return String(value);
}
function pageTitle(title, subtitle) { return div('page-heading', heading(1, title), subtitle ? p(subtitle) : null); }
function sectionTitle(title, action) { return div('section-heading', heading(2, title), action); }
function toast(message, error = false) {
  const node = document.querySelector('#toast');
  node.textContent = message;
  node.className = error ? 'toast error' : 'toast';
  node.hidden = false;
  clearTimeout(toast.timer);
  toast.timer = setTimeout(() => { node.hidden = true; }, 4800);
}
function errorBox(message) { return div('error', el('p', { role: 'alert' }, message)); }
async function api(path, { method = 'GET', body, adult = false } = {}) {
  const headers = { Accept: 'application/json' };
  if (body !== undefined) headers['Content-Type'] = 'application/json';
  if (adult && state.adminToken) headers.Authorization = `Bearer ${state.adminToken}`;
  let response;
  try { response = await fetch(`/api${path}`, { method, headers, body: body === undefined ? undefined : JSON.stringify(body), cache: 'no-store' }); }
  catch { throw new Error(hosted ? 'Conexiunea cu aplicația nu a reușit. Verifică conexiunea la internet.' : 'Conexiunea cu aplicația nu a reușit. Verifică dacă serverul local este pornit.'); }
  let data;
  try { data = await response.json(); } catch { data = {}; }
  if (!response.ok) {
    if (adult && response.status === 401) { state.adminToken = ''; sessionStorage.removeItem('raisa.adminToken'); }
    let detail = data.detail || data.error || data.message;
    if (Array.isArray(detail)) detail = detail.map(x => x.msg || printable(x)).join(' · ');
    const error = new Error(typeof detail === 'string' ? detail : `Cererea nu a reușit (${response.status}).`);
    error.status = response.status;
    throw error;
  }
  return data;
}
async function busy(control, task) {
  if (control?.disabled) return;
  if (control) control.disabled = true;
  try { return await task(); }
  catch (error) { toast(error.message, true); }
  finally { if (control) control.disabled = false; }
}
function setContent(...nodes) { closeActiveCamera?.(); main.replaceChildren(...nodes.flat().filter(Boolean)); }
window.addEventListener('pagehide', () => closeActiveCamera?.());
function subjectTabs(onChange) {
  return el('div', { class: 'subject-tabs', role: 'group', 'aria-label': 'Disciplina' }, Object.entries(subjectNames).filter(([id]) => id !== 'mixed').map(([id, name]) =>
    button(name, () => { selectSubject(id); onChange(id); }, state.subject === id ? 'active' : '', { 'aria-pressed': String(state.subject === id) })
  ));
}
function selectSubject(id) {
  if (!['math', 'romanian'].includes(id)) return;
  state.subject = id;
  localStorage.setItem('raisa.subject', id);
}
function readStored(key) {
  try { return JSON.parse(localStorage.getItem(key) || 'null'); }
  catch { return null; }
}
function rememberRoute() {
  const hash = location.hash || '#/';
  if (/^#\/(?:$|teorie(?:[/?]|$)|exercitii(?:[/?]|$)|teste(?:[/?]|$))/.test(hash)) localStorage.setItem('raisa.lastRoute', hash);
}
function replaceRoute(path) {
  history.replaceState(null, '', `#/${path}`);
  rememberRoute();
}
function currentSubject(id = state.subject) { return state.curriculum.subjects?.find(s => s.id === id); }
function allTopics(id = state.subject) { return (currentSubject(id)?.chapters || []).flatMap(chapter => chapter.topics || []); }
function allCompetencies(id) { return (id ? [currentSubject(id)] : state.curriculum.subjects || []).filter(Boolean).flatMap(s => (s.chapters || []).flatMap(ch => (ch.topics || []).flatMap(t => t.competencies || []))); }
function findLesson(id) {
  for (const subject of state.curriculum.subjects || []) for (const chapter of subject.chapters || []) for (const topic of chapter.topics || []) for (const competency of topic.competencies || []) {
    const lesson = (competency.lessons || []).find(item => item.id === id);
    if (lesson) return { subject, chapter, topic, competency, lesson };
  }
  return null;
}
function findCompetency(id) { return allCompetencies().find(c => c.id === id); }
function subjectLabel(id) { return subjectNames[id] || id || ''; }
function testTypeLabel(id) { return testTypes[id] || String(id || '').replaceAll('_', ' '); }
function levelLabel(n) { return difficultyNames[Math.max(0, Math.min(5, Number(n) || 0))]; }
function progressTrack(value) {
  const percent = Math.max(0, Math.min(100, Math.round((Number(value) || 0) * 100)));
  return el('div', { class: 'progress-track', role: 'progressbar', 'aria-label': 'Progres', 'aria-valuemin': '0', 'aria-valuemax': '100', 'aria-valuenow': String(percent) }, el('span', { style: { width: `${percent}%` } }));
}
function competencyStatus(item) {
  const labels = { untested: 'Neevaluat', needs_support: 'Are nevoie de sprijin', developing: 'În dezvoltare', nearly_mastered: 'Aproape consolidat', mastered: 'Consolidat', review_due: 'De recapitulat' };
  return labels[item.status] || item.status || 'Neevaluat';
}
function routeTo(path) { location.hash = `#/${path}`; }
function lessonRoute(id) { return `#/teorie/${encodeURIComponent(id)}`; }
function practiceRoute(competency) { return competency ? `#/exercitii?competency=${encodeURIComponent(competency)}` : '#/exercitii'; }
function showLoading(title) { setContent(pageTitle(title), p('Se încarcă…', 'muted')); }

async function showHome() {
  showLoading('Bine ai venit!');
  let progress = {}, competencies = [];
  try {
    const [summary, detail] = await Promise.all([api('/progress'), api('/progress/competencies')]);
    progress = summary; competencies = detail.competencies || [];
  } catch (error) { toast(error.message, true); }
  if (state.route !== '') return;
  const hero = div('hero', div('hero-text', heading(1, 'Hai să învățăm împreună!'), p('Explorează lecțiile de matematică și limba română, exersează în ritmul tău și urmărește ce ai învățat.'), link('Începe să exersezi →', '#/exercitii', 'btn')),
    el('div', { class: 'hero-visual', 'aria-hidden': 'true' }, div('book one', el('span', {}, '12')), div('book two', el('span', {}, 'Ab')), div('star', '✦')));
  const tiles = [
    ['▤', 'Teorie', 'Descoperă explicații clare, exemple și reguli, pas cu pas.', '#/teorie', 'Deschide lecțiile'],
    ['✓', 'Teste', 'Verifică ce ai învățat cu teste și simulări.', '#/teste', 'Alege un test'],
    ['✎', 'Probleme și exerciții', 'Rezolvă câte o întrebare, cu sprijin la fiecare pas.', '#/exercitii', 'Exersează'],
  ].map(([icon, title, description, href, action]) => el('a', { href, class: 'card action-card' }, el('span', { class: 'tile-icon', 'aria-hidden': 'true' }, icon), heading(3, title), p(description), el('span', { class: 'card-link' }, `${action} →`)));
  const stats = [
    [progress.total_attempts || 0, 'Încercări la exerciții'],
    [progress.studied_lessons || 0, 'Lecții studiate'],
    [progress.completed_tests || 0, 'Teste finalizate'],
  ].map(([value, name]) => div('card stat', el('strong', {}, value), el('span', {}, name)));
  const toReview = competencies.filter(c => c.mastery !== null && c.mastery !== undefined).sort((a, b) => a.mastery - b.mastery).slice(0, 4);
  const recommendations = toReview.length ? div('progress-list', toReview.map(c => div('', div('progress-pair', el('strong', {}, c.title || c.id), el('span', { class: 'small muted' }, competencyStatus(c))), progressTrack(c.mastery), link('Exersează →', practiceRoute(c.id), 'btn ghost')))) : p('După primele exerciții vei găsi aici recomandări personalizate.', 'muted');
  setContent(hero, sectionTitle('Alege ce vrei să faci'), div('grid home-nav', tiles), sectionTitle('Progresul tău'), div('grid stat-grid', stats), sectionTitle('Ce merită să repeți'), card(recommendations));
}

function svgElement(tag, attributes = {}, text = null) {
  const node = document.createElementNS('http://www.w3.org/2000/svg', tag);
  for (const [key, value] of Object.entries(attributes)) node.setAttribute(key, String(value));
  if (text !== null) node.textContent = text;
  return node;
}
function diagramSvg(width, height, label) {
  return svgElement('svg', { viewBox: `0 0 ${width} ${height}`, class: 'geometry-diagram', role: 'img', 'aria-label': label });
}
function diagramText(x, y, text, anchor = 'middle', cls = 'diagram-label') {
  return svgElement('text', { x, y, 'text-anchor': anchor, class: cls }, text);
}
function diagramLine(x1, y1, x2, y2, cls = 'diagram-edge') {
  return svgElement('line', { x1, y1, x2, y2, class: cls });
}
function diagramPolygon(points, cls = 'diagram-face') {
  return svgElement('polygon', { points: points.map(point => point.join(',')).join(' '), class: cls });
}

function rectangleDiagram(visual) {
  const ratio = Math.max(0.18, Math.min(5, (Number(visual.ratio?.[0]) || 1) / (Number(visual.ratio?.[1]) || 1)));
  const width = Math.min(210, 132 * ratio), height = width / ratio;
  const x = (340 - width) / 2, y = (208 - height) / 2;
  const svg = diagramSvg(340, 208, [ratio === 1 ? 'Pătrat' : 'Dreptunghi', visual.top, visual.left, visual.center].filter(Boolean).join(', '));
  svg.append(svgElement('rect', { x, y, width, height, class: 'diagram-face' }));
  if (visual.highlight) {
    svg.append(diagramLine(x, y, x + width, y, 'diagram-emphasis'));
    svg.append(visual.highlight === 'opposite' ? diagramLine(x, y + height, x + width, y + height, 'diagram-emphasis') : diagramLine(x, y, x, y + height, 'diagram-emphasis'));
  }
  if (visual.top) svg.append(diagramText(x + width / 2, y - 10, visual.top));
  if (visual.left) svg.append(diagramText(x - 9, y + height / 2 + 5, visual.left, 'end'));
  if (visual.center) svg.append(diagramText(x + width / 2, y + height / 2 + 5, visual.center));
  return svg;
}

function triangleDiagram(visual) {
  const [a, b, base] = visual.sides || [5, 5, 6];
  const offset = (a * a + base * base - b * b) / (2 * base);
  const altitude = Math.sqrt(Math.max(0, a * a - offset * offset));
  const scale = Math.min(204 / base, 128 / (altitude || 1));
  const x = (340 - base * scale) / 2, y = 172;
  const points = [[x, y], [x + offset * scale, y - altitude * scale], [x + base * scale, y]];
  const svg = diagramSvg(340, 208, visual.unit ? `Triunghi cu laturile ${a}, ${b} și ${base} ${visual.unit}` : 'Triunghi');
  svg.append(diagramPolygon(points));
  if (visual.unit) {
    svg.append(diagramText((points[0][0] + points[1][0]) / 2 - 9, (points[0][1] + points[1][1]) / 2 - 3, `${a} ${visual.unit}`, 'end'));
    svg.append(diagramText((points[1][0] + points[2][0]) / 2 + 9, (points[1][1] + points[2][1]) / 2 - 3, `${b} ${visual.unit}`, 'start'));
    svg.append(diagramText(x + base * scale / 2, y + 23, `${base} ${visual.unit}`));
  }
  return svg;
}

function angleDiagram() {
  const svg = diagramSvg(340, 208, 'Un unghi comparat cu marginea unei foi dreptunghiulare');
  svg.append(diagramLine(85, 165, 85, 30, 'diagram-hidden'), diagramLine(85, 165, 275, 165), diagramLine(85, 165, 246, 58));
  svg.append(svgElement('path', { d: 'M 125 165 A 40 40 0 0 0 118.3 142.9', class: 'diagram-emphasis', fill: 'none' }));
  svg.append(svgElement('path', { d: 'M 85 143 H 107 V 165', class: 'diagram-hidden', fill: 'none' }));
  return svg;
}

function gridDiagram(visual) {
  const coordinate = visual.kind === 'coordinate_grid';
  const partial = visual.kind === 'partial_grid';
  const rows = partial ? 1 : Number(visual.rows), columns = Number(visual.columns);
  if (!Number.isInteger(rows) || !Number.isInteger(columns) || rows < 1 || columns < 1 || rows > 20 || columns > 20) return null;
  const cell = Math.min(coordinate ? 38 : 26, 270 / columns, 166 / rows);
  const x = (340 - cell * columns) / 2, y = partial ? 35 : (216 - cell * rows) / 2;
  const startCell = visual.start ? `${String.fromCharCode(65 + visual.start[0])}${visual.start[1] + 1}` : '';
  const description = coordinate ? `Rețea cu coloanele A–${String.fromCharCode(64 + columns)} și ${rows} rânduri.${startCell ? ` Start în ${startCell}.` : ''}` : partial ? `Un rând de ${columns} pătrățele. Numărul de rânduri este necunoscut.` : `Rețea cu ${rows} rânduri și ${columns} coloane`;
  const svg = diagramSvg(340, partial ? 150 : 216, description);
  const empty = visual.empty || [];
  for (let row = 0; row < rows; row++) {
    for (let col = 0; col < columns; col++) {
      const start = coordinate && visual.start?.[0] === col && visual.start?.[1] === row;
      const blank = coordinate || empty.some(([ex, ey, ew, eh]) => col >= ex && col < ex + ew && row >= ey && row < ey + eh);
      svg.append(svgElement('rect', { x: x + col * cell, y: y + row * cell, width: cell, height: cell, class: `diagram-cell ${start ? 'diagram-start' : blank ? 'diagram-blank' : ''}` }));
      if (start) svg.append(diagramText(x + (col + 0.5) * cell, y + (row + 0.5) * cell + 4, 'Start', 'middle', 'diagram-start-label'));
    }
  }
  if (coordinate) {
    for (let col = 0; col < columns; col++) svg.append(diagramText(x + (col + 0.5) * cell, y - 8, String.fromCharCode(65 + col)));
    for (let row = 0; row < rows; row++) svg.append(diagramText(x - 12, y + (row + 0.5) * cell + 5, String(row + 1), 'end'));
  }
  if (visual.top) svg.append(diagramText(x + columns * cell / 2, y - 10, visual.top));
  if (visual.left) svg.append(diagramText(x - 7, y + rows * cell / 2 + 5, visual.left, 'end'));
  if (partial) {
    svg.append(svgElement('rect', { x, y: y + cell, width: columns * cell, height: 55, class: 'diagram-unknown' }));
    svg.append(diagramText(170, y + cell + 33, '⋮'), diagramText(170, y + cell + 77, '? rânduri'));
  }
  return svg;
}

const geometryShapeNames = { square: 'Pătrat', circle: 'Cerc', triangle: 'Triunghi', rhombus: 'Romb', cone: 'Con', cylinder: 'Cilindru', cube: 'Cub', sphere: 'Sferă' };

function shapeDiagram(shape) {
  const svg = diagramSvg(140, 132, geometryShapeNames[shape] || 'Figură geometrică');
  if (shape === 'square') svg.append(svgElement('rect', { x: 30, y: 25, width: 80, height: 80, class: 'diagram-face' }));
  else if (shape === 'circle') svg.append(svgElement('circle', { cx: 70, cy: 65, r: 43, class: 'diagram-face' }));
  else if (shape === 'triangle') svg.append(diagramPolygon([[70, 18], [18, 106], [122, 106]]));
  else if (shape === 'rhombus') svg.append(diagramPolygon([[70, 18], [126, 65], [70, 112], [14, 65]]));
  else if (shape === 'cube') {
    svg.append(diagramPolygon([[28, 43], [54, 18], [112, 18], [86, 43]], 'diagram-top-face'));
    svg.append(diagramPolygon([[86, 43], [112, 18], [112, 80], [86, 105]], 'diagram-side-face'));
    svg.append(diagramPolygon([[28, 43], [86, 43], [86, 105], [28, 105]]));
    svg.append(diagramLine(54, 18, 54, 80, 'diagram-hidden'), diagramLine(54, 80, 112, 80, 'diagram-hidden'), diagramLine(28, 105, 54, 80, 'diagram-hidden'));
  } else if (shape === 'cylinder') {
    svg.append(svgElement('path', { d: 'M 30 33 L 30 96 A 40 14 0 0 0 110 96 L 110 33 Z', class: 'diagram-face' }));
    svg.append(svgElement('ellipse', { cx: 70, cy: 33, rx: 40, ry: 14, class: 'diagram-top-face' }));
    svg.append(svgElement('path', { d: 'M 30 96 A 40 14 0 0 1 110 96', class: 'diagram-hidden', fill: 'none' }));
  } else if (shape === 'cone') {
    svg.append(svgElement('path', { d: 'M 70 15 L 25 96 A 45 14 0 0 0 115 96 Z', class: 'diagram-face' }));
    svg.append(svgElement('path', { d: 'M 25 96 A 45 14 0 0 1 115 96', class: 'diagram-hidden', fill: 'none' }));
  } else if (shape === 'sphere') {
    svg.append(svgElement('circle', { cx: 70, cy: 65, r: 45, class: 'diagram-face' }));
    svg.append(svgElement('path', { d: 'M 25 65 A 45 16 0 0 0 115 65', class: 'diagram-edge', fill: 'none' }));
    svg.append(svgElement('path', { d: 'M 25 65 A 45 16 0 0 1 115 65', class: 'diagram-hidden', fill: 'none' }));
  } else return null;
  return svg;
}

function layerDiagram(rows, columns, label) {
  const svg = diagramSvg(140, 120, label);
  for (let row = 0; row < rows; row++) {
    for (let col = 0; col < columns; col++) {
      const x = 82 + (col - row) * 15, y = 20 + (col + row) * 9;
      const top = [x, y], left = [x - 15, y + 9], right = [x + 15, y + 9], front = [x, y + 18];
      const low = point => [point[0], point[1] + 20];
      svg.append(diagramPolygon([left, front, low(front), low(left)]), diagramPolygon([front, right, low(right), low(front)], 'diagram-side-face'), diagramPolygon([top, right, front, left], 'diagram-top-face'));
    }
  }
  return svg;
}

function geometryDiagram(visual) {
  if (visual.kind === 'rectangle') return rectangleDiagram(visual);
  if (visual.kind === 'triangle') return triangleDiagram(visual);
  if (visual.kind === 'angle') return angleDiagram();
  if (['grid', 'coordinate_grid', 'partial_grid'].includes(visual.kind)) return gridDiagram(visual);
  if (visual.kind === 'cube') return div('geometry-single-shape', shapeDiagram('cube'));
  if (visual.kind === 'collection') return div('geometry-collection', (visual.shapes || []).filter(shape => geometryShapeNames[shape]).map(shape => div('geometry-item', shapeDiagram(shape), p(geometryShapeNames[shape], 'geometry-item-label'))));
  if (visual.kind === 'layers') return div('geometry-collection', Array.from({ length: visual.layers }, (_, index) => div('geometry-item', layerDiagram(visual.rows, visual.columns, `Stratul ${index + 1}`), p(`Stratul ${index + 1}`, 'geometry-item-label'))));
  return null;
}

function visualAid(visual) {
  if (!visual || typeof visual !== 'object') return null;
  const type = visual.type;
  const figure = el('figure', { class: 'visual' });
  const caption = visual.caption || visual.description || visual.label;
  if (type === 'geometry_diagram') {
    const diagram = geometryDiagram(visual);
    if (!diagram) return null;
    figure.classList.add('geometry-visual');
    figure.append(diagram);
  } else if (type === 'bar_model' || type === 'fraction' || type === 'fraction_diagram') {
    const parts = Math.max(1, Math.min(24, Number(visual.parts || visual.denominator || 1)));
    if (!Number.isInteger(parts)) return null;
    const shaded = Math.max(0, Math.min(parts, Number(visual.shaded || visual.numerator || visual.highlighted_parts || visual.highlighted || 0)));
    const labels = Array.isArray(visual.labels) ? visual.labels : [];
    if (visual.total !== undefined && visual.total !== null) figure.append(div('visual-total', `Întregul: ${printable(visual.total)}`));
    figure.append(el('div', { class: 'bar-model', role: 'img', 'aria-label': `Întreg împărțit în ${parts} părți egale` }, Array.from({ length: parts }, (_, index) => el('span', { class: index < shaded ? 'highlight' : '' }, labels[index] ?? ''))));
  } else if (type === 'number_line') {
    let values = Array.isArray(visual.values) ? visual.values : Array.isArray(visual.ticks) ? visual.ticks : [];
    if (!values.length) {
      const min = Number(visual.min ?? visual.start ?? 0), max = Number(visual.max ?? visual.end ?? 10), step = Number(visual.step || 1);
      if (Number.isFinite(min) && Number.isFinite(max) && step > 0) for (let value = min; value <= max && values.length < 24; value += step) values.push(value);
    }
    const marked = (visual.marked || []).map(String);
    figure.append(div('number-line', values.slice(0, 24).map(v => el('span', { class: marked.includes(String(v)) ? 'marked' : '' }, printable(v)))));
  } else if (type === 'table') {
    const rows = visual.rows || visual.data || (visual.values?.length ? [visual.values] : []);
    const header = visual.headers || visual.labels || [];
    const formatRow = (row, tag) => el('tr', {}, (Array.isArray(row) ? row : Object.values(row)).map(value => el(tag, {}, printable(value))));
    figure.append(el('table', {}, header.length ? el('thead', {}, formatRow(header, 'th')) : null, el('tbody', {}, rows.slice(0, 25).map(row => formatRow(row, 'td')))));
  } else if (type === 'geometry' || type === 'geometric_figure' || type === 'shape' || ['square', 'circle', 'triangle', 'rectangle'].includes(type)) {
    const knownShapes = { square: 'pătrat', circle: 'cerc', triangle: 'triunghi', rectangle: 'dreptunghi', pătrat: 'pătrat', cerc: 'cerc', triunghi: 'triunghi', dreptunghi: 'dreptunghi' };
    const shape = visual.shape || type;
    const cls = ({ pătrat: 'square', cerc: 'circle', triunghi: 'triangle', dreptunghi: 'rectangle' })[shape] || shape;
    if (!knownShapes[shape]) return caption ? figcaptionOnly(caption) : null;
    const geometryStyle = {};
    const width = Number(visual.width), height = Number(visual.height);
    if (cls === 'rectangle' && width > 0 && height > 0) {
      const scale = 150 / Math.max(width, height); geometryStyle.width = `${width * scale}px`; geometryStyle.height = `${height * scale}px`;
      if (visual.grid) { geometryStyle.backgroundImage = 'linear-gradient(to right, #438d7f 1px, transparent 1px), linear-gradient(to bottom, #438d7f 1px, transparent 1px)'; geometryStyle.backgroundSize = `${100 / width}% ${100 / height}%`; }
    }
    figure.append(el('div', { class: `geometry ${cls}`, role: 'img', 'aria-label': knownShapes[shape], style: geometryStyle }));
    const unit = visual.unit ? ` ${visual.unit}` : '';
    if (visual.width || visual.height || visual.side) figure.append(p([visual.width ? `Lungime: ${visual.width}${unit}` : '', visual.height ? `Lățime: ${visual.height}${unit}` : '', visual.side ? `Latura: ${visual.side}${unit}` : ''].filter(Boolean).join(' · '), 'small'));
  } else if (type === 'text' || type === 'diagram' || type === 'illustration') {
    figure.append(el('p', { style: { whiteSpace: 'pre-wrap', textAlign: 'left', lineHeight: '1.65' } }, printable(visual.text || visual.content || caption || '')));
  } else if (!caption) return null;
  if (caption) figure.append(el('figcaption', {}, printable(caption)));
  return figure;
}
function figcaptionOnly(caption) { return el('figure', { class: 'visual' }, el('figcaption', {}, printable(caption))); }
function lessonSection(title, items, cls = '', ordered = false) {
  if (!items || (Array.isArray(items) && !items.length)) return null;
  return el('section', { class: cls }, heading(3, title), Array.isArray(items) ? list(items, ordered) : p(printable(items)));
}
async function showTheory(lessonId) {
  const requestedRoute = location.hash;
  const metadata = lessonId ? findLesson(lessonId) : null;
  if (metadata) selectSubject(metadata.subject.id);
  showLoading('Teorie');
  const subject = currentSubject();
  const active = lessonId || subject?.chapters?.[0]?.topics?.[0]?.competencies?.[0]?.lessons?.[0]?.id;
  let lesson = active ? findLesson(active)?.lesson : null;
  if (active) {
    try { lesson = await api(`/lessons/${encodeURIComponent(active)}`); if (lesson.lesson) lesson = lesson.lesson; }
    catch (error) { if (!lesson) toast(error.message, true); }
  }
  if (state.route !== 'teorie' || location.hash !== requestedRoute) return;
  const selected = findLesson(active);
  if (selected) replaceRoute(`teorie/${encodeURIComponent(active)}`);
  const chooseSubject = () => { if (location.hash !== '#/teorie') routeTo('teorie'); else showTheory(); };
  const chapters = (subject?.chapters || []).map(chapter => {
    const containsActive = chapter.topics?.some(t => t.competencies?.some(c => c.lessons?.some(l => l.id === active)));
    return el('details', { open: Boolean(containsActive) }, el('summary', {}, chapter.title), (chapter.topics || []).map(topic => div('', p(topic.title, 'topic-label'), (topic.competencies || []).flatMap(c => (c.lessons || []).map(l => link(l.title, lessonRoute(l.id), `lesson-link${l.id === active ? ' active' : ''}`))))));
  });
  const panel = div('card chapter-panel', heading(2, 'Capitole și lecții'), chapters.length ? chapters : p('Lecțiile vor apărea aici.', 'muted'));
  let article;
  if (lesson && selected) {
    const examples = (lesson.worked_examples || []).map(example => el('details', { class: 'example', open: true }, el('summary', {}, example.question || example.title || 'Exemplu'), list(example.steps || example.solution, true), example.answer !== undefined ? p(`Răspuns: ${printable(example.answer)}`) : null, visualAid(example.visual)));
    const prereqLinks = (selected.competency.prerequisites || []).map(id => {
      const c = findCompetency(id); return c?.lessons?.[0] ? link(c.title, lessonRoute(c.lessons[0].id), 'btn secondary') : null;
    }).filter(Boolean);
    article = el('article', { class: 'card lesson' }, p(`${selected.chapter.title} · ${selected.topic.title}`, 'small muted'), heading(2, lesson.title), p(lesson.explanation || '', 'lesson-intro'),
      lessonSection('Reține', lesson.definitions, 'info-box'), (lesson.visuals || []).map(visualAid),
      examples.length ? el('section', {}, heading(3, 'Exemple rezolvate'), examples) : null,
      lessonSection('Greșeli frecvente', lesson.common_mistakes, 'warning-box'), lessonSection('Cum poți proceda', lesson.strategies),
      lessonSection('Verifică dacă ai înțeles', lesson.comprehension, '', true), lessonSection('Încearcă și o provocare', lesson.challenges, '', true),
      prereqLinks.length ? el('section', {}, heading(3, 'Pentru început'), div('btn-row', prereqLinks)) : null,
      div('btn-row', link('Exersează această lecție →', practiceRoute(selected.competency.id), 'btn')));
  } else article = card(heading(2, 'Alege o lecție'), p('Selectează un capitol pentru a descoperi explicațiile și exemplele.', 'muted'));
  setContent(pageTitle('Teorie', 'Înțelege câte un concept, descoperă exemple și aplică ceea ce ai învățat.'), subjectTabs(chooseSubject), div('theory-layout', panel, article));
}

function topicSelect(selected = '') { return select([['', 'Toate capitolele și temele'], ...allTopics().map(t => [t.id, t.title])], selected); }
function difficultySelect(selected = 'auto') { return select([['auto', 'Automată, în funcție de progres'], ...difficultyNames.slice(1).map((label, i) => [i + 1, label])], selected); }
function modeSelect(selected = '') {
  const schoolModes = state.catalog.filter(t => !t.configurable && ['admission', 'admission_simulation'].includes(t.type) && (t.subject === state.subject || t.subject === 'mixed')).map(t => [t.id, t.title]);
  return select([['', 'Programa școlară și recapitulare'], ['admission', 'Pregătire pentru admitere'], ...schoolModes, ['olympiad', 'Pregătire pentru olimpiadă']], selected);
}
function questionStatement(question) { return question.question || question.statement || question.prompt || ''; }
function normalizeOptions(options) {
  if (!Array.isArray(options)) return [];
  return options.map((option, i) => typeof option === 'object' && option !== null ? { value: option.value ?? option.id ?? option.text ?? i, label: option.label ?? option.text ?? option.value ?? option.id ?? i } : { value: option, label: option });
}
const OCR_WRITTEN_TYPES = new Set(['number', 'numeric', 'fraction', 'short_text', 'grammar', 'fill_blank', 'composition', 'reasoning', 'reading', 'multi_step', 'long_text', 'open_text', 'open_ended']);
const OCR_LONG_TYPES = new Set(['composition', 'reasoning', 'reading', 'multi_step', 'long_text', 'open_text', 'open_ended']);

async function optimizeOnlinePhoto(file) {
  if (!hosted || file.size < 900000 || !file.type.startsWith('image/') || !window.createImageBitmap) return file;
  try {
    const bitmap = await createImageBitmap(file);
    const canvas = document.createElement('canvas');
    const scale = Math.min(1, 2000 / Math.max(bitmap.width, bitmap.height));
    canvas.width = Math.round(bitmap.width * scale);
    canvas.height = Math.round(bitmap.height * scale);
    const ctx = canvas.getContext('2d');
    ctx.fillStyle = '#fff';
    ctx.fillRect(0, 0, canvas.width, canvas.height);
    ctx.drawImage(bitmap, 0, 0, canvas.width, canvas.height);
    bitmap.close();
    const blob = await new Promise(resolve => canvas.toBlob(resolve, 'image/jpeg', 0.88));
    return blob && blob.size < file.size ? new File([blob], 'fotografie.jpg', { type: 'image/jpeg' }) : file;
  } catch { return file; }
}
async function encodeAttachment(file) {
  file = await optimizeOnlinePhoto(file);
  return new Promise((resolve, reject) => {
    const reader = new FileReader();
    reader.onload = () => resolve({ name: file.name, data: String(reader.result).split(',', 2)[1] });
    reader.onerror = () => reject(new Error('Fișierul nu a putut fi citit.'));
    reader.readAsDataURL(file);
  });
}

function attachmentControl(question, path, applyAnswer, isEmpty) {
  let processing = false, cameraStream = null, cameraVersion = 0;
  const files = input({ type: 'file', hidden: true, multiple: true, accept: '.pdf,.docx,.txt,.jpg,.jpeg,.png,.webp,.bmp,.gif,.tif,.tiff', 'aria-label': 'Atașează fișiere' });
  const cameraFile = input({ type: 'file', hidden: true, accept: 'image/*', capture: 'environment', 'aria-label': 'Fotografie răspuns' });
  const status = el('p', { class: 'ocr-status small', role: 'status', 'aria-live': 'polite' });
  const preview = div('ocr-preview');
  const attach = button('Atașează documente', () => files.click(), 'btn secondary ocr-action');
  const camera = button('Fă o poză', openCamera, 'btn secondary ocr-action');
  const video = el('video', { autoplay: true, muted: true, playsInline: true, 'aria-label': 'Previzualizare cameră' });
  const capture = button('Capturează fotografia', takePhoto, 'btn', { disabled: true });
  const cameraPreview = div('ocr-camera', video, div('btn-row', capture, button('Închide camera', () => { closeCamera(); status.textContent = ''; }, 'btn secondary')));
  cameraPreview.hidden = true;
  const panel = div('ocr-panel', div('ocr-heading', el('strong', {}, 'Sau încarcă rezolvarea scrisă'), div('ocr-actions', attach, camera)),
    p(`JPG, PNG, WebP, PDF, DOCX sau TXT · maximum 3 fișiere${hosted ? ', aproximativ 3 MB după comprimare' : ''}. Fotografiile și PDF-urile sunt analizate de AI; atașează doar rezolvarea, fără date personale.`, 'small muted'), files, cameraFile, cameraPreview, status, preview);

  function closeCamera() {
    cameraVersion++;
    cameraStream?.getTracks().forEach(track => track.stop());
    cameraStream = null;
    video.srcObject = null;
    cameraPreview.hidden = true;
    capture.disabled = true;
    if (closeActiveCamera === closeCamera) closeActiveCamera = null;
  }

  async function openCamera() {
    if (processing) return;
    if (window.matchMedia?.('(pointer: coarse)')?.matches || !navigator.mediaDevices?.getUserMedia) {
      cameraFile.click();
      return;
    }
    closeActiveCamera?.();
    const version = ++cameraVersion;
    cameraPreview.hidden = false;
    closeActiveCamera = closeCamera;
    status.textContent = 'Se deschide camera…';
    try {
      const stream = await navigator.mediaDevices.getUserMedia({ audio: false, video: { facingMode: { ideal: 'environment' } } });
      if (version !== cameraVersion || !panel.isConnected) { stream.getTracks().forEach(track => track.stop()); return; }
      cameraStream = stream;
      video.srcObject = stream;
      capture.disabled = false;
      status.textContent = 'Așază foaia în cadru și capturează fotografia.';
      status.classList.remove('ocr-error');
    } catch (error) {
      if (version !== cameraVersion) return;
      closeCamera();
      status.textContent = 'Camera nu este disponibilă. Poți alege o fotografie din dispozitiv.';
      status.classList.add('ocr-error');
      preview.replaceChildren(button('Alege o fotografie', () => cameraFile.click(), 'btn secondary'));
    }
  }

  function takePhoto() {
    if (!video.videoWidth || !video.videoHeight || processing) { status.textContent = 'Așteaptă să pornească imaginea camerei.'; return; }
    capture.disabled = true;
    const canvas = document.createElement('canvas');
    const scale = Math.min(1, 2400 / Math.max(video.videoWidth, video.videoHeight));
    canvas.width = Math.round(video.videoWidth * scale);
    canvas.height = Math.round(video.videoHeight * scale);
    canvas.getContext('2d').drawImage(video, 0, 0, canvas.width, canvas.height);
    canvas.toBlob(blob => {
      closeCamera();
      if (blob && panel.isConnected) processFiles([new File([blob], 'fotografie.jpg', { type: 'image/jpeg' })]);
    }, 'image/jpeg', 0.94);
  }

  async function processFiles(selected) {
    if (!selected.length || processing) return;
    if (selected.length > 3 || selected.some(file => !file.size || file.size > 12 * 1024 * 1024) || selected.reduce((sum, file) => sum + file.size, 0) > 20 * 1024 * 1024) {
      status.textContent = 'Alege maximum 3 fișiere, de cel mult 12 MB fiecare și 20 MB în total.';
      status.classList.add('ocr-error');
      return;
    }
    closeCamera();
    processing = true;
    panel.setAttribute('aria-busy', 'true');
    attach.disabled = camera.disabled = true;
    status.classList.remove('ocr-error');
    status.textContent = 'Se citește rezolvarea…';
    try {
      const encoded = await Promise.all(selected.map(encodeAttachment));
      if (hosted && encoded.reduce((sum, item) => sum + item.data.length, 0) > 4000000) throw new Error('Atașamentele depășesc limita versiunii online. Trimite fotografiile separat sau alege un document mai mic.');
      const result = await api(path, { method: 'POST', body: { question_id: question.id, files: encoded } });
      if (!panel.isConnected || result.question_id !== question.id) return;
      const canUse = Boolean(result.answer || result.reasoning);
      const used = canUse && isEmpty();
      if (used) applyAnswer(result);
      status.textContent = !result.answer ? 'Textul a fost extras, dar răspunsul final nu este clar. Completează-l înainte de corectare.' : result.unclear ? 'Unele fragmente pot fi neclare. Verifică transcrierea înainte de corectare.' : 'Textul a fost extras. Verifică-l înainte de corectare.';
      const details = el('details', { class: 'ocr-transcript', open: Boolean(result.unclear || !used) }, el('summary', {}, 'Vezi textul extras'), el('p', { class: 'ocr-transcript-text' }, result.text));
      const actions = div('ocr-actions');
      if (canUse && !used) {
        const use = button(result.answer ? 'Folosește textul extras' : 'Folosește calculele extrase', () => { if (applyAnswer(result)) actions.replaceChildren(); }, 'btn secondary');
        actions.append(use);
        if (result.answer && OCR_LONG_TYPES.has(question.answer_type)) actions.append(button('Adaugă la răspuns', () => { if (applyAnswer(result, true)) actions.replaceChildren(); }, 'btn secondary'));
      }
      preview.replaceChildren(details, actions);
    } catch (error) {
      if (panel.isConnected) {
        status.textContent = error.message || 'Extragerea textului nu a reușit.';
        status.classList.add('ocr-error');
      }
    } finally { processing = false; panel.setAttribute('aria-busy', 'false'); attach.disabled = camera.disabled = false; }
  }

  for (const picker of [files, cameraFile]) picker.addEventListener('change', event => {
    event.stopPropagation();
    const selected = Array.from(picker.files || []);
    picker.value = '';
    processFiles(selected);
  });
  return { panel, pending: () => processing };
}

function answerControl(question, initial = null, reasoning = '', clarify = false, ocrPath = null) {
  const type = question.answer_type || 'short_text';
  let control, read, answerInput, attachment;
  const options = normalizeOptions(question.options || question.choices || question.items || []);
  if (['multiple_choice', 'multiple_select'].includes(type) && options.length) {
    const multi = type === 'multiple_select';
    const initialValues = new Set((multi && Array.isArray(initial) ? initial : [initial]).map(v => String(v)));
    const inputs = [];
    control = el('fieldset', { class: 'choice-list' }, el('legend', {}, multi ? 'Alege toate variantele corecte' : 'Alege un răspuns'), options.map(option => {
      const radio = input({ type: multi ? 'checkbox' : 'radio', name: `choice-${question.id}`, value: String(option.value), checked: initialValues.has(String(option.value)) });
      inputs.push({ radio, value: option.value });
      return el('label', { class: 'choice' }, radio, el('span', {}, printable(option.label)));
    }));
    read = () => multi ? inputs.filter(item => item.radio.checked).map(item => item.value) : inputs.find(item => item.radio.checked)?.value ?? '';
  } else if (type === 'matching') {
    const left = question.left || question.matching_left || question.options?.left || question.pairs?.map(pair => pair.left) || [];
    const right = question.right || question.matching_right || question.options?.right || question.pairs?.map(pair => pair.right) || [];
    const leftOptions = normalizeOptions(left), rightOptions = normalizeOptions(right);
    if (leftOptions.length && rightOptions.length) {
      const selections = leftOptions.map(option => ({ value: option.value, input: select([['', 'Alege perechea'], ...rightOptions.map(r => [r.value, r.label])], initial?.[option.value]) }));
      control = div('question-form', selections.map((entry, i) => field(printable(leftOptions[i].label), entry.input)));
      read = () => Object.fromEntries(selections.map(entry => [entry.value, rightOptions.find(option => String(option.value) === entry.input.value)?.value ?? '']));
    }
  } else if (type === 'ordering' && options.length) {
    const initialOrder = Array.isArray(initial) ? initial : [];
    const fields = options.map((_, i) => select([['', 'Alege elementul'], ...options.map(o => [o.value, o.label])], initialOrder[i]));
    control = div('question-form', fields.map((item, index) => field(`Poziția ${index + 1}`, item)));
    read = () => fields.map(item => options.find(option => String(option.value) === item.value)?.value).filter(value => value !== undefined);
  }
  if (!control) {
    const long = ['composition', 'reasoning', 'reading', 'grammar', 'multi_step', 'long_text', 'open_text', 'open_ended'].includes(type);
    const placeholder = type === 'fraction' ? 'De exemplu, 3/4' : ['number', 'numeric'].includes(type) ? 'Scrie rezultatul' : type === 'composition' ? 'Scrie textul aici…' : 'Scrie răspunsul aici…';
    const item = long ? el('textarea', { rows: type === 'composition' ? 8 : 4, placeholder, value: initial === null ? '' : printable(initial), maxLength: 6000 }) : input({ value: initial === null ? '' : printable(initial), placeholder, inputMode: ['number', 'numeric'].includes(type) ? 'decimal' : 'text', maxLength: 6000, autocomplete: 'off' });
    answerInput = item;
    control = field(type === 'composition' ? 'Textul tău' : 'Răspunsul tău', item,
      question.subject === 'romanian' && ['composition', 'reasoning', 'reading', 'open_ended'].includes(type) ? 'Folosește exemple imaginare și evită datele personale.' : null);
    read = () => item.value.trim();
  }
  const showReasoning = clarify || (question.subject === 'math' && !['reasoning', 'composition', 'reading'].includes(type));
  let reasoningInput = null, reasoningDetails = null;
  const wrapper = div('question-form', control);
  if (showReasoning) {
    const reasoningLabel = question.subject === 'math' ? 'Cum ai rezolvat?' : 'Cum ai ales răspunsul?';
    reasoningInput = el('textarea', { rows: 3, value: reasoning || '', placeholder: 'Scrie calculele sau explică metoda folosită.', maxLength: 6000, 'aria-label': reasoningLabel });
    reasoningDetails = el('details', { class: 'reasoning', open: Boolean(reasoning) || clarify }, el('summary', {}, `${reasoningLabel} (opțional)`), reasoningInput);
    wrapper.append(reasoningDetails);
  }
  if (ocrPath && answerInput && OCR_WRITTEN_TYPES.has(type)) {
    attachment = attachmentControl(question, ocrPath, (result, append = false) => {
      if (result.answer) {
        const value = append ? [answerInput.value.trim(), result.answer].filter(Boolean).join('\n\n') : result.answer;
        if (value.length > 6000) { toast('Răspunsul poate avea cel mult 6 000 de caractere.', true); return false; }
        answerInput.value = value;
      }
      if (reasoningInput && result.reasoning) { reasoningInput.value = result.reasoning; reasoningDetails.open = true; }
      answerInput.dispatchEvent(new Event('input', { bubbles: true }));
      answerInput.focus();
      return true;
    }, () => !answerInput.value.trim() && !reasoningInput?.value.trim());
    wrapper.insertBefore(attachment.panel, reasoningDetails);
  }
  return { wrapper, pendingOCR: () => Boolean(attachment?.pending()), value: () => ({ answer: read(), reasoning: reasoningInput?.value.trim() || '' }) };
}
function isFilled(answer) {
  if (Array.isArray(answer)) return answer.length > 0 && answer.every(v => String(v).trim());
  if (answer !== null && typeof answer === 'object') return Object.values(answer).length > 0 && Object.values(answer).every(v => String(v).trim());
  return answer !== null && answer !== undefined && String(answer).trim() !== '';
}
function questionDisplay(question) {
  const passage = question.passage || question.reading_passage;
  return div('', passage ? el('blockquote', { class: 'info-box', style: { whiteSpace: 'pre-wrap' } }, passage) : null, el('p', { class: 'question-text' }, questionStatement(question)), visualAid(question.visual || question.visual_aid));
}
function rememberPractice(session = state.practice) {
  if (!session || state.practice !== session) return;
  localStorage.setItem('raisa.activePractice', JSON.stringify({ id: session.id, count: session.count, questionId: session.question.id,
    initial: session.initial, reasoning: session.reasoning, hint: session.hint, pendingId: session.pendingId, pendingPayload: session.pendingPayload }));
}
function clearPractice() {
  state.practice = null;
  localStorage.removeItem('raisa.activePractice');
  replaceRoute('exercitii');
  showPracticeSetup();
}
async function restorePractice(id) {
  const saved = readStored('raisa.activePractice');
  const route = location.hash;
  let data;
  try { data = await api(`/practice/${encodeURIComponent(id)}`); }
  catch (error) {
    if (error.status === 404 && location.hash === route) { clearPractice(); toast(error.message, true); return; }
    throw error;
  }
  if (state.route !== 'exercitii' || location.hash !== route) return;
  const sameQuestion = saved?.id === id && saved.questionId === data.question.id && (!data.question_number || saved.count === data.question_number);
  const last = data.last_attempt || {};
  const pendingId = sameQuestion && saved.pendingId !== last.submission_id ? saved.pendingId : null;
  state.practice = { id: data.session_id || id, question: data.question, count: data.question_number || (saved?.id === id ? saved.count : 1) || 1,
    feedback: data.last_feedback || null, hint: sameQuestion ? saved.hint || null : data.last_hint || null,
    initial: sameQuestion ? saved.initial ?? last.answer ?? null : last.answer ?? null,
    reasoning: sameQuestion ? saved.reasoning ?? last.reasoning ?? '' : last.reasoning || '',
    pendingId, pendingPayload: pendingId ? saved.pendingPayload : null };
  selectSubject(data.question.subject);
  replaceRoute(`exercitii/${encodeURIComponent(state.practice.id)}`);
  rememberPractice(); renderPractice();
}
function showPracticeSetup(competencyId = '') {
  if (competencyId) {
    const found = (state.curriculum.subjects || []).find(s => allCompetencies(s.id).some(c => c.id === competencyId));
    if (found) selectSubject(found.id);
  }
  const options = state.practiceConfig;
  const topic = topicSelect(options.topic || '');
  if (competencyId) {
    const containingTopic = allTopics().find(t => t.competencies?.some(c => c.id === competencyId));
    if (containingTopic) topic.value = containingTopic.id;
  }
  const difficulty = difficultySelect(options.difficulty || 'auto');
  const mode = modeSelect(options.mode || '');
  const setup = el('form', { class: 'card setup-card' }, heading(2, 'Alege ce vrei să exersezi'),
    div('selection-grid', field('Temă', topic), field('Dificultate', difficulty), field('Pregătire', mode)),
    competencyId ? div('info-box', p(`Competența aleasă: ${findCompetency(competencyId)?.title || competencyId}`)) : null,
    div('btn-row', el('button', { type: 'submit', class: 'btn' }, 'Începe exercițiile →')));
  setup.addEventListener('submit', event => {
    event.preventDefault();
    const submit = setup.querySelector('[type=submit]');
    busy(submit, async () => {
      const config = { subject: state.subject, topic: topic.value || null, difficulty: difficulty.value === 'auto' ? 'auto' : Number(difficulty.value), mode: mode.value || null };
      if (competencyId && allTopics().find(t => t.id === topic.value)?.competencies?.some(c => c.id === competencyId)) config.competency = competencyId;
      state.practiceConfig = config;
      const data = await api('/practice/start', { method: 'POST', body: Object.fromEntries(Object.entries(config).filter(([, value]) => value !== null)) });
      if (state.route !== 'exercitii') return;
      const id = data.session_id || data.id;
      let question = data.question;
      if (!question && id) question = (await api(`/practice/${encodeURIComponent(id)}/next`)).question;
      state.practice = { id, question, count: data.question_number || 1, feedback: null, hint: null, initial: null, reasoning: '', pendingId: null };
      replaceRoute(`exercitii/${encodeURIComponent(id)}`);
      rememberPractice(); renderPractice();
    });
  });
  const savedPractice = readStored('raisa.activePractice');
  const resume = savedPractice?.id ? card(heading(2, 'Ai o sesiune începută'), button('Continuă exercițiile', event => busy(event.currentTarget, () => restorePractice(savedPractice.id)), 'btn secondary')) : null;
  setContent(pageTitle('Probleme și exerciții', 'Lucrează câte un exercițiu. Dacă greșești, primești un indiciu și poți încerca din nou.'), subjectTabs(() => { state.practiceConfig = {}; showPracticeSetup(); }), resume, setup,
    sectionTitle('Lasă aplicația să aleagă'), card(p('Dificultatea automată și temele mixte te ajută să revii la noțiunile care au nevoie de atenție.'), button('Exerciții recomandate', event => busy(event.currentTarget, async () => {
      const data = await api('/practice/start', { method: 'POST', body: { subject: state.subject, difficulty: 'auto' } });
      if (state.route !== 'exercitii') return;
      state.practice = { id: data.session_id || data.id, question: data.question, count: data.question_number || 1, feedback: null, hint: null, initial: null, reasoning: '', pendingId: null };
      replaceRoute(`exercitii/${encodeURIComponent(state.practice.id)}`);
      rememberPractice(); renderPractice();
    }))));
}
function aiGradePanel(evaluation, includeFeedback = false) {
  if (!evaluation) return null;
  const score = evaluation.score ?? evaluation.points;
  const maximum = evaluation.max_score ?? evaluation.max_points;
  return div('ai-grade', div('ai-grade-heading', el('strong', {}, 'Punctaj estimat de AI'), el('strong', { class: 'ai-grade-score' }, `${printable(score)} / ${printable(maximum)}`)),
    includeFeedback && evaluation.feedback ? p(evaluation.feedback) : null,
    (evaluation.criteria || []).map(criterion => div('ai-grade-criterion', div('progress-pair', el('strong', {}, criterion.description || criterion.criterion_id), el('span', { class: 'ai-grade-points' }, `${printable(criterion.awarded)}${criterion.max_points !== undefined ? ` / ${criterion.max_points}` : ''} p`)), p(criterion.evidence, 'small'))),
    p('Punctajul poate fi confirmat de un adult.', 'small muted'));
}
function feedbackPanel(result, isHint = false) {
  const correct = result.correct === true || result.assessment === 'correct';
  const neutral = isHint || result.correct === null || result.assessment === 'ambiguous';
  const label = isHint ? 'Un indiciu' : result.ai_evaluation ? 'Analiza răspunsului tău' : correct ? 'Bravo, ai reușit!' : neutral ? 'Hai să mai verificăm' : 'Mai încearcă o dată';
  const messages = [result.feedback, result.explanation, result.hint, result.clarifying_question].filter(value => typeof value === 'string' && value.trim());
  const unique = [...new Set(messages)];
  const steps = result.explanation_steps || (result.reveal_solution ? result.solution : null);
  const panel = el('section', { class: `feedback${(correct || result.ai_evaluation) && !isHint ? '' : ' incorrect'}`, 'aria-live': 'polite' }, p(label, 'feedback-label'), unique.map(message => p(message)), Array.isArray(steps) && steps.length ? list(steps, true) : null, visualAid(result.visual_aid || result.visual));
  if (result.mastery !== null && result.mastery !== undefined) panel.append(div('mastery-feedback', p('Progres la această noțiune', 'small muted'), progressTrack(result.mastery)));
  if (result.score_kind === 'pending_review') panel.append(p('Răspunsul a fost salvat pentru evaluarea unui adult.', 'small muted'));
  if (result.ai_evaluation) panel.append(aiGradePanel(result.ai_evaluation));
  if (result.reveal_solution) panel.append(p('Acum încearcă un exercițiu asemănător, ca să verifici că ai înțeles.', 'small'));
  return panel;
}
async function nextPractice(control) {
  await busy(control, async () => {
    const session = state.practice;
    const next = await api(`/practice/${encodeURIComponent(session.id)}/next`);
    if (!next.question) { if (state.practice === session && state.route === 'exercitii') clearPractice(); toast('Ai terminat sesiunea. Poți începe una nouă.'); return; }
    Object.assign(session, { question: next.question, count: next.question_number || session.count + 1, feedback: null, hint: null, initial: null, reasoning: '', pendingId: null, pendingPayload: null });
    rememberPractice(session);
    if (state.route === 'exercitii' && state.practice === session) renderPractice();
  });
}
function renderPractice() {
  const session = state.practice;
  if (!session?.question) { showPracticeSetup(); return; }
  const { question, feedback, hint } = session;
  const action = feedback?.recommended_next_action;
  const finished = feedback && (feedback.correct === true || feedback.reveal_solution === true || feedback.can_retry === false || ['next_question', 'equivalent_question', 'easier_prerequisite'].includes(action));
  const formControl = answerControl(question, session.initial, session.reasoning, Boolean(feedback?.clarifying_question),
    finished ? null : `/practice/${encodeURIComponent(session.id)}/ocr`);
  const form = el('form', { class: 'question-form' }, formControl.wrapper);
  const captureDraft = () => {
    if (state.practice !== session || session.question.id !== question.id) return;
    const values = formControl.value();
    Object.assign(session, { initial: values.answer, reasoning: values.reasoning });
    rememberPractice(session);
  };
  formControl.wrapper.addEventListener('input', captureDraft);
  formControl.wrapper.addEventListener('change', captureDraft);
  if (finished) for (const item of form.querySelectorAll('input, textarea, select')) item.disabled = true;
  if (!finished) {
    const submit = el('button', { type: 'submit', class: 'btn' }, feedback ? 'Încearcă din nou' : 'Verifică răspunsul');
    const hintButton = button('Am nevoie de un indiciu', event => busy(event.currentTarget, async () => {
      if (formControl.pendingOCR()) throw new Error('Așteaptă extragerea textului din atașament.');
      Object.assign(session, { initial: formControl.value().answer, reasoning: formControl.value().reasoning });
      const result = await api(`/practice/${encodeURIComponent(session.id)}/hint`, { method: 'POST', body: { question_id: question.id } });
      session.hint = typeof result === 'string' ? { hint: result } : result;
      rememberPractice(session);
      if (state.route === 'exercitii' && state.practice === session) renderPractice();
    }), 'btn secondary');
    form.append(div('btn-row', submit, hintButton));
    form.addEventListener('submit', event => {
      event.preventDefault();
      if (formControl.pendingOCR()) { toast('Așteaptă extragerea textului din atașament.', true); return; }
      const values = formControl.value();
      if (!isFilled(values.answer)) { toast('Scrie sau alege un răspuns înainte de verificare.', true); return; }
      busy(submit, async () => {
        const payload = JSON.stringify(values);
        if (!session.pendingId || session.pendingPayload !== payload) { session.pendingId = crypto.randomUUID?.() || `${Date.now()}-${Math.random()}`; session.pendingPayload = payload; }
        Object.assign(session, { initial: values.answer, reasoning: values.reasoning });
        rememberPractice(session);
        let result;
        const body = { ...values, question_id: question.id, submission_id: session.pendingId };
        if (feedback && feedback.can_retry !== false) await api(`/practice/${encodeURIComponent(session.id)}/retry`, { method: 'POST', body: { question_id: question.id } });
        result = await api(`/practice/${encodeURIComponent(session.id)}/answer`, { method: 'POST', body });
        if (result.question && !('correct' in result) && !result.feedback) {
          Object.assign(session, { question: result.question, feedback: null, hint: null, initial: null, reasoning: '', pendingId: null });
        } else {
          Object.assign(session, { feedback: result, hint: null, initial: values.answer, reasoning: values.reasoning, pendingId: null });
        }
        rememberPractice(session);
        if (state.route === 'exercitii' && state.practice === session) renderPractice();
      });
    });
  }
  const competency = findCompetency(question.competency || question.competency_id);
  const cardNodes = [div('question-top', el('span', { class: 'chip' }, subjectLabel(question.subject || state.subject)), el('span', { class: 'small muted' }, levelLabel(question.difficulty))),
    heading(2, competency?.title || 'Rezolvă exercițiul'), questionDisplay(question), form,
    feedback ? feedbackPanel(feedback) : null, hint ? feedbackPanel(hint, true) : null];
  if (feedback && (finished || action === 'recommend_theory')) {
    cardNodes.push(div('btn-row', finished ? button(feedback.reveal_solution ? 'Exercițiu asemănător →' : 'Următorul exercițiu →', event => nextPractice(event.currentTarget)) : null,
      competency?.lessons?.[0] ? link('Vezi teoria', lessonRoute(competency.lessons[0].id), 'btn secondary') : null,
      feedback.prerequisite_lesson_id ? link('Repetă noțiunea necesară', lessonRoute(feedback.prerequisite_lesson_id), 'btn secondary') : null));
  }
  setContent(div('practice-shell', div('practice-settings', button('← Alege alte exerciții', clearPractice, 'btn ghost'), el('span', { class: 'question-count' }, `Exercițiul ${session.count}`)), div('card exercise-card', cardNodes)));
}

function normalizedTestSession(data) {
  const source = data.session || data;
  const answerMap = {};
  if (Array.isArray(source.answers)) {
    for (const answer of source.answers) if (answer.question_id) answerMap[answer.question_id] = { answer: answer.answer, reasoning: answer.reasoning || '' };
  } else {
    for (const [id, value] of Object.entries(source.answers || {})) answerMap[id] = value && typeof value === 'object' && 'answer' in value ? value : { answer: value, reasoning: '' };
  }
  return {
    id: source.session_id || source.id, title: source.title || 'Test', subject: source.subject || state.subject,
    questions: source.questions || [], answers: answerMap, duration: Number(source.duration_minutes || 0),
    start: parseTimestamp(source.started_at), index: 0, saving: null, activeControl: null,
  };
}
function parseTimestamp(value) {
  if (typeof value === 'number') return value < 1e12 ? value * 1000 : value;
  const parsed = Date.parse(value || '');
  return Number.isFinite(parsed) ? parsed : Date.now();
}
function rememberTest(test = state.test) {
  if (!test || state.test !== test) return;
  localStorage.setItem('raisa.activeTest', test.id);
  localStorage.setItem('raisa.testDraft', JSON.stringify({ id: test.id, questionId: test.questions[test.index]?.id, pending: test.pending || {} }));
}
function forgetTest(id) {
  if (localStorage.getItem('raisa.activeTest') === id) localStorage.removeItem('raisa.activeTest');
  if (readStored('raisa.testDraft')?.id === id) localStorage.removeItem('raisa.testDraft');
}
async function restoreTest(id) {
  const route = location.hash;
  let data;
  try { data = await api(`/tests/${encodeURIComponent(id)}`); }
  catch (error) {
    if (error.status === 404 && location.hash === route) { forgetTest(id); state.test = null; state.testResults = null; replaceRoute('teste'); await showTests(); toast(error.message, true); return; }
    throw error;
  }
  if (state.route !== 'teste' || location.hash !== route) return;
  if (data.submitted || data.status === 'submitted' || data.completed_at) {
    const result = await api(`/tests/${encodeURIComponent(id)}/results`);
    if (state.route !== 'teste' || location.hash !== route) return;
    forgetTest(id); state.test = null; state.testResults = result;
    replaceRoute(`teste/${encodeURIComponent(id)}`); renderTestResults(); return;
  }
  const test = normalizedTestSession(data);
  const saved = readStored('raisa.testDraft');
  if (saved?.id === test.id) {
    const index = test.questions.findIndex(question => question.id === saved.questionId);
    if (index >= 0) test.index = index;
    test.pending = {};
    for (const question of test.questions) {
      const draft = saved.pending?.[question.id];
      if (draft && JSON.stringify(test.answers[question.id]) !== JSON.stringify(draft)) {
        test.pending[question.id] = draft;
        test.answers[question.id] = draft;
      }
    }
  }
  state.test = test; state.testResults = null;
  selectSubject(test.subject);
  replaceRoute(`teste/${encodeURIComponent(test.id)}`);
  rememberTest(); renderTest();
  if (Object.keys(test.pending || {}).length && (!test.duration || Date.now() < test.start + test.duration * 60000)) await saveTestAnswer({ quiet: true });
}
async function startTest(config, control) {
  await busy(control, async () => {
    const data = await api('/tests/start', { method: 'POST', body: config });
    if (state.route !== 'teste') return;
    state.test = normalizedTestSession(data);
    state.testResults = null;
    replaceRoute(`teste/${encodeURIComponent(state.test.id)}`);
    rememberTest();
    renderTest();
  });
}
async function showTests() {
  showLoading('Teste');
  let catalog = [];
  try { const data = await api('/tests'); catalog = data.tests || []; }
  catch (error) { toast(error.message, true); }
  if (state.route !== 'teste') return;
  const config = state.testConfig;
  const types = [ ['diagnostic', 'Evaluare inițială'], ['chapter', 'Evaluare pe capitol'], ['mixed', 'Evaluare mixtă'], ['national', 'Simulare Evaluare Națională'], ['admission', 'Simulare de admitere'], ['olympiad', 'Pregătire pentru olimpiadă'], ['revision', 'Recapitulare personalizată'], ['retention', 'Test de consolidare'] ];
  const type = select(types, config.type || 'mixed');
  const topic = topicSelect(config.topic || '');
  const count = numberInput(config.count || 10, 1, 50);
  const duration = numberInput(config.duration_minutes ?? 30, 0, 240);
  const scoring = select([['equal', 'Puncte egale'], ['difficulty_weighted', 'Punctaj în funcție de dificultate']], config.scoring_method || 'equal');
  const difficulty = difficultySelect(config.difficulty || 'auto');
  const start = el('button', { type: 'submit', class: 'btn' }, 'Începe testul →');
  const form = el('form', { class: 'card setup-card' }, heading(2, 'Configurează un test'), div('selection-grid', field('Tipul testului', type), field('Temă', topic), field('Dificultate', difficulty), field('Număr de exerciții', count), field('Timp de lucru (minute)', duration, 'Alege 0 pentru un test fără limită de timp.'), field('Metoda de punctare', scoring)), div('btn-row', start));
  form.addEventListener('submit', event => {
    event.preventDefault();
    const data = { subject: state.subject, type: type.value, difficulty: difficulty.value === 'auto' ? 'auto' : Number(difficulty.value), count: Number(count.value), duration_minutes: Number(duration.value), scoring_method: scoring.value };
    if (topic.value) data.topics = [topic.value];
    state.testConfig = { ...data, topic: topic.value };
    startTest(data, start);
  });
  const resume = localStorage.getItem('raisa.activeTest');
  const resumeCard = resume ? card(heading(2, 'Ai un test început'), p('Poți relua de unde ai rămas.'), button('Continuă testul', event => busy(event.currentTarget, () => restoreTest(resume)))) : null;
  const choices = catalog.filter(t => t.subject === state.subject || t.subject === 'mixed' || !t.subject);
  const cards = choices.map(t => div('card test-card', el('span', { class: 'chip' }, testTypeLabel(t.type)), heading(3, t.title), p(t.description || [subjectLabel(t.subject), t.duration_minutes ? `${t.duration_minutes} min` : 'Fără limită de timp', (t.question_count ?? t.question_ids?.length) ? `${t.question_count ?? t.question_ids.length} exerciții` : ''].filter(Boolean).join(' · '), 'small muted'), t.scoring && typeof t.scoring === 'string' ? p(t.scoring, 'small muted') : null,
    button('Începe testul', event => startTest({ test_id: t.id, subject: t.subject || state.subject }, event.currentTarget), 'btn secondary')));
  setContent(pageTitle('Teste', 'Verifică ce ai învățat. Vei vedea rezultatele și explicațiile după ce predai testul.'), subjectTabs(() => { state.testConfig = {}; showTests(); }), resumeCard, form,
    sectionTitle('Teste și simulări pregătite'), cards.length ? div('grid test-cards', cards) : card(p('Momentan poți configura un test din opțiunile de mai sus.', 'muted')));
}
function currentTestAnswer() {
  if (!state.test?.activeControl) return null;
  return state.test.activeControl.value();
}
function captureTestDraft(test = state.test) {
  if (!test || state.test !== test || !test.activeControl || !test.questions[test.index]) return;
  const questionId = test.questions[test.index].id;
  const values = currentTestAnswer();
  if (!values) return;
  if (JSON.stringify(test.answers[questionId]) !== JSON.stringify(values)) {
    test.answers[questionId] = values;
    test.pending = test.pending || {};
    test.pending[questionId] = values;
  }
  rememberTest(test);
}
async function saveTestAnswer({ quiet = false } = {}) {
  const test = state.test;
  if (!test || !test.activeControl || !test.questions[test.index]) return;
  captureTestDraft(test);
  if (!Object.keys(test.pending || {}).length) return;
  clearTimeout(test.autosave);
  const save = async () => {
    for (const [id, answer] of Object.entries(test.pending || {})) {
      await api(`/tests/${encodeURIComponent(test.id)}/answers`, { method: 'PUT', body: { question_id: id, ...answer } });
      if (test.pending[id] === answer) delete test.pending[id];
      rememberTest(test);
    }
  };
  const previous = test.saving || Promise.resolve();
  test.saving = previous.catch(() => {}).then(save);
  const saveLabel = main.querySelector('#save-status');
  if (saveLabel) saveLabel.textContent = 'Se salvează…';
  try { await test.saving; if (saveLabel) saveLabel.textContent = 'Salvat automat'; }
  catch (error) { if (saveLabel) saveLabel.textContent = 'Salvarea nu a reușit'; if (!quiet) throw error; }
}
async function switchTestQuestion(index, control) {
  const test = state.test;
  if (!test || index < 0 || index >= test.questions.length) return;
  if (test.activeControl?.pendingOCR()) { toast('Așteaptă extragerea textului din atașament.', true); return; }
  await busy(control, async () => { await saveTestAnswer(); test.index = index; rememberTest(test); renderTest(); });
}
async function flushTest() {
  const test = state.test;
  if (!test) return;
  if (test.activeControl?.pendingOCR()) throw new Error('Așteaptă extragerea textului din atașament.');
  await saveTestAnswer();
  if (test.saving) await test.saving.catch(() => {});
  for (const [id, value] of Object.entries(test.pending || {})) {
    await api(`/tests/${encodeURIComponent(test.id)}/answers`, { method: 'PUT', body: { question_id: id, ...value } });
    delete test.pending[id];
    rememberTest(test);
  }
}
async function submitTest(control, expired = false) {
  const test = state.test;
  if (!test || test.submitting) return;
  if (!expired && test.activeControl?.pendingOCR()) { toast('Așteaptă extragerea textului din atașament.', true); return; }
  const answered = test.questions.filter(question => isFilled(question.id === test.questions[test.index]?.id ? currentTestAnswer()?.answer : test.answers[question.id]?.answer)).length;
  expired = expired || (test.duration > 0 && Date.now() >= test.start + test.duration * 60000);
  if (!expired && !confirm(answered === test.questions.length ? 'Predai testul acum?' : `Ai completat ${answered} din ${test.questions.length} exerciții. Predai testul acum?`)) return;
  test.submitting = true;
  await busy(control, async () => {
    try {
      if (!expired) await flushTest();
      else if (test.saving) await test.saving.catch(() => {});
      const result = await api(`/tests/${encodeURIComponent(test.id)}/submit`, { method: 'POST', body: {} });
      state.testResults = result.review || result.results ? result.results || result : await api(`/tests/${encodeURIComponent(test.id)}/results`);
      clearInterval(state.timer); state.test = null; forgetTest(test.id);
      if (state.route === 'teste') { replaceRoute(`teste/${encodeURIComponent(test.id)}`); renderTestResults(); }
    } finally { test.submitting = false; }
  });
}
function updateTestTimer() {
  const test = state.test;
  if (!test || state.route !== 'teste') return;
  const timer = document.querySelector('#test-timer');
  if (!timer) return;
  if (test.duration <= 0) { timer.textContent = 'Fără limită de timp'; return; }
  const left = Math.max(0, Math.ceil((test.start + test.duration * 60000 - Date.now()) / 1000));
  timer.textContent = `${String(Math.floor(left / 60)).padStart(2, '0')}:${String(left % 60).padStart(2, '0')}`;
  timer.classList.toggle('urgent', left < 60);
  if (left === 0 && !test.submitting && !test.expiryTriggered) {
    test.expiryTriggered = true;
    toast('Timpul de lucru s-a încheiat. Se predă testul.');
    submitTest(document.querySelector('#submit-test'), true);
  }
}
function renderTest() {
  const test = state.test;
  if (!test?.questions.length) { showTests(); return; }
  clearInterval(state.timer);
  const question = test.questions[test.index];
  const saved = test.answers[question.id];
  const controls = answerControl(question, saved?.answer ?? null, saved?.reasoning || '', false, `/tests/${encodeURIComponent(test.id)}/ocr`);
  test.activeControl = controls;
  const debounce = () => {
    captureTestDraft(test);
    clearTimeout(test.autosave);
    test.autosave = setTimeout(() => saveTestAnswer({ quiet: true }), 550);
  };
  controls.wrapper.addEventListener('input', debounce);
  controls.wrapper.addEventListener('change', debounce);
  const navigation = div('question-nav', test.questions.map((q, index) => {
    const cls = index === test.index ? 'current' : isFilled(test.answers[q.id]?.answer) ? 'answered' : '';
    return button(String(index + 1), event => switchTestQuestion(index, event.currentTarget), cls, { 'aria-label': `Exercițiul ${index + 1}`, 'aria-current': index === test.index ? 'step' : undefined });
  }));
  const exit = button('← Lista de teste', event => busy(event.currentTarget, async () => { await flushTest(); clearInterval(state.timer); state.test = null; replaceRoute('teste'); showTests(); }), 'btn ghost');
  const submit = button('Predă testul', event => submitTest(event.currentTarget), 'btn', { id: 'submit-test' });
  const navigationActions = div('test-nav-actions', button('← Înapoi', event => switchTestQuestion(test.index - 1, event.currentTarget), 'btn secondary', { disabled: test.index === 0 }), test.index < test.questions.length - 1 ? button('Următorul →', event => switchTestQuestion(test.index + 1, event.currentTarget), 'btn secondary') : submit);
  setContent(div('practice-shell', div('test-top', exit, el('span', { class: 'timer', id: 'test-timer', 'aria-label': 'Timp rămas' }, '…')), heading(1, test.title),
    p('Răspunsurile sunt salvate automat. Poți reveni la oricare dintre exerciții înainte de a preda testul.', 'muted small'), navigation,
    div('card exercise-card', div('question-top', el('span', { class: 'chip' }, subjectLabel(question.subject || test.subject)), el('span', { class: 'question-count' }, `Exercițiul ${test.index + 1} din ${test.questions.length}`)), questionDisplay(question), controls.wrapper, el('p', { class: 'muted small', id: 'save-status', role: 'status' }, 'Se salvează automat'), navigationActions),
    test.index < test.questions.length - 1 ? div('btn-row', submit) : null));
  updateTestTimer(); state.timer = setInterval(updateTestTimer, 1000);
}
function isCodedAssessment(result) {
  return result.scoring_method === 'codes' || result.score_kind === 'coded_assessment';
}
function codeLabel(code) { return code === null || code === undefined || code === '' ? 'În așteptarea evaluării' : `Cod ${printable(code)}`; }
function codedSummary(result) {
  const counts = new Map();
  for (const item of result.review || []) {
    const code = item.assessment_code;
    if (code !== null && code !== undefined && code !== '') counts.set(String(code), (counts.get(String(code)) || 0) + 1);
  }
  if (!counts.size && result.code_counts && typeof result.code_counts === 'object') {
    for (const [code, count] of Object.entries(result.code_counts)) counts.set(code, Number(count) || 0);
  }
  const entries = [...counts.entries()].sort(([a], [b]) => a.localeCompare(b, 'ro', { numeric: true }));
  return div('card', heading(2, 'Rezultate pe coduri'), p('Evaluare conform codurilor din barem.', 'muted'),
    typeof result.scoring === 'string' ? p(result.scoring, 'small muted') : null,
    entries.length ? div('code-summary', entries.map(([code, count]) => div('code-pill', el('span', {}, codeLabel(code)), el('strong', {}, count), el('small', {}, count === 1 ? 'exercițiu' : 'exerciții')))) : p('Codurile vor apărea după evaluare.', 'small muted'),
    result.pending_count ? p(`${result.pending_count} exerciții așteaptă evaluarea.`, 'small muted') : null);
}
function subjectScoreSummary(result) {
  const values = Object.entries(result.subject_scores || {});
  if (!values.length) return null;
  return div('progress-list', values.map(([subject, value]) => div('progress-pair', el('strong', {}, subjectLabel(subject)), p(`${value.score} / ${value.max_points} puncte${value.pending_count ? ` · ${value.pending_count} în așteptare` : ''}`, 'small'))));
}
function renderTestResults() {
  const result = state.testResults;
  if (!result) { showTests(); return; }
  const coded = isCodedAssessment(result);
  const score = result.score ?? result.points ?? 0;
  const maximum = result.max_points ?? result.max_score ?? 0;
  const aiItems = (result.review || []).filter(item => item.points === null && item.personalised_feedback?.ai_evaluation?.max_score > 0);
  const estimatedTotal = Math.round((Number(score) + aiItems.reduce((sum, item) => {
    const grade = item.personalised_feedback.ai_evaluation;
    return sum + Number(item.max_points) * grade.score / grade.max_score;
  }, 0)) * 100) / 100;
  const percent = maximum ? Math.round(Number(score) / Number(maximum) * 100) : null;
  const scoreKindLabels = { pending_review: 'Punctaj confirmat până acum', local_verified: 'Punctaj verificat local', official: 'Punctaj conform baremului oficial', ai_estimated: 'Punctaj estimat cu ajutorul AI', estimated: 'Punctaj estimat', local: 'Punctaj calculat local', automatic: 'Punctaj calculat automat', human_verified: 'Punctaj verificat de un adult', pending: 'Evaluare în așteptare' };
  const kind = scoreKindLabels[result.score_kind] || result.score_kind || 'Punctaj calculat de aplicație';
  const reviews = (result.review || result.questions || []).map((item, index) => {
    const question = typeof item.question === 'object' ? item.question : { question: item.question || item.statement };
    const correctness = item.correct === true ? 'Corect' : item.correct === false ? 'De revăzut' : 'Necesită evaluare';
    const competency = item.competency || question.competency;
    const c = findCompetency(competency);
    const solution = item.solution || item.explanation_steps;
    return div('card review-card', div('review-heading', heading(3, `Exercițiul ${index + 1}`), el('span', { class: item.correct === true ? 'correct-label' : item.correct === false ? 'incorrect-label' : 'muted' }, coded ? codeLabel(item.assessment_code) : `${correctness}${item.points !== undefined ? ` · ${item.points ?? '—'}/${item.max_points ?? ''} p` : ''}`)),
      p(questionStatement(question)), visualAid(question.visual), coded && item.allowed_codes?.[item.assessment_code] ? p(printable(item.allowed_codes[item.assessment_code]), 'small muted') : null, p(`Răspunsul tău: ${printable(item.answer)}`, 'small'), item.expected_answer !== undefined && item.correct !== true && item.correct !== null ? p(`Răspunsul așteptat: ${printable(item.expected_answer)}`, 'small') : null, item.feedback && !item.personalised_feedback?.ai_evaluation ? p(item.feedback) : null, aiGradePanel(item.personalised_feedback?.ai_evaluation, true),
      solution?.length ? el('details', { class: 'example' }, el('summary', {}, 'Rezolvare și explicație'), Array.isArray(solution) ? list(solution, true) : p(solution)) : null,
      item.correct !== true && competency ? div('btn-row', (item.lesson_id || c?.lessons?.[0]?.id) ? link('Deschide lecția', lessonRoute(item.lesson_id || c.lessons[0].id), 'btn secondary') : null, link('Exersează', practiceRoute(competency), 'btn secondary'),
        item.question?.id && result.session_id && !item.personalised_feedback?.ai_evaluation ? button('Analizează răspunsul', event => {
          const control = event.currentTarget;
          busy(control, async () => {
            const detail = await api(`/tests/${encodeURIComponent(result.session_id)}/analysis`, { method: 'POST', body: { question_id: item.question.id } });
            control.parentElement.after(feedbackPanel(detail)); control.remove();
          });
        }, 'btn secondary') : null) : null);
  });
  const weak = (result.weak_competencies || []).map(value => {
    const id = typeof value === 'string' ? value : value.id || value.competency;
    return id ? link(findCompetency(id)?.title || value.title || id, practiceRoute(id), 'btn secondary') : null;
  });
  setContent(pageTitle('Rezultatul testului', result.title || 'Ai încheiat testul!'), coded ? codedSummary(result) : div('card', heading(2, `${score} / ${maximum} puncte`), p(kind, 'muted'), aiItems.length ? p(`Punctaj estimat până acum, inclusiv AI: ${estimatedTotal} / ${maximum} puncte`) : null, typeof result.scoring === 'string' ? p(result.scoring, 'small muted') : null, subjectScoreSummary(result), result.pending_count ? p(`${result.pending_count} exerciții așteaptă confirmarea punctajului.`, 'small muted') : null, percent !== null ? progressTrack(percent / 100) : null, percent !== null ? p(`${percent}% din punctaj`, 'small muted') : null),
    weak.length ? sectionTitle('Ce poți repeta') : null, weak.length ? card(div('btn-row', weak)) : null,
    sectionTitle('Exercițiu cu exercițiu'), reviews.length ? reviews : p('Rezultatul detaliat este disponibil în raport.', 'muted'),
    div('btn-row', button('Alege alt test', () => { state.testResults = null; replaceRoute('teste'); showTests(); }), link('Exersează în ritmul tău', '#/exercitii')));
}

function checkField(label, checked, help) {
  const node = input({ type: 'checkbox', checked: Boolean(checked) });
  return { node, wrapper: div('field', el('label', { class: 'check-label' }, node, label), help ? el('small', {}, help) : null) };
}
function showAdminLogin() {
  const pin = input({ type: 'password', autocomplete: 'current-password', required: true, placeholder: 'PIN de administrare' });
  const submit = el('button', { type: 'submit', class: 'btn' }, 'Autentificare');
  const form = el('form', { class: 'card admin-login' }, heading(2, 'Acces pentru adulți'), p('Autentificarea este necesară pentru setările și rapoartele detaliate.'), field('PIN', pin), div('btn-row', submit));
  form.addEventListener('submit', event => {
    event.preventDefault();
    busy(submit, async () => {
      const response = await api('/admin/login', { method: 'POST', body: { pin: pin.value } });
      state.adminToken = response.token; sessionStorage.setItem('raisa.adminToken', state.adminToken);
      pin.value = ''; showAdmin();
    });
  });
  setContent(pageTitle('Spațiul adultului', 'Rapoarte de învățare și configurarea aplicației.'), form);
}
function logout() { state.adminToken = ''; sessionStorage.removeItem('raisa.adminToken'); showAdminLogin(); }
function makeUsageView(usage, settings) {
  const knownPrices = Number(settings.input_price_per_million) > 0 && Number(settings.output_price_per_million) > 0;
  const n = value => value === undefined || value === null ? '—' : value;
  const entries = [
    ['Cereri astăzi', usage.today_requests ?? usage.daily_requests ?? usage.requests_today ?? usage.requests],
    ['Tokenuri de intrare', usage.input_tokens ?? usage.total_input_tokens],
    ['Tokenuri de ieșire', usage.output_tokens ?? usage.total_output_tokens],
    ['Cost estimat (USD)', knownPrices ? usage.estimated_cost ?? usage.estimated_cost_usd ?? usage.cost ?? usage.cost_usd : null],
  ];
  return div('', div('grid', entries.map(([label, value]) => div('card stat', el('strong', {}, n(value)), el('span', {}, label)))), !knownPrices ? p('Estimarea costurilor este indisponibilă până la configurarea tarifelor modelului.', 'small muted') : null);
}
function rubricDisplay(rubric, showPoints = true) {
  if (!rubric) return null;
  const criteria = Array.isArray(rubric) ? rubric : rubric.criteria;
  if (Array.isArray(criteria)) {
    return el('section', { class: 'info-box' }, heading(3, 'Criterii de evaluare'), list(criteria.map(criterion => {
      if (typeof criterion === 'string') return criterion;
      const description = criterion.description || criterion.label || criterion.title || printable(criterion);
      const points = criterion.max_points ?? criterion.points;
      return showPoints && points !== undefined ? `${description} (${points} p)` : description;
    })));
  }
  return div('info-box', heading(3, 'Criterii de evaluare'), p(printable(rubric)));
}
function practiceReviewPanel(data) {
  if (!data) return card(errorBox('Lista răspunsurilor de evaluat nu este momentan disponibilă.'));
  const reviews = data.reviews || [];
  if (!reviews.length) return card(p('Nu sunt răspunsuri deschise de evaluat.', 'muted'));
  return div('progress-list', reviews.map(item => {
    const question = item.question || {};
    const assessment = select([['', 'Alege evaluarea'], ['correct', 'Corect'], ['partial', 'Parțial corect'], ['incorrect', 'Incorect']], '', { required: true });
    const feedback = el('textarea', { rows: 3, placeholder: 'Explică ce a reușit elevul și unde poate îmbunătăți.', maxLength: 5000 });
    const submit = el('button', { type: 'submit', class: 'btn' }, 'Salvează evaluarea exercițiului');
    const form = el('form', { class: 'question-form practice-review-form' }, div('selection-grid', field('Evaluare', assessment), field('Observații pentru elev', feedback)), div('btn-row', submit));
    form.addEventListener('submit', event => {
      event.preventDefault();
      if (!assessment.value) { toast('Alege evaluarea înainte de salvare.', true); return; }
      busy(submit, async () => {
        await api(`/admin/practice-reviews/${encodeURIComponent(item.id)}`, { adult: true, method: 'PUT', body: { assessment: assessment.value, feedback: feedback.value.trim() } });
        toast('Evaluarea exercițiului a fost salvată.');
        await showAdmin();
      });
    });
    const evaluation = item.ai_evaluation;
    return card(div('question-top', el('span', { class: 'chip' }, subjectLabel(question.subject)), item.created_at ? p(new Date(item.created_at).toLocaleDateString('ro-RO'), 'small muted') : null), heading(3, questionStatement(question)),
      heading(4, 'Răspunsul elevului'), el('p', { class: 'student-written' }, printable(item.answer)),
      item.reasoning ? el('section', {}, heading(4, 'Raționament'), el('p', { class: 'student-written' }, printable(item.reasoning))) : null,
      rubricDisplay(item.rubric), item.solution?.length ? el('details', { class: 'example' }, el('summary', {}, 'Rezolvare de referință'), Array.isArray(item.solution) ? list(item.solution, true) : p(printable(item.solution))) : null,
      aiGradePanel(evaluation, true), form);
  }));
}
async function showAdmin() {
  if (!state.adminToken) { showAdminLogin(); return; }
  showLoading('Spațiul adultului');
  let settings, usage, progress, competencies, testHistory, practiceReviews;
  try {
    [settings, usage, progress, competencies] = await Promise.all([api('/admin/settings', { adult: true }), api('/admin/ai/usage', { adult: true }), api('/progress'), api('/progress/competencies')]);
    [testHistory, practiceReviews] = await Promise.all([
      api('/admin/tests', { adult: true }).catch(() => null),
      api('/admin/practice-reviews', { adult: true }).catch(() => null),
    ]);
    if (!state.adminToken) { showAdminLogin(); return; }
  } catch (error) {
    if (!state.adminToken) { showAdminLogin(); return; }
    setContent(pageTitle('Spațiul adultului'), errorBox(error.message), button('Încearcă din nou', showAdmin)); return;
  }
  if (state.route !== 'adult') return;
  const ai = settings.ai || settings;
  const enabled = checkField('Activează tutorul AI', ai.enabled, 'Include interpretarea răspunsurilor numerice scrise în cuvinte sau cu greșeli de tastare.');
  const generation = checkField('Permite generarea dinamică de exerciții', ai.generation_enabled);
  const grading = checkField('Permite evaluarea asistată AI a răspunsurilor deschise', ai.grading_enabled, 'Trimite textele fără date personale detectabile pentru analiză și punctaj pe criterii.');
  const provider = select([['openai', 'OpenAI']], ai.provider || 'openai');
  const model = input({ value: ai.model || '', placeholder: 'gpt-4.1-nano', autocomplete: 'off' });
  const key = input({ type: 'password', placeholder: ai.key_configured ? 'Cheie configurată' : 'Introdu o cheie API', autocomplete: 'new-password', disabled: ai.key_managed_by_env });
  const effort = select([['', 'Implicit'], ['none', 'Fără'], ['minimal', 'Minim'], ['low', 'Redus'], ['medium', 'Mediu'], ['high', 'Ridicat'], ['xhigh', 'Foarte ridicat']], ai.reasoning_effort || '');
  const output = numberInput(ai.max_output_tokens ?? 1200, 128, 16000);
  const timeout = numberInput(ai.timeout ?? 30, 1, 120, 0.1);
  const retries = numberInput(ai.max_retries ?? 1, 0, 3);
  const daily = numberInput(ai.daily_request_limit ?? 100, 0, 10000);
  const budget = numberInput(ai.budget ?? 5, 0, 10000, 0.01);
  const inputPrice = numberInput(ai.input_price_per_million ?? 0, 0, 10000, 0.0001);
  const outputPrice = numberInput(ai.output_price_per_million ?? 0, 0, 10000, 0.0001);
  const intervalValues = settings.review_intervals || settings.spaced_repetition_intervals || [1, 3, 7, 14, 30];
  const intervals = input({ value: Array.isArray(intervalValues) ? intervalValues.join(', ') : '1, 3, 7, 14, 30' });
  const saveButton = el('button', { type: 'submit', class: 'btn' }, 'Salvează setările');
  const status = div('status', ai.key_configured ? 'Există o cheie API configurată pe server.' : 'Aplicația poate fi folosită fără cheie API.');
  const form = el('form', { class: 'card admin-settings' }, heading(2, 'Configurarea tutorului AI'), status,
    enabled.wrapper, generation.wrapper, grading.wrapper,
    div('selection-grid', field('Furnizor API', provider), field('Model', model), field('Cheie API', key, ai.key_managed_by_env ? 'Cheia se gestionează în variabilele private din Vercel.' : 'Cheia este transmisă doar serverului local și nu este afișată ulterior.'), field('Efort de raționament', effort, 'În funcție de opțiunile modelului selectat.'), field('Număr maxim de tokenuri de ieșire', output), field('Termen de răspuns (secunde)', timeout), field('Număr maxim de reîncercări', retries), field('Limită zilnică de cereri', daily), field('Buget estimat (USD)', budget, 'Valoarea 0 dezactivează plafonul de cost. Limita zilnică de cereri rămâne activă.'), field('Cost intrare per milion de tokenuri (USD)', inputPrice, 'Introdu tariful modelului pentru a estima costurile.'), field('Cost ieșire per milion de tokenuri (USD)', outputPrice, 'Valoarea 0 indică un tarif necunoscut pentru estimare.')),
    heading(3, 'Recapitulare'), field('Intervale de repetare (zile)', intervals, 'Separă numerele prin virgule.'),
    div('btn-row', saveButton, button('Testează conexiunea', event => busy(event.currentTarget, async () => {
      const response = await api('/admin/ai/test-connection', { method: 'POST', adult: true, body: {} });
      toast(response.message || (response.ok || response.success ? 'Conexiunea este disponibilă.' : 'Conexiunea nu este disponibilă.'), response.ok === false || response.success === false);
    }), 'btn secondary')));
  form.addEventListener('submit', event => {
    event.preventDefault();
    busy(saveButton, async () => {
      const data = { provider: provider.value, model: model.value.trim(), enabled: enabled.node.checked, generation_enabled: generation.node.checked, grading_enabled: grading.node.checked, reasoning_effort: effort.value || '', max_output_tokens: Number(output.value), timeout: Number(timeout.value), max_retries: Number(retries.value), daily_request_limit: Number(daily.value), budget: Number(budget.value), input_price_per_million: Number(inputPrice.value), output_price_per_million: Number(outputPrice.value), review_intervals: intervals.value.split(',').map(value => Number(value.trim())).filter(value => Number.isInteger(value) && value > 0) };
      if (key.value.trim()) data.api_key = key.value.trim();
      await api('/admin/settings', { method: 'PUT', adult: true, body: data });
      key.value = ''; toast('Setările au fost salvate.'); showAdmin();
    });
  });
  const stats = div('grid stat-grid', [[progress.total_attempts || 0, 'Încercări'], [progress.correct_attempts || 0, 'Răspunsuri corecte'], [progress.completed_tests || 0, 'Teste finalizate']].map(([value, name]) => div('card stat', el('strong', {}, value), el('span', {}, name))));
  const competenciesTable = card(div('table-wrap', el('table', { class: 'data-table' }, el('thead', {}, el('tr', {}, ['Competență', 'Disciplină', 'Nivel', 'Stăpânire', 'Recapitulare'].map(title => el('th', {}, title)))), el('tbody', {}, (competencies.competencies || []).map(c => el('tr', {}, el('td', {}, c.title || c.id), el('td', {}, subjectLabel(c.subject)), el('td', {}, competencyStatus(c)), el('td', {}, c.mastery === null || c.mastery === undefined ? '—' : div('', p(`${Math.round(c.mastery * 100)}%`, 'small'), progressTrack(c.mastery))), el('td', {}, c.due_at ? new Date(c.due_at).toLocaleDateString('ro-RO') : '—')))))));
  const history = testHistory ? card(div('table-wrap', el('table', { class: 'data-table' }, el('thead', {}, el('tr', {}, ['Test', 'Rezultat', 'În așteptare', 'Detalii'].map(title => el('th', {}, title)))), el('tbody', {}, (testHistory.tests || []).map(t => el('tr', {}, el('td', {}, t.title), el('td', {}, isCodedAssessment(t) ? 'Evaluare pe coduri' : `${t.score ?? '—'}/${t.max_points ?? '—'}`), el('td', {}, t.pending_count || 0), el('td', {}, button('Deschide', event => busy(event.currentTarget, () => showAdminTest(t.id || t.session_id)), 'btn secondary')))))))) : null;
  const privacy = card(heading(2, 'Date locale și confidențialitate'), p('Poți exporta sau șterge istoricul educațional local. Rapoartele rămân accesibile doar în spațiul adultului.'), div('btn-row', button('Exportă datele', event => busy(event.currentTarget, async () => {
    const data = await api('/admin/export', { adult: true });
    const blob = new Blob([JSON.stringify(data, null, 2)], { type: 'application/json' });
    const url = URL.createObjectURL(blob);
    const anchor = el('a', { href: url, download: `raisa-progres-${new Date().toISOString().slice(0, 10)}.json` });
    document.body.append(anchor); anchor.click(); anchor.remove(); setTimeout(() => URL.revokeObjectURL(url), 1000);
  }), 'btn secondary'), button('Șterge progresul', event => {
    if (!confirm('Ștergi definitiv toate datele de progres ale elevului?')) return;
    busy(event.currentTarget, async () => { await api('/admin/progress', { method: 'DELETE', adult: true }); localStorage.removeItem('raisa.activeTest'); localStorage.removeItem('raisa.testDraft'); localStorage.removeItem('raisa.activePractice'); localStorage.removeItem('raisa.lastRoute'); state.practice = null; state.test = null; state.testResults = null; toast('Datele de progres au fost șterse.'); showAdmin(); });
  }, 'btn danger')));
  setContent(div('admin-page', div('progress-pair', pageTitle('Spațiul adultului', 'Monitorizarea progresului, configurarea AI și gestionarea datelor.'), button('Ieșire', logout, 'btn secondary')),
    sectionTitle('Progresul elevului'), stats, sectionTitle('Competențe'), competenciesTable,
    sectionTitle('Răspunsuri deschise de evaluat'), practiceReviewPanel(practiceReviews),
    history ? sectionTitle('Istoricul testelor') : null, history,
    sectionTitle('Utilizarea API'), makeUsageView(usage, ai), sectionTitle('Setări'), form, sectionTitle('Confidențialitate'), privacy));
}
async function showAdminTest(id) {
  const result = await api(`/admin/tests/${encodeURIComponent(id)}`, { adult: true });
  const coded = isCodedAssessment(result);
  const rows = (result.review || []).map(item => {
    const question = typeof item.question === 'object' ? item.question : { question: item.question };
    const points = numberInput(item.points ?? 0, 0, item.max_points ?? 1, 0.01);
    const allowedCodes = Object.entries(item.allowed_codes || {});
    const assessmentCode = select([['', 'Alege codul'], ...allowedCodes.map(([code, description]) => [code, `${code} · ${printable(description)}`])], item.assessment_code ?? '', { required: true });
    const feedback = el('textarea', { value: item.feedback || '', rows: 2, placeholder: 'Observații pentru elev' });
    const gradeForm = el('form', { class: 'question-form' }, coded ? field('Cod din barem', assessmentCode) : field(`Punctaj acordat (maximum ${item.max_points ?? 1})`, points), field('Observații', feedback), el('button', { type: 'submit', class: 'btn secondary' }, 'Salvează evaluarea'));
    const canGrade = coded ? allowedCodes.length > 0 && (item.correct === null || item.human_verified) : Boolean(item.rubric || item.correct === null || item.human_verified);
    gradeForm.addEventListener('submit', event => {
      event.preventDefault();
      if (coded && !assessmentCode.value) { toast('Alege codul din barem.', true); return; }
      busy(gradeForm.querySelector('button'), async () => {
        const grade = { question_id: question.id || item.question_id, feedback: feedback.value.trim() };
        if (coded) grade.assessment_code = assessmentCode.value; else grade.points = Number(points.value);
        await api(`/admin/tests/${encodeURIComponent(id)}/grade`, { adult: true, method: 'PUT', body: grade });
        toast('Evaluarea a fost salvată.'); await showAdminTest(id);
      });
    });
    return card(heading(3, questionStatement(question)), visualAid(question.visual), p(`Răspuns: ${printable(item.answer)}`), item.reasoning ? p(`Raționament: ${item.reasoning}`) : null, rubricDisplay(item.rubric || question.rubric, !coded), coded ? p([codeLabel(item.assessment_code), item.allowed_codes?.[item.assessment_code]].filter(Boolean).join(' · '), 'small') : p(`Punctaj: ${item.points ?? '—'}/${item.max_points ?? '—'}`), coded && item.feedback ? p(item.feedback, 'small muted') : null, aiGradePanel(item.personalised_feedback?.ai_evaluation, true), canGrade ? gradeForm : !coded ? p('Punctaj verificat local.', 'small muted') : null);
  });
  setContent(pageTitle(result.title || 'Evaluarea unui test'), button('← Spațiul adultului', showAdmin, 'btn ghost'), coded ? codedSummary(result) : card(heading(2, `${result.score ?? 0}/${result.max_points ?? 0} puncte`), p(`${result.pending_count || 0} exerciții în așteptarea evaluării.`), subjectScoreSummary(result)), div('progress-list', rows));
}

async function renderRoute() {
  const path = location.hash.replace(/^#\/?/, '');
  const [cleanPath, query = ''] = path.split('?');
  const [route, encodedId] = cleanPath.split('/');
  const previous = state.route;
  const legacy = !localStorage.getItem('raisa.lastRoute');
  if (previous === 'teste' && (route !== 'teste' || (encodedId && encodedId !== encodeURIComponent(state.test?.id))) && state.test) {
    try { await flushTest(); } catch (error) { toast(error.message, true); }
    clearInterval(state.timer);
  }
  state.route = route || '';
  rememberRoute();
  const titles = { teorie: 'Teorie', teste: 'Teste', exercitii: 'Probleme și exerciții', adult: 'Spațiul adultului' };
  breadcrumb.textContent = titles[state.route] || 'Pagina principală';
  for (const nav of document.querySelectorAll('[data-nav]')) {
    const active = nav.dataset.nav === state.route;
    nav.classList.toggle('active', active);
    if (active) nav.setAttribute('aria-current', 'page'); else nav.removeAttribute('aria-current');
  }
  document.title = `Raisa · ${titles[state.route] || 'Învățare pas cu pas'}`;
  try {
    if (state.route === 'teorie') await showTheory(encodedId ? decodeURIComponent(encodedId) : '');
    else if (state.route === 'exercitii') {
      const competency = new URLSearchParams(query).get('competency');
      const id = encodedId ? decodeURIComponent(encodedId) : (legacy ? readStored('raisa.activePractice')?.id : null);
      if (id && state.practice?.id !== id) { showLoading('Probleme și exerciții'); await restorePractice(id); }
      else if (id || (!competency && state.practice)) { replaceRoute(`exercitii/${encodeURIComponent(state.practice.id)}`); renderPractice(); }
      else { state.practice = null; showPracticeSetup(competency); }
    }
    else if (state.route === 'teste') {
      const id = encodedId ? decodeURIComponent(encodedId) : (legacy ? localStorage.getItem('raisa.activeTest') : null);
      if (id && state.test?.id !== id && state.testResults?.session_id !== id) { showLoading('Teste'); await restoreTest(id); }
      else if (state.test && (!id || state.test.id === id)) { replaceRoute(`teste/${encodeURIComponent(state.test.id)}`); renderTest(); }
      else if (state.testResults) {
        if (state.testResults.session_id) {
          try { state.testResults = await api(`/tests/${encodeURIComponent(state.testResults.session_id)}/results`); } catch { state.testResults = null; }
        }
        if (state.testResults) { if (state.testResults.session_id) replaceRoute(`teste/${encodeURIComponent(state.testResults.session_id)}`); renderTestResults(); } else await showTests();
      } else await showTests();
    }
    else if (state.route === 'adult') await showAdmin();
    else { state.route = ''; await showHome(); }
  } catch (error) { setContent(pageTitle(titles[state.route] || 'Raisa'), errorBox(error.message), button('Încearcă din nou', renderRoute)); }
  main.focus({ preventScroll: true }); window.scrollTo({ top: 0 });
}
async function initialize() {
  const savedRoute = localStorage.getItem('raisa.lastRoute');
  if (!location.hash && savedRoute && /^#\/(?:$|teorie(?:[/?]|$)|exercitii(?:[/?]|$)|teste(?:[/?]|$))/.test(savedRoute)) history.replaceState(null, '', savedRoute);
  try {
    state.curriculum = await api('/curriculum');
    try { state.catalog = (await api('/tests')).tests || []; } catch { state.catalog = []; }
  }
  catch (error) { setContent(pageTitle('Bine ai venit!'), errorBox(error.message), button('Încearcă din nou', initialize)); return; }
  await renderRoute();
  window.addEventListener('hashchange', renderRoute);
  window.addEventListener('pagehide', () => {
    const test = state.test;
    if (state.route !== 'teste' || !test || test.submitting) return;
    captureTestDraft(test);
    const question = test?.questions?.[test.index];
    const pending = test.pending?.[question?.id];
    if (question && pending) fetch(`/api/tests/${encodeURIComponent(test.id)}/answers`, { method: 'PUT', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify({ question_id: question.id, ...pending }), keepalive: true }).catch(() => {});
  });
}
document.querySelector('.skip-link').addEventListener('click', event => { event.preventDefault(); main.focus(); });
const installButton = document.querySelector('#install-app');
let installPrompt = null;
window.addEventListener('beforeinstallprompt', event => {
  event.preventDefault();
  installPrompt = event;
  installButton.hidden = false;
});
installButton.addEventListener('click', async () => {
  if (!installPrompt) return;
  try { await installPrompt.prompt(); await installPrompt.userChoice; }
  catch { toast('Instalarea nu a pornit. Încearcă din meniul browserului.', true); }
  finally { installPrompt = null; installButton.hidden = true; }
});
window.addEventListener('appinstalled', () => { installPrompt = null; installButton.hidden = true; });
if ('serviceWorker' in navigator) navigator.serviceWorker.register('/service-worker.js', { updateViaCache: 'none' }).catch(() => {});
initialize();
