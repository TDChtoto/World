const STORAGE_KEY = 'world-archive-data-v4';

const state = loadState();
let activeView = 'vault';
let selectedWorldId = state.worlds[0]?.id ?? null;
let query = '';
let draggingTaskId = null;

const ui = {
  tabVault: document.getElementById('tabVault'),
  tabBoard: document.getElementById('tabBoard'),
  tabGraph: document.getElementById('tabGraph'),
  tabManage: document.getElementById('tabManage'),

  viewVault: document.getElementById('viewVault'),
  viewBoard: document.getElementById('viewBoard'),
  viewGraph: document.getElementById('viewGraph'),
  viewManage: document.getElementById('viewManage'),

  globalSearch: document.getElementById('globalSearch'),
  worldGrid: document.getElementById('worldGrid'),
  detailTitle: document.getElementById('detailTitle'),
  detailDescription: document.getElementById('detailDescription'),
  detailTags: document.getElementById('detailTags'),
  detailEntries: document.getElementById('detailEntries'),
  detailRelations: document.getElementById('detailRelations'),
  detailTasks: document.getElementById('detailTasks'),

  taskForm: document.getElementById('taskForm'),
  taskTitle: document.getElementById('taskTitle'),
  taskWorld: document.getElementById('taskWorld'),
  taskEntry: document.getElementById('taskEntry'),
  taskTags: document.getElementById('taskTags'),
  todoList: document.getElementById('todoList'),
  inprogressList: document.getElementById('inprogressList'),
  doneList: document.getElementById('doneList'),
  todoCount: document.getElementById('todoCount'),
  inprogressCount: document.getElementById('inprogressCount'),
  doneCount: document.getElementById('doneCount'),

  graph: document.getElementById('graph'),

  worldForm: document.getElementById('worldForm'),
  worldName: document.getElementById('worldName'),
  worldDescription: document.getElementById('worldDescription'),
  worldTags: document.getElementById('worldTags'),
  worldImage: document.getElementById('worldImage'),
  worldList: document.getElementById('worldList'),

  entryForm: document.getElementById('entryForm'),
  entryTitle: document.getElementById('entryTitle'),
  entryType: document.getElementById('entryType'),
  entryLink: document.getElementById('entryLink'),
  entryContent: document.getElementById('entryContent'),
  entryTags: document.getElementById('entryTags'),
  entryList: document.getElementById('entryList'),

  relationForm: document.getElementById('relationForm'),
  relationWorld: document.getElementById('relationWorld'),
  relationEntry: document.getElementById('relationEntry'),
  relationLabel: document.getElementById('relationLabel'),
  relationList: document.getElementById('relationList'),

  exportBtn: document.getElementById('exportBtn'),
  importInput: document.getElementById('importInput'),
  resetBtn: document.getElementById('resetBtn'),

  emptyTemplate: document.getElementById('emptyTemplate'),
  kanban: document.getElementById('kanban'),
};

function uid() { return crypto.randomUUID(); }

function parseTags(raw) {
  return [...new Set(String(raw || '').split(',').map((t) => t.trim().toLowerCase()).filter(Boolean))];
}

function escapeHtml(value) {
  return String(value)
    .replaceAll('&', '&amp;')
    .replaceAll('<', '&lt;')
    .replaceAll('>', '&gt;')
    .replaceAll('"', '&quot;')
    .replaceAll("'", '&#39;');
}

function normalizeWorld(value) {
  return {
    id: value.id || uid(),
    name: String(value.name || ''),
    description: String(value.description || ''),
    tags: Array.isArray(value.tags) ? value.tags.filter(Boolean) : [],
    imageData: typeof value.imageData === 'string' ? value.imageData : (typeof value.image === 'string' ? value.image : ''),
  };
}

function normalizeEntry(value) {
  return {
    id: value.id || uid(),
    title: String(value.title || ''),
    type: value.type === 'art' ? 'art' : 'text',
    link: String(value.link || ''),
    content: String(value.content || ''),
    tags: Array.isArray(value.tags) ? value.tags.filter(Boolean) : [],
  };
}

function normalizeRelation(value) {
  return {
    id: value.id || uid(),
    worldId: String(value.worldId || ''),
    entryId: String(value.entryId || ''),
    label: String(value.label || ''),
  };
}

function normalizeTask(value) {
  return {
    id: value.id || uid(),
    title: String(value.title || ''),
    description: String(value.description || ''),
    status: ['todo', 'inprogress', 'done'].includes(value.status) ? value.status : 'todo',
    worldId: String(value.worldId || ''),
    entryId: String(value.entryId || ''),
    tags: Array.isArray(value.tags) ? value.tags.filter(Boolean) : [],
  };
}

function loadState() {
  const raw = localStorage.getItem(STORAGE_KEY)
    || localStorage.getItem('world-archive-data-v3')
    || localStorage.getItem('world-archive-data-v2')
    || localStorage.getItem('world-archive-data-v1');

  if (!raw) return { worlds: [], entries: [], relations: [], tasks: [] };

  try {
    const parsed = JSON.parse(raw);
    return {
      worlds: Array.isArray(parsed.worlds) ? parsed.worlds.map(normalizeWorld) : [],
      entries: Array.isArray(parsed.entries) ? parsed.entries.map(normalizeEntry) : [],
      relations: Array.isArray(parsed.relations) ? parsed.relations.map(normalizeRelation) : [],
      tasks: Array.isArray(parsed.tasks) ? parsed.tasks.map(normalizeTask) : [],
    };
  } catch {
    return { worlds: [], entries: [], relations: [], tasks: [] };
  }
}

function saveState() {
  localStorage.setItem(STORAGE_KEY, JSON.stringify(state));
}

function isMatch(textParts = [], tags = []) {
  const q = query.trim().toLowerCase();
  if (!q) return true;
  const haystack = textParts.filter(Boolean).join(' ').toLowerCase();
  const t = tags.map((x) => x.toLowerCase());
  if (q.startsWith('#')) return t.some((x) => x.includes(q.slice(1)));
  return haystack.includes(q) || t.some((x) => x.includes(q));
}

function emptyNode() {
  return ui.emptyTemplate.content.cloneNode(true);
}


function debounce(fn, delay = 160) {
  let timer;
  return (...args) => {
    clearTimeout(timer);
    timer = setTimeout(() => fn(...args), delay);
  };
}

const debouncedRenderAll = debounce(() => renderAll(), 180);

function getRelationCountMap() {
  const map = new Map();
  state.relations.forEach((rel) => {
    map.set(rel.worldId, (map.get(rel.worldId) || 0) + 1);
  });
  return map;
}


function setView(name) {
  activeView = name;
  const views = {
    vault: ui.viewVault,
    board: ui.viewBoard,
    graph: ui.viewGraph,
    manage: ui.viewManage,
  };
  const tabs = {
    vault: ui.tabVault,
    board: ui.tabBoard,
    graph: ui.tabGraph,
    manage: ui.tabManage,
  };

  Object.entries(views).forEach(([key, node]) => node.classList.toggle('active', key === name));
  Object.entries(tabs).forEach(([key, node]) => node.classList.toggle('active', key === name));

  if (name === 'graph') renderGraph();
}

function renderSelects() {
  const worldOptions = state.worlds.map((w) => `<option value="${w.id}">${escapeHtml(w.name)}</option>`).join('');
  const entryOptions = state.entries.map((e) => `<option value="${e.id}">${escapeHtml(e.title)}</option>`).join('');

  ui.relationWorld.innerHTML = worldOptions;
  ui.relationEntry.innerHTML = entryOptions;
  ui.taskWorld.innerHTML = `<option value="">Без мира</option>${worldOptions}`;
  ui.taskEntry.innerHTML = `<option value="">Без материала</option>${entryOptions}`;
}

function renderWorldGrid() {
  ui.worldGrid.innerHTML = '';
  const worlds = state.worlds.filter((w) => isMatch([w.name, w.description], w.tags));

  if (!worlds.length) {
    ui.worldGrid.appendChild(emptyNode());
    renderWorldDetails(null);
    return;
  }

  if (!worlds.find((w) => w.id === selectedWorldId)) selectedWorldId = worlds[0].id;

  const relationCountMap = getRelationCountMap();

  worlds.forEach((world) => {
    const button = document.createElement('button');
    button.type = 'button';
    button.className = `world-card${world.id === selectedWorldId ? ' active' : ''}`;
    button.dataset.world = world.id;

    const cover = document.createElement('div');
    cover.className = 'world-cover';
    if (world.imageData) cover.style.backgroundImage = `url("${world.imageData}")`;

    const body = document.createElement('div');
    body.className = 'world-body';
    body.innerHTML = `<h3>${escapeHtml(world.name)}</h3><p>${relationCountMap.get(world.id) || 0} связей</p><div class="meta">${world.tags.map((t) => `<span class="tag">#${escapeHtml(t)}</span>`).join('')}</div>`;

    button.append(cover, body);
    ui.worldGrid.appendChild(button);
  });

  renderWorldDetails(selectedWorldId);
}

function renderTagChips(container, tags) {
  container.innerHTML = '';
  tags.forEach((tag) => {
    const chip = document.createElement('button');
    chip.type = 'button';
    chip.className = 'tag tag-chip';
    chip.dataset.tag = tag;
    chip.textContent = `#${tag}`;
    container.appendChild(chip);
  });
}

function renderWorldDetails(worldId) {
  ui.detailEntries.innerHTML = '';
  ui.detailRelations.innerHTML = '';
  ui.detailTasks.innerHTML = '';

  if (!worldId) {
    ui.detailTitle.textContent = 'Выберите мир';
    ui.detailDescription.textContent = 'Детали мира появятся здесь.';
    ui.detailTags.innerHTML = '';
    ui.detailEntries.appendChild(emptyNode());
    ui.detailRelations.appendChild(emptyNode());
    ui.detailTasks.appendChild(emptyNode());
    return;
  }

  const world = state.worlds.find((w) => w.id === worldId);
  if (!world) return;

  ui.detailTitle.textContent = world.name;
  ui.detailDescription.textContent = world.description || 'Описание не заполнено.';
  renderTagChips(ui.detailTags, world.tags);

  const relations = state.relations.filter((r) => r.worldId === worldId);
  const entryIds = new Set(relations.map((r) => r.entryId));
  const entries = state.entries.filter((e) => entryIds.has(e.id)).filter((e) => isMatch([e.title, e.content], e.tags));
  const tasks = state.tasks.filter((t) => t.worldId === worldId).filter((t) => isMatch([t.title, t.description], t.tags));

  if (!entries.length) ui.detailEntries.appendChild(emptyNode());
  else entries.forEach((e) => {
    const card = document.createElement('article');
    card.className = 'item';
    card.innerHTML = `<h4>${escapeHtml(e.title)}</h4><p>${escapeHtml(e.content || 'Без содержания.')}</p><div class="meta"><span class="tag">${e.type === 'art' ? 'Арт' : 'Текст'}</span>${e.tags.map((t) => `<span class="tag">#${escapeHtml(t)}</span>`).join('')}</div>`;
    ui.detailEntries.appendChild(card);
  });

  if (!relations.length) ui.detailRelations.appendChild(emptyNode());
  else relations.forEach((r) => {
    const entry = state.entries.find((e) => e.id === r.entryId);
    const card = document.createElement('article');
    card.className = 'item';
    card.innerHTML = `<h4>${escapeHtml(r.label)}</h4><p>${escapeHtml(entry?.title || 'Материал не найден')}</p>`;
    ui.detailRelations.appendChild(card);
  });

  if (!tasks.length) ui.detailTasks.appendChild(emptyNode());
  else tasks.forEach((t) => {
    const card = document.createElement('article');
    card.className = 'item';
    card.innerHTML = `<h4>${escapeHtml(t.title)}</h4><p>${escapeHtml(taskStatusLabel(t.status))}</p><div class="meta">${t.tags.map((x) => `<span class="tag">#${escapeHtml(x)}</span>`).join('')}</div>`;
    ui.detailTasks.appendChild(card);
  });
}

function renderWorldList() {
  ui.worldList.innerHTML = '';
  const worlds = state.worlds.filter((w) => isMatch([w.name, w.description], w.tags));
  if (!worlds.length) return ui.worldList.appendChild(emptyNode());

  worlds.forEach((w) => {
    const card = document.createElement('article');
    card.className = 'item';
    card.innerHTML = `<div class="row"><h4>${escapeHtml(w.name)}</h4><button class="delete" data-del-world="${w.id}">Удалить</button></div><p>${escapeHtml(w.description || 'Без описания.')}</p><div class="meta">${w.tags.map((t) => `<span class="tag">#${escapeHtml(t)}</span>`).join('')}</div>`;
    ui.worldList.appendChild(card);
  });
}

function renderEntryList() {
  ui.entryList.innerHTML = '';
  const entries = state.entries.filter((e) => isMatch([e.title, e.content, e.link], e.tags));
  if (!entries.length) return ui.entryList.appendChild(emptyNode());

  entries.forEach((e) => {
    const link = e.link ? `<p><a href="${escapeHtml(e.link)}" target="_blank" rel="noopener noreferrer">Открыть ссылку</a></p>` : '';
    const card = document.createElement('article');
    card.className = 'item';
    card.innerHTML = `<div class="row"><h4>${escapeHtml(e.title)}</h4><button class="delete" data-del-entry="${e.id}">Удалить</button></div><p>${escapeHtml(e.content || 'Без содержания.')}</p>${link}<div class="meta"><span class="tag">${e.type === 'art' ? 'Арт' : 'Текст'}</span>${e.tags.map((t) => `<span class="tag">#${escapeHtml(t)}</span>`).join('')}</div>`;
    ui.entryList.appendChild(card);
  });
}

function renderRelationList() {
  ui.relationList.innerHTML = '';
  const rels = state.relations.filter((r) => {
    const w = state.worlds.find((x) => x.id === r.worldId);
    const e = state.entries.find((x) => x.id === r.entryId);
    return w && e && isMatch([r.label, w.name, e.title], [...w.tags, ...e.tags]);
  });

  if (!rels.length) return ui.relationList.appendChild(emptyNode());

  rels.forEach((r) => {
    const w = state.worlds.find((x) => x.id === r.worldId);
    const e = state.entries.find((x) => x.id === r.entryId);
    const card = document.createElement('article');
    card.className = 'item';
    card.innerHTML = `<div class="row"><h4>${escapeHtml(r.label)}</h4><button class="delete" data-del-rel="${r.id}">Удалить</button></div><p>${escapeHtml(w?.name || '?')} ↔ ${escapeHtml(e?.title || '?')}</p>`;
    ui.relationList.appendChild(card);
  });
}

function taskStatusLabel(status) {
  if (status === 'todo') return 'Идеи';
  if (status === 'inprogress') return 'В работе';
  return 'Готово';
}

function createTaskElement(task) {
  const world = state.worlds.find((w) => w.id === task.worldId);
  const entry = state.entries.find((e) => e.id === task.entryId);
  const card = document.createElement('article');
  card.className = `task ${task.status}`;
  card.draggable = true;
  card.dataset.task = task.id;
  card.innerHTML = `<div class="row"><h4>${escapeHtml(task.title)}</h4><button class="delete" data-del-task="${task.id}">×</button></div><p>${world ? `🌍 ${escapeHtml(world.name)}` : ''} ${entry ? `📌 ${escapeHtml(entry.title)}` : ''}</p><div class="meta">${task.tags.map((t) => `<span class="tag">#${escapeHtml(t)}</span>`).join('')}</div>`;

  card.addEventListener('dragstart', () => { draggingTaskId = task.id; });
  card.addEventListener('dragend', () => { draggingTaskId = null; });
  return card;
}

function renderBoard() {
  ui.todoList.innerHTML = '';
  ui.inprogressList.innerHTML = '';
  ui.doneList.innerHTML = '';

  const tasks = state.tasks.filter((t) => isMatch([t.title, t.description], t.tags));
  tasks.forEach((t) => {
    const node = createTaskElement(t);
    if (t.status === 'todo') ui.todoList.appendChild(node);
    else if (t.status === 'inprogress') ui.inprogressList.appendChild(node);
    else ui.doneList.appendChild(node);
  });

  ui.todoCount.textContent = String(tasks.filter((t) => t.status === 'todo').length);
  ui.inprogressCount.textContent = String(tasks.filter((t) => t.status === 'inprogress').length);
  ui.doneCount.textContent = String(tasks.filter((t) => t.status === 'done').length);

  [ui.todoList, ui.inprogressList, ui.doneList].forEach((col) => {
    if (!col.children.length) col.appendChild(emptyNode());
  });
}

function setupDnD() {
  document.querySelectorAll('.column').forEach((col) => {
    col.addEventListener('dragover', (e) => {
      e.preventDefault();
      col.classList.add('drag-over');
    });
    col.addEventListener('dragleave', () => col.classList.remove('drag-over'));
    col.addEventListener('drop', () => {
      col.classList.remove('drag-over');
      if (!draggingTaskId) return;
      const task = state.tasks.find((t) => t.id === draggingTaskId);
      if (!task) return;
      task.status = col.dataset.status;
      persistAndRender();
    });
  });
}

function renderGraph() {
  ui.graph.innerHTML = '';

  const worlds = state.worlds;
  const entries = state.entries;
  const tasks = state.tasks;

  if (!worlds.length && !entries.length && !tasks.length) {
    const text = document.createElementNS('http://www.w3.org/2000/svg', 'text');
    text.setAttribute('x', '40');
    text.setAttribute('y', '60');
    text.setAttribute('class', 'graph-label');
    text.textContent = 'Добавьте данные для построения графа.';
    ui.graph.appendChild(text);
    return;
  }

  const width = 1400;
  const height = 780;
  const cx = width / 2;
  const cy = height / 2;

  const points = (arr, radius, offset = 0, labelKey = 'name') => {
    const map = new Map();
    arr.forEach((item, i) => {
      const angle = (i / Math.max(arr.length, 1)) * Math.PI * 2 + offset;
      map.set(item.id, {
        x: cx + Math.cos(angle) * radius,
        y: cy + Math.sin(angle) * radius,
        label: item[labelKey] || item.title || item.name || 'Без названия',
      });
    });
    return map;
  };

  const worldPoints = points(worlds, 310, 0, 'name');
  const entryPoints = points(entries, 205, Math.PI / 6, 'title');
  const taskPoints = points(tasks, 100, Math.PI / 12, 'title');

  const line = (a, b) => {
    if (!a || !b) return;
    const ln = document.createElementNS('http://www.w3.org/2000/svg', 'line');
    ln.setAttribute('x1', String(a.x));
    ln.setAttribute('y1', String(a.y));
    ln.setAttribute('x2', String(b.x));
    ln.setAttribute('y2', String(b.y));
    ln.setAttribute('class', 'graph-line');
    ui.graph.appendChild(ln);
  };

  state.relations.forEach((r) => line(worldPoints.get(r.worldId), entryPoints.get(r.entryId)));
  tasks.forEach((t) => {
    if (t.worldId) line(taskPoints.get(t.id), worldPoints.get(t.worldId));
    if (t.entryId) line(taskPoints.get(t.id), entryPoints.get(t.entryId));
  });

  const drawNodes = (map, cls, r) => {
    map.forEach((p) => {
      const c = document.createElementNS('http://www.w3.org/2000/svg', 'circle');
      c.setAttribute('cx', String(p.x));
      c.setAttribute('cy', String(p.y));
      c.setAttribute('r', String(r));
      c.setAttribute('class', cls);
      ui.graph.appendChild(c);

      const t = document.createElementNS('http://www.w3.org/2000/svg', 'text');
      t.setAttribute('x', String(p.x + 10));
      t.setAttribute('y', String(p.y + 4));
      t.setAttribute('class', 'graph-label');
      t.textContent = p.label.length > 30 ? `${p.label.slice(0, 30)}…` : p.label;
      ui.graph.appendChild(t);
    });
  };

  drawNodes(worldPoints, 'graph-world', 11);
  drawNodes(entryPoints, 'graph-entry', 8);
  drawNodes(taskPoints, 'graph-task', 6);
}

function removeWorld(worldId) {
  state.worlds = state.worlds.filter((w) => w.id !== worldId);
  state.relations = state.relations.filter((r) => r.worldId !== worldId);
  state.tasks = state.tasks.map((t) => (t.worldId === worldId ? { ...t, worldId: '' } : t));
  if (selectedWorldId === worldId) selectedWorldId = state.worlds[0]?.id ?? null;
}

function removeEntry(entryId) {
  state.entries = state.entries.filter((e) => e.id !== entryId);
  state.relations = state.relations.filter((r) => r.entryId !== entryId);
  state.tasks = state.tasks.map((t) => (t.entryId === entryId ? { ...t, entryId: '' } : t));
}

function removeRelation(relationId) {
  state.relations = state.relations.filter((r) => r.id !== relationId);
}

function removeTask(taskId) {
  state.tasks = state.tasks.filter((t) => t.id !== taskId);
}

function renderAll() {
  renderSelects();
  renderWorldGrid();
  renderWorldList();
  renderEntryList();
  renderRelationList();
  renderBoard();
  setView(activeView);
}

function persistAndRender() {
  saveState();
  renderAll();
}

function readImageAsDataUrl(file) {
  return new Promise((resolve, reject) => {
    const reader = new FileReader();
    reader.onload = () => resolve(typeof reader.result === 'string' ? reader.result : '');
    reader.onerror = () => reject(new Error('Ошибка чтения файла'));
    reader.readAsDataURL(file);
  });
}

ui.tabVault.addEventListener('click', () => setView('vault'));
ui.tabBoard.addEventListener('click', () => setView('board'));
ui.tabGraph.addEventListener('click', () => setView('graph'));
ui.tabManage.addEventListener('click', () => setView('manage'));

ui.globalSearch.addEventListener('input', () => {
  query = ui.globalSearch.value;
  debouncedRenderAll();
});

ui.worldGrid.addEventListener('click', (event) => {
  const tag = event.target.closest('[data-tag]');
  if (tag) {
    query = `#${tag.dataset.tag}`;
    ui.globalSearch.value = query;
    renderAll();
    return;
  }

  const card = event.target.closest('[data-world]');
  if (!card) return;
  selectedWorldId = card.dataset.world;
  renderWorldGrid();
});

ui.detailTags.addEventListener('click', (event) => {
  const tag = event.target.closest('[data-tag]');
  if (!tag) return;
  query = `#${tag.dataset.tag}`;
  ui.globalSearch.value = query;
  renderAll();
});

ui.taskForm.addEventListener('submit', (event) => {
  event.preventDefault();
  const title = ui.taskTitle.value.trim();
  if (!title) return alert('Название задачи не может быть пустым.');

  state.tasks.unshift(normalizeTask({
    id: uid(),
    title,
    description: '',
    status: 'todo',
    worldId: ui.taskWorld.value,
    entryId: ui.taskEntry.value,
    tags: parseTags(ui.taskTags.value),
  }));

  ui.taskForm.reset();
  persistAndRender();
});

ui.worldForm.addEventListener('submit', async (event) => {
  event.preventDefault();
  const name = ui.worldName.value.trim();
  if (!name) return alert('Название мира не может быть пустым.');

  let imageData = '';
  const file = ui.worldImage.files?.[0];
  if (file) {
    try {
      imageData = await readImageAsDataUrl(file);
    } catch {
      return alert('Не удалось прочитать изображение.');
    }
  }

  state.worlds.unshift(normalizeWorld({
    id: uid(),
    name,
    description: ui.worldDescription.value.trim(),
    tags: parseTags(ui.worldTags.value),
    imageData,
  }));

  selectedWorldId = state.worlds[0].id;
  ui.worldForm.reset();
  persistAndRender();
});

ui.entryForm.addEventListener('submit', (event) => {
  event.preventDefault();
  const title = ui.entryTitle.value.trim();
  if (!title) return alert('Название материала не может быть пустым.');

  state.entries.unshift(normalizeEntry({
    id: uid(),
    title,
    type: ui.entryType.value,
    link: ui.entryLink.value.trim(),
    content: ui.entryContent.value.trim(),
    tags: parseTags(ui.entryTags.value),
  }));

  ui.entryForm.reset();
  persistAndRender();
});

ui.relationForm.addEventListener('submit', (event) => {
  event.preventDefault();
  if (!state.worlds.length || !state.entries.length) return alert('Сначала добавьте мир и материал.');

  const label = ui.relationLabel.value.trim();
  if (!label) return alert('Тип связи не может быть пустым.');

  const worldId = ui.relationWorld.value;
  const entryId = ui.relationEntry.value;
  if (state.relations.some((r) => r.worldId === worldId && r.entryId === entryId && r.label === label)) {
    return alert('Такая связь уже существует.');
  }

  state.relations.unshift(normalizeRelation({ id: uid(), worldId, entryId, label }));
  ui.relationForm.reset();
  persistAndRender();
});

ui.worldList.addEventListener('click', (event) => {
  const btn = event.target.closest('[data-del-world]');
  if (!btn) return;
  removeWorld(btn.dataset.delWorld);
  persistAndRender();
});

ui.entryList.addEventListener('click', (event) => {
  const btn = event.target.closest('[data-del-entry]');
  if (!btn) return;
  removeEntry(btn.dataset.delEntry);
  persistAndRender();
});

ui.relationList.addEventListener('click', (event) => {
  const btn = event.target.closest('[data-del-rel]');
  if (!btn) return;
  removeRelation(btn.dataset.delRel);
  persistAndRender();
});

ui.kanban.addEventListener('click', (event) => {
  const btn = event.target.closest('[data-del-task]');
  if (!btn) return;
  removeTask(btn.dataset.delTask);
  persistAndRender();
});

ui.exportBtn.addEventListener('click', () => {
  const blob = new Blob([JSON.stringify(state, null, 2)], { type: 'application/json' });
  const url = URL.createObjectURL(blob);
  const a = document.createElement('a');
  a.href = url;
  a.download = 'world-archive-data.json';
  document.body.appendChild(a);
  a.click();
  a.remove();
  URL.revokeObjectURL(url);
});

ui.importInput.addEventListener('change', async () => {
  const [file] = ui.importInput.files;
  if (!file) return;

  try {
    const parsed = JSON.parse(await file.text());
    state.worlds = Array.isArray(parsed.worlds) ? parsed.worlds.map(normalizeWorld) : [];
    state.entries = Array.isArray(parsed.entries) ? parsed.entries.map(normalizeEntry) : [];
    state.relations = Array.isArray(parsed.relations) ? parsed.relations.map(normalizeRelation) : [];
    state.tasks = Array.isArray(parsed.tasks) ? parsed.tasks.map(normalizeTask) : [];
    selectedWorldId = state.worlds[0]?.id ?? null;
    persistAndRender();
  } catch {
    alert('Не удалось импортировать файл. Проверьте JSON.');
  } finally {
    ui.importInput.value = '';
  }
});

ui.resetBtn.addEventListener('click', () => {
  if (!confirm('Удалить все данные?')) return;
  state.worlds = [];
  state.entries = [];
  state.relations = [];
  state.tasks = [];
  selectedWorldId = null;
  query = '';
  ui.globalSearch.value = '';
  persistAndRender();
});

setupDnD();
renderAll();
