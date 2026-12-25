// Atlas02 · the server owns the live position. Only ply changes during review.
const $ = (id) => document.getElementById(id);
const paths = {
  play: 'M6 4l13 8-13 8z',
  review: 'M3 3v18h18M6 15l5-6 4 3 6-8',
  about: 'M12 22a10 10 0 1 0 0-20 10 10 0 0 0 0 20M12 11v6m0-10v.5',
  notation: 'M9 5h12M9 12h12M9 19h12M3 4l1-1v4m-1 4q2-2 2 0l-2 3h2m-2 3h2l-1 2q3 2-1 2',
  sound: 'M3 9h4l5-4v14l-5-4H3z M16 8q4 4 0 8M19 5q7 7 0 14',
  mute: 'M3 9h4l5-4v14l-5-4H3z M16 9l6 6m0-6-6 6',
  settings:
    'M3 7h5m4 0h9M3 17h10m4 0h4M8 7a2 2 0 1 0 4 0 2 2 0 1 0-4 0M13 17a2 2 0 1 0 4 0 2 2 0 1 0-4 0',
  first: 'M6 5v14m12-14-7 7 7 7',
  prev: 'M15 5l-7 7 7 7',
  next: 'M9 5l7 7-7 7',
  last: 'M18 5v14M6 5l7 7-7 7',
  person: 'M8 8a4 4 0 1 0 8 0 4 4 0 1 0-8 0M4 21v-2a8 6 0 0 1 16 0v2',
  export: 'M12 3v12m-5-5 5 5 5-5M4 15v5h16v-5',
  newGame: 'M12 4v16M4 12h16',
  flip: 'M3 10a9 9 0 0 1 16-4l2 3m0-6v6h-6M21 14a9 9 0 0 1-16 4l-2-3m0 6v-6h6',
  close: 'M6 6l12 12M6 18 18 6',
  empty: 'M4 4h16v16H4zM4 9h16M4 15h16M9 4v16M15 4v16',
};
const icon = (name) =>
  '<svg aria-hidden="true" fill="none" stroke="currentColor" stroke-linejoin="round" stroke-linecap="round" stroke-width="1.8" viewBox="0 0 24 24"><path d="' +
  paths[name] +
  '"/></svg>';
for (const id of [
  'play',
  'review',
  'about',
  'notation',
  'sound',
  'settings',
  'first',
  'prev',
  'next',
  'last',
  'person',
  'export',
  'newGame',
  'flip',
  'close',
])
  $(id).insertAdjacentHTML('afterbegin', icon(id));
const dialog = document.querySelector('dialog'),
  board = $('board'),
  levels = $('levels');
const pref = { sound: true, level: 'hard', coords: true, hints: true, flip: false, theme: 'slate' };
try {
  Object.assign(pref, JSON.parse(localStorage.getItem('atlasClassicPrefs')));
} catch {}
const save = () => {
  try {
    localStorage.setItem('atlasClassicPrefs', JSON.stringify(pref));
  } catch {}
};
const themes = {
  slate: ['#4a6782', '#e0d9cc'],
  forest: ['#648772', '#efe8d2'],
  walnut: ['#aa7759', '#f4dab5'],
};
const names = { p: 'pawn', r: 'rook', n: 'knight', q: 'queen', k: 'king', b: 'bishop' };
const budgets = { easy: 0.5, medium: 2, hard: 5, expert: 10 };
const files = 'abcdefgh';
const idx = (s) => s.row * 8 + s.col,
  coord = (i) => files[i % 8] + (8 - Math.floor(i / 8));
const piece = (p) => '/static/assets/pieces/' + p + '.png';
const clock = (t) =>
  [Math.floor(t / 60), Math.floor(t % 60)].map((n) => String(n).padStart(2, '0')).join(':');
const at = (f, i) => f.board[i >> 3].slice(2 * (i % 8), 2 * (i % 8) + 2);
let data,
  ply = 0,
  analysis = false,
  busy = '',
  epoch = 0,
  selected = -1,
  legal = [],
  pending,
  drag,
  stamp,
  noticeTimer,
  controller,
  selectionId = 0;
const live = () => data && ply === data.history.length;
const canPlay = () => live() && !busy && !analysis && data.turn === 'w' && !data.gameOver;
function notify(msg) {
  $('notice').textContent = msg;
  $('notice').hidden = false;
  clearTimeout(noticeTimer);
  noticeTimer = setTimeout(() => ($('notice').hidden = true), 3200);
}
function sound(key) {
  if (!pref.sound) return;
  new Audio('/static/assets/sounds/' + key + '.mp3').play().catch(() => {});
}
function configure() {
  const colors = themes[pref.theme] || themes.slate;
  document.body.style.setProperty('--dark', colors[0]);
  document.body.style.setProperty('--light', colors[1]);
  $('sound').innerHTML = icon(pref.sound ? 'sound' : 'mute');
  $('sound').title = pref.sound ? 'Mute sound' : 'Enable sound';
  $('arena').classList.toggle('flip', pref.flip);
  if (!Object.hasOwn(budgets, pref.level)) pref.level = 'hard';
  $('budget').textContent = budgets[pref.level] + ' s / move';
  for (const button of levels.children) {
    button.disabled = Boolean(busy);
    button.setAttribute('aria-pressed', button.value === pref.level);
    button.title = budgets[button.value] + ' s / move';
  }
}
levels.onclick = (event) => {
  const button = event.target.closest('button');
  if (!button || busy) return;
  pref.level = button.value;
  configure();
  save();
};
function modal(title, html) {
  $('title').textContent = title;
  $('content').innerHTML = html;
  if (!dialog.open) dialog.showModal();
}
$('close').onclick = () => dialog.close();
$('sound').onclick = () => {
  pref.sound = !pref.sound;
  save();
  configure();
  sound('move');
};
function about() {
  modal(
    'About Atlas Chess',
    '<p>Play White against Atlas02, a local chess engine. Difficulty controls the search time per move. Clocks show time used, with no flag fall.</p><p>Analysis shows the engine’s static material and piece placement score in pawns. Positive favors White. It is not a win probability.</p><p>Use ← → to browse, End to return, F to flip. Download PGN before restarting. Games live in the server session.</p>',
  );
}
$('about').onclick = about;
$('settings').onclick = () => {
  modal(
    'Board settings',
    '<label class="line">Board colors<select id="theme"><option value="slate">Atlas Classic</option><option value="forest">Forest</option><option value="walnut">Walnut</option></select></label><label class="line">Coordinates<input id="coords" type="checkbox"></label><label class="line">Legal moves<input id="hints" type="checkbox"></label><button id="help">About & shortcuts</button>',
  );
  $('help').onclick = about;
  for (const k of ['coords', 'hints', 'theme']) {
    const prop = k === 'theme' ? 'value' : 'checked';
    $(k)[prop] = pref[k];
    $(k).onchange = () => {
      pref[k] = $(k)[prop];
      save();
      configure();
      paint();
    };
  }
};
function clear() {
  selected = -1;
  legal = [];
  pending = null;
  selectionId++;
  endDrag();
}
// Render from the selected server snapshot, including promotions and castling.
function paint() {
  if (!data) return;
  const f = data.frames[ply],
    m = data.history[ply - 1],
    focus = document.activeElement.dataset.sq;
  const cells = [];
  for (let j = 0; j < 64; j++) {
    const i = pref.flip ? 63 - j : j,
      p = at(f, i),
      s = coord(i),
      b = document.createElement('button');
    b.dataset.sq = i;
    b.dataset.name = s;
    b.classList.toggle('dark', ((i >> 3) + i) % 2 === 1);
    b.setAttribute(
      'aria-label',
      s + (p === '..' ? ' empty' : (p[0] === 'w' ? ' white ' : ' black ') + names[p[1]]),
    );
    if (m && (idx(m.from) === i || idx(m.to) === i)) b.classList.add('last');
    if (f.check && p === (ply % 2 ? 'bk' : 'wk')) b.classList.add('check');
    if (selected === i) b.classList.add('selected');
    if (pref.hints && legal.some((a) => idx(a.to) === i)) {
      b.classList.add('legal');
      if (p !== '..') b.classList.add('capture');
    }
    if (p !== '..') {
      const img = new Image();
      img.src = piece(p);
      img.alt = '';
      img.draggable = false;
      b.append(img);
      if (drag?.active && i === selected) img.style.opacity = '.25';
    }
    if (pref.coords && j % 8 === 0) b.insertAdjacentHTML('beforeend', '<i>' + s[1] + '</i>');
    if (pref.coords && j >= 56) b.insertAdjacentHTML('beforeend', '<i class="file">' + s[0] + '</i>');
    cells.push(b);
  }
  board.replaceChildren(...cells);
  if (focus !== undefined)
    board.querySelector('[data-sq="' + focus + '"]')?.focus({ preventScroll: true });
}
function updateClocks() {
  if (!data) return;
  for (const side of ['w', 'b']) {
    const box = $(side === 'w' ? 'white' : 'black'),
      on = live() && data.turn === side && !data.gameOver;
    const seconds =
      (live() ? data : data.frames[ply]).clocks[side] + (on ? (performance.now() - stamp) / 1000 : 0);
    box.querySelector('time').textContent = clock(seconds);
    box.classList.toggle('on', on);
  }
}
setInterval(updateClocks, 500);
function result() {
  const r = data.gameOver;
  return !r ? '*' : r.winner === 'white' ? '1-0' : r.winner === 'black' ? '0-1' : '1/2-1/2';
}
function outcome() {
  return (
    { '1-0': 'You won', '0-1': 'Atlas02 won', '1/2-1/2': 'Draw' }[result()] +
    ' · ' +
    data.gameOver.victoryType
  );
}
function centerMove() {
  const list = $('list');
  const cur = list.querySelector('.current');
  if (cur) {
    const rect = cur.getBoundingClientRect();
    list.scrollTop +=
      rect.top - list.getBoundingClientRect().top - (list.clientHeight - rect.height) / 2;
  } else list.scrollTop = 0;
}
new ResizeObserver(centerMove).observe($('list'));

function render() {
  configure();
  if (!data) return;
  paint();
  updateClocks();
  const f = data.frames[ply],
    n = data.history.length;
  const value = (x) => (x === 0 ? '0.00' : (x > 0 ? '+' : '') + (x / 100).toFixed(2));
  const bar =
    live() && data.gameOver
      ? result() === '1-0'
        ? 100
        : result() === '0-1'
          ? 0
          : 50
      : 50 + 44 * Math.tanh(f.score / 520);
  $('whiteBar').style.height = bar + '%';
  $('score').textContent =
    live() && data.gameOver
      ? bar === 50
        ? '½'
        : '#'
      : Math.min(99, Math.abs(f.score / 100)).toFixed(Math.abs(f.score) < 1000 ? 1 : 0);
  const dark = bar < 50;
  $('score').style.color = dark ? 'white' : '#142130';
  $('score').style.top = dark !== pref.flip ? '5px' : 'auto';
  $('score').style.bottom = dark !== pref.flip ? 'auto' : '5px';
  $('meter').title = 'White static evaluation ' + value(f.score) + ' pawns';
  $('reading').textContent = value(f.score);
  const lost = data.frames
    .slice(1, ply + 1)
    .map((x) => x.taken)
    .filter(Boolean);
  for (const side of ['b', 'w']) {
    const el = $(side === 'w' ? 'white' : 'black').querySelector('.taken');
    el.replaceChildren();
    for (const p of lost.filter((p) => p[0] !== side).sort()) {
      const img = new Image();
      img.src = piece(p);
      img.alt = names[p[1]];
      el.append(img);
    }
  }
  $('play').classList.toggle('active', !analysis);
  $('review').classList.toggle('active', analysis);
  $('analysis').hidden = !analysis;
  if (analysis) {
    $('plot').replaceChildren(
      ...data.frames.map((fr, i) => {
        const b = document.createElement('button');
        b.title = (fr.san || 'Start') + ' · ' + value(fr.score);
        b.classList.toggle('highlight', i === ply);
        b.onclick = () => go(i);
        const mark = document.createElement('i');
        mark.style.height = Math.min(50, 2 + Math.abs(fr.score) / 12) + '%';
        mark.style[fr.score >= 0 ? 'bottom' : 'top'] = '50%';
        b.append(mark);
        return b;
      }),
    );
  }
  const status = $('status');
  $('arena').classList.toggle('reviewing', analysis);
  status.classList.toggle('ended', Boolean(data.gameOver));
  status.classList.toggle('busy', !!busy);
  status.textContent =
    analysis || !live()
      ? 'Review · ' + ply + ' / ' + n
      : busy ||
        (data.gameOver
          ? outcome()
          : data.turn === 'w'
            ? data.check
              ? 'Your move · Check'
              : 'Your move'
            : 'Black to move');
  if (!live() || analysis || (!busy && !data.gameOver && data.turn === 'b')) {
    const b = document.createElement('button');
    b.textContent = !live() || analysis ? 'Back to game' : 'Retry';
    b.onclick = !live() || analysis ? resume : think;
    status.append(b);
  }
  const list = $('list');
  list.replaceChildren();
  if (!n) list.innerHTML = '<div class="empty">' + icon('empty') + 'Make your first move</div>';
  for (let i = 1; i <= n; i += 2) {
    const row = document.createElement('div');
    row.className = 'row';
    row.textContent = (i + 1) / 2 + '.';
    for (let k = i; k <= Math.min(i + 1, n); k++) {
      const b = document.createElement('button');
      b.textContent = data.frames[k].san;
      b.classList.toggle('current', k === ply);
      b.onclick = () => go(k);
      row.append(b);
    }
    list.append(row);
  }
  centerMove();
  $('first').disabled = $('prev').disabled = !ply;
  $('last').disabled = $('next').disabled = live();
  $('export').disabled = !n;
  $('newGame').disabled = busy === 'Starting…' || busy === 'Moving…';
}
function go(i) {
  if (!data) return;
  clear();
  ply = Math.min(data.history.length, Math.max(0, i));
  render();
}
function resume() {
  analysis = false;
  if (data) go(data.history.length);
}
$('play').onclick = resume;
$('review').onclick = () => {
  analysis = true;
  go(ply);
};
$('first').onclick = () => go(0);
$('prev').onclick = () => go(ply - 1);
$('next').onclick = () => go(ply + 1);
$('last').onclick = () => go(Infinity);
$('flip').onclick = () => {
  clear();
  pref.flip = !pref.flip;
  save();
  configure();
  paint();
};
document.addEventListener('keydown', (e) => {
  if (e.target.tagName === 'SELECT' || dialog.open || e.altKey || e.ctrlKey || e.metaKey) return;
  const id = { ArrowLeft: 'prev', ArrowRight: 'next', Home: 'first', End: 'last', f: 'flip', F: 'flip' }[
    e.key
  ];
  if (id) {
    e.preventDefault();
    $(id).click();
  }
  if (e.key === 'Escape') {
    clear();
    paint();
  }
});
function pgn() {
  const tags = {
    Event: 'Atlas Chess',
    Site: 'Local',
    Date: data.date,
    Round: '-',
    White: 'Player',
    Black: 'Atlas02',
    Result: result(),
  };
  const line = data.frames
    .slice(1)
    .map((f, i) => (i % 2 ? '' : i / 2 + 1 + '. ') + f.san)
    .join(' ');
  return (
    Object.entries(tags)
      .map(([k, v]) => '[' + k + ' "' + v + '"]')
      .join('\n') +
    '\n\n' +
    line +
    ' ' +
    result() +
    '\n'
  );
}
function download() {
  const url = URL.createObjectURL(new Blob([pgn()], { type: 'application/x-chess-pgn' }));
  const a = document.createElement('a');
  a.href = url;
  a.download = 'Atlas02-' + data.date + '.pgn';
  a.click();
  setTimeout(() => URL.revokeObjectURL(url), 3000);
}
$('export').onclick = () => {
  if (data) download();
};
function finish() {
  modal(
    'Game over',
    '<p id="outcome"></p><button id="again" class="primary">Play again</button><button id="inspect">Analyze game</button><button id="save">Save PGN</button>',
  );
  $('outcome').textContent = outcome();
  $('again').onclick = restart;
  $('inspect').onclick = () => {
    dialog.close();
    $('review').click();
  };
  $('save').onclick = download;
}
async function api(name, body, signal) {
  const headers = { 'Content-Type': 'application/json' };
  if (data) headers['X-Atlas-State'] = data.match + '/' + data.history.length;
  const r = await fetch('/api/' + name, {
    method: body ? 'POST' : 'GET',
    headers,
    body: JSON.stringify(body),
    signal,
    cache: 'no-store',
  });
  if (!r.ok) throw new Error('HTTP ' + r.status);
  return r.json();
}
// Ignore old responses when a new game starts during a pending search.
async function sync(action = 'board', move) {
  const id = ++epoch;
  controller?.abort();
  controller = new AbortController();
  clear();
  busy = action === 'restart' ? 'Starting…' : action === 'move' ? 'Moving…' : 'Connecting…';
  render();
  try {
    const d = await api(
      action,
      action === 'board' ? undefined : move ? { move } : {},
      controller.signal,
    );
    if (epoch !== id) return;
    analysis = false;
    accept(d, true, action !== 'board');
    if (!data.gameOver && data.turn === 'b') think();
  } catch (err) {
    if (id === epoch) recover(action);
  }
}
function recover(action) {
  busy = '';
  clear();
  render();
  if (action !== 'board') {
    notify('Position changed or request interrupted. Refreshing…');
    sync('board');
  } else {
    modal(
      'Connection interrupted',
      '<p>Could not load the board.</p><button id="retry" class="primary">Reconnect</button>',
    );
    $('retry').onclick = () => {
      dialog.close();
      sync();
    };
  }
}
function accept(d, follow, audio) {
  data = d;
  stamp = performance.now();
  busy = '';
  clear();
  if (follow) ply = d.history.length;
  render();
  if (audio && follow && d.move && !matchMedia('(prefers-reduced-motion: reduce)').matches) {
    const source = board.querySelector('[data-sq="' + idx(d.move.from) + '"]').getBoundingClientRect();
    const target = board.querySelector('[data-sq="' + idx(d.move.to) + '"]');
    const dest = target.getBoundingClientRect();
    const img = target.querySelector('img');
    if (img) {
      img.style.zIndex = 3;
      img.animate(
        [
          {
            transform:
              'translate(' + (source.left - dest.left) + 'px,' + (source.top - dest.top) + 'px)',
          },
          { transform: 'none' },
        ],
        { duration: 155, easing: 'ease-out' },
      );
    }
  }
  if (audio) {
    const frame = d.frames.at(-1),
      kind = d.move?.type;
    sound(
      d.gameOver
        ? 'game-end'
        : !d.move
          ? 'game-start'
          : d.check
            ? 'check'
            : kind === 'promotion'
              ? 'promote'
              : frame.taken
                ? 'capture'
                : kind.startsWith('castle')
                  ? 'castle'
                  : 'move',
    );
    if (d.gameOver && !dialog.open && follow) finish();
  }
}
async function think() {
  if (busy || data.gameOver || data.turn !== 'b') return;
  const id = ++epoch;
  controller = new AbortController();
  busy = 'Atlas02 is thinking…';
  render();
  try {
    const d = await api('engine_move?level=' + pref.level, {}, controller.signal);
    if (id === epoch) accept(d, live() && !analysis, true);
  } catch (err) {
    if (id !== epoch) return;
    busy = '';
    render();
    notify('Engine interrupted. Retry or reload the game.');
    try {
      const d = await api('board');
      if (epoch === id && (d.match !== data.match || d.history.length !== data.history.length))
        accept(d, true, false);
    } catch {}
  }
}
function restart() {
  dialog.close();
  sync('restart');
}
$('newGame').onclick = () => {
  if (!data) return sync();
  if (!data.history.length) return restart();
  modal(
    'Start a new game?',
    '<p>The current game will be replaced. Save the moves first if you want to keep them.</p><button id="save">Save PGN</button><button id="again" class="primary">Start new game</button>',
  );
  $('save').onclick = download;
  $('again').onclick = restart;
};
// Keep the pending selection so a quick drop can wait for the server.
function select(i) {
  const token = ++selectionId;
  legal = [];
  selected = i;
  paint();
  pending = api('get_moves', { square: { row: i >> 3, col: i % 8 } })
    .then((d) => {
      if (token === selectionId) {
        legal = d.moves;
        paint();
      }
    })
    .catch(() => {
      if (token === selectionId) {
        clear();
        paint();
        notify('Could not load legal moves. Try again.');
      }
    });
}
async function attempt(i) {
  const token = selectionId;
  await pending;
  if (token !== selectionId || !canPlay()) return;
  const m = legal.find((m) => idx(m.to) === i);
  if (!m) {
    clear();
    paint();
    return;
  }
  if (m.type !== 'promotion') {
    sync('move', m);
    return;
  }
  modal('Promote pawn', '<div id="options"></div>');
  for (const p of 'qrbn') {
    const b = document.createElement('button');
    b.className = 'piece';
    b.title = names[p];
    b.innerHTML = '<img alt="' + names[p] + '" src="' + piece('w' + p) + '">';
    b.onclick = () => {
      dialog.close();
      sync('move', { ...m, piece: p });
    };
    $('options').append(b);
  }
}
function squareAt(e) {
  return document.elementFromPoint(e.clientX, e.clientY)?.closest('[data-sq]');
}
function endDrag() {
  if (drag?.active) {
    $('ghost')?.remove();
    board.querySelector('.target')?.classList.remove('target');
  }
  drag = null;
}
// Avoid a second, synthesized tap on the promotion dialog under the finger.
board.addEventListener('touchstart', (event) => {
  if (event.cancelable && event.touches.length === 1) event.preventDefault();
}, { passive: false });
board.onpointerdown = (e) => {
  if (!e.isPrimary || e.button !== 0 || !canPlay()) return;
  const target = squareAt(e);
  if (!target) return;
  e.preventDefault();
  const i = +target.dataset.sq;
  if (at(data.frames[ply], i)[0] !== 'w') {
    if (selected >= 0) attempt(i);
    return;
  }
  const toggle = selected === i;
  if (!toggle) select(i);
  drag = { id: e.pointerId, x: e.clientX, y: e.clientY, toggle };
  board.setPointerCapture(e.pointerId);
};
board.onpointermove = (e) => {
  if (!drag || e.pointerId !== drag.id) return;
  if (!drag.active) {
    if (Math.hypot(e.clientX - drag.x, e.clientY - drag.y) < 6) return;
    drag.active = true;
    const img = new Image();
    img.id = 'ghost';
    img.src = piece(at(data.frames[ply], selected));
    img.style.width = board.clientWidth / 8 + 'px';
    document.body.append(img);
    paint();
  }
  const ghost = $('ghost');
  ghost.style.left = e.clientX + 'px';
  ghost.style.top = e.clientY + 'px';
  board.querySelector('.target')?.classList.remove('target');
  squareAt(e)?.classList.add('target');
};
board.onpointerup = (e) => {
  if (!drag || drag.id !== e.pointerId) return;
  const { active, toggle } = drag,
    target = squareAt(e);
  endDrag();
  if (active && target) attempt(+target.dataset.sq);
  else if (active || toggle) {
    clear();
    paint();
  }
};
board.onpointercancel = () => {
  clear();
  paint();
};
board.onclick = (e) => {
  // Physical taps already ran through pointerdown, even if detail was zero.
  if (e.pointerType || e.detail || !canPlay()) return;
  const b = e.target.closest('[data-sq]');
  if (!b) return;
  const i = +b.dataset.sq;
  if (selected === i) {
    clear();
    paint();
  } else if (at(data.frames[ply], i)[0] === 'w') select(i);
  else if (selected >= 0) attempt(i);
};
configure();
sync();
