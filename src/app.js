const CATEGORIES = ['sweet', 'savory', 'sour', 'bitter', 'other'];
const ALIASES = { savoury: 'savory', neutral: 'other' };
// 'V_TR.FOOD_POTATOES_MASHED_T7' -> 'potatoes mashed'
const cleanId = id => id.replace(/^V_/, '').replace(/^TR\.FOOD_/, '').replace(/_T\d+$/, '').replace(/_/g, ' ').toLowerCase();
// Display text: the sheet's screen_name if given, else a cleaned-up id.
const label = id => (S && S.names && S.names[id]) || cleanId(id);
const KEY = 'tasteSession.v1';
const $ = id => document.getElementById(id);

let S = null; // {train:[{food,category}], test:[food], phase, idx, responses:[], placed:{cat:[{food,miss}]}}
let locked = false, shownAt = 0;

const shuffle = a => { a = a.slice(); for (let i = a.length - 1; i > 0; i--) { const j = Math.floor(Math.random() * (i + 1)); [a[i], a[j]] = [a[j], a[i]]; } return a; };
const save = () => localStorage.setItem(KEY, JSON.stringify(S));
const show = id => ['start', 'game', 'between', 'done'].forEach(s => $(s).hidden = s !== id);

function buildZones() {
  $('zones').innerHTML = '';
  CATEGORIES.forEach((c, i) => {
    const z = document.createElement('div');
    z.className = 'zone'; z.dataset.cat = c;
    z.innerHTML = `<h3>${i + 1}. ${c}</h3><div class="items"></div>`;
    z.addEventListener('dragover', e => { e.preventDefault(); z.classList.add('over'); });
    z.addEventListener('dragleave', () => z.classList.remove('over'));
    z.addEventListener('drop', e => { e.preventDefault(); z.classList.remove('over'); choose(c); });
    $('zones').appendChild(z);
  });
}

const zone = c => document.querySelector(`.zone[data-cat="${c}"]`);
function addChip(c, food, miss) {
  const el = document.createElement('span');
  el.className = 'chip' + (miss ? ' miss' : '');
  el.textContent = label(food); el.title = food;
  zone(c).querySelector('.items').appendChild(el);
}

function renderPlaced() {
  document.querySelectorAll('.items').forEach(e => e.innerHTML = '');
  CATEGORIES.forEach(c => (S.placed[c] || []).forEach(p => addChip(c, p.food, p.miss)));
}

function current() {
  return S.phase === 'train' ? S.train[S.idx] : { food: S.test[S.idx] };
}

function render() {
  const list = S.phase === 'train' ? S.train : S.test;
  if (S.idx >= list.length) {
    if (S.phase === 'train') { $('progress').hidden = true; show('between'); return; }
    $('progress').hidden = true; $('participant-code').textContent = S.pid; show('done'); return;
  }
  show('game');
  $('progress').hidden = false;
  $('phase').textContent = S.phase === 'train' ? 'Training' : 'Test';
  $('count').textContent = `${S.idx + 1} / ${list.length}`;
  $('barfill').style.width = (S.idx / list.length * 100) + '%';
  $('food').textContent = label(current().food);
  $('food').style.visibility = 'visible';
  renderPlaced();
  locked = false; shownAt = performance.now();
}

function choose(cat) {
  if (locked) return;
  locked = true;
  const item = current();
  const rt = Math.round(performance.now() - shownAt);
  const correct = S.phase === 'train' ? item.category : '';
  const ok = S.phase === 'train' ? cat === correct : '';
  S.responses.push({ food: item.food, phase: S.phase, chosen: cat, correct_category: correct, is_correct: ok === '' ? '' : (ok ? 1 : 0), rt_ms: rt, time: new Date().toISOString() });
  const advance = () => {
    S.idx++; save();
    const finished = S.phase === 'test' && S.idx >= S.test.length;
    syncToServer().then(() => { if (finished) downloadCsv(); });
    render();
  };

  if (S.phase === 'test') { advance(); return; }

  if (ok) {
    zone(cat).classList.add('correct');
    S.placed[cat] = (S.placed[cat] || []).concat({ food: item.food, miss: false });
    setTimeout(() => { zone(cat).classList.remove('correct'); advance(); }, 600);
  } else {
    zone(cat).classList.add('wrong');
    zone(correct).classList.add('target');
    S.placed[correct] = (S.placed[correct] || []).concat({ food: item.food, miss: true });
    flyTo(correct, () => {
      setTimeout(() => { zone(cat).classList.remove('wrong'); zone(correct).classList.remove('target'); advance(); }, 900);
    });
  }
}

function flyTo(cat, done) {
  const f = $('food'), r = f.getBoundingClientRect(), t = zone(cat).getBoundingClientRect();
  f.classList.add('fly');
  f.style.left = r.left + 'px'; f.style.top = r.top + 'px';
  void f.offsetWidth;
  f.style.left = (t.left + t.width / 2 - r.width / 2) + 'px';
  f.style.top = (t.top + 40) + 'px';
  setTimeout(() => {
    f.classList.remove('fly'); f.style.left = f.style.top = '';
    f.style.visibility = 'hidden';
    addChip(cat, current().food, true);
    done();
  }, 650);
}

function start(train, test, names) {
  const alphabet = 'ABCDEFGHIJKLMNOPQRSTUVWXYZ0123456789';
  let pid = '';
  while (pid.length < 8) {
    const bytes = crypto.getRandomValues(new Uint8Array(8));
    for (const byte of bytes) {
      if (byte < 252 && pid.length < 8) pid += alphabet[byte % alphabet.length];
    }
  }
  S = { pid, startedAt: new Date().toISOString(), names, train: shuffle(train), test: shuffle(test), phase: 'train', idx: 0, responses: [], placed: {} };
  save(); buildZones(); render();
}

function parseWorkbook(buf) {
  const wb = XLSX.read(buf, { type: 'array' });
  if (wb.SheetNames.length < 2) throw new Error('Workbook needs two sheets (training, test).');
  const all = n => XLSX.utils.sheet_to_json(wb.Sheets[wb.SheetNames[n]], { header: 1, defval: '' })
    .map(r => r.map(v => String(v).trim())).filter(r => r.some(v => v));
  // Columns are found by header ("Variabel Id"/"food", "cluster_name"/"category"); with no header, column A = food, B = category.
  const sheet = (n, needCat) => {
    const rows = all(n), head = rows[0].map(h => h.toLowerCase());
    const foodCol = head.findIndex(h => /^(variabel id|food)$/.test(h));
    const catCol = head.findIndex(h => /^(cluster_name|category)$/.test(h));
    const nameCol = head.findIndex(h => /^(screen_name|screen name)$/.test(h));
    if (foodCol >= 0 && (!needCat || catCol >= 0)) return { rows: rows.slice(1), foodCol, catCol, nameCol };
    if (head.some(h => /^(food|variabel|categ|cluster)/.test(h)) ) throw new Error(`Sheet ${n + 1}: could not find ${needCat ? 'food and category' : 'food'} columns by header.`);
    return { rows, foodCol: 0, catCol: 1, nameCol: -1 };
  };
  const a = sheet(0, true), b = sheet(1, false);
  const names = {};
  const note = (s, r) => { if (s.nameCol >= 0 && r[s.nameCol]) names[r[s.foodCol]] = r[s.nameCol]; };
  const train = a.rows.filter(r => r[a.foodCol]).map(r => {
    note(a, r);
    const c = r[a.catCol].toLowerCase();
    return { food: r[a.foodCol], category: ALIASES[c] || c };
  });
  const bad = train.filter(t => !CATEGORIES.includes(t.category));
  if (bad.length) throw new Error(`Unknown categories in training sheet (allowed: ${CATEGORIES.join(', ')}): ` +
    [...new Set(bad.map(x => `"${x.category}"`))].join(', '));
  const test = b.rows.filter(r => r[b.foodCol]).map(r => { note(b, r); return r[b.foodCol]; });
  if (!train.length || !test.length) throw new Error('Both sheets must contain at least one food.');
  return { train, test, names };
}

const DEFAULT_STIMULI = 'foods.xlsx';

// Chosen file wins; otherwise ?stimuli=<name> or the tracked default from data/stimuli (served by server.py).
async function loadStimuli() {
  const f = $('file').files[0];
  if (f) return f.arrayBuffer();
  const name = new URLSearchParams(location.search).get('stimuli') || DEFAULT_STIMULI;
  let r;
  try { r = await fetch('/stimuli/' + encodeURIComponent(name)); } catch { r = null; }
  if (!r || !r.ok) throw new Error(`Could not load data/stimuli/${name}. Run via server.py, or choose an Excel file below.`);
  return r.arrayBuffer();
}

$('startbtn').addEventListener('click', async () => {
  $('error').textContent = '';
  try {
    const { train, test, names } = parseWorkbook(await loadStimuli());
    start(train, test, names);
  } catch (err) { $('error').textContent = err.message; }
});

$('begin-test').onclick = () => { S.phase = 'test'; S.idx = 0; save(); renderPlaced(); render(); };
$('resume').onclick = () => { S = JSON.parse(localStorage.getItem(KEY)); buildZones(); render(); };
$('reset').onclick = () => { localStorage.removeItem(KEY); $('resume').hidden = $('reset').hidden = true; };

function buildCsv() {
  const cols = ['participant_id', 'date', 'food', 'phase', 'chosen', 'correct_category', 'is_correct', 'rt_ms', 'time'];
  const esc = v => `"${String(v).replace(/"/g, '""')}"`;
  const date = S.startedAt.slice(0, 10);
  const timestamp = S.startedAt.replace(/:/g, '-');
  const rows = S.responses.map(r => cols.map(c => esc(c === 'participant_id' ? S.pid : c === 'date' ? date : r[c])).join(','));
  return { csv: [cols.join(',')].concat(rows).join('\n'), filename: `${S.pid.replace(/[^\w-]+/g, '_')}_${timestamp}.csv` };
}

// Writes data/<file> when served by server.py; silently ignored on a plain static host.
let syncing = null, syncAgain = false;
function syncToServer() {
  if (syncing) { syncAgain = true; return syncing; }
  const { csv, filename } = buildCsv();
  syncing = fetch('/save', { method: 'POST', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify({ filename, csv }) })
    .then(r => setStatus(r.ok)).catch(() => setStatus(false))
    .then(() => { syncing = null; if (syncAgain) { syncAgain = false; return syncToServer(); } });
  return syncing;
}
function setStatus(ok) { $('savestatus').textContent = ok ? 'Responses saved to data folder.' : 'Server not running: download the CSV manually.'; }

function downloadCsv() {
  const { csv, filename } = buildCsv();
  const a = document.createElement('a');
  a.href = URL.createObjectURL(new Blob([csv], { type: 'text/csv' }));
  a.download = filename; a.click();
}
$('download').onclick = downloadCsv;

$('food').addEventListener('dragstart', e => { e.dataTransfer.setData('text/plain', 'food'); });
document.addEventListener('keydown', e => {
  if ($('game').hidden) return;
  const i = parseInt(e.key, 10);
  if (i >= 1 && i <= CATEGORIES.length) choose(CATEGORIES[i - 1]);
});

if (localStorage.getItem(KEY)) { $('resume').hidden = $('reset').hidden = false; }
