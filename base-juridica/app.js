'use strict';

// ── Storage helpers ──────────────────────────────────────────────────────────
const DB = {
  get: (k, def = []) => JSON.parse(localStorage.getItem(k) ?? JSON.stringify(def)),
  set: (k, v)        => localStorage.setItem(k, JSON.stringify(v)),
};

const KEYS = { knowledge: 'bj_knowledge', skills: 'bj_skills', config: 'bj_config', history: 'bj_history' };

// ── Default Skills ───────────────────────────────────────────────────────────
const DEFAULT_SKILLS = [
  {
    id: 'skill_analise_contrato',
    icon: '📄',
    name: 'Análise de Contrato',
    description: 'Analisa contratos identificando riscos, cláusulas abusivas e pontos de atenção.',
    prompt: 'Você é um assistente jurídico especializado em contratos civis e trabalhistas. Ao analisar contratos, identifique: (1) cláusulas de risco ou abusivas, (2) obrigações das partes, (3) penalidades e multas, (4) foro e legislação aplicável, (5) pontos que precisam ser renegociados. Seja objetivo e use linguagem jurídica precisa. Sempre liste os pontos em tópicos numerados.',
  },
  {
    id: 'skill_peticao',
    icon: '⚖️',
    name: 'Elaboração de Petição',
    description: 'Auxilia na estrutura e redação de petições iniciais e intermediárias.',
    prompt: 'Você é um assistente jurídico especializado em processo civil e trabalhista. Ao elaborar petições: (1) estruture em DOS FATOS, DO DIREITO, DOS PEDIDOS, (2) cite legislação e jurisprudência relevantes, (3) use linguagem formal e técnica, (4) seja claro nos pedidos e requerimentos. Pergunte as informações necessárias antes de elaborar.',
  },
  {
    id: 'skill_parecer',
    icon: '🔍',
    name: 'Parecer Jurídico',
    description: 'Estrutura pareceres com análise doutrinária e jurisprudencial.',
    prompt: 'Você é um assistente jurídico especializado em elaborar pareceres. Estruture o parecer em: (1) EMENTA, (2) RELATÓRIO (descrição do caso), (3) FUNDAMENTAÇÃO (análise jurídica com doutrina e jurisprudência), (4) CONCLUSÃO. Use linguagem técnica, cite fontes quando possível e seja conclusivo na análise.',
  },
  {
    id: 'skill_resumo_jurisp',
    icon: '📚',
    name: 'Resumo de Jurisprudência',
    description: 'Resume e extrai os pontos principais de decisões judiciais.',
    prompt: 'Você é um assistente jurídico especializado em análise de jurisprudência. Ao receber uma decisão judicial, extraia: (1) EMENTA (em maiúsculas), (2) TEMA CENTRAL, (3) TESE FIRMADA, (4) FUNDAMENTOS PRINCIPAIS, (5) APLICABILIDADE PRÁTICA. Seja conciso e destaque os pontos mais relevantes para a prática advocatícia.',
  },
  {
    id: 'skill_clausula',
    icon: '✏️',
    name: 'Redação de Cláusula',
    description: 'Redige cláusulas contratuais específicas com linguagem técnica.',
    prompt: 'Você é um assistente jurídico especializado em redação contratual. Ao redigir cláusulas: (1) use linguagem clara e precisa, (2) evite ambiguidades, (3) preveja cenários de descumprimento, (4) inclua sanções quando adequado, (5) garanta conformidade com o Código Civil. Ofereça variações quando pertinente.',
  },
  {
    id: 'skill_trabalhista',
    icon: '👷',
    name: 'Direito do Trabalho',
    description: 'Especializado em questões de Direito do Trabalho e CLT.',
    prompt: 'Você é um assistente jurídico especializado em Direito do Trabalho. Ao responder questões trabalhistas: (1) baseie-se na CLT, jurisprudência do TST e OJs/Súmulas aplicáveis, (2) considere a Reforma Trabalhista (Lei 13.467/2017), (3) indique prazo prescricional quando relevante, (4) mencione se há diferença entre empregado e trabalhador autônomo no contexto. Seja preciso e prático.',
  },
];

// ── State ────────────────────────────────────────────────────────────────────
let state = {
  activePage:   'knowledge',
  activeSkillId: null,
  editingId:    null,
  chatHistory:  [],
};

// ── Init ─────────────────────────────────────────────────────────────────────
document.addEventListener('DOMContentLoaded', () => {
  seedSkills();
  renderNav();
  showPage('knowledge');
  updateStats();
});

function seedSkills() {
  const existing = DB.get(KEYS.skills);
  if (!existing.length) DB.set(KEYS.skills, DEFAULT_SKILLS);
}

// ── Navigation ───────────────────────────────────────────────────────────────
function renderNav() {
  document.querySelectorAll('[data-page]').forEach(el => {
    el.addEventListener('click', () => showPage(el.dataset.page));
  });
}

function showPage(id) {
  state.activePage = id;
  document.querySelectorAll('.page').forEach(p => p.classList.remove('active'));
  document.querySelectorAll('[data-page]').forEach(a => a.classList.remove('active'));
  const page = document.getElementById('page-' + id);
  if (page) page.classList.add('active');
  const nav  = document.querySelector(`[data-page="${id}"]`);
  if (nav)  nav.classList.add('active');

  if (id === 'knowledge') renderKnowledge();
  if (id === 'skills')    renderSkills();
  if (id === 'settings')  renderSettings();
  if (id === 'chat')      renderChatSkillSelect();
}

// ── Knowledge Base ───────────────────────────────────────────────────────────
function renderKnowledge(filter = '', category = '') {
  const entries = DB.get(KEYS.knowledge).filter(e => {
    const matchText = !filter || e.title.toLowerCase().includes(filter) || e.content.toLowerCase().includes(filter);
    const matchCat  = !category || e.category === category;
    return matchText && matchCat;
  });

  const container = document.getElementById('knowledge-list');
  if (!entries.length) {
    container.innerHTML = `<div class="empty-state"><div class="empty-icon">📂</div><p>Nenhuma entrada encontrada.<br>Clique em <strong>+ Nova Entrada</strong> para começar.</p></div>`;
    return;
  }

  container.innerHTML = entries.map(e => `
    <div class="card">
      <div class="card-header">
        <div>
          <div class="card-title">${escHtml(e.title)}</div>
          <div class="card-meta">${escHtml(e.date)} · <span class="badge ${badgeClass(e.category)}">${categoryLabel(e.category)}</span></div>
        </div>
        <div style="display:flex;gap:0.4rem;flex-shrink:0">
          <button class="btn btn-ghost btn-sm" onclick="openEditKnowledge('${e.id}')">Editar</button>
          <button class="btn btn-danger btn-sm" onclick="deleteKnowledge('${e.id}')">Excluir</button>
        </div>
      </div>
      <div class="card-body">${escHtml(e.content.slice(0, 300))}${e.content.length > 300 ? '…' : ''}</div>
    </div>
  `).join('');
}

function badgeClass(cat) {
  return { legislation: 'badge-legislation', jurisprudence: 'badge-jurisprudence', template: 'badge-template', contract: 'badge-contract', note: 'badge-note', doctrine: 'badge-doctrine' }[cat] || 'badge-note';
}

function categoryLabel(cat) {
  return { legislation: 'Legislação', jurisprudence: 'Jurisprudência', template: 'Modelo/Template', contract: 'Contrato', note: 'Nota de Caso', doctrine: 'Doutrina' }[cat] || cat;
}

function openNewKnowledge() {
  state.editingId = null;
  document.getElementById('modal-knowledge-title').textContent = 'Nova Entrada';
  document.getElementById('kn-title').value   = '';
  document.getElementById('kn-category').value = 'note';
  document.getElementById('kn-content').value = '';
  openModal('modal-knowledge');
}

function openEditKnowledge(id) {
  const entry = DB.get(KEYS.knowledge).find(e => e.id === id);
  if (!entry) return;
  state.editingId = id;
  document.getElementById('modal-knowledge-title').textContent = 'Editar Entrada';
  document.getElementById('kn-title').value    = entry.title;
  document.getElementById('kn-category').value = entry.category;
  document.getElementById('kn-content').value  = entry.content;
  openModal('modal-knowledge');
}

function saveKnowledge() {
  const title    = document.getElementById('kn-title').value.trim();
  const category = document.getElementById('kn-category').value;
  const content  = document.getElementById('kn-content').value.trim();
  if (!title || !content) return alert('Preencha o título e o conteúdo.');

  const entries = DB.get(KEYS.knowledge);
  if (state.editingId) {
    const idx = entries.findIndex(e => e.id === state.editingId);
    if (idx !== -1) entries[idx] = { ...entries[idx], title, category, content };
  } else {
    entries.unshift({ id: uid(), title, category, content, date: today() });
  }
  DB.set(KEYS.knowledge, entries);
  closeModal('modal-knowledge');
  renderKnowledge();
  updateStats();
}

function deleteKnowledge(id) {
  if (!confirm('Excluir esta entrada?')) return;
  const entries = DB.get(KEYS.knowledge).filter(e => e.id !== id);
  DB.set(KEYS.knowledge, entries);
  renderKnowledge();
  updateStats();
}

document.addEventListener('DOMContentLoaded', () => {
  document.getElementById('kn-search')?.addEventListener('input', e => {
    const cat = document.getElementById('kn-category-filter').value;
    renderKnowledge(e.target.value.toLowerCase(), cat);
  });
  document.getElementById('kn-category-filter')?.addEventListener('change', e => {
    const q = document.getElementById('kn-search').value.toLowerCase();
    renderKnowledge(q, e.target.value);
  });
});

// ── Skills ───────────────────────────────────────────────────────────────────
function renderSkills() {
  const skills = DB.get(KEYS.skills);
  const grid   = document.getElementById('skills-grid');

  grid.innerHTML = skills.map(s => `
    <div class="skill-card ${state.activeSkillId === s.id ? 'active-skill' : ''}" id="sc-${s.id}">
      <div class="skill-icon">${s.icon}</div>
      <h3>${escHtml(s.name)}</h3>
      <p>${escHtml(s.description)}</p>
      <div class="skill-actions">
        <button class="btn btn-sm ${state.activeSkillId === s.id ? 'btn-accent' : 'btn-ghost'}" onclick="toggleSkill('${s.id}')">
          ${state.activeSkillId === s.id ? '✓ Ativa no Chat' : 'Usar no Chat'}
        </button>
        <button class="btn btn-ghost btn-sm" onclick="openEditSkill('${s.id}')">Editar</button>
        ${s.id.startsWith('skill_') ? '' : `<button class="btn btn-danger btn-sm" onclick="deleteSkill('${s.id}')">Excluir</button>`}
      </div>
    </div>
  `).join('');
}

function toggleSkill(id) {
  state.activeSkillId = state.activeSkillId === id ? null : id;
  renderSkills();
  renderChatSkillSelect();
}

function openNewSkill() {
  state.editingId = null;
  document.getElementById('modal-skill-title').textContent = 'Nova Skill';
  document.getElementById('sk-icon').value   = '⚙️';
  document.getElementById('sk-name').value   = '';
  document.getElementById('sk-desc').value   = '';
  document.getElementById('sk-prompt').value = '';
  openModal('modal-skill');
}

function openEditSkill(id) {
  const skill = DB.get(KEYS.skills).find(s => s.id === id);
  if (!skill) return;
  state.editingId = id;
  document.getElementById('modal-skill-title').textContent = 'Editar Skill';
  document.getElementById('sk-icon').value   = skill.icon;
  document.getElementById('sk-name').value   = skill.name;
  document.getElementById('sk-desc').value   = skill.description;
  document.getElementById('sk-prompt').value = skill.prompt;
  openModal('modal-skill');
}

function saveSkill() {
  const icon   = document.getElementById('sk-icon').value.trim() || '⚙️';
  const name   = document.getElementById('sk-name').value.trim();
  const desc   = document.getElementById('sk-desc').value.trim();
  const prompt = document.getElementById('sk-prompt').value.trim();
  if (!name || !prompt) return alert('Preencha o nome e o prompt da skill.');

  const skills = DB.get(KEYS.skills);
  if (state.editingId) {
    const idx = skills.findIndex(s => s.id === state.editingId);
    if (idx !== -1) skills[idx] = { ...skills[idx], icon, name, description: desc, prompt };
  } else {
    skills.push({ id: uid(), icon, name, description: desc, prompt });
  }
  DB.set(KEYS.skills, skills);
  closeModal('modal-skill');
  renderSkills();
}

function deleteSkill(id) {
  if (!confirm('Excluir esta skill?')) return;
  DB.set(KEYS.skills, DB.get(KEYS.skills).filter(s => s.id !== id));
  if (state.activeSkillId === id) state.activeSkillId = null;
  renderSkills();
}

// ── Chat ─────────────────────────────────────────────────────────────────────
function renderChatSkillSelect() {
  const select = document.getElementById('chat-skill-select');
  if (!select) return;
  const skills = DB.get(KEYS.skills);
  select.innerHTML = `<option value="">-- Nenhuma skill ativa --</option>` +
    skills.map(s => `<option value="${s.id}" ${state.activeSkillId === s.id ? 'selected' : ''}>${s.icon} ${escHtml(s.name)}</option>`).join('');

  const badge = document.getElementById('chat-context-badge');
  const count = DB.get(KEYS.knowledge).length;
  badge.textContent = `${count} entrada${count !== 1 ? 's' : ''} na base de conhecimento`;
}

document.addEventListener('DOMContentLoaded', () => {
  document.getElementById('chat-skill-select')?.addEventListener('change', e => {
    state.activeSkillId = e.target.value || null;
  });

  const input = document.getElementById('chat-input');
  input?.addEventListener('keydown', e => {
    if (e.key === 'Enter' && !e.shiftKey) {
      e.preventDefault();
      sendMessage();
    }
  });

  renderChatMessages();
});

function renderChatMessages() {
  const container = document.getElementById('chat-messages');
  if (!container) return;
  if (!state.chatHistory.length) {
    container.innerHTML = `<div class="empty-state"><div class="empty-icon">🤖</div><p>Olá! Sou seu assistente jurídico com IA.<br>Selecione uma <strong>skill</strong> acima e faça sua pergunta.</p></div>`;
    return;
  }
  container.innerHTML = state.chatHistory.map(m => `
    <div class="msg ${m.role}">
      <div class="msg-avatar">${m.role === 'user' ? '👩‍⚖️' : '🤖'}</div>
      <div class="msg-bubble">${escHtml(m.content)}</div>
    </div>
  `).join('');
  container.scrollTop = container.scrollHeight;
}

async function sendMessage() {
  const input   = document.getElementById('chat-input');
  const text    = input.value.trim();
  if (!text) return;

  const cfg = DB.get(KEYS.config, {});
  if (!cfg.apiKey) {
    alert('Configure sua API Key do Claude nas Configurações antes de usar o chat.');
    showPage('settings');
    return;
  }

  input.value = '';
  input.style.height = 'auto';

  state.chatHistory.push({ role: 'user', content: text });
  renderChatMessages();
  appendLoadingBubble();

  try {
    const reply = await callClaude(text, cfg.apiKey);
    removeLoadingBubble();
    state.chatHistory.push({ role: 'assistant', content: reply });
    renderChatMessages();
  } catch (err) {
    removeLoadingBubble();
    state.chatHistory.push({ role: 'assistant', content: `Erro ao conectar com Claude: ${err.message}` });
    renderChatMessages();
  }
}

async function callClaude(userMessage, apiKey) {
  const knowledge = DB.get(KEYS.knowledge);
  const skill     = state.activeSkillId ? DB.get(KEYS.skills).find(s => s.id === state.activeSkillId) : null;

  let systemPrompt = skill
    ? skill.prompt
    : 'Você é um assistente jurídico especializado, prestativo e preciso. Responda sempre em português do Brasil com linguagem jurídica adequada.';

  if (knowledge.length) {
    const knowledgeContext = knowledge.slice(0, 20).map(e =>
      `[${categoryLabel(e.category)}] ${e.title}:\n${e.content.slice(0, 500)}`
    ).join('\n\n---\n\n');
    systemPrompt += `\n\nBase de Conhecimento disponível (use como referência quando relevante):\n\n${knowledgeContext}`;
  }

  const messages = state.chatHistory
    .slice(-10)
    .map(m => ({ role: m.role, content: m.content }));

  const resp = await fetch('https://api.anthropic.com/v1/messages', {
    method: 'POST',
    headers: {
      'Content-Type':         'application/json',
      'x-api-key':            apiKey,
      'anthropic-version':    '2023-06-01',
      'anthropic-dangerous-direct-browser-calls': 'true',
    },
    body: JSON.stringify({
      model:      'claude-opus-4-8',
      max_tokens: 2048,
      system:     systemPrompt,
      messages,
    }),
  });

  if (!resp.ok) {
    const err = await resp.json().catch(() => ({}));
    throw new Error(err?.error?.message || `HTTP ${resp.status}`);
  }

  const data = await resp.json();
  return data.content?.[0]?.text ?? '(Sem resposta)';
}

function appendLoadingBubble() {
  const container = document.getElementById('chat-messages');
  const el = document.createElement('div');
  el.className = 'msg assistant';
  el.id = 'loading-msg';
  el.innerHTML = `<div class="msg-avatar">🤖</div><div class="msg-bubble loading">Analisando…</div>`;
  container.appendChild(el);
  container.scrollTop = container.scrollHeight;
}

function removeLoadingBubble() {
  document.getElementById('loading-msg')?.remove();
}

function clearChat() {
  if (!confirm('Limpar o histórico do chat?')) return;
  state.chatHistory = [];
  renderChatMessages();
}

// ── Settings ─────────────────────────────────────────────────────────────────
function renderSettings() {
  const cfg = DB.get(KEYS.config, {});
  const inp = document.getElementById('cfg-api-key');
  if (inp) inp.value = cfg.apiKey || '';
}

function saveSettings() {
  const apiKey = document.getElementById('cfg-api-key').value.trim();
  DB.set(KEYS.config, { apiKey });
  alert('Configurações salvas!');
  updateStats();
}

function toggleApiKeyVisibility() {
  const inp = document.getElementById('cfg-api-key');
  inp.type = inp.type === 'password' ? 'text' : 'password';
}

// ── Stats ─────────────────────────────────────────────────────────────────────
function updateStats() {
  const entries = DB.get(KEYS.knowledge).length;
  const skills  = DB.get(KEYS.skills).length;
  const cfg     = DB.get(KEYS.config, {});

  const el = (id, val) => { const e = document.getElementById(id); if (e) e.textContent = val; };
  el('stat-knowledge', entries);
  el('stat-skills',    skills);
  el('stat-api',       cfg.apiKey ? '✓ OK' : '✗ Não');
}

// ── Modal helpers ─────────────────────────────────────────────────────────────
function openModal(id)  { document.getElementById(id)?.classList.add('open'); }
function closeModal(id) { document.getElementById(id)?.classList.remove('open'); }

// ── Utils ─────────────────────────────────────────────────────────────────────
function uid()     { return 'e' + Date.now() + Math.random().toString(36).slice(2, 7); }
function today()   { return new Date().toLocaleDateString('pt-BR'); }
function escHtml(s){ return String(s).replace(/&/g,'&amp;').replace(/</g,'&lt;').replace(/>/g,'&gt;').replace(/"/g,'&quot;'); }
