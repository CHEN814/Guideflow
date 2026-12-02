/* DLBCL-Evidence frontend (two-column + auth + true SSE). */
// Use ?? so API_BASE '' (same-origin under /app/) is not replaced by 127.0.0.1.
const API_BASE = window.API_BASE ?? 'http://127.0.0.1:8001';

const els = {
  appRoot: document.getElementById('appRoot'),
  sidebar: document.getElementById('sidebar'),
  historyList: document.getElementById('historyList'),
  chatLog: document.getElementById('chatLog'),
  followUpInput: document.getElementById('followUpInput'),
  askBtn: document.getElementById('askBtn'),
  newChatBtn: document.getElementById('newChatBtn'),
  collapseSidebarBtn: document.getElementById('collapseSidebarBtn'),
  expandSidebarBtn: document.getElementById('expandSidebarBtn'),
  sidebarBackdrop: document.getElementById('sidebarBackdrop'),
  userArea: document.getElementById('userArea'),
  loginOpenBtn: document.getElementById('loginOpenBtn'),
  authModal: document.getElementById('authModal'),
  authForm: document.getElementById('authForm'),
  authTitle: document.getElementById('authTitle'),
  authEmail: document.getElementById('authEmail'),
  authPassword: document.getElementById('authPassword'),
  authPasswordLabel: document.getElementById('authPasswordLabel'),
  authNewPassword: document.getElementById('authNewPassword'),
  authNewPasswordLabel: document.getElementById('authNewPasswordLabel'),
  authPwToggle: document.getElementById('authPwToggle'),
  authNewPwToggle: document.getElementById('authNewPwToggle'),
  authError: document.getElementById('authError'),
  authHint: document.getElementById('authHint'),
  authSubmitBtn: document.getElementById('authSubmitBtn'),
  authToggleModeBtn: document.getElementById('authToggleModeBtn'),
  authForgotBtn: document.getElementById('authForgotBtn'),
  authCloseBtn: document.getElementById('authCloseBtn'),
  citePopover: document.getElementById('citePopover'),
  toolsBtn: document.getElementById('toolsBtn'),
  toolsMenu: document.getElementById('toolsMenu'),
  molecularEvidenceBtn: document.getElementById('molecularEvidenceBtn'),
  molecularEvidenceModal: document.getElementById('molecularEvidenceModal'),
  molecularEvidenceForm: document.getElementById('molecularEvidenceForm'),
  molecularVariantsText: document.getElementById('molecularVariantsText'),
  molecularDisease: document.getElementById('molecularDisease'),
  molecularSampleType: document.getElementById('molecularSampleType'),
  molecularGenomeBuild: document.getElementById('molecularGenomeBuild'),
  molecularTranscript: document.getElementById('molecularTranscript'),
  molecularVariantType: document.getElementById('molecularVariantType'),
  molecularProviderMode: document.getElementById('molecularProviderMode'),
  molecularQuestion: document.getElementById('molecularQuestion'),
  molecularEvidenceError: document.getElementById('molecularEvidenceError'),
  molecularEvidenceCloseBtn: document.getElementById('molecularEvidenceCloseBtn'),
  molecularEvidenceCancelBtn: document.getElementById('molecularEvidenceCancelBtn'),
  shareChatBtn: document.getElementById('shareChatBtn'),
  headerTitle: document.getElementById('headerTitle'),
  evidenceDrawer: document.getElementById('evidenceDrawer'),
  evidenceDrawerBody: document.getElementById('evidenceDrawerBody'),
  evidenceDrawerTitle: document.getElementById('evidenceDrawerTitle'),
  evidenceDrawerCloseBtn: document.getElementById('evidenceDrawerCloseBtn'),
  evidenceBackdrop: document.getElementById('evidenceBackdrop'),
  statsModal: document.getElementById('statsModal'),
  statsBody: document.getElementById('statsBody'),
  statsCloseBtn: document.getElementById('statsCloseBtn'),
  composerBox: document.getElementById('composerBox'),
  dataSourceChip: document.getElementById('dataSourceChip'),
  dataSourceChipLabel: document.getElementById('dataSourceChipLabel'),
  dataSourceChipIcon: document.getElementById('dataSourceChipIcon'),
  dataSourceMenu: document.getElementById('dataSourceMenu'),
  dataSourceWrap: document.getElementById('dataSourceWrap'),
  enableLiteratureChip: document.getElementById('enableLiteratureChip'),
  caseOpenBtn: document.getElementById('caseOpenBtn'),
  caseModal: document.getElementById('caseModal'),
  caseForm: document.getElementById('caseForm'),
  caseText: document.getElementById('caseText'),
  caseQuestion: document.getElementById('caseQuestion'),
  caseDataSource: document.getElementById('caseDataSource'),
  caseError: document.getElementById('caseError'),
  caseCloseBtn: document.getElementById('caseCloseBtn'),
  caseCancelBtn: document.getElementById('caseCancelBtn'),
  feedbackModal: document.getElementById('feedbackModal'),
  feedbackForm: document.getElementById('feedbackForm'),
  feedbackMessageId: document.getElementById('feedbackMessageId'),
  feedbackQuestion: document.getElementById('feedbackQuestion'),
  feedbackAnswer: document.getElementById('feedbackAnswer'),
  feedbackRating: document.getElementById('feedbackRating'),
  feedbackCategory: document.getElementById('feedbackCategory'),
  feedbackRatingChips: document.getElementById('feedbackRatingChips'),
  feedbackCategoryChips: document.getElementById('feedbackCategoryChips'),
  feedbackComment: document.getElementById('feedbackComment'),
  feedbackError: document.getElementById('feedbackError'),
  feedbackCloseBtn: document.getElementById('feedbackCloseBtn'),
  feedbackCancelBtn: document.getElementById('feedbackCancelBtn'),
};

const ICON = {
  copy: `<svg viewBox="0 0 24 24" width="16" height="16" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><rect x="9" y="9" width="11" height="11" rx="2"/><path d="M5 15V5a2 2 0 0 1 2-2h10"/></svg>`,
  regen: `<svg viewBox="0 0 24 24" width="16" height="16" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="M21 12a9 9 0 1 1-2.6-6.3"/><path d="M21 3v6h-6"/></svg>`,
  up: `<svg viewBox="0 0 24 24" width="16" height="16" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="M7 11v10"/><path d="M15 21H9a2 2 0 0 1-2-2v-7l5.2-8.1a1.6 1.6 0 0 1 2.9 1.2L14 10h5.4a2 2 0 0 1 1.9 2.6l-1.5 6A2 2 0 0 1 17.9 21H15z"/></svg>`,
  down: `<svg viewBox="0 0 24 24" width="16" height="16" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="M17 13V3"/><path d="M9 3h6a2 2 0 0 1 2 2v7l-5.2 8.1a1.6 1.6 0 0 1-2.9-1.2L10 14H4.6a2 2 0 0 1-1.9-2.6l1.5-6A2 2 0 0 1 6.1 3H9z"/></svg>`,
  share: `<svg viewBox="0 0 24 24" width="16" height="16" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><circle cx="18" cy="5" r="2.5"/><circle cx="6" cy="12" r="2.5"/><circle cx="18" cy="19" r="2.5"/><path d="M8.4 13.3l7.2 4.4M15.6 6.3l-7.2 4.4"/></svg>`,
  shareChat: `<svg viewBox="0 0 24 24" width="18" height="18" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="M12 3v10"/><path d="M8 7l4-4 4 4"/><path d="M5 12v6a2 2 0 0 0 2 2h10a2 2 0 0 0 2-2v-6"/></svg>`,
  check: `<svg viewBox="0 0 24 24" width="16" height="16" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="M5 13l4 4L19 7"/></svg>`,
  edit: `<svg viewBox="0 0 24 24" width="16" height="16" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="M12 20h9"/><path d="M16.5 3.5a2.1 2.1 0 0 1 3 3L7 19l-4 1 1-4L16.5 3.5z"/></svg>`,
  trash: `<svg viewBox="0 0 24 24" width="16" height="16" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="M3 6h18"/><path d="M8 6V4h8v2"/><path d="M19 6l-1 14a2 2 0 0 1-2 2H8a2 2 0 0 1-2-2L5 6"/><path d="M10 11v6M14 11v6"/></svg>`,
  feedback: `<svg class="chip-icon" viewBox="0 0 24 24" width="15" height="15" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="M12 20h9"/><path d="M16.5 3.5a2.1 2.1 0 0 1 3 3L7 19l-4 1 1-4L16.5 3.5z"/></svg>`,
};

const FEEDBACK_RATING_LABELS = {
  5: '很好',
  4: '较好',
  3: '一般',
  2: '不太好',
  1: '很差',
};
const FEEDBACK_CATEGORIES = [
  '其他',
  '正确性问题',
  '证据不足 / 漏证据',
  '召回问题',
  '表达问题',
  '安全性 / 风险提示问题',
  '交互体验问题',
  '肯定反馈',
];

const SUGGESTIONS = [
  'DLBCL 一线治疗如何推荐？',
  'DLBCL 中 GCB 与 ABC 有何差异？',
  'TP53 对 DLBCL 预后有何影响？',
  'DLBCL 何时考虑 CNS prophylaxis？',
];

const DATA_SOURCE_KEY = 'gf_data_source';
const LIT_TOGGLE_KEY = 'gf_enable_literature';
const DATA_SOURCE_LABELS = { nccn: 'NCCN', csco: 'CSCO', eha: 'EHA' };
const DATA_SOURCE_ALLOWED = new Set(Object.keys(DATA_SOURCE_LABELS));
// Distinct icons per guideline (chip + dropdown).
const GUIDE_ICONS = {
  nccn: `<svg class="chip-icon chip-icon-guide" viewBox="0 0 24 24" width="15" height="15" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="M12 3l7 3v5c0 5-3.5 8.5-7 10-3.5-1.5-7-5-7-10V6l7-3z"/><path d="M9.5 12l1.8 1.8L15 10"/></svg>`,
  csco: `<svg class="chip-icon chip-icon-guide" viewBox="0 0 24 24" width="15" height="15" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="M4 19.5A2.5 2.5 0 0 1 6.5 17H20"/><path d="M4 4.5A2.5 2.5 0 0 1 6.5 2H20v20H6.5A2.5 2.5 0 0 1 4 19.5v-15z"/><path d="M8 7h8M8 11h6"/></svg>`,
  eha: `<svg class="chip-icon chip-icon-guide" viewBox="0 0 24 24" width="15" height="15" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><circle cx="12" cy="12" r="9"/><path d="M12 7v10M7 12h10"/><circle cx="12" cy="12" r="2.2"/></svg>`,
};

function loadDataSource() {
  const v = (localStorage.getItem(DATA_SOURCE_KEY) || 'nccn').toLowerCase();
  return DATA_SOURCE_ALLOWED.has(v) ? v : 'nccn';
}

function saveDataSource(key) {
  const v = DATA_SOURCE_ALLOWED.has((key || '').toLowerCase()) ? key.toLowerCase() : 'nccn';
  localStorage.setItem(DATA_SOURCE_KEY, v);
  return v;
}

function loadEnableLiterature() {
  return localStorage.getItem(LIT_TOGGLE_KEY) === '1';
}

function saveEnableLiterature(on) {
  localStorage.setItem(LIT_TOGGLE_KEY, on ? '1' : '0');
  return !!on;
}

const state = {
  user: null,
  conversations: [],
  activeConversationId: null,
  /** Active path for rendering (derived from tree). */
  messages: [],
  /** Conversation message tree (DeepSeek-style branches). */
  tree: {
    nodesById: {},
    rootIds: [],
    activeRootId: null,
  },
  lastPayload: null,
  isSubmitting: false,
  authMode: 'login', // login | register | reset
  authOverlayDown: false,
  citeHideTimer: null,
  citePinned: false,
  sidebarCollapsed: localStorage.getItem('gf_sidebar_collapsed') === '1',
  abortController: null,
  dataSource: loadDataSource(),
  enableLiterature: loadEnableLiterature(),
  evidenceMsgId: null,
};

const ACTIVE_CONV_KEY = 'gf_active_conversation_id';
const DRAFT_KEY = 'gf_chat_draft';
const LOCAL_CONV_KEY = 'gf_local_conversations';
const ICON_EYE = `<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="M2 12s3.5-6 10-6 10 6 10 6-3.5 6-10 6S2 12 2 12z"/><circle cx="12" cy="12" r="2.5"/></svg>`;
const ICON_EYE_OFF = `<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="M3 3l18 18"/><path d="M10.6 10.6a2.5 2.5 0 0 0 3.5 3.5"/><path d="M9.9 5.2A11.3 11.3 0 0 1 12 5c6.5 0 10 7 10 7a17.6 17.6 0 0 1-4.1 4.8"/><path d="M6.1 6.1C3.9 7.8 2 12 2 12s3.5 6 10 6c1.3 0 2.5-.2 3.6-.6"/></svg>`;

function isLocalConversationId(id) {
  return typeof id === 'string' && id.startsWith('local-');
}

function newLocalConversationId() {
  if (typeof crypto !== 'undefined' && crypto.randomUUID) {
    return `local-${crypto.randomUUID()}`;
  }
  return `local-${Date.now()}-${Math.random().toString(36).slice(2, 9)}`;
}

function loadLocalConversations() {
  try {
    const list = JSON.parse(localStorage.getItem(LOCAL_CONV_KEY) || '[]');
    return Array.isArray(list) ? list : [];
  } catch {
    return [];
  }
}

// Persist guest conversations in localStorage (not sessionStorage) so history
// survives tab closes and browser restarts. Cap the list: each entry carries a
// full payload snapshot and localStorage quota is ~5MB.
const LOCAL_CONV_MAX = 20;
function saveLocalConversations(list) {
  const trimmed = [...list]
    .sort((a, b) => new Date(b.updated_at).getTime() - new Date(a.updated_at).getTime());
  for (const cap of [LOCAL_CONV_MAX, 10, 3]) {
    try {
      localStorage.setItem(LOCAL_CONV_KEY, JSON.stringify(trimmed.slice(0, cap)));
      return;
    } catch { /* quota exceeded — retry with fewer entries */ }
  }
}

function newNodeId() {
  if (typeof crypto !== 'undefined' && crypto.randomUUID) {
    return `n-${crypto.randomUUID()}`;
  }
  return `n-${Date.now()}-${Math.random().toString(36).slice(2, 9)}`;
}

function emptyTree() {
  return { nodesById: {}, rootIds: [], activeRootId: null };
}

function resetTree() {
  state.tree = emptyTree();
  state.messages = [];
}

function getNode(id) {
  return id ? state.tree.nodesById[id] || null : null;
}

function createNode({
  role,
  content = '',
  parentId = null,
  serverId = null,
  payload = null,
  feedback = null,
  pending = false,
  id = null,
}) {
  const node = {
    id: id || newNodeId(),
    serverId: serverId || null,
    role,
    content,
    payload,
    feedback,
    parentId,
    childIds: [],
    activeChildId: null,
    pending: Boolean(pending),
    statusSteps: [],
    editing: false,
    citePayload: null,
  };
  state.tree.nodesById[node.id] = node;
  if (parentId) {
    const parent = getNode(parentId);
    if (parent) {
      if (!parent.childIds.includes(node.id)) parent.childIds.push(node.id);
      parent.activeChildId = node.id;
    }
  } else {
    if (!state.tree.rootIds.includes(node.id)) state.tree.rootIds.push(node.id);
    state.tree.activeRootId = node.id;
  }
  return node;
}

function siblingsOf(node) {
  if (!node) return [];
  if (!node.parentId) {
    return state.tree.rootIds.map((id) => getNode(id)).filter(Boolean);
  }
  const parent = getNode(node.parentId);
  if (!parent) return [node];
  return parent.childIds.map((id) => getNode(id)).filter(Boolean);
}

function siblingIndex(node) {
  const sibs = siblingsOf(node);
  return Math.max(0, sibs.findIndex((s) => s.id === node.id));
}

function activeChildOf(node) {
  if (!node) return null;
  if (node.activeChildId && getNode(node.activeChildId)) {
    return getNode(node.activeChildId);
  }
  if (node.childIds.length) {
    return getNode(node.childIds[node.childIds.length - 1]);
  }
  return null;
}

function rebuildActivePath() {
  const path = [];
  let cur = null;
  if (state.tree.activeRootId && getNode(state.tree.activeRootId)) {
    cur = getNode(state.tree.activeRootId);
  } else if (state.tree.rootIds.length) {
    cur = getNode(state.tree.rootIds[state.tree.rootIds.length - 1]);
    state.tree.activeRootId = cur?.id || null;
  }
  const seen = new Set();
  while (cur && !seen.has(cur.id)) {
    seen.add(cur.id);
    path.push(cur);
    cur = activeChildOf(cur);
  }
  state.messages = path;
  const lastAsst = [...path].reverse().find((m) => m.role === 'assistant' && !m.pending);
  if (lastAsst?.payload) state.lastPayload = lastAsst.payload;
  return path;
}

function collectSubtreeIds(rootId) {
  const out = [];
  const walk = (id) => {
    const n = getNode(id);
    if (!n) return;
    for (const cid of n.childIds) walk(cid);
    out.push(id);
  };
  walk(rootId);
  return out;
}

function setActiveSibling(node) {
  if (!node) return;
  if (!node.parentId) {
    state.tree.activeRootId = node.id;
  } else {
    const parent = getNode(node.parentId);
    if (parent) parent.activeChildId = node.id;
  }
}

async function syncActiveBranchToServer(node) {
  if (!state.user || !node?.serverId) return;
  const convId = state.activeConversationId;
  if (!convId || isLocalConversationId(convId)) return;
  try {
    const resp = await api(`/api/conversations/${convId}/active-branch`, {
      method: 'POST',
      body: JSON.stringify({ message_id: node.serverId }),
    });
    if (!resp.ok) throw new Error('active-branch failed');
  } catch {
    await openConversation(convId);
  }
}

async function switchBranch(node, delta) {
  const sibs = siblingsOf(node);
  const idx = siblingIndex(node);
  const next = idx + delta;
  if (next < 0 || next >= sibs.length) return;
  setActiveSibling(sibs[next]);
  rebuildActivePath();
  persistChatState();
  renderChat();
  await syncActiveBranchToServer(sibs[next]);
}

async function deleteBranch(node) {
  if (!node) return;
  const sibs = siblingsOf(node);
  const idx = siblingIndex(node);
  const fallback = idx > 0 ? sibs[idx - 1] : (idx + 1 < sibs.length ? sibs[idx + 1] : null);
  const toDelete = collectSubtreeIds(node.id);
  const deleteSet = new Set(toDelete);

  if (node.serverId && state.user && state.activeConversationId
      && !isLocalConversationId(state.activeConversationId)) {
    try {
      const resp = await api(`/api/messages/${node.serverId}`, { method: 'DELETE' });
      if (!resp.ok) throw new Error('delete failed');
    } catch {
      await openConversation(state.activeConversationId);
      return;
    }
  }

  if (!node.parentId) {
    state.tree.rootIds = state.tree.rootIds.filter((id) => !deleteSet.has(id));
    if (state.tree.activeRootId === node.id || deleteSet.has(state.tree.activeRootId)) {
      state.tree.activeRootId = fallback?.id || state.tree.rootIds[0] || null;
    }
  } else {
    const parent = getNode(node.parentId);
    if (parent) {
      parent.childIds = parent.childIds.filter((id) => !deleteSet.has(id));
      if (parent.activeChildId === node.id || deleteSet.has(parent.activeChildId)) {
        parent.activeChildId = fallback?.id || parent.childIds[parent.childIds.length - 1] || null;
      }
    }
  }
  for (const id of Object.keys(state.tree.nodesById)) {
    const n = state.tree.nodesById[id];
    if (deleteSet.has(n.activeChildId)) n.activeChildId = null;
  }
  for (const id of toDelete) delete state.tree.nodesById[id];

  rebuildActivePath();
  persistChatState();
  renderChat();
  if (state.user) await loadConversations();
  else renderHistory();
}

/**
 * Build tree from server messages (with parent_id) or legacy linear / old variant drafts.
 */
function buildTreeFromMessages(list, activeRootId = null) {
  resetTree();
  const raw = Array.isArray(list) ? list : [];
  if (!raw.length) {
    rebuildActivePath();
    return;
  }

  // Tree format: nodes with parentId / parent_id (server always sends parent_id after migration)
  const looksLikeTree = raw.some((m) => (
    Object.prototype.hasOwnProperty.call(m, 'parent_id')
    || Object.prototype.hasOwnProperty.call(m, 'parentId')
    || (Array.isArray(m.childIds) && m.childIds.length)
  ));
  if (looksLikeTree) {
    const idMap = {}; // server/local id -> local node id
    for (const m of raw) {
      const srcId = m.id || m.serverId || newNodeId();
      const node = {
        id: srcId,
        serverId: m.serverId || m.id || null,
        role: m.role,
        content: m.content || '',
        payload: m.payload || null,
        feedback: m.feedback || null,
        parentId: null, // wired in second pass
        childIds: [],
        activeChildId: null,
        pending: false,
        statusSteps: [],
        editing: false,
        citePayload: null,
        _rawParent: m.parent_id ?? m.parentId ?? null,
        _rawActiveChild: m.active_child_id ?? m.activeChildId ?? null,
      };
      state.tree.nodesById[node.id] = node;
      idMap[srcId] = node.id;
      if (m.serverId && m.serverId !== srcId) idMap[m.serverId] = node.id;
    }
    for (const node of Object.values(state.tree.nodesById)) {
      const pid = node._rawParent;
      if (pid && idMap[pid]) {
        node.parentId = idMap[pid];
        const parent = getNode(node.parentId);
        if (parent && !parent.childIds.includes(node.id)) parent.childIds.push(node.id);
      } else {
        if (!state.tree.rootIds.includes(node.id)) state.tree.rootIds.push(node.id);
      }
      delete node._rawParent;
    }
    // Preserve creation order in childIds / rootIds by original list order
    state.tree.rootIds = raw
      .filter((m) => !(m.parent_id ?? m.parentId))
      .map((m) => idMap[m.id || m.serverId])
      .filter(Boolean);
    for (const node of Object.values(state.tree.nodesById)) {
      const kids = raw
        .filter((m) => (m.parent_id ?? m.parentId) === (node.serverId || node.id)
          || (m.parent_id ?? m.parentId) === node.id)
        .map((m) => idMap[m.id || m.serverId])
        .filter(Boolean);
      if (kids.length) node.childIds = kids;
    }
    for (const node of Object.values(state.tree.nodesById)) {
      const ac = node._rawActiveChild;
      if (ac && idMap[ac]) node.activeChildId = idMap[ac];
      else if (node.childIds.length) node.activeChildId = node.childIds[node.childIds.length - 1];
      delete node._rawActiveChild;
    }
    if (activeRootId && idMap[activeRootId]) state.tree.activeRootId = idMap[activeRootId];
    else if (state.tree.rootIds.length) {
      state.tree.activeRootId = state.tree.rootIds[state.tree.rootIds.length - 1];
    }
    rebuildActivePath();
    return;
  }

  // Legacy flat list (ignore old variants — keep linear active path only)
  let prevId = null;
  for (const m of raw) {
    if (m.pending) continue;
    const node = createNode({
      role: m.role,
      content: m.content || '',
      parentId: prevId,
      serverId: m.id || m.serverId || null,
      payload: m.payload || null,
      feedback: m.feedback || null,
      id: m.id || undefined,
    });
    // createNode already appends; for linear chain fix roots when not first
    if (prevId) {
      state.tree.rootIds = state.tree.rootIds.filter((id) => id !== node.id);
      state.tree.activeRootId = state.tree.rootIds[0] || state.tree.activeRootId;
      const parent = getNode(prevId);
      if (parent) parent.activeChildId = node.id;
    }
    prevId = node.id;
  }
  if (state.tree.rootIds.length) {
    state.tree.activeRootId = state.tree.rootIds[0];
  }
  rebuildActivePath();
}

function snapshotTreeForStore() {
  const nodes = Object.values(state.tree.nodesById).filter((n) => !n.pending);
  return {
    activeRootId: state.tree.activeRootId,
    messages: nodes.map((n) => ({
      id: n.id,
      serverId: n.serverId,
      role: n.role,
      content: n.content,
      payload: n.payload || null,
      feedback: n.feedback || null,
      parentId: n.parentId,
      activeChildId: n.activeChildId,
      childIds: n.childIds.slice(),
    })),
  };
}

function conversationTitleFromMessages(messages) {
  const firstUser = (messages || []).find((m) => m.role === 'user' && m.content);
  const raw = String(firstUser?.content || '新对话').trim().replace(/\s+/g, ' ');
  return (raw.slice(0, 40) || '新对话');
}

function conversationTitleFromTree() {
  const root = getNode(state.tree.activeRootId) || getNode(state.tree.rootIds[0]);
  const raw = String(root?.content || '新对话').trim().replace(/\s+/g, ' ');
  return (raw.slice(0, 40) || '新对话');
}

function localConversationsAsSummaries(list) {
  return (list || []).map((c) => ({
    id: c.id,
    title: c.title || '新对话',
    updated_at: c.updated_at,
    created_at: c.updated_at,
    message_count: c.tree?.messages?.length
      ?? (c.messages || []).length,
  }));
}

function syncLocalConversationsToState() {
  const list = loadLocalConversations();
  list.sort((a, b) => new Date(b.updated_at).getTime() - new Date(a.updated_at).getTime());
  state.conversations = localConversationsAsSummaries(list);
}

function upsertLocalConversationFromState() {
  if (state.user) return;
  const snap = snapshotTreeForStore();
  if (!snap.messages.length) return;

  let id = state.activeConversationId;
  if (!isLocalConversationId(id)) {
    id = newLocalConversationId();
    state.activeConversationId = id;
  }

  const list = loadLocalConversations();
  const prev = list.find((c) => c.id === id);
  const autoTitle = conversationTitleFromTree();
  const prevAuto = prev?.tree
    ? (String(prev.tree.messages?.find((m) => m.role === 'user')?.content || '新对话').trim().slice(0, 40) || '新对话')
    : conversationTitleFromMessages(prev?.messages || []);
  const keepRename = Boolean(prev?.title && prev.title !== '新对话' && prev.title !== prevAuto);
  const entry = {
    id,
    title: keepRename ? prev.title : autoTitle,
    updated_at: new Date().toISOString(),
    tree: snap,
    // Keep flat messages for older readers (active path only)
    messages: state.messages.filter((m) => !m.pending).map((m) => ({
      id: m.id,
      serverId: m.serverId,
      role: m.role,
      content: m.content,
      payload: m.payload || null,
      feedback: m.feedback || null,
      parentId: m.parentId,
      activeChildId: m.activeChildId,
    })),
    lastPayload: state.lastPayload,
  };
  const idx = list.findIndex((c) => c.id === id);
  if (idx >= 0) list[idx] = entry;
  else list.unshift(entry);

  list.sort((a, b) => new Date(b.updated_at).getTime() - new Date(a.updated_at).getTime());
  saveLocalConversations(list);
  state.conversations = localConversationsAsSummaries(list);
}

function openLocalConversation(id) {
  const list = loadLocalConversations();
  const conv = list.find((c) => c.id === id);
  if (!conv) return;
  closeEvidence();
  state.activeConversationId = conv.id;
  if (conv.tree?.messages?.length) {
    buildTreeFromMessages(conv.tree.messages, conv.tree.activeRootId);
  } else {
    buildTreeFromMessages(conv.messages || [], null);
  }
  state.lastPayload = conv.lastPayload || null;
  persistChatState();
  renderHistory();
  renderChat();
}

function renameLocalConversation(id, title) {
  const trimmed = String(title || '').trim().slice(0, 200);
  if (!trimmed) return;
  const list = loadLocalConversations();
  const conv = list.find((c) => c.id === id);
  if (!conv) return;
  conv.title = trimmed;
  conv.updated_at = new Date().toISOString();
  saveLocalConversations(list);
  syncLocalConversationsToState();
  renderHistory();
}

function deleteLocalConversation(id) {
  const list = loadLocalConversations().filter((c) => c.id !== id);
  saveLocalConversations(list);
  syncLocalConversationsToState();
  if (state.activeConversationId === id) newChat({ skipSave: true });
  else renderHistory();
}

function detachLocalActiveConversation() {
  if (isLocalConversationId(state.activeConversationId)) {
    state.activeConversationId = null;
  }
}

function persistChatState() {
  try {
    if (!state.user) upsertLocalConversationFromState();
    if (state.activeConversationId && !isLocalConversationId(state.activeConversationId)) {
      localStorage.setItem(ACTIVE_CONV_KEY, state.activeConversationId);
    } else {
      localStorage.removeItem(ACTIVE_CONV_KEY);
    }
    const snap = snapshotTreeForStore();
    const draft = {
      conversationId: state.activeConversationId,
      tree: snap,
      messages: snap.messages,
      lastPayload: state.lastPayload,
    };
    sessionStorage.setItem(DRAFT_KEY, JSON.stringify(draft));
  } catch { /* ignore */ }
}

function loadDraft() {
  try {
    return JSON.parse(sessionStorage.getItem(DRAFT_KEY) || 'null');
  } catch {
    return null;
  }
}

async function restoreChatAfterLoad() {
  const savedId = localStorage.getItem(ACTIVE_CONV_KEY);
  if (state.user && savedId && !isLocalConversationId(savedId)) {
    const exists = state.conversations.some((c) => c.id === savedId);
    if (exists) {
      await openConversation(savedId);
      return;
    }
    localStorage.removeItem(ACTIVE_CONV_KEY);
  }
  const draft = loadDraft();
  const draftMsgs = draft?.tree?.messages || draft?.messages;
  if (!draftMsgs?.length) {
    if (!state.user) {
      syncLocalConversationsToState();
      renderHistory();
    }
    return;
  }
  if (draft.conversationId && state.user && !isLocalConversationId(draft.conversationId)) {
    const exists = state.conversations.some((c) => c.id === draft.conversationId);
    if (exists) {
      await openConversation(draft.conversationId);
      return;
    }
  }
  state.activeConversationId = draft.conversationId || null;
  if (state.user) detachLocalActiveConversation();
  buildTreeFromMessages(draftMsgs, draft.tree?.activeRootId || draft.activeRootId || null);
  state.lastPayload = draft.lastPayload || null;
  if (!state.user) upsertLocalConversationFromState();
  renderHistory();
  renderChat();
}

function api(path, options = {}) {
  return fetch(`${API_BASE}${path}`, {
    credentials: 'include',
    headers: { 'Content-Type': 'application/json', ...(options.headers || {}) },
    ...options,
  });
}

function escapeHtml(text) {
  return String(text ?? '').replace(/[&<>"']/g, (s) => ({
    '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;',
  }[s]));
}

function resolveImageUrl(url) {
  if (!url) return '';
  if (/^https?:\/\//i.test(url)) return url;
  return `${API_BASE}${url.startsWith('/') ? url : `/${url}`}`;
}

function normalizeMarkdownRanges(md) {
  // CSCO / clinical Chinese uses ASCII "~" for numeric ranges (IPI 2~5, 40~50mg,
  // d1~5). GFM strikethrough is "~~…~~"; a pair of single "~" in one paragraph
  // can still be mis-parsed as <del> by some marked builds. Normalize ranges to
  // the fullwidth tilde so they never become strikethrough.
  return String(md || '').replace(
    /([0-9A-Za-z])\s*~\s*([0-9A-Za-z])/g,
    '$1～$2',
  );
}

function renderMarkdown(md) {
  const raw = normalizeMarkdownRanges(md);
  let html;
  try {
    html = window.marked?.parse ? window.marked.parse(raw, { breaks: true }) : raw;
  } catch {
    html = escapeHtml(raw).replace(/\n/g, '<br>');
  }
  return window.DOMPurify ? window.DOMPurify.sanitize(html) : html;
}

const mobileMQ = window.matchMedia('(max-width:900px)');

function isMobileLayout() {
  return mobileMQ.matches;
}

function setSidebarCollapsed(collapsed, { persist = true } = {}) {
  state.sidebarCollapsed = collapsed;
  els.appRoot.classList.toggle('collapsed', collapsed);
  els.expandSidebarBtn.hidden = !collapsed;
  if (els.sidebarBackdrop) {
    els.sidebarBackdrop.hidden = collapsed || !isMobileLayout();
  }
  if (persist) {
    localStorage.setItem('gf_sidebar_collapsed', collapsed ? '1' : '0');
  }
  if (!collapsed) requestAnimationFrame(updateHistoryScrollFade);
}

function closeSidebarOnMobile() {
  if (isMobileLayout() && !state.sidebarCollapsed) {
    setSidebarCollapsed(true, { persist: false });
  }
}

function showAuthError(msg) {
  els.authError.hidden = !msg;
  els.authError.textContent = typeof msg === 'string' ? msg : (msg?.detail || '请求失败');
}

function setAuthHint(msg) {
  if (!els.authHint) return;
  els.authHint.hidden = !msg;
  els.authHint.textContent = msg || '';
}

function openAuthModal(mode = 'login') {
  state.authMode = mode;
  const isReset = mode === 'reset';
  const isLogin = mode === 'login';
  els.authTitle.textContent = isReset ? '重置密码' : (isLogin ? '登录' : '注册');
  els.authSubmitBtn.textContent = isReset ? '更新密码' : (isLogin ? '登录' : '注册');
  els.authToggleModeBtn.textContent = isLogin ? '没有账号？注册' : '已有账号？登录';
  els.authToggleModeBtn.hidden = isReset;
  if (els.authForgotBtn) els.authForgotBtn.hidden = isReset;
  if (els.authPasswordLabel) els.authPasswordLabel.hidden = isReset;
  if (els.authNewPasswordLabel) els.authNewPasswordLabel.hidden = !isReset;
  els.authPassword.required = !isReset;
  if (els.authNewPassword) els.authNewPassword.required = isReset;
  setAuthHint(isReset
    ? '输入注册邮箱与新密码。当前为本地重置（未接入邮件验证）；生产环境请关闭 AUTH_ALLOW_PASSWORD_RESET。'
    : '');
  showAuthError('');
  els.authModal.hidden = false;
  els.authEmail.focus();
}

function closeAuthModal() {
  els.authModal.hidden = true;
}

function formatApiDetail(data) {
  if (!data) return '请求失败';
  if (typeof data.detail === 'string') return data.detail;
  if (Array.isArray(data.detail)) {
    return data.detail.map((d) => d.msg || JSON.stringify(d)).join('；') || '请求失败';
  }
  return data.message || '请求失败';
}

async function refreshMe() {
  try {
    const resp = await api('/api/auth/me');
    if (!resp.ok) {
      state.user = null;
    } else {
      const data = await resp.json();
      // FastAPI may return JSON null when unauthenticated
      state.user = data && data.email ? data : null;
    }
  } catch {
    state.user = null;
  }
  renderUserArea();
  if (state.user) {
    detachLocalActiveConversation();
    await loadConversations();
  } else {
    syncLocalConversationsToState();
    renderHistory();
  }
  await restoreChatAfterLoad();
}

function renderUserArea() {
  if (state.user) {
    els.userArea.innerHTML = `
      <div class="user-chip" id="userMenuBtn">
        <span class="email">${escapeHtml(state.user.email)}</span>
        <span class="sub">点击退出登录</span>
      </div>`;
    document.getElementById('userMenuBtn')?.addEventListener('click', async () => {
      if (!confirm('确定要退出登录吗？')) return;
      await api('/api/auth/logout', { method: 'POST', body: '{}' });
      state.user = null;
      state.activeConversationId = null;
      state.messages = [];
      state.lastPayload = null;
      localStorage.removeItem(ACTIVE_CONV_KEY);
      sessionStorage.removeItem(DRAFT_KEY);
      syncLocalConversationsToState();
      renderUserArea();
      renderHistory();
      renderChat();
      openAuthModal('login');
    });
  } else {
    els.userArea.innerHTML = `<button class="user-chip" id="loginOpenBtn">登录 / 注册</button>`;
    document.getElementById('loginOpenBtn')?.addEventListener('click', () => openAuthModal('login'));
  }
}

function groupConversations(list) {
  const now = Date.now();
  const day = 86400000;
  const groups = [
    { key: '今天', items: [] },
    { key: '7 天内', items: [] },
    { key: '30 天内', items: [] },
    { key: '更早', items: [] },
  ];
  for (const c of list) {
    const t = new Date(c.updated_at).getTime();
    const age = now - t;
    if (age < day) groups[0].items.push(c);
    else if (age < 7 * day) groups[1].items.push(c);
    else if (age < 30 * day) groups[2].items.push(c);
    else groups[3].items.push(c);
  }
  return groups.filter((g) => g.items.length);
}

async function loadConversations() {
  if (!state.user) return;
  try {
    const resp = await api('/api/conversations');
    if (resp.status === 401) {
      state.user = null;
      renderUserArea();
      syncLocalConversationsToState();
      renderHistory();
      return;
    }
    if (!resp.ok) {
      els.historyList.innerHTML = `<div class="muted small" style="padding:10px">历史加载失败（${resp.status}）</div>`;
      return;
    }
    state.conversations = await resp.json();
    renderHistory();
  } catch {
    els.historyList.innerHTML = `<div class="muted small" style="padding:10px">历史加载失败，请检查后端是否运行</div>`;
  }
}

function updateHistoryScrollFade() {
  const wrap = els.historyList?.closest('.history-wrap');
  const list = els.historyList;
  if (!wrap || !list) return;
  const canScroll = list.scrollHeight > list.clientHeight + 2;
  const atBottom = list.scrollTop + list.clientHeight >= list.scrollHeight - 4;
  wrap.classList.toggle('can-scroll-more', canScroll && !atBottom);
}

function bindHistoryScrollFade() {
  const list = els.historyList;
  if (!list || list.dataset.scrollFadeBound) return;
  list.dataset.scrollFadeBound = '1';
  list.addEventListener('scroll', updateHistoryScrollFade, { passive: true });
  window.addEventListener('resize', updateHistoryScrollFade);
}

function renderHistory() {
  if (!state.conversations.length) {
    els.historyList.innerHTML = `<div class="muted small" style="padding:10px">暂无历史对话</div>`;
    updateHistoryScrollFade();
    return;
  }
  const groups = groupConversations(state.conversations);
  els.historyList.innerHTML = groups.map((g) => `
    <div class="history-group">${escapeHtml(g.key)}</div>
    ${g.items.map((c) => `
      <div class="history-item ${c.id === state.activeConversationId ? 'active' : ''}" data-id="${escapeHtml(c.id)}">
        <div class="title">${escapeHtml(c.title || '新对话')}</div>
        <button class="more" data-more="${escapeHtml(c.id)}" title="更多">⋯</button>
      </div>`).join('')}
  `).join('');

  els.historyList.querySelectorAll('.history-item').forEach((el) => {
    el.addEventListener('click', (e) => {
      if (e.target.closest('[data-more]')) return;
      openConversation(el.dataset.id);
      closeSidebarOnMobile();
    });
  });
  els.historyList.querySelectorAll('[data-more]').forEach((btn) => {
    btn.addEventListener('click', (e) => {
      e.stopPropagation();
      openHistoryMenu(btn.dataset.more, e.clientX, e.clientY);
    });
  });
  bindHistoryScrollFade();
  requestAnimationFrame(updateHistoryScrollFade);
}

function openHistoryMenu(id, x, y) {
  document.getElementById('ctxMenu')?.remove();
  const menu = document.createElement('div');
  menu.className = 'context-menu';
  menu.id = 'ctxMenu';
  menu.style.left = `${x}px`;
  menu.style.top = `${y}px`;
  menu.innerHTML = `
    <button data-act="rename">重命名</button>
    <button data-act="delete">删除</button>`;
  document.body.appendChild(menu);
  const close = () => { menu.remove(); document.removeEventListener('click', close); };
  setTimeout(() => document.addEventListener('click', close), 0);
  menu.querySelector('[data-act="rename"]').onclick = async () => {
    const title = prompt('新标题');
    if (!title?.trim()) return;
    if (isLocalConversationId(id)) {
      renameLocalConversation(id, title);
      return;
    }
    await api(`/api/conversations/${id}`, { method: 'PATCH', body: JSON.stringify({ title: title.trim() }) });
    await loadConversations();
  };
  menu.querySelector('[data-act="delete"]').onclick = async () => {
    if (!confirm('确认删除该对话？')) return;
    if (isLocalConversationId(id)) {
      deleteLocalConversation(id);
      return;
    }
    await api(`/api/conversations/${id}`, { method: 'DELETE' });
    if (state.activeConversationId === id) newChat({ skipSave: true });
    await loadConversations();
  };
}

async function openConversation(id) {
  if (isLocalConversationId(id)) {
    openLocalConversation(id);
    return;
  }
  closeEvidence();
  const resp = await api(`/api/conversations/${id}`);
  if (!resp.ok) return;
  const data = await resp.json();
  state.activeConversationId = data.id;
  buildTreeFromMessages(data.messages || [], data.active_root_id || null);
  const lastAssistant = [...state.messages].reverse().find((m) => m.role === 'assistant');
  state.lastPayload = lastAssistant?.payload || null;
  persistChatState();
  renderHistory();
  renderChat();
}

function newChat({ skipSave = false } = {}) {
  if (!skipSave && !state.user) {
    upsertLocalConversationFromState();
  }
  closeEvidence();
  state.activeConversationId = null;
  resetTree();
  state.lastPayload = null;
  if (state.abortController) state.abortController.abort();
  localStorage.removeItem(ACTIVE_CONV_KEY);
  sessionStorage.removeItem(DRAFT_KEY);
  if (!state.user) syncLocalConversationsToState();
  renderHistory();
  renderChat();
  closeSidebarOnMobile();
  els.followUpInput.focus();
}

function updateShareChatBtn() {
  if (!els.shareChatBtn) return;
  const hasAssistant = state.messages.some((m) => m.role === 'assistant' && !m.pending);
  els.shareChatBtn.hidden = !hasAssistant;
}

function updateHeaderTitle() {
  if (!els.headerTitle) return;
  const conv = state.conversations.find((c) => c.id === state.activeConversationId);
  const title = (conv?.title || '').trim();
  els.headerTitle.textContent = title && title !== '新对话' ? title : '';
  els.headerTitle.title = els.headerTitle.textContent;
}

function renderChat() {
  updateHeaderTitle();
  if (!state.messages.length) {
    closeEvidence();
    els.chatLog.innerHTML = `
      <div class="empty-state">
        <h2>面向 DLBCL 的 NCCN 指南问答</h2>
        <p>答案受证据约束，支持流程图、参考文献悬浮与 Trace 调试。</p>
        <div class="template-row">
          ${SUGGESTIONS.map((q) => `<button class="template-pill" data-q="${escapeHtml(q)}">${escapeHtml(q)}</button>`).join('')}
        </div>
      </div>`;
    els.chatLog.querySelectorAll('[data-q]').forEach((btn) => {
      btn.addEventListener('click', () => askQuestion(btn.dataset.q));
    });
    updateShareChatBtn();
    return;
  }
  els.chatLog.innerHTML = state.messages.map((m, idx) => renderMessage(m, idx)).join('');
  bindMessageActions();
  bindCitations();
  bindFigures();
  bindTables();
  bindMolecularCards();
  updateShareChatBtn();
  if (state.evidenceMsgId) {
    const stillThere = findMessageByEvidenceId(state.evidenceMsgId);
    if (stillThere?.payload) openEvidence(state.evidenceMsgId);
    else closeEvidence();
  }
  const editingInput = els.chatLog.querySelector('.user-edit-input');
  if (editingInput) {
    editingInput.focus();
    editingInput.setSelectionRange(editingInput.value.length, editingInput.value.length);
    editingInput.closest('.message')?.scrollIntoView({ behavior: 'smooth', block: 'nearest' });
  } else {
    els.chatLog.scrollTop = els.chatLog.scrollHeight;
  }
}

function renderVersionNav(current, total, prevAct, nextAct) {
  if (total <= 1) return '';
  return `
    <span class="msg-version">
      <button type="button" data-act="${prevAct}" ${current <= 0 ? 'disabled' : ''} title="上一版本" aria-label="上一版本">‹</button>
      <span class="msg-version-label">${current + 1} / ${total}</span>
      <button type="button" data-act="${nextAct}" ${current >= total - 1 ? 'disabled' : ''} title="下一版本" aria-label="下一版本">›</button>
    </span>`;
}

function renderBranchControls(message) {
  const sibs = siblingsOf(message);
  const total = sibs.length;
  const current = siblingIndex(message);
  const vNav = renderVersionNav(current, total, 'prev-branch', 'next-branch');
  // Always show delete on both sides (remove this node + its subtree).
  const delBtn = `<button type="button" data-act="del-branch" class="btn-del-branch" title="删除此分支" aria-label="删除此分支"${state.isSubmitting ? ' disabled' : ''}>${ICON.trash}</button>`;
  return { vNav, delBtn, total };
}

function renderMessage(message, idx) {
  if (message.role === 'user') {
    if (message.editing) {
      return `
        <div class="msg-row user editing" data-msg-idx="${idx}" data-node-id="${escapeHtml(message.id || '')}">
          <div class="message user editing">
            <div class="user-edit-box">
              <textarea class="user-edit-input" rows="3" aria-label="编辑问题">${escapeHtml(message.content)}</textarea>
              <div class="user-edit-actions">
                <button type="button" class="btn ghost" data-act="edit-cancel">取消</button>
                <button type="button" class="btn primary" data-act="edit-send">发送</button>
              </div>
            </div>
          </div>
        </div>`;
    }
    const { vNav, delBtn } = renderBranchControls(message);
    return `
      <div class="msg-row user" data-msg-idx="${idx}" data-node-id="${escapeHtml(message.id || '')}">
        <div class="message user">
          <div class="tag">用户提问</div>
          <div class="user-content">${escapeHtml(message.content)}</div>
        </div>
        <div class="msg-actions msg-actions-user">
          ${vNav}
          <span class="msg-actions-icons">
            ${delBtn}
            <button type="button" data-act="copy-user" title="复制" aria-label="复制">${ICON.copy}</button>
            <button type="button" data-act="edit" title="编辑" aria-label="编辑"${state.isSubmitting ? ' disabled' : ''}>${ICON.edit}</button>
          </span>
        </div>
      </div>`;
  }
  if (message.pending) {
    const steps = Array.isArray(message.statusSteps) ? message.statusSteps : [];
    const stepsHtml = steps.length
      ? `<ul class="status-steps">${steps.map((s, i) => {
          const done = i < steps.length - 1;
          return `<li class="${done ? 'done' : 'active'}"><span class="dot"></span><span>${escapeHtml(s.label || s.stage || '')}</span></li>`;
        }).join('')}</ul>`
      : '';
    const current = steps.length ? steps[steps.length - 1].label : '正在检索与生成回答…';
    return `
      <div class="msg-row assistant" data-msg-idx="${idx}" data-node-id="${escapeHtml(message.id || '')}">
        <div class="message assistant">
          <div class="tag">AI 回答</div>
          <div class="answer">
            <div class="typing-indicator">
              <span class="spinner" aria-hidden="true"></span>
              <span class="status-current">${escapeHtml(current)}</span>
            </div>
            ${stepsHtml}
          </div>
        </div>
      </div>`;
  }
  const payload = message.payload || state.lastPayload || {};
  const body = renderAnswerBody(payload, message.content);
  const feedback = message.feedback || '';
  const tag = answerKindLabel(payload.answer_kind);
  const src = (payload.data_source || message.dataSource || '').toLowerCase();
  const srcChip = src
    ? `<span class="source-chip ${src === 'nccn' ? '' : src}">${escapeHtml(DATA_SOURCE_LABELS[src] || src)}</span>`
    : '';
  const { vNav, delBtn } = renderBranchControls(message);
  const msgId = message.serverId || message.id || '';
  const evidenceBar = renderEvidenceBar(payload, msgId);
  return `
    <div class="msg-row assistant" data-msg-idx="${idx}" data-node-id="${escapeHtml(message.id || '')}" data-msg-id="${escapeHtml(msgId)}">
      <div class="answer-layout">
        <div class="message assistant">
          <div class="tag">${escapeHtml(tag)}${srcChip}</div>
          <div class="answer">${body}</div>
        </div>
      </div>
      ${evidenceBar}
      <div class="msg-actions">
        ${vNav}
        <span class="msg-actions-icons">
          ${delBtn}
          <button type="button" data-act="copy" title="复制" aria-label="复制">${ICON.copy}</button>
          <button type="button" data-act="regen" title="重说" aria-label="重说"${state.isSubmitting ? ' disabled' : ''}>${ICON.regen}</button>
          <button type="button" data-act="up" class="${feedback === 'up' ? 'active' : ''}" title="点赞" aria-label="点赞">${ICON.up}</button>
          <button type="button" data-act="down" class="${feedback === 'down' ? 'active' : ''}" title="点踩" aria-label="点踩">${ICON.down}</button>
          <button type="button" data-act="share" title="分享此回答" aria-label="分享此回答">${ICON.share}</button>
          <button type="button" data-act="open-feedback" class="composer-chip msg-feedback-chip" data-tip="填写结构化医生反馈" aria-label="提交意见">
            ${ICON.feedback}<span class="chip-label">提交意见</span>
          </button>
        </span>
      </div>
    </div>`;
}

function isTableSource(s) {
  return !!s && (s.is_table === true || s.content_type === 'table') && !!(s.table_markdown || s.text);
}

// Map each cited table source to the paragraph that first references it, so the
// full table renders inline (not hidden inside an evidence card). Returns the
// per-paragraph table indices plus any cited tables left unanchored.
function planCitedTables(paragraphs, payload) {
  const sources = payload.sources || [];
  const byParagraph = paragraphs.map(() => []);
  const placed = new Set();
  paragraphs.forEach((p, idx) => {
    const re = /\[S(\d+)\]/gi;
    let m;
    while ((m = re.exec(String(p))) !== null) {
      const si = Number(m[1]) - 1;
      if (placed.has(si)) continue;
      if (isTableSource(sources[si])) {
        placed.add(si);
        byParagraph[idx].push(si);
      }
    }
  });
  // Table evidence that exists but was never cited → still show it to the reader.
  const leftovers = [];
  sources.forEach((s, si) => {
    if (isTableSource(s) && !placed.has(si)) leftovers.push(si);
  });
  return { byParagraph, leftovers };
}

function renderAnswerBody(payload, fallbackText) {
  const paragraphs = (payload.answer_paragraphs && payload.answer_paragraphs.length)
    ? payload.answer_paragraphs
    : [payload.answer_markdown || fallbackText || ''];
  const figures = payload.figures || [];
  const anchored = new Map();
  const unanchored = [];
  for (const fig of figures) {
    if (fig.anchor_paragraph != null) {
      const list = anchored.get(fig.anchor_paragraph) || [];
      list.push(fig);
      anchored.set(fig.anchor_paragraph, list);
    } else unanchored.push(fig);
  }
  const sources = payload.sources || [];
  const tablePlan = planCitedTables(paragraphs, payload);
  let html = paragraphs.map((p, idx) => {
    const figs = (anchored.get(idx) || []).map((f, i) => renderFigureCard(f, `${idx}-${i}`)).join('');
    const tbls = tablePlan.byParagraph[idx]
      .map((si) => renderTableCard(sources[si], si))
      .join('');
    return `<div class="answer-block">${decorateCitations(renderMarkdown(p), payload)}${tbls}${figs}</div>`;
  }).join('');
  if (tablePlan.leftovers.length) {
    html += `<div class="answer-block table-extra">${tablePlan.leftovers.map((si) => renderTableCard(sources[si], si)).join('')}</div>`;
  }
  if (unanchored.length) {
    html += `<div class="answer-block"><h3>相关流程图</h3>${unanchored.map((f, i) => renderFigureCard(f, `u-${i}`)).join('')}</div>`;
  }
  const molCard = renderMolecularCard(payload);
  if (molCard) html += molCard;
  const molHint = renderMolecularHint(payload);
  if (molHint) html += molHint;
  html += `<p class="ai-disclaimer">本回答由 AI 生成，内容仅供参考，请仔细甄别</p>`;
  return html;
}

function renderMolecularHint(payload) {
  const hint = payload && payload.molecular_hint;
  if (!hint || payload.molecular_evidence) return '';
  const variantsText = hint.variants_text || (hint.genes || []).join(' ');
  const href = molecularEvidenceHrefWith(variantsText, 'DLBCL');
  return `
    <div class="mol-hint">
      <span>${escapeHtml(hint.message || '')}</span>
      <button type="button" class="btn ghost" data-mol-open="${escapeHtml(href)}">打开分子证据页</button>
    </div>`;
}

function molecularEvidenceHrefWith(variantsText, disease) {
  const dir = molecularEvidenceHref().replace(/molecular-evidence\.html$/, '');
  const params = new URLSearchParams();
  if (variantsText) params.set('variants', variantsText);
  if (disease) params.set('disease', disease || 'DLBCL');
  params.set('autorun', '1');
  return `${dir}molecular-evidence.html?${params.toString()}`;
}

function renderMolecularCard(payload) {
  const mol = payload && payload.molecular_evidence;
  if (!mol) return '';
  const variants = Array.isArray(mol.variants) ? mol.variants : [];
  const evidence = Array.isArray(mol.evidence) ? mol.evidence : [];
  if (!variants.length && !evidence.length) return '';
  const variantRows = variants.map((v) => {
    const hgvs = v.protein_hgvs || v.cdna_hgvs || v.genomic_hgvs || v.unresolved_position || '未明确位点';
    return `
      <tr>
        <td class="mol-gene">${escapeHtml(v.gene || '—')}</td>
        <td>${escapeHtml(String(hgvs))}</td>
        <td class="mol-mapping">${escapeHtml(v.mapping_status || '')}</td>
        <td>${escapeHtml((v.disease_match || v.disease || '') + '')}</td>
      </tr>`;
  }).join('');
  const evidenceRows = evidence.map((e, i) => {
    const title = e.source_title || e.title || e.provider || '证据卡';
    const meta = [e.evidence_level, e.disease].filter(Boolean).join(' · ');
    const claim = e.claim || e.summary || '';
    return `
      <li class="mol-evidence-item" data-mol-index="${i}">
        <span class="mol-cite">M${variants.length + i + 1}</span>
        <div>
          <div class="mol-evidence-title">${escapeHtml(String(title))}</div>
          ${meta ? `<div class="mol-evidence-meta">${escapeHtml(meta)}</div>` : ''}
          ${claim ? `<div class="mol-evidence-claim">${escapeHtml(String(claim))}</div>` : ''}
        </div>
      </li>`;
  }).join('');
  const warnings = Array.isArray(mol.global_warnings) ? mol.global_warnings.filter(Boolean) : [];
  const variantsText = (mol.query && mol.query.variants_text) || variants
    .map((v) => `${v.gene || ''} ${v.protein_hgvs || v.cdna_hgvs || ''}`.trim())
    .filter(Boolean)
    .join(', ');
  const href = molecularEvidenceHrefWith(variantsText, (mol.query && mol.query.disease) || 'DLBCL');
  return `
    <div class="mol-card" id="mol-card-${escapeHtml(String((payload.run_id || 'x')))}">
      <div class="mol-head">
        <span class="mol-title">分子证据 · CIViC / ClinVar / gnomAD / MyVariant / VEP</span>
        <span class="mol-badge live">实时检索</span>
      </div>
      ${variantRows ? `
      <table class="mol-variants">
        <thead><tr><th>基因</th><th>HGVS</th><th>映射</th><th>疾病</th></tr></thead>
        <tbody>${variantRows}</tbody>
      </table>` : ''}
      ${evidenceRows ? `<ul class="mol-evidence">${evidenceRows}</ul>` : ''}
      ${warnings.length ? `<div class="mol-warn">${escapeHtml(warnings.join('；'))}</div>` : ''}
      <div class="mol-foot">
        <button type="button" class="btn ghost" data-mol-open="${escapeHtml(href)}">在分子证据页查看完整报告</button>
        <span class="mol-note">分子证据仅作补充线索，不替代指南推荐</span>
      </div>
    </div>`;
}

function renderTableCard(s, key) {
  if (!s) return '';
  const md = String(s.table_markdown || s.text || '').trim();
  if (!md) return '';
  let caption = s.display_title || s.citation_label || '指南表格';
  let bodyMd = md;
  const capMatch = md.match(/^\*\*(.+?)\*\*\s*\n+/);
  if (capMatch) {
    caption = capMatch[1].trim();
    bodyMd = md.slice(capMatch[0].length).trim();
  }
  const tableHtml = renderMarkdown(bodyMd);
  const foot = [s.citation_label, s.source_label].filter(Boolean).join(' · ');
  const copyPayload = encodeURIComponent(bodyMd);
  return `
    <figure class="table-card" data-table-key="${escapeHtml(String(key))}">
      <figcaption class="table-card-head">
        <span class="table-card-title">${escapeHtml(caption)}</span>
        <button type="button" class="table-copy" data-copy-md="${copyPayload}" title="复制表格" aria-label="复制表格">${ICON.copy}<span class="table-copy-label">复制</span></button>
      </figcaption>
      <div class="table-card-body">${tableHtml}</div>
      ${foot ? `<figcaption class="table-card-foot">${escapeHtml(foot)}</figcaption>` : ''}
    </figure>`;
}

function renderFigureCard(fig, key) {
  const compact = resolveImageUrl(fig.image_url || fig.full_image_url);
  const full = resolveImageUrl(fig.full_image_url || fig.image_url);
  if (!compact) return '';
  const label = fig.page_code || `pdf_page=${fig.pdf_page}`;
  return `
    <figure class="figure-card" data-fig-key="${escapeHtml(key)}">
      <div class="fig-head">
        <span>${escapeHtml(label)}</span>
        <button type="button" class="btn ghost" data-fig-open="${escapeHtml(full || compact)}" data-fig-label="${escapeHtml(label)}">原图</button>
      </div>
      <img src="${escapeHtml(compact)}" alt="${escapeHtml(label)}" data-fig-open="${escapeHtml(full || compact)}" />
      ${fig.caption ? `<div class="fig-cap">${escapeHtml(fig.caption)}</div>` : ''}
    </figure>`;
}

function decorateCitations(html, payload) {
  const sources = payload.sources || [];
  const refs = payload.attached_references || [];
  const lit = payload.literature || [];
  const { citeMap } = collectEvidenceGroups(payload);
  const citeBtn = (type, index, ref, tip, fallbackNo) => {
    const key = type === 'R' ? `R-${ref}` : `${type}-${index}`;
    const n = citeMap[key] || fallbackNo;
    const indexAttr = index != null ? ` data-index="${index}"` : '';
    const refAttr = ref != null && ref !== '' ? ` data-ref="${escapeHtml(String(ref))}"` : '';
    return `<button class="cite" data-cite="${type}"${indexAttr}${refAttr} aria-label="${tip}">${n}</button>`;
  };
  return html
    .replace(/\[M(\d+)\]/gi, (_, n) => {
      const mol = payload.molecular_evidence || {};
      const variants = Array.isArray(mol.variants) ? mol.variants : [];
      const evidence = Array.isArray(mol.evidence) ? mol.evidence : [];
      const idx = Number(n) - 1;
      const hit = idx < variants.length
        ? variants[idx]
        : evidence[idx - variants.length] || {};
      const tip = escapeHtml(
        (hit.gene ? `${hit.gene} ${hit.protein_hgvs || hit.cdna_hgvs || ''}` : '')
        || hit.source_title || hit.title || `分子证据${n}`
      );
      return citeBtn('M', idx, null, tip, n);
    })
    .replace(/\[S(\d+)\]/gi, (_, n) => {
      const idx = Number(n) - 1;
      const s = sources[idx] || {};
      const tip = escapeHtml(s.display_title || s.citation_label || s.printed_page_code || `S${n}`);
      return citeBtn('S', idx, null, tip, n);
    })
    .replace(/\[L(\d+)\]/gi, (_, n) => {
      const idx = Number(n) - 1;
      const hit = lit[idx] || lit.find((x) => Number(x.rank) === Number(n)) || {};
      const tip = escapeHtml(hit.display_title || hit.title || `文献${n}`);
      return citeBtn('L', idx, null, tip, n);
    })
    .replace(/\[G(\d+)\]/gi, (_, n) => {
      const idx = Number(n) - 1;
      return citeBtn('G', idx, null, `G${n}`, n);
    })
    .replace(/(?<!\w)G(\d+)(?!\w)/g, (_, n) => citeBtn('G', Number(n) - 1, null, `G${n}`, n))
    .replace(/\[(\d{1,3})\]/g, (m, n) => {
      const hit = refs.find((r) => String(r.ref_number) === String(n));
      if (!hit) return m;
      const tip = escapeHtml(hit.display_title || hit.author_year || hit.citation_label || n);
      return citeBtn('R', null, n, tip, n);
    });
}

function answerKindLabel(kind) {
  if (kind === 'chitchat') return 'AI 回答 · 闲聊';
  if (kind === 'general_medical') return 'AI 回答 · 非指南内容';
  return 'AI 回答 · 证据约束';
}

const EVIDENCE_TIER_TIPS = {
  E1: '改变实践：III期RCT / 高质量系统综述Meta / 已被指南引用',
  E2: '注册性证据：单臂II期或关键Ib/II期（如CAR-T、双抗获批依据）',
  E3: '前瞻性探索：非注册II期或前瞻队列',
  E4: '真实世界：回顾性队列 / RWE',
  E5: '弱证据：病例报告 / 综述评论',
};

function renderEvidenceTierBadge(tier, tip) {
  const t = String(tier || '').toUpperCase();
  if (!/^E[1-5]$/.test(t)) return '';
  const title = tip || EVIDENCE_TIER_TIPS[t] || t;
  return `<span class="badge tier-${t.toLowerCase()}" title="${escapeHtml(title)}">${escapeHtml(t)}</span>`;
}

function collectEvidenceGroups(payload) {
  const sources = payload.sources || [];
  const refs = payload.attached_references || [];
  const lit = payload.literature || [];
  const graph = payload.graph_triples || [];
  const guideline = sources.map((s, i) => {
    const metaParts = [s.subtitle, s.source_label, s.locator].filter(Boolean);
    return {
      title: s.display_title || s.printed_page_code || s.source_id || `Source ${i + 1}`,
      meta: metaParts.join(' · ') || (s.page_type || 'source'),
      badge: s.badge || (s.page_type === 'clinical_guideline' ? '指南' : (s.page_type || 'Source')),
      cite: { type: 'S', index: i, label: s.citation_label || s.printed_page_code || `S${i + 1}` },
      anchor: `S-${i}`,
    };
  });
  const graphItems = graph.map((g, i) => {
    const sourceTag = g.review_status === 'synthetic' ? 'Synthetic' : (g.evidence_kind === 'neo4j' ? 'Neo4j' : 'Graph');
    return {
      title: `${g.subject_name || ''} → ${g.relation || ''} → ${g.object_name || ''}`,
      meta: (g.evidence_text || '').slice(0, 160) || `confidence ${Number(g.confidence || 0).toFixed(2)}`,
      badge: sourceTag,
      cite: { type: 'G', index: i, label: `G${i + 1}` },
      anchor: `G-${i}`,
    };
  });
  const literature = [];
  refs.forEach((r) => {
    literature.push({
      title: r.display_title || r.paper_title || (r.text || '').replace(/\s+/g, ' ').trim(),
      meta: r.source_label || [r.journal, r.year, r.authors].filter(Boolean).join('. ') || 'Literature',
      badge: r.badge || '文献',
      url: r.url,
      cite: {
        type: 'R',
        ref: r.ref_number,
        label: r.author_year || r.citation_label || String(r.ref_number || ''),
      },
      anchor: `R-${r.ref_number}`,
    });
  });
  lit.forEach((l, i) => {
    const rank = l.rank || i + 1;
    const tier = String(l.evidence_tier || '').toUpperCase();
    const metaPrimary = l.journal_meta || [l.journal, l.year].filter(Boolean).join(' · ');
    const metaSecondary = l.tier_label || 'PubMed · 仅摘要';
    literature.push({
      title: l.display_title || l.title || `PMID ${l.pmid}`,
      meta: metaPrimary ? `${metaPrimary}\n${metaSecondary}` : metaSecondary,
      metaPrimary,
      metaSecondary,
      badge: l.badge || 'PubMed',
      badgeClass: 'pubmed',
      evidenceTier: /^E[1-5]$/.test(tier) ? tier : '',
      evidenceTierTip: EVIDENCE_TIER_TIPS[tier] || '',
      url: l.url || (l.pmid ? `https://pubmed.ncbi.nlm.nih.gov/${l.pmid}/` : null),
      // label unused in sidebar (global refNo shown); kept for citeMap / popovers
      cite: { type: 'L', index: i, label: String(rank) },
      anchor: `L-${i}`,
    });
  });
  const citeMap = {};
  let refNo = 0;
  [...guideline, ...graphItems, ...literature].forEach((it) => {
    refNo += 1;
    it.refNo = refNo;
    if (it.anchor) citeMap[it.anchor] = refNo;
  });
  return { guideline, graph: graphItems, literature, citeMap, total: refNo };
}

function renderCiteChip(cite) {
  if (!cite) return '';
  const label = escapeHtml(cite.label || `${cite.type}${Number(cite.index) + 1}`);
  const indexAttr = cite.index != null ? ` data-index="${cite.index}"` : '';
  const refAttr = cite.ref != null && cite.ref !== '' ? ` data-ref="${escapeHtml(String(cite.ref))}"` : '';
  return `<button class="cite" data-cite="${escapeHtml(cite.type)}"${indexAttr}${refAttr}>${label}</button> `;
}

function renderRefItem(it) {
  const title = it.url
    ? `<a href="${escapeHtml(it.url)}" target="_blank" rel="noopener">${escapeHtml(it.title)}</a>`
    : escapeHtml(it.title);
  // Doctor view: global refNo only (matches body cite buttons). No「文献n」chip / 已进指南 badges.
  const tierBadge = renderEvidenceTierBadge(it.evidenceTier, it.evidenceTierTip);
  const metaHtml = it.metaPrimary || it.metaSecondary
    ? `<div class="rmeta-lines">
        ${it.metaPrimary ? `<div class="rmeta-line rmeta-journal">${escapeHtml(it.metaPrimary)}</div>` : ''}
        ${it.metaSecondary ? `<div class="rmeta-line rmeta-status">${escapeHtml(it.metaSecondary)}</div>` : ''}
      </div>`
    : `<span>${escapeHtml(it.meta || '')}</span>`;
  const num = it.refNo != null ? it.refNo : '';
  const cite = it.cite || {};
  const indexAttr = cite.index != null ? ` data-index="${cite.index}"` : '';
  const refAttr = cite.ref != null && cite.ref !== '' ? ` data-ref="${escapeHtml(String(cite.ref))}"` : '';
  const typeAttr = cite.type ? ` data-cite="${escapeHtml(cite.type)}"` : '';
  const numHtml = num !== ''
    ? (cite.type
      ? `<button type="button" class="rnum cite"${typeAttr}${indexAttr}${refAttr}>${num}.</button> `
      : `<span class="rnum">${num}.</span> `)
    : '';
  return `
    <div class="ref-item" data-ref-anchor="${escapeHtml(it.anchor || '')}">
      <div class="rtitle">${numHtml}${title}</div>
      <div class="rmeta">${metaHtml}${tierBadge}<span class="badge${it.badgeClass ? ` ${it.badgeClass}` : ''}">${escapeHtml(it.badge)}</span></div>
    </div>`;
}

function renderRefGroup(key, title, items, open) {
  if (!items.length) return '';
  return `
    <details class="refs-group" data-refs-group="${escapeHtml(key)}"${open ? ' open' : ''}>
      <summary>
        <span class="refs-group-title">${escapeHtml(title)}</span>
        <span class="muted small">${items.length}</span>
      </summary>
      <div class="refs-group-body">
        ${items.map((it) => renderRefItem(it)).join('')}
      </div>
    </details>`;
}

function renderEvidenceBar(payload, msgId) {
  const groups = collectEvidenceGroups(payload);
  if (!groups.total) return '';
  const parts = [];
  if (groups.guideline.length) parts.push(`指南 ${groups.guideline.length}`);
  if (groups.graph.length) parts.push(`图谱 ${groups.graph.length}`);
  if (groups.literature.length) parts.push(`文献 ${groups.literature.length}`);
  return `
    <button type="button" class="evidence-bar" data-act="open-evidence" data-msg-id="${escapeHtml(msgId || '')}" aria-label="查看证据">
      <svg class="refs-icon" width="14" height="14" viewBox="0 0 16 16" aria-hidden="true">
        <text x="1" y="5" font-size="5" fill="currentColor" font-family="sans-serif">1</text>
        <line x1="7" y1="3.5" x2="15" y2="3.5" stroke="currentColor" stroke-width="1.2"/>
        <text x="1" y="10" font-size="5" fill="currentColor" font-family="sans-serif">2</text>
        <line x1="7" y1="8.5" x2="15" y2="8.5" stroke="currentColor" stroke-width="1.2"/>
        <text x="1" y="15" font-size="5" fill="currentColor" font-family="sans-serif">3</text>
        <line x1="7" y1="13.5" x2="15" y2="13.5" stroke="currentColor" stroke-width="1.2"/>
      </svg>
      <span>证据 ${groups.total}</span>
      ${parts.length ? `<span class="evidence-bar-parts">· ${parts.join(' · ')}</span>` : ''}
    </button>`;
}

function renderEvidenceBody(payload) {
  const groups = collectEvidenceGroups(payload);
  if (!groups.total) return '<div class="muted small" style="padding:12px 2px">暂无证据</div>';
  return `
    <div class="refs-panel" aria-label="证据列表">
      ${renderRefGroup('guideline', '指南证据', groups.guideline, true)}
      ${renderRefGroup('graph', '图谱', groups.graph, false)}
      ${renderRefGroup('literature', '文献', groups.literature, false)}
    </div>`;
}

function findMessageByEvidenceId(msgId) {
  if (!msgId) return null;
  return state.messages.find((m) => String(m.serverId || m.id || '') === String(msgId)) || null;
}

function closeEvidence() {
  state.evidenceMsgId = null;
  els.appRoot?.classList.remove('evidence-open');
  if (els.evidenceBackdrop) els.evidenceBackdrop.hidden = true;
  if (els.evidenceDrawerBody) els.evidenceDrawerBody.innerHTML = '';
  if (els.evidenceDrawerTitle) els.evidenceDrawerTitle.textContent = '证据';
}

function openEvidence(msgId, anchorKey = '') {
  const message = findMessageByEvidenceId(msgId) || state.messages.filter((m) => m.role === 'assistant').slice(-1)[0];
  const payload = message?.payload || state.lastPayload;
  if (!payload) return;
  const resolvedId = message ? String(message.serverId || message.id || '') : String(msgId || '');
  state.evidenceMsgId = resolvedId;
  const groups = collectEvidenceGroups(payload);
  if (els.evidenceDrawerTitle) els.evidenceDrawerTitle.textContent = groups.total ? `证据 ${groups.total}` : '证据';
  if (els.evidenceDrawerBody) els.evidenceDrawerBody.innerHTML = renderEvidenceBody(payload);
  els.appRoot?.classList.add('evidence-open');
  if (els.evidenceBackdrop) els.evidenceBackdrop.hidden = false;

  const panel = els.evidenceDrawerBody;
  if (!panel) return;
  const type = anchorKey ? String(anchorKey).split('-')[0] : '';
  const groupKey = type === 'S' ? 'guideline' : type === 'G' ? 'graph' : (type === 'L' || type === 'R') ? 'literature' : '';
  if (groupKey) {
    const group = panel.querySelector(`details[data-refs-group="${groupKey}"]`);
    if (group) group.open = true;
  }
  panel.querySelectorAll('.ref-item.is-flash').forEach((el) => el.classList.remove('is-flash'));
  if (anchorKey) {
    const esc = typeof CSS !== 'undefined' && CSS.escape ? CSS.escape(anchorKey) : anchorKey;
    const item = panel.querySelector(`[data-ref-anchor="${esc}"]`);
    if (item) {
      item.classList.add('is-flash');
      requestAnimationFrame(() => item.scrollIntoView({ behavior: 'smooth', block: 'nearest' }));
    }
  }
}

function bindFigures() {
  els.chatLog.querySelectorAll('[data-fig-open]').forEach((el) => {
    el.addEventListener('click', (e) => {
      e.preventDefault();
      openLightbox(el.getAttribute('data-fig-open'), el.getAttribute('data-fig-label') || '');
    });
  });
}

function bindMolecularCards() {
  els.chatLog.querySelectorAll('[data-mol-open]').forEach((el) => {
    el.addEventListener('click', (e) => {
      e.preventDefault();
      const href = el.getAttribute('data-mol-open');
      if (href) window.open(href, '_blank', 'noopener');
    });
  });
}

function bindTables() {
  els.chatLog.querySelectorAll('.table-copy[data-copy-md]').forEach((el) => {
    el.addEventListener('click', async (e) => {
      e.preventDefault();
      const md = decodeURIComponent(el.getAttribute('data-copy-md') || '');
      if (!md) return;
      const label = el.querySelector('.table-copy-label');
      const done = () => {
        el.classList.add('copied');
        const prev = label ? label.textContent : '';
        if (label) label.textContent = '已复制';
        setTimeout(() => {
          el.classList.remove('copied');
          if (label) label.textContent = prev || '复制';
        }, 1400);
      };
      try {
        await navigator.clipboard.writeText(md);
        done();
      } catch {
        const ta = document.createElement('textarea');
        ta.value = md;
        ta.style.position = 'fixed';
        ta.style.opacity = '0';
        document.body.appendChild(ta);
        ta.select();
        try { document.execCommand('copy'); done(); } catch { /* ignore */ }
        ta.remove();
      }
    });
  });
}

function openLightbox(src, label) {
  const overlay = document.createElement('div');
  overlay.className = 'lightbox';
  overlay.innerHTML = `<img src="${escapeHtml(src)}" alt="${escapeHtml(label)}" />`;
  overlay.addEventListener('click', () => overlay.remove());
  document.body.appendChild(overlay);
}

function isNoiseLabel(value) {
  const s = String(value || '').trim();
  if (!s) return true;
  if (/^\d+$/.test(s)) return true;
  if (/^\[\d+\]$/.test(s)) return true;
  if (/^\d{5,}$/.test(s)) return true;
  if (/^(node|edge|entity|item|page|triple)[:_\-]?\d*$/i.test(s)) return true;
  return false;
}

function humanizeNodeLabel(node) {
  const props = node?.properties || {};
  const type = String(node?.type || '').toLowerCase();
  if (type.includes('triple')) {
    const subj = String(props.subject_name || '').trim();
    const rel = String(props.relation || '').trim();
    const obj = String(props.object_name || '').trim();
    if (subj && rel && obj) return `${subj} → ${rel} → ${obj}`;
  }
  if (type.includes('reference')) {
    const refNo = props.ref_number != null ? String(props.ref_number) : '';
    const text = String(props.text || props.title || props.name || '').replace(/\s+/g, ' ').trim();
    const snippet = text ? text.slice(0, 42) : '';
    if (refNo && snippet) return `文献${refNo} · ${snippet}`;
    if (snippet) return snippet;
    if (refNo) return `文献 ${refNo}`;
  }
  const candidates = [
    props.name,
    props.title,
    props.label,
    node?.label,
    props.page_code,
    props.printed_page_code,
    props.article_title,
    props.subject_name,
    props.object_name,
    props.source_name,
    props.text ? String(props.text).slice(0, 42) : '',
    node?.id,
  ];
  for (const candidate of candidates) {
    const text = String(candidate || '').trim();
    if (!text || isNoiseLabel(text)) continue;
    return text;
  }
  return '未命名节点';
}

function normalizeConceptKey(label) {
  return String(label || '')
    .toLowerCase()
    .replace(/[^a-z0-9\u4e00-\u9fff]+/g, '')
    .trim();
}

/** Collapse TrustedTriple intermediates into concept–relation–concept edges (Neo4j Browser style). */
function projectClinicalGraph(data) {
  const rawNodes = Array.isArray(data?.nodes) ? data.nodes : [];
  const rawEdges = Array.isArray(data?.edges) ? data.edges : [];
  const byId = new Map(rawNodes.map((n) => [String(n.id), n]));

  const isTriple = (n) => String(n?.type || '').toLowerCase().includes('triple');
  const isStructuralRel = (rel) => {
    const r = String(rel || '').toUpperCase();
    return r === 'SUBJECT_OF' || r === 'OBJECT_OF' || r === 'EDGE' || r === 'RELATED_TO';
  };

  // Build subject/object of each triple via SUBJECT_OF / OBJECT_OF or triple properties.
  const tripleSubjects = new Map();
  const tripleObjects = new Map();
  for (const e of rawEdges) {
    const rel = String(e.label || e.type || '').toUpperCase();
    const s = String(e.source);
    const t = String(e.target);
    if (rel === 'SUBJECT_OF') tripleSubjects.set(t, s);
    if (rel === 'OBJECT_OF') tripleObjects.set(s, t);
  }

  const conceptNodes = [];
  const idAlias = new Map(); // original id -> merged concept key
  const merged = new Map(); // concept key -> node

  const ensureConcept = (node) => {
    if (!node || isTriple(node)) return null;
    const displayLabel = humanizeNodeLabel(node);
    const key = normalizeConceptKey(displayLabel) || String(node.id);
    if (!merged.has(key)) {
      const item = {
        ...node,
        id: key,
        displayLabel,
        type: String(node.type || 'Concept'),
        properties: { ...(node.properties || {}), original_ids: [String(node.id)] },
      };
      merged.set(key, item);
      conceptNodes.push(item);
    } else {
      const exist = merged.get(key);
      const ids = exist.properties.original_ids || [];
      if (!ids.includes(String(node.id))) ids.push(String(node.id));
      exist.properties.original_ids = ids;
    }
    idAlias.set(String(node.id), key);
    return key;
  };

  for (const n of rawNodes) {
    if (!isTriple(n)) ensureConcept(n);
  }

  const edgeKeySet = new Set();
  const edges = [];
  const pushEdge = (source, target, label, properties = {}) => {
    if (!source || !target || source === target) return;
    const rel = String(label || 'RELATED_TO').toUpperCase();
    if (isStructuralRel(rel)) return;
    const k = `${source}|${rel}|${target}`;
    if (edgeKeySet.has(k)) return;
    edgeKeySet.add(k);
    edges.push({
      id: k,
      source,
      target,
      label: rel,
      type: rel,
      properties,
    });
  };

  // Concept edges from triple nodes (preferred clinical relations).
  for (const n of rawNodes) {
    if (!isTriple(n)) continue;
    const props = n.properties || {};
    const tid = String(n.id);
    let subjId = tripleSubjects.get(tid);
    let objId = tripleObjects.get(tid);
    if (!subjId && props.subject_id) subjId = String(props.subject_id);
    if (!objId && props.object_id) objId = String(props.object_id);
    // Also match by name if id missing
    if (!subjId && props.subject_name) {
      const hit = rawNodes.find((x) => !isTriple(x) && humanizeNodeLabel(x) === props.subject_name);
      if (hit) subjId = String(hit.id);
    }
    if (!objId && props.object_name) {
      const hit = rawNodes.find((x) => !isTriple(x) && humanizeNodeLabel(x) === props.object_name);
      if (hit) objId = String(hit.id);
    }
    // Synthesize concept nodes from names if needed
    if (!subjId && props.subject_name) {
      const fake = { id: `name:${props.subject_name}`, label: props.subject_name, type: props.subject_type || 'OntologyConcept', properties: { name: props.subject_name } };
      subjId = ensureConcept(fake) || String(fake.id);
      if (!byId.has(String(fake.id))) byId.set(String(fake.id), fake);
    }
    if (!objId && props.object_name) {
      const fake = { id: `name:${props.object_name}`, label: props.object_name, type: props.object_type || 'OntologyConcept', properties: { name: props.object_name } };
      objId = ensureConcept(fake) || String(fake.id);
      if (!byId.has(String(fake.id))) byId.set(String(fake.id), fake);
    }
    const sKey = subjId ? (idAlias.get(String(subjId)) || ensureConcept(byId.get(String(subjId))) || ensureConcept({ id: subjId, label: props.subject_name, type: 'OntologyConcept', properties: { name: props.subject_name } })) : null;
    const oKey = objId ? (idAlias.get(String(objId)) || ensureConcept(byId.get(String(objId))) || ensureConcept({ id: objId, label: props.object_name, type: 'OntologyConcept', properties: { name: props.object_name } })) : null;
    const rel = props.relation || n.label || 'RELATED_TO';
    pushEdge(sKey, oKey, rel, {
      confidence: Number(props.confidence ?? n.properties?.confidence ?? 1),
      evidence_kind: props.evidence_kind || n.properties?.evidence_kind || 'graph',
    });
  }

  // Direct non-structural edges between concepts
  for (const e of rawEdges) {
    const rel = String(e.label || e.type || '');
    if (isStructuralRel(rel)) continue;
    const sn = byId.get(String(e.source));
    const tn = byId.get(String(e.target));
    if (!sn || !tn || isTriple(sn) || isTriple(tn)) continue;
    const sKey = idAlias.get(String(e.source)) || ensureConcept(sn);
    const tKey = idAlias.get(String(e.target)) || ensureConcept(tn);
    pushEdge(sKey, tKey, rel);
  }

  // Resolve center to merged concept key
  let center = String(data?.center || '');
  if (idAlias.has(center)) center = idAlias.get(center);
  else {
    const cn = byId.get(center);
    if (cn && !isTriple(cn)) {
      const k = ensureConcept(cn);
      if (k) center = k;
    } else {
      const byName = conceptNodes.find((n) => normalizeConceptKey(n.displayLabel) === normalizeConceptKey(center));
      if (byName) center = byName.id;
      else if (conceptNodes[0]) center = conceptNodes[0].id;
    }
  }

  // Prefer connected neighborhood around center (max ~18 nodes)
  const adj = new Map();
  for (const e of edges) {
    if (!adj.has(e.source)) adj.set(e.source, new Set());
    if (!adj.has(e.target)) adj.set(e.target, new Set());
    adj.get(e.source).add(e.target);
    adj.get(e.target).add(e.source);
  }
  const keep = new Set();
  if (center) {
    keep.add(center);
    const q = [center];
    while (q.length && keep.size < 18) {
      const cur = q.shift();
      for (const nb of adj.get(cur) || []) {
        if (keep.has(nb)) continue;
        keep.add(nb);
        q.push(nb);
        if (keep.size >= 18) break;
      }
    }
  }
  let nodes = conceptNodes.filter((n) => keep.size === 0 || keep.has(n.id));
  if (!nodes.length) nodes = conceptNodes.slice(0, 18);
  const nodeIds = new Set(nodes.map((n) => n.id));
  const finalEdges = edges.filter((e) => nodeIds.has(e.source) && nodeIds.has(e.target));


  const finalNodeIds = new Set(nodes.map((n) => n.id));
  const finalFocusedEdges = finalEdges.filter((e) => finalNodeIds.has(e.source) && finalNodeIds.has(e.target));

  return {
    center,
    depth: data?.depth,
    nodes,
    edges: finalFocusedEdges,
    stats: { nodes: nodes.length, edges: finalFocusedEdges.length },
  };
}

function graphNodeCategory(type, properties = {}, nodeId = '') {
  const t = `${String(type || '')} ${String(properties.type || '')} ${String(nodeId || '')}`.toLowerCase();
  if (t.includes('disease') || t.includes('diagnos')) return '疾病';
  if (t.includes('subtype')) return '分型';
  if (t.includes('treat') || t.includes('drug') || t.includes('therapy') || t.includes('regimen')) return '治疗';
  if (t.includes('test') || t.includes('procedure')) return '检查';
  if (t.includes('biomarker') || t.includes('gene') || t.includes('protein') || t.includes('mutation')) return '分子标志物';
  if (t.includes('risk') || t.includes('scoring') || t.includes('patientgroup')) return '风险因素';
  if (t.includes('outcome') || t.includes('prognos')) return '预后';
  if (t.includes('page') || t.includes('reference') || t.includes('article')) return '证据来源';
  const name = `${String(properties.name || '')} ${String(properties.label || '')}`.toLowerCase();
  if (/dlbcl|\bfl\b|\bmcl\b|\blbcl\b|lymphoma|淋巴瘤/.test(name)) return '疾病';
  if (/gcb|abc|double-hit|double-expressor|non-gcb|分型/.test(name)) return '分型';
  if (/r-chop|pola|epoch|car-t|asct|antibody|抗体|治疗/.test(name)) return '治疗';
  if (/pet|fish|biopsy|ldh|echocardiography|检查|活检/.test(name)) return '检查';
  if (/tp53|myc|bcl2|bcl6|cd19|cd20|基因|蛋白/.test(name)) return '分子标志物';
  if (/ipi|ecog|age|bulky|风险|评分/.test(name)) return '风险因素';
  if (/prognosis|response|remission|预后|缓解/.test(name)) return '预后';
  return '其他';
}

function renderNeo4jGraph(data, selectedId = '', filters = {}) {
  const projected = projectClinicalGraph(data || {});
  let nodes = projected.nodes || [];
  let edges = projected.edges || [];
  const allowedTypes = filters.nodeTypes instanceof Set && filters.nodeTypes.size ? filters.nodeTypes : null;
  const allowedRelations = filters.relations instanceof Set && filters.relations.size ? filters.relations : null;
  const minConfidence = Number(filters.minConfidence || 0);
  if (allowedTypes || allowedRelations || minConfidence > 0) {
    const visibleIds = new Set(nodes.filter((node) => {
      return !allowedTypes || allowedTypes.has(graphNodeCategory(node.type, node.properties, node.id));
    }).map((node) => String(node.id)));
    edges = edges.filter((edge) => {
      const relation = String(edge.label || edge.type || 'RELATED_TO').toUpperCase();
      return visibleIds.has(String(edge.source)) && visibleIds.has(String(edge.target))
        && (!allowedRelations || allowedRelations.has(relation))
        && Number(edge.properties?.confidence ?? 1) >= minConfidence;
    });
    const connectedIds = new Set(edges.flatMap((edge) => [String(edge.source), String(edge.target)]));
    if (projected.center && visibleIds.has(String(projected.center))) connectedIds.add(String(projected.center));
    nodes = nodes.filter((node) => connectedIds.has(String(node.id)));
  }
  if (!nodes.length) return '<div class="muted" style="padding:16px">没有可视化数据（请换一个临床实体 seed，如 DLBCL / TP53 / R-CHOP）</div>';

  const typeWeight = (type) => {
    const t = String(type || '').toLowerCase();
    if (t.includes('disease') || t.includes('diagnos') || t.includes('concept')) return 5;
    if (t.includes('treat') || t.includes('drug') || t.includes('therapy') || t.includes('regimen')) return 4;
    if (t.includes('biomarker') || t.includes('gene') || t.includes('protein') || t.includes('mutation')) return 4;
    if (t.includes('outcome') || t.includes('prognos') || t.includes('risk')) return 3;
    if (t.includes('page') || t.includes('reference')) return 1;
    return 2;
  };
  const scored = nodes.map((n) => {
    const deg = edges.filter((e) => e.source === n.id || e.target === n.id).length;
    const score = typeWeight(n.type) + Math.min(4, deg) + (String(n.id) === String(projected.center) ? 5 : 0);
    return { ...n, __score: score, displayLabel: n.displayLabel || humanizeNodeLabel(n), __focus: false };
  });

  const w = 980;
  const h = 700;
  const cx = w / 2;
  const cy = h / 2;
  const centerNode = scored.find((n) => String(n.id) === String(projected.center)) || scored[0];
  const others = scored.filter((n) => String(n.id) !== String(centerNode?.id));

  // Simple force-ish layout: center + one ring (Neo4j Browser-like star)
  const layout = [];
  if (centerNode) layout.push({ ...centerNode, x: cx, y: cy });
  const n = Math.max(others.length, 1);
  const radius = Math.min(280, 120 + n * 12);
  others.forEach((node, idx) => {
    const angle = -Math.PI / 2 + (2 * Math.PI * idx) / n;
    layout.push({
      ...node,
      x: cx + Math.cos(angle) * radius,
      y: cy + Math.sin(angle) * radius,
    });
  });
  // Light repulsion pass
  for (let iter = 0; iter < 40; iter += 1) {
    for (let i = 0; i < layout.length; i += 1) {
      for (let j = i + 1; j < layout.length; j += 1) {
        const a = layout[i];
        const b = layout[j];
        let dx = b.x - a.x;
        let dy = b.y - a.y;
        let dist = Math.sqrt(dx * dx + dy * dy) || 1;
        const minD = 88;
        if (dist < minD) {
          const push = (minD - dist) / 2;
          dx /= dist;
          dy /= dist;
          if (i !== 0) {
            a.x -= dx * push;
            a.y -= dy * push;
          }
          if (j !== 0) {
            b.x += dx * push;
            b.y += dy * push;
          }
        }
      }
    }
  }
  if (centerNode) {
    layout[0].x = cx;
    layout[0].y = cy;
  }

  const nodeMap = new Map(layout.map((n) => [String(n.id), n]));
  const edgeLines = edges.map((edge) => {
    const s = nodeMap.get(String(edge.source));
    const t = nodeMap.get(String(edge.target));
    if (!s || !t) return '';
    const midX = (s.x + t.x) / 2;
    const midY = (s.y + t.y) / 2;
    const rawLabel = String(edge.label || edge.type || '').replace(/_/g, ' ');
    const label = escapeHtml(rawLabel.slice(0, 22));
    return `
      <g>
        <line x1="${s.x}" y1="${s.y}" x2="${t.x}" y2="${t.y}" stroke="${edge.properties?.evidence_kind === 'literature' ? '#c08457' : '#9aa4b2'}" stroke-width="${edge.properties?.evidence_kind === 'flowchart' ? '2.8' : '1.6'}" stroke-dasharray="${edge.properties?.evidence_kind === 'predicted' ? '4 4' : 'none'}" marker-end="url(#arrow)" />
        ${label ? `<rect x="${midX - Math.min(40, label.length * 3)}" y="${midY - 11}" width="${Math.min(90, Math.max(28, label.length * 6))}" height="15" rx="7" fill="rgba(248,250,252,.96)" stroke="rgba(148,163,184,.35)" />` : ''}
        ${label ? `<text x="${midX}" y="${midY}" text-anchor="middle" font-size="9" fill="#64748b">${label}</text>` : ''}
      </g>`;
  }).join('');

  const typeColor = (type) => {
    const t = String(type || '').toLowerCase();
    if (t.includes('disease') || t.includes('diagnos')) return '#4f86f7';
    if (t.includes('treat')) return '#2f9e6a';
    if (t.includes('biomarker') || t.includes('gene') || t.includes('protein')) return '#f59e0b';
    if (t.includes('reference')) return '#94a3b8';
    if (t.includes('concept')) return '#64748b';
    return '#94a3b8';
  };

  const nodeEls = layout.map((node) => {
    const selected = String(node.id) === String(selectedId);
    const isCenter = String(node.id) === String(centerNode?.id);
    const isFocus = Boolean(node.__focus);
    const fills = {
      '疾病': '#4f86f7', '分型': '#a855f7', '治疗': '#2f9e6a', '检查': '#38bdf8',
      '分子标志物': '#f59e0b', '风险因素': '#eab308', '预后': '#ec7caa', '证据来源': '#94a3b8', '其他': '#cbd5e1',
    };
    const category = graphNodeCategory(node.type);
    const fill = isCenter ? '#fff7ed' : fills[category];
    const opacity = 1;
    const labelRaw = String(node.displayLabel || node.label || node.id);
    const label = escapeHtml(labelRaw.length > 18 ? `${labelRaw.slice(0, 16)}…` : labelRaw);
    const tooltip = escapeHtml([
      `名称: ${labelRaw}`,
      `类型: ${String(node.type || '')}`,
      `ID: ${String(node.id || '')}`,
    ].join('\n'));
    const r = isCenter ? 34 : 26;
    return `
      <g class="neo4j-node ${selected ? 'selected' : ''}" data-node-id="${escapeHtml(String(node.id))}" data-node-label="${escapeHtml(labelRaw)}" style="cursor:pointer;opacity:${opacity}">
        <title>${tooltip}</title>
        <circle cx="${node.x}" cy="${node.y}" r="${r}" fill="${fill}" fill-opacity="${isCenter ? '1' : '.88'}" stroke="${selected || isCenter ? '#ea580c' : typeColor(node.type)}" stroke-width="${selected || isCenter ? '3' : '1.6'}" />
        <text x="${node.x}" y="${node.y + 4}" text-anchor="middle" font-size="${isCenter ? 12 : 10}" fill="#1e293b" font-weight="${isCenter ? '600' : '500'}">${label}</text>
      </g>`;
  }).join('');

  return `
    <div class="muted small" style="padding:12px 14px 0">中心：${escapeHtml(String(centerNode?.displayLabel || projected.center || ''))} · 概念节点 ${layout.length} · 关系 ${edges.length}</div>
    <svg viewBox="0 0 ${w} ${h}" width="100%" height="700" preserveAspectRatio="xMidYMid meet" style="display:block;background:#f8fafc">
      <defs>
        <marker id="arrow" markerWidth="10" markerHeight="10" refX="9" refY="3" orient="auto" markerUnits="strokeWidth">
          <path d="M0,0 L0,6 L9,3 z" fill="#94a3b8"></path>
        </marker>
      </defs>
      ${edgeLines}
      ${nodeEls}
    </svg>`;
}

function bindNeo4jGraphInteractions(root, onSelect, onExpand) {
  root?.querySelectorAll('.neo4j-node').forEach((node) => {
    node.addEventListener('mouseenter', () => {
      node.querySelector('circle')?.setAttribute('stroke-width', '3');
    });
    node.addEventListener('mouseleave', () => {
      const selected = node.classList.contains('selected');
      node.querySelector('circle')?.setAttribute('stroke-width', selected ? '3' : '1.6');
    });
    node.addEventListener('click', () => {
      const id = node.dataset.nodeId;
      const label = node.dataset.nodeLabel || id;
      if (!id) return;
      onSelect?.(id, label);
    });
    node.addEventListener('dblclick', () => {
      const id = node.dataset.nodeId;
      const label = node.dataset.nodeLabel || id;
      if (id) onExpand?.(id, label);
    });
  });
}

function bindCitations() {
  const pop = els.citePopover;
  if (!pop) return;

  const clearHide = () => {
    if (state.citeHideTimer) {
      clearTimeout(state.citeHideTimer);
      state.citeHideTimer = null;
    }
  };
  const hidePopover = () => {
    clearHide();
    pop.hidden = true;
    state.citePinned = false;
  };
  const scheduleHide = () => {
    if (state.citePinned) return;
    clearHide();
    state.citeHideTimer = setTimeout(() => {
      pop.hidden = true;
      state.citeHideTimer = null;
    }, 160);
  };
  const payloadForBtn = (btn) => {
    const row = btn?.closest?.('.msg-row');
    const msg = messageFromRow(row);
    return msg?.payload || state.lastPayload || {};
  };
  const scrollToRefs = (btn) => {
    hidePopover();
    const row = btn?.closest?.('.msg-row');
    const msgId = row?.dataset?.msgId || state.evidenceMsgId || '';
    const type = btn?.dataset?.cite;
    let key = '';
    if (type === 'S' || type === 'G' || type === 'L') key = `${type}-${btn.dataset.index}`;
    else if (type === 'R') key = `R-${btn.dataset.ref}`;
    if (type === 'M') {
      hidePopover();
      const card = row?.querySelector?.('.mol-card');
      if (card) card.scrollIntoView({ behavior: 'smooth', block: 'center' });
      return;
    }
    openEvidence(msgId, key);
  };

  const showFor = (btn, { pin = false } = {}) => {
    clearHide();
    state.citePinned = !!pin;
    const payload = payloadForBtn(btn);
    const type = btn.dataset.cite;
    const citeKey = `${type}:${btn.dataset.index ?? ''}:${btn.dataset.ref ?? ''}`;
    pop.dataset.citeKey = citeKey;
    let html = '';
    let seeCount = (payload.sources || []).length
      + (payload.attached_references || []).length
      + (payload.literature || []).length
      + (payload.graph_triples || []).length;
    if (type === 'S') {
      const s = (payload.sources || [])[Number(btn.dataset.index)] || {};
      const metaLine = [s.subtitle, s.source_label, s.locator].filter(Boolean).join(' · ');
      html = `
        <div class="ref-head"><span class="k">Reference</span><button type="button" class="see" data-see-all>See All (${seeCount})</button></div>
        <div class="ref-title">${escapeHtml(s.display_title || s.printed_page_code || s.source_id || 'Source')}</div>
        <div class="ref-meta"><span>${escapeHtml(metaLine || 'NCCN B-Cell Lymphomas')}</span><span class="badge">${escapeHtml(s.badge || (s.page_type === 'clinical_guideline' ? '指南' : (s.page_type || 'Guideline')))}</span></div>
        <div class="muted small" style="margin-top:8px">${escapeHtml((s.text || s.section || '').slice(0, 180))}</div>`;
    } else if (type === 'L') {
      const l = (payload.literature || [])[Number(btn.dataset.index)] || {};
      const journalLine = l.journal_meta || [l.journal, l.year].filter(Boolean).join(' · ');
      const metaLine = l.tier_label || 'PubMed · 仅摘要';
      const tierBadge = renderEvidenceTierBadge(l.evidence_tier);
      html = `
        <div class="ref-head"><span class="k">PubMed</span><button type="button" class="see" data-see-all>See All (${seeCount})</button></div>
        <div class="ref-title">${escapeHtml(l.display_title || l.title || `PMID ${l.pmid || ''}`)}</div>
        <div class="ref-meta"><span class="rmeta-journal">${escapeHtml(journalLine || metaLine)}</span>${tierBadge}<span class="badge pubmed">PubMed</span></div>
        ${journalLine ? `<div class="muted small" style="margin-top:4px">${escapeHtml(metaLine)}</div>` : ''}
        <div class="muted small" style="margin-top:8px;max-width:320px;white-space:pre-wrap">${escapeHtml((l.summary_zh || l.abstract || '').slice(0, 220))}</div>
        ${l.url || l.pmid ? `<div><a class="cite-ext-link" href="${escapeHtml(l.url || `https://pubmed.ncbi.nlm.nih.gov/${l.pmid}/`)}" target="_blank" rel="noopener">打开 PubMed<svg viewBox="0 0 24 24" width="13" height="13" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="M14 5h5v5"/><path d="M10 14L19 5"/><path d="M19 12v6a2 2 0 0 1-2 2H7a2 2 0 0 1-2-2V7a2 2 0 0 1 2-2h6"/></svg></a></div>` : ''}`;
    } else if (type === 'G') {
      const g = (payload.graph_triples || [])[Number(btn.dataset.index)] || {};
      html = `
        <div class="ref-head"><span class="k">Graph</span><button type="button" class="see" data-see-all>See All (${seeCount})</button></div>
        <div class="ref-title">${escapeHtml(g.subject_name || '')} → ${escapeHtml(g.relation || '')} → ${escapeHtml(g.object_name || '')}</div>
        <div class="ref-meta"><span>confidence ${Number(g.confidence || 0).toFixed(2)}</span><span class="badge">${escapeHtml(g.validation_status || 'graph')}</span></div>
        <div class="muted small" style="margin-top:8px;max-width:320px;white-space:pre-wrap">${escapeHtml((g.evidence_text || '').slice(0, 220))}</div>
        <div style="margin-top:10px;display:flex;gap:8px;flex-wrap:wrap">
          <button class="btn primary" data-open-neo4j>查看图谱</button>
        </div>`;
    } else if (type === 'M') {
      const mol = payload.molecular_evidence || {};
      const variants = Array.isArray(mol.variants) ? mol.variants : [];
      const evidence = Array.isArray(mol.evidence) ? mol.evidence : [];
      const idx = Number(btn.dataset.index);
      const hit = idx < variants.length ? variants[idx] : evidence[idx - variants.length] || {};
      const isVariant = idx < variants.length;
      const title = isVariant
        ? `${hit.gene || '—'} ${hit.protein_hgvs || hit.cdna_hgvs || hit.genomic_hgvs || ''}`
        : (hit.source_title || hit.title || hit.provider || '证据卡');
      const meta = isVariant
        ? (hit.mapping_status || '')
        : [hit.evidence_level, hit.disease].filter(Boolean).join(' · ');
      html = `
        <div class="ref-head"><span class="k">Molecular</span><span class="badge mol">${escapeHtml(mol.provider_mode || '')}</span></div>
        <div class="ref-title">${escapeHtml(String(title).trim() || '分子证据')}</div>
        ${meta ? `<div class="ref-meta"><span>${escapeHtml(meta)}</span><span class="badge">${escapeHtml(hit.provider || (isVariant ? '变异' : '数据库'))}</span></div>` : ''}
        ${hit.claim || hit.summary ? `<div class="muted small" style="margin-top:8px;max-width:320px;white-space:pre-wrap">${escapeHtml(String(hit.claim || hit.summary).slice(0, 220))}</div>` : ''}
        <div style="margin-top:10px;display:flex;gap:8px;flex-wrap:wrap">
          <button class="btn primary" data-see-all>查看证据卡</button>
        </div>`;
    } else {
      const r = (payload.attached_references || []).find((x) => String(x.ref_number) === String(btn.dataset.ref)) || {};
      const metaLine = r.source_label || [r.journal, r.year, r.authors].filter(Boolean).join('. ') || (r.pmid ? `PMID ${r.pmid}` : 'Literature');
      html = `
        <div class="ref-head"><span class="k">Reference</span><button type="button" class="see" data-see-all>See All (${seeCount})</button></div>
        <div class="ref-title">${escapeHtml(r.display_title || (r.text || '').slice(0, 160))}</div>
        <div class="ref-meta"><span>${escapeHtml(metaLine)}</span><span class="badge">${escapeHtml(r.badge || '文献')}</span></div>
        ${r.url || r.pmid ? `<div><a class="cite-ext-link" href="${escapeHtml(r.url || `https://pubmed.ncbi.nlm.nih.gov/${r.pmid}/`)}" target="_blank" rel="noopener">打开来源<svg viewBox="0 0 24 24" width="13" height="13" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="M14 5h5v5"/><path d="M10 14L19 5"/><path d="M19 12v6a2 2 0 0 1-2 2H7a2 2 0 0 1-2-2V7a2 2 0 0 1 2-2h6"/></svg></a></div>` : ''}`;
    }
    pop.innerHTML = html;
    pop.hidden = false;
    const rect = btn.getBoundingClientRect();
    const popW = Math.min(360, window.innerWidth * 0.92);
    let left = rect.left;
    if (left + popW + 12 > window.innerWidth) left = Math.max(8, rect.right - popW);
    left = Math.min(window.innerWidth - popW - 8, Math.max(8, left));
    const top = Math.min(window.innerHeight - 200, rect.bottom + 8);
    pop.style.left = `${left}px`;
    pop.style.top = `${top}px`;
    pop.querySelector('[data-see-all]')?.addEventListener('click', (e) => {
      e.preventDefault();
      e.stopPropagation();
      scrollToRefs(btn);
    });
    pop.querySelector('[data-open-neo4j]')?.addEventListener('click', (e) => {
      e.preventDefault();
      e.stopPropagation();
      const g = (payload.graph_triples || [])[Number(btn.dataset.index)] || {};
      const seed = g.subject_name || g.object_name || payload.standalone_question || payload.question || '';
      openToolsDrawer('neo4j', seed);
    });
  };

  if (!pop.dataset.bound) {
    pop.dataset.bound = '1';
    pop.addEventListener('mouseenter', clearHide);
    pop.addEventListener('mouseleave', scheduleHide);
    document.addEventListener('pointerdown', (e) => {
      if (pop.hidden) return;
      const t = e.target;
      if (pop.contains(t) || (t instanceof Element && t.closest('.cite'))) return;
      hidePopover();
    });
    document.addEventListener('keydown', (e) => {
      if (e.key === 'Escape' && !pop.hidden) hidePopover();
    });
  }

  els.chatLog.querySelectorAll('.cite').forEach((btn) => {
    btn.addEventListener('mouseenter', () => {
      if (!state.citePinned) showFor(btn, { pin: false });
    });
    btn.addEventListener('mouseleave', scheduleHide);
    btn.addEventListener('click', (e) => {
      e.preventDefault();
      e.stopPropagation();
      const citeKey = `${btn.dataset.cite}:${btn.dataset.index ?? ''}:${btn.dataset.ref ?? ''}`;
      if (!pop.hidden && state.citePinned && pop.dataset.citeKey === citeKey) {
        hidePopover();
        return;
      }
      showFor(btn, { pin: true });
    });
  });
}

function resizeComposer() {
  const el = els.followUpInput;
  if (!el) return;
  el.style.height = 'auto';
  el.style.height = `${Math.min(180, Math.max(48, el.scrollHeight))}px`;
}

function pulseChipIcon(icon, className) {
  if (!icon) return;
  icon.classList.remove(className);
  // Restart CSS animation even when toggling rapidly.
  void icon.offsetWidth;
  icon.classList.add(className);
  const onEnd = () => {
    icon.classList.remove(className);
    icon.removeEventListener('animationend', onEnd);
  };
  icon.addEventListener('animationend', onEnd);
}

function syncLiteratureChip() {
  const chip = els.enableLiteratureChip;
  if (!chip) return;
  const on = !!state.enableLiterature;
  chip.classList.toggle('is-active', on);
  chip.setAttribute('aria-pressed', on ? 'true' : 'false');
}

function syncDataSourceChip() {
  const key = state.dataSource || 'nccn';
  const label = DATA_SOURCE_LABELS[key] || key.toUpperCase();
  if (els.dataSourceChipLabel) els.dataSourceChipLabel.textContent = label;
  if (els.dataSourceChipIcon) els.dataSourceChipIcon.innerHTML = GUIDE_ICONS[key] || GUIDE_ICONS.nccn;
  if (els.dataSourceChip) {
    els.dataSourceChip.classList.add('is-active');
    els.dataSourceChip.setAttribute('data-source-active', key);
    els.dataSourceChip.title = `当前指南：${label}`;
  }
}

function closeDataSourceMenu() {
  if (!els.dataSourceMenu || !els.dataSourceChip) return;
  els.dataSourceMenu.hidden = true;
  els.dataSourceChip.setAttribute('aria-expanded', 'false');
}

function syncDataSourceMenu() {
  if (!els.dataSourceMenu) return;
  els.dataSourceMenu.querySelectorAll('[data-source]').forEach((btn) => {
    const src = btn.getAttribute('data-source');
    const selected = src === state.dataSource;
    btn.classList.toggle('is-selected', selected);
    btn.setAttribute('aria-selected', selected ? 'true' : 'false');
    const iconSlot = btn.querySelector('[data-guide-icon]');
    if (iconSlot && !iconSlot.dataset.ready) {
      iconSlot.innerHTML = GUIDE_ICONS[src] || '';
      iconSlot.dataset.ready = '1';
    }
  });
}

function openDataSourceMenu() {
  if (!els.dataSourceMenu || !els.dataSourceChip) return;
  syncDataSourceMenu();
  els.dataSourceMenu.hidden = false;
  els.dataSourceChip.setAttribute('aria-expanded', 'true');
}

function setDataSource(key, { animate = false } = {}) {
  state.dataSource = saveDataSource(key);
  syncDataSourceChip();
  syncDataSourceMenu();
  if (animate) {
    pulseChipIcon(els.dataSourceChip?.querySelector('.chip-icon-guide'), 'is-pop');
  }
}

function bindPasswordToggle(btn, input) {
  if (!btn || !input) return;
  const sync = () => {
    const showing = input.type === 'text';
    btn.innerHTML = showing ? ICON_EYE_OFF : ICON_EYE;
    btn.title = showing ? '隐藏密码' : '显示密码';
    btn.setAttribute('aria-label', btn.title);
    btn.setAttribute('aria-pressed', showing ? 'true' : 'false');
  };
  sync();
  btn.addEventListener('click', () => {
    input.type = input.type === 'password' ? 'text' : 'password';
    sync();
  });
}

function flashActionIcon(btn, tempKey, tempLabel, restoreHtml, restoreLabel, ms) {
  btn.innerHTML = ICON[tempKey];
  btn.title = tempLabel;
  btn.setAttribute('aria-label', tempLabel);
  clearTimeout(btn._flashTimer);
  btn._flashTimer = setTimeout(() => {
    btn.innerHTML = restoreHtml;
    btn.title = restoreLabel;
    btn.setAttribute('aria-label', restoreLabel);
  }, ms);
}

/** Clipboard API 仅在安全上下文（HTTPS / localhost）可用；HTTP 部署用 execCommand 回退。 */
async function copyTextToClipboard(text) {
  const value = String(text ?? '');
  if (navigator.clipboard?.writeText && window.isSecureContext) {
    await navigator.clipboard.writeText(value);
    return true;
  }
  const ta = document.createElement('textarea');
  ta.value = value;
  ta.setAttribute('readonly', '');
  ta.style.cssText = 'position:fixed;left:-9999px;top:0;opacity:0';
  document.body.appendChild(ta);
  ta.focus();
  ta.select();
  ta.setSelectionRange(0, ta.value.length);
  let ok = false;
  try {
    ok = document.execCommand('copy');
  } catch {
    ok = false;
  }
  document.body.removeChild(ta);
  if (!ok) throw new Error('clipboard unavailable');
  return true;
}

function buildShareUrl(token, { messageId = null } = {}) {
  const base = `${location.origin}${location.pathname.replace(/index\.html.?$/, '')}share.html`;
  const params = new URLSearchParams({ token });
  // Same-origin (''): omit api= so share page also auto-detects. Else pass absolute API.
  if (API_BASE) params.set('api', API_BASE);
  if (messageId) params.set('message_id', messageId);
  return `${base}?${params.toString()}`;
}

async function createShareLink({ messageId = null } = {}) {
  if (!state.user) {
    openAuthModal('login');
    return null;
  }
  let convId = state.activeConversationId;
  if (!convId) {
    alert('当前对话尚未保存到云端。请确认已登录，并在登录后重新提问一次，再分享。');
    return null;
  }
  const resp = await api(`/api/conversations/${convId}/share`, { method: 'POST', body: '{}' });
  if (resp.status === 401) {
    state.user = null;
    renderUserArea();
    openAuthModal('login');
    return null;
  }
  if (!resp.ok) {
    alert('分享失败');
    return null;
  }
  const data = await resp.json();
  return buildShareUrl(data.token, { messageId });
}

async function copyShareLink(url, btn, restoreHtml, restoreLabel = '分享') {
  try {
    await copyTextToClipboard(url);
    if (btn) flashActionIcon(btn, 'check', '已复制链接', restoreHtml, restoreLabel, 1200);
  } catch {
    prompt('分享链接（请手动复制）:', url);
  }
}

function renderFeedbackStats(stats) {
  if (!stats) return '<div class="muted">暂无反馈数据</div>';
  const items = Object.entries(stats.categories || {})
    .sort((a, b) => b[1] - a[1])
    .map(([k, v]) => `<li><span>${escapeHtml(k)}</span><strong>${v}</strong></li>`)
    .join('');
  return `
    <div class="stats-grid">
      <div class="stats-card"><div class="muted small">总反馈数</div><strong>${stats.total || 0}</strong></div>
    </div>
    <ul class="stats-list">${items}</ul>`;
}

async function openFeedbackStats() {
  if (!els.statsModal || !els.statsBody) return;
  const title = els.statsModal.querySelector('.modal-header h2');
  if (title) title.textContent = '反馈统计';
  els.statsBody.textContent = '加载中…';
  els.statsModal.hidden = false;
  const resp = await api('/api/feedback/summary');
  if (!resp.ok) {
    els.statsBody.textContent = '加载失败';
    return;
  }
  const data = await resp.json();
  els.statsBody.innerHTML = renderFeedbackStats(data);
}

let lastFeedbackList = [];

function feedbackListControls(filters = {}) {
  const category = filters.category || '';
  const rating = filters.rating || '';
  const q = filters.q || '';
  const categories = ['其他', '正确性问题', '证据不足 / 漏证据', '召回问题', '表达问题', '安全性 / 风险提示问题', '交互体验问题', '肯定反馈'];
  return `
    <div class="feedback-toolbar">
      <input type="search" data-feedback-filter="q" placeholder="搜索问题 / 回答 / 意见" value="${escapeHtml(q)}" />
      <select data-feedback-filter="category">
        <option value="">全部分类</option>
        ${categories.map((name) => `<option value="${escapeHtml(name)}"${name === category ? ' selected' : ''}>${escapeHtml(name)}</option>`).join('')}
      </select>
      <select data-feedback-filter="rating">
        <option value="">全部评分</option>
        ${[5, 4, 3, 2, 1].map((n) => `<option value="${n}"${String(n) === String(rating) ? ' selected' : ''}>${n} 分</option>`).join('')}
      </select>
      <button type="button" class="btn" data-feedback-act="search">筛选</button>
      <button type="button" class="btn" data-feedback-act="refresh">刷新</button>
      <button type="button" class="btn" data-feedback-act="export">导出 CSV</button>
    </div>`;
}

function renderFeedbackList(data, filters = {}) {
  const items = Array.isArray(data?.items) ? data.items : [];
  lastFeedbackList = items;
  const total = Number(data?.total || items.length);
  const empty = !items.length ? '<div class="muted feedback-empty">暂无医生反馈</div>' : '';
  const cards = items.map((fb) => {
    const created = fb.created_at ? new Date(fb.created_at).toLocaleString() : '';
    return `
      <article class="feedback-item">
        <div class="feedback-item-head">
          <strong>${escapeHtml(fb.primary_category || '其他')}</strong>
          <span class="muted small">${escapeHtml(created)}</span>
        </div>
        <div class="feedback-meta muted small">评分：${escapeHtml(fb.rating ?? '-')} · 自动分类：${escapeHtml(fb.auto_primary || '-')}</div>
        <div class="feedback-block"><span>医生意见</span><p>${escapeHtml(fb.comment || '-')}</p></div>
        <details>
          <summary>查看问题与回答摘要</summary>
          <div class="feedback-block"><span>问题</span><p>${escapeHtml(fb.question || '-')}</p></div>
          <div class="feedback-block"><span>回答摘要</span><p>${escapeHtml(fb.answer || '-')}</p></div>
        </details>
      </article>`;
  }).join('');
  return `${feedbackListControls(filters)}<div class="feedback-list-head muted small">共 ${total} 条，显示 ${items.length} 条</div>${empty}${cards}`;
}

function feedbackFiltersFromModal() {
  const q = els.statsBody?.querySelector('[data-feedback-filter="q"]')?.value || '';
  const category = els.statsBody?.querySelector('[data-feedback-filter="category"]')?.value || '';
  const rating = els.statsBody?.querySelector('[data-feedback-filter="rating"]')?.value || '';
  return { q: q.trim(), category, rating };
}

function feedbackListQuery(filters = {}) {
  const params = new URLSearchParams({ limit: '50' });
  if (filters.q) params.set('q', filters.q);
  if (filters.category) params.set('category', filters.category);
  if (filters.rating) params.set('rating', filters.rating);
  return params.toString();
}

function downloadFeedbackCsv(items) {
  const headers = ['提交时间', '评分', '反馈分类', '自动分类', '医生意见', '问题', '回答摘要'];
  const rows = items.map((fb) => [
    fb.created_at ? new Date(fb.created_at).toLocaleString() : '',
    fb.rating ?? '',
    fb.primary_category || '',
    fb.auto_primary || '',
    fb.comment || '',
    fb.question || '',
    fb.answer || '',
  ]);
  const csv = [headers, ...rows]
    .map((row) => row.map((cell) => `"${String(cell).replace(/"/g, '""')}"`).join(','))
    .join('\n');
  const blob = new Blob([`\ufeff${csv}`], { type: 'text/csv;charset=utf-8' });
  const url = URL.createObjectURL(blob);
  const a = document.createElement('a');
  a.href = url;
  a.download = `dlbcl-evidence-feedback-${new Date().toISOString().slice(0, 10)}.csv`;
  document.body.appendChild(a);
  a.click();
  a.remove();
  URL.revokeObjectURL(url);
}

async function openFeedbackList(filters = {}) {
  if (!els.statsModal || !els.statsBody) return;
  const title = els.statsModal.querySelector('.modal-header h2');
  if (title) title.textContent = '反馈列表';
  els.statsBody.innerHTML = `${feedbackListControls(filters)}<div class="muted">加载中…</div>`;
  els.statsModal.hidden = false;
  const resp = await api(`/api/feedback/list?${feedbackListQuery(filters)}`);
  const data = await resp.json().catch(() => ({}));
  if (!resp.ok) {
    els.statsBody.innerHTML = `${feedbackListControls(filters)}<div class="auth-error">${escapeHtml(formatApiDetail(data) || '加载失败')}</div>`;
    return;
  }
  els.statsBody.innerHTML = renderFeedbackList(data, filters);
}

function findQuestionForAssistant(message) {
  let cur = getNode(message?.parentId);
  while (cur) {
    if (cur.role === 'user') return cur.content || '';
    cur = getNode(cur.parentId);
  }
  return '';
}

function answerTextForFeedback(message) {
  const text = message?.payload?.answer_markdown || message?.content || '';
  return String(text).replace(/\s+/g, ' ').trim().slice(0, 1200);
}

function showFeedbackError(text) {
  if (!els.feedbackError) return;
  els.feedbackError.textContent = text || '';
  els.feedbackError.hidden = !text;
}

function setFeedbackRating(value) {
  const v = String(value || '5');
  if (els.feedbackRating) els.feedbackRating.value = v;
  els.feedbackRatingChips?.querySelectorAll('[data-rating]').forEach((btn) => {
    const on = btn.getAttribute('data-rating') === v;
    btn.classList.toggle('is-active', on);
    btn.setAttribute('aria-checked', on ? 'true' : 'false');
  });
}

function setFeedbackCategory(value) {
  const v = value || '其他';
  if (els.feedbackCategory) els.feedbackCategory.value = v;
  els.feedbackCategoryChips?.querySelectorAll('[data-category]').forEach((btn) => {
    const on = btn.getAttribute('data-category') === v;
    btn.classList.toggle('is-active', on);
    btn.setAttribute('aria-checked', on ? 'true' : 'false');
  });
}

function ensureFeedbackChips() {
  if (els.feedbackRatingChips && !els.feedbackRatingChips.dataset.ready) {
    els.feedbackRatingChips.innerHTML = [5, 4, 3, 2, 1].map((n) => (
      `<button type="button" class="composer-chip feedback-pick-chip" role="radio" data-rating="${n}" aria-checked="false" title="${FEEDBACK_RATING_LABELS[n]}">${n}<span class="feedback-pick-hint">${FEEDBACK_RATING_LABELS[n]}</span></button>`
    )).join('');
    els.feedbackRatingChips.dataset.ready = '1';
  }
  if (els.feedbackCategoryChips && !els.feedbackCategoryChips.dataset.ready) {
    els.feedbackCategoryChips.innerHTML = FEEDBACK_CATEGORIES.map((c) => (
      `<button type="button" class="composer-chip feedback-pick-chip" role="radio" data-category="${escapeHtml(c)}" aria-checked="false">${escapeHtml(c)}</button>`
    )).join('');
    els.feedbackCategoryChips.dataset.ready = '1';
  }
}

function openFeedbackModal(message, opts = {}) {
  if (!els.feedbackModal || !message) return;
  showFeedbackError('');
  ensureFeedbackChips();
  if (els.feedbackMessageId) els.feedbackMessageId.value = message.serverId || '';
  if (els.feedbackQuestion) els.feedbackQuestion.value = findQuestionForAssistant(message);
  if (els.feedbackAnswer) els.feedbackAnswer.value = answerTextForFeedback(message);
  setFeedbackRating(opts.fromDown ? '2' : '5');
  setFeedbackCategory('其他');
  if (els.feedbackComment) els.feedbackComment.value = '';
  const context = els.feedbackModal.querySelector('.feedback-context');
  if (context) context.open = false;
  els.feedbackModal.hidden = false;
  els.feedbackComment?.focus();
}

function closeFeedbackModal() {
  if (els.feedbackModal) els.feedbackModal.hidden = true;
  showFeedbackError('');
}

function showCaseError(text) {
  if (!els.caseError) return;
  els.caseError.textContent = text || '';
  els.caseError.hidden = !text;
}

function showMolecularEvidenceError(text) {
  if (!els.molecularEvidenceError) return;
  els.molecularEvidenceError.textContent = text || '';
  els.molecularEvidenceError.hidden = !text;
}

function openCaseModal() {
  showCaseError('');
  if (els.caseDataSource) els.caseDataSource.value = state.dataSource === 'nccn' ? 'nccn' : 'csco';
  if (els.caseModal) els.caseModal.hidden = false;
  els.caseText?.focus();
}

function closeCaseModal() {
  if (els.caseModal) els.caseModal.hidden = true;
  showCaseError('');
}

function openMolecularEvidenceModal() {
  showMolecularEvidenceError('');
  if (els.molecularEvidenceForm) els.molecularEvidenceForm.reset?.();
  if (els.molecularVariantsText) {
    els.molecularVariantsText.value = els.followUpInput?.value?.trim() || 'MYD88 p.L265P, CD79B p.Y196H';
  }
  if (els.molecularDisease) els.molecularDisease.value = 'DLBCL';
  if (els.molecularSampleType) els.molecularSampleType.value = 'tumor tissue';
  if (els.molecularProviderMode) els.molecularProviderMode.value = 'mock';
  if (els.molecularQuestion) els.molecularQuestion.value = '请输出 DLBCL 分子证据闭环结果，并提示安全边界。';
  if (els.molecularEvidenceModal) els.molecularEvidenceModal.hidden = false;
  els.molecularVariantsText?.focus();
}

function closeMolecularEvidenceModal() {
  if (els.molecularEvidenceModal) els.molecularEvidenceModal.hidden = true;
  showMolecularEvidenceError('');
}

function appendMolecularEvidenceResult({ queryLabel, payload }) {
  const leaf = state.messages.length ? state.messages[state.messages.length - 1] : null;
  const parentId = leaf && !leaf.pending ? leaf.id : null;
  const userNode = createNode({
    role: 'user',
    content: `分子证据查询：${queryLabel}`,
    parentId,
  });
  const assistant = createNode({
    role: 'assistant',
    content: payload.answer_markdown || '',
    parentId: userNode.id,
    payload,
    pending: false,
  });
  state.lastPayload = payload;
  rebuildActivePath();
  persistChatState();
  renderHistory();
  renderChat();
  return assistant;
}

function messageFromRow(node) {
  if (!node) return null;
  const idx = Number(node.dataset.msgIdx);
  return state.messages[idx] || getNode(node.dataset.nodeId);
}

function bindMessageActions() {
  els.chatLog.querySelectorAll('.msg-row').forEach((node) => {
    const msg = messageFromRow(node);
    if (!msg) return;

    node.querySelectorAll('[data-act]').forEach((btn) => {
      btn.addEventListener('click', async () => {
        const act = btn.dataset.act;

        if (act === 'prev-branch' || act === 'next-branch') {
          await switchBranch(msg, act === 'prev-branch' ? -1 : 1);
          return;
        }
        if (act === 'del-branch') {
          if (state.isSubmitting) return;
          const multi = siblingsOf(msg).length > 1;
          const tip = multi
            ? '删除此分支及其后续对话？其他版本会保留。'
            : (msg.role === 'user'
              ? '删除此问题及其后续对话？'
              : '删除此回答及其后续对话？');
          if (!confirm(tip)) return;
          await deleteBranch(msg);
          return;
        }

        if (msg.role === 'user') {
          if (act === 'copy-user') {
            try {
              await copyTextToClipboard(msg.content || '');
              flashActionIcon(btn, 'check', '已复制', ICON.copy, '复制', 1000);
            } catch {
              alert('复制失败，请手动选择文本复制');
            }
            return;
          }
          if (act === 'edit') {
            if (state.isSubmitting) return;
            Object.values(state.tree.nodesById).forEach((m) => { if (m.role === 'user') m.editing = false; });
            msg.editing = true;
            renderChat();
            return;
          }
          if (act === 'edit-cancel') {
            msg.editing = false;
            renderChat();
            return;
          }
          if (act === 'edit-send') {
            const input = node.querySelector('.user-edit-input');
            const next = String(input?.value || '').trim();
            if (!next) return;
            if (next === String(msg.content || '').trim()) {
              msg.editing = false;
              renderChat();
              return;
            }
            askQuestion(next, { editFromNodeId: msg.id });
            return;
          }
          return;
        }

        // assistant
        if (act === 'copy') {
          const text = msg.payload?.answer_markdown || msg.content || '';
          try {
            await copyTextToClipboard(text);
            flashActionIcon(btn, 'check', '已复制', ICON.copy, '复制', 1000);
          } catch {
            alert('复制失败，请手动选择文本复制');
          }
        } else if (act === 'regen') {
          if (state.isSubmitting) return;
          const userMsg = getNode(msg.parentId);
          if (userMsg?.role === 'user') {
            askQuestion(userMsg.content, { regenerate: true, userNodeId: userMsg.id });
          }
        } else if (act === 'up' || act === 'down') {
          const value = msg.feedback === act ? null : act;
          const serverId = msg.serverId || null;
          if (state.user && serverId) {
            const resp = await api(`/api/messages/${serverId}/feedback`, {
              method: 'POST',
              body: JSON.stringify({ value }),
            });
            if (!resp.ok) {
              alert('反馈提交失败，请稍后重试');
              return;
            }
          }
          msg.feedback = value;
          persistChatState();
          renderChat();
          if (act === 'down' && value === 'down') {
            openFeedbackModal(msg, { fromDown: true });
          }
        } else if (act === 'share') {
          const url = await createShareLink({ messageId: msg.serverId || null });
          if (!url) return;
          await copyShareLink(url, btn, ICON.share, '分享此回答');
        } else if (act === 'open-feedback') {
          openFeedbackModal(msg);
        } else if (act === 'open-evidence') {
          openEvidence(btn.dataset.msgId || msg.serverId || msg.id || '');
        }
      });
    });
  });
}

function setAskBtnMode(mode) {
  if (!els.askBtn) return;
  if (mode === 'stop') {
    els.askBtn.classList.add('is-stopping');
    els.askBtn.textContent = '■';
    els.askBtn.setAttribute('aria-label', '停止生成');
    els.askBtn.disabled = false;
  } else {
    els.askBtn.classList.remove('is-stopping');
    els.askBtn.textContent = '➤';
    els.askBtn.setAttribute('aria-label', '发送');
    els.askBtn.disabled = false;
  }
}

function stopGeneration() {
  if (state.abortController) state.abortController.abort();
}

function emptyAnswerPayload(text) {
  return {
    answer_markdown: text,
    answer_paragraphs: [text],
    sources: [],
    figures: [],
    attached_references: [],
    literature: [],
    reference_links: {},
    graph_triples: [],
  };
}

function finalizeStoppedAssistant(assistant) {
  // newChat() may have cleared tree after aborting; ignore stale assistants.
  if (!assistant || !getNode(assistant.id)) return;
  const partial = String(assistant.content || '').trim();
  if (assistant.pending || !partial) {
    assistant.pending = false;
    assistant.content = '已停止生成';
    assistant.payload = emptyAnswerPayload(assistant.content);
  } else {
    assistant.pending = false;
    if (!assistant.payload) {
      assistant.payload = emptyAnswerPayload(assistant.content);
    }
  }
  state.lastPayload = assistant.payload;
  rebuildActivePath();
  renderChat();
}

async function askQuestion(question, meta = {}) {
  const q = String(question || '').trim();
  if (!q || state.isSubmitting) return;
  state.isSubmitting = true;
  setAskBtnMode('stop');
  if (els.followUpInput) els.followUpInput.value = '';
  resizeComposer();

  let assistant = null;
  let userNode = null;
  let parentMessageId = null; // server id for API
  let regenerate = false;

  if (meta.editFromNodeId) {
    const oldUser = getNode(meta.editFromNodeId);
    if (!oldUser || oldUser.role !== 'user') {
      state.isSubmitting = false;
      setAskBtnMode('send');
      return;
    }
    oldUser.editing = false;
    const parent = getNode(oldUser.parentId);
    parentMessageId = parent?.serverId || null;
    userNode = createNode({
      role: 'user',
      content: q,
      parentId: oldUser.parentId,
    });
    assistant = createNode({
      role: 'assistant',
      content: '',
      parentId: userNode.id,
      pending: true,
    });
  } else if (meta.regenerate) {
    const user = getNode(meta.userNodeId) || (() => {
      const last = state.messages.at(-1);
      return last?.role === 'assistant' ? getNode(last.parentId) : null;
    })();
    if (!user || user.role !== 'user') {
      state.isSubmitting = false;
      setAskBtnMode('send');
      return;
    }
    regenerate = true;
    parentMessageId = user.serverId || null;
    userNode = user;
    assistant = createNode({
      role: 'assistant',
      content: '',
      parentId: user.id,
      pending: true,
    });
  } else {
    const leaf = state.messages.length ? state.messages[state.messages.length - 1] : null;
    const parentId = leaf && !leaf.pending ? leaf.id : null;
    parentMessageId = leaf && !leaf.pending ? (leaf.serverId || null) : null;
    userNode = createNode({
      role: 'user',
      content: q,
      parentId,
    });
    assistant = createNode({
      role: 'assistant',
      content: '',
      parentId: userNode.id,
      pending: true,
    });
  }

  rebuildActivePath();
  renderChat();

  if (state.abortController) state.abortController.abort();
  state.abortController = new AbortController();

  try {
    // Active path without pending bubbles; drop current user turn (sent as `question`).
    const history = state.messages
      .filter((m) => !m.pending)
      .slice(0, -1)
      .slice(-6)
      .map((m) => ({
        role: m.role,
        content: (m.content || m.payload?.answer_markdown || '').slice(0, 1200),
      }))
      .filter((m) => m.content && m.content.trim());
    const conversationId = isLocalConversationId(state.activeConversationId)
      ? null
      : (state.activeConversationId || null);
    const resp = await api('/api/ask', {
      method: 'POST',
      body: JSON.stringify({
        question: q,
        stream: true,
        trace: true,
        conversation_id: conversationId,
        history,
        parent_message_id: parentMessageId,
        regenerate,
        data_source: state.dataSource || 'nccn',
        enable_literature: !!state.enableLiterature,
      }),
      signal: state.abortController.signal,
    });
    if (!resp.ok) throw new Error(`HTTP ${resp.status}`);
    const ctype = resp.headers.get('content-type') || '';
    if (ctype.includes('text/event-stream') && resp.body) {
      await consumeSSE(resp, assistant, userNode);
    } else {
      const data = await resp.json();
      finalizeAssistant(assistant, data, userNode);
    }
  } catch (err) {
    if (err.name === 'AbortError') {
      finalizeStoppedAssistant(assistant);
    } else {
      assistant.pending = false;
      assistant.content = '请求失败，请稍后重试。';
      assistant.payload = emptyAnswerPayload(assistant.content);
      state.lastPayload = assistant.payload;
      state.lastQuestionText = q;
      rebuildActivePath();
      renderChat();
    }
  } finally {
    state.isSubmitting = false;
    setAskBtnMode('send');
    persistChatState();
    renderChat();
    if (state.user) await loadConversations();
    else renderHistory();
  }
}

async function consumeSSE(resp, assistant, userNode = null) {
  const reader = resp.body.getReader();
  const decoder = new TextDecoder('utf-8');
  let buffer = '';
  let answer = '';
  const answerEl = () => els.chatLog.querySelector('.msg-row.assistant:last-of-type .answer');
  const msgEl = () => els.chatLog.querySelector('.msg-row.assistant:last-of-type');

  const paintStatus = () => {
    if (!assistant.pending) return;
    const el = msgEl();
    if (!el) return;
    // Re-render only this pending bubble for live status steps.
    const idx = Number(el.dataset.msgIdx);
    if (Number.isFinite(idx)) {
      el.outerHTML = renderMessage(assistant, idx);
      bindMessageActions();
      els.chatLog.scrollTop = els.chatLog.scrollHeight;
    }
  };

  while (true) {
    const { done, value } = await reader.read();
    if (done) break;
    buffer += decoder.decode(value, { stream: true });
    const parts = buffer.split('\n\n');
    buffer = parts.pop() || '';
    for (const part of parts) {
      const line = part.split('\n').find((l) => l.startsWith('data: '));
      if (!line) continue;
      let event;
      try { event = JSON.parse(line.slice(6)); } catch { continue; }
      if (event.type === 'status') {
        if (!Array.isArray(assistant.statusSteps)) assistant.statusSteps = [];
        assistant.statusSteps.push({
          stage: event.stage || '',
          label: event.label || event.stage || '处理中…',
          detail: event.detail || {},
        });
        paintStatus();
      } else if (event.type === 'cite_context') {
        assistant.citePayload = {
          sources: event.sources || [],
          attached_references: event.attached_references || [],
        };
      } else if (event.type === 'token') {
        answer += event.text || '';
        assistant.content = answer;
        assistant.pending = false;
        const el = answerEl();
        const citeCtx = assistant.citePayload || state.lastPayload || {};
        if (el) el.innerHTML = decorateCitations(renderMarkdown(answer), citeCtx);
        else renderChat();
        els.chatLog.scrollTop = els.chatLog.scrollHeight;
      } else if (event.type === 'final') {
        finalizeAssistant(assistant, event.payload || {}, userNode);
        return;
      }
    }
  }
}

function beginCaseAnalysis({ question, dataSource }) {
  const leaf = state.messages.length ? state.messages[state.messages.length - 1] : null;
  const parentId = leaf && !leaf.pending ? leaf.id : null;
  const userNode = createNode({ role: 'user', content: `病例分析问题：${question}`, parentId });
  const assistant = createNode({
    role: 'assistant',
    content: '',
    parentId: userNode.id,
    pending: true,
  });
  assistant.dataSource = dataSource || state.dataSource;
  const progress = [
    { stage: 'case_parse', label: '正在解析病例信息' },
    { stage: 'clinical_extract', label: '提取诊断、治疗史和当前状态' },
    { stage: 'evidence_route', label: '匹配指南、相似病例和分子证据' },
    { stage: 'synthesis', label: '综合证据并形成结论' },
  ];
  assistant.statusSteps = [progress[0]];
  let progressIndex = 1;
  assistant.caseProgressTimer = window.setInterval(() => {
    if (!assistant.pending || progressIndex >= progress.length) {
      window.clearInterval(assistant.caseProgressTimer);
      assistant.caseProgressTimer = null;
      return;
    }
    assistant.statusSteps.push(progress[progressIndex]);
    progressIndex += 1;
    renderChat();
  }, 900);
  rebuildActivePath();
  renderChat();
  els.chatLog.scrollTop = els.chatLog.scrollHeight;
  return assistant;
}

function appendCaseAnalysisResult({ question, payload, dataSource, assistant = null }) {
  const target = assistant || beginCaseAnalysis({ question, dataSource });
  target.pending = false;
  if (target.caseProgressTimer) {
    window.clearInterval(target.caseProgressTimer);
    target.caseProgressTimer = null;
  }
  target.content = payload.answer_markdown || '';
  target.payload = payload;
  target.dataSource = dataSource || state.dataSource;
  state.lastPayload = payload;
  rebuildActivePath();
  persistChatState();
  renderHistory();
  renderChat();
}

function finalizeAssistant(assistant, payload, userNode = null) {
  if (!assistant || !getNode(assistant.id)) return;
  assistant.pending = false;
  if (payload && !payload.data_source) {
    payload.data_source = state.dataSource || 'nccn';
  }
  assistant.payload = payload;
  assistant.dataSource = payload?.data_source || state.dataSource;
  assistant.content = payload.answer_markdown || assistant.content || '';
  if (payload.assistant_message_id) {
    assistant.serverId = payload.assistant_message_id;
  }
  const user = userNode || getNode(assistant.parentId);
  if (user && payload.user_message_id) {
    user.serverId = payload.user_message_id;
  }
  if (payload.conversation_id) {
    if (state.user) {
      state.activeConversationId = payload.conversation_id;
    } else if (!isLocalConversationId(state.activeConversationId)) {
      // Guests keep local-* ids; ignore server ids if any.
      state.activeConversationId = state.activeConversationId || newLocalConversationId();
    }
  }
  state.lastPayload = payload;
  rebuildActivePath();
  persistChatState();
  renderChat();
}

function openToolsDrawer(kind, seedOverride = '') {
  const payload = state.lastPayload;
  if (!payload) { alert('请先完成一次问答'); return; }
  const overlay = document.createElement('div');
  overlay.className = 'drawer-overlay';
  let body = '';
  if (kind === 'trace') {
    body = `<pre style="white-space:pre-wrap;font-size:12px">${escapeHtml(JSON.stringify(payload.trace || {}, null, 2))}</pre>`;
  } else if (kind === 'sources') {
    body = (payload.sources || []).map((s, i) => `
      <div class="evidence-card"><strong>${escapeHtml(s.citation_label || s.printed_page_code || s.source_id || `Source ${i + 1}`)}</strong>
      <div class="muted small">${escapeHtml(s.source_label || s.page_type || '')}${s.locator ? ` · ${escapeHtml(s.locator)}` : ''}</div>
      ${s.subtitle ? `<div class="muted small" style="margin-top:4px">${escapeHtml(s.subtitle)}</div>` : ''}
      <div style="margin-top:8px">${escapeHtml((s.text || '').slice(0, 400))}</div></div>`).join('') || '<div class="muted">无证据</div>';
  } else if (kind === 'graph') {
    body = (payload.graph_triples || []).map((g, i) => `
      <div class="evidence-card">
        <div><button class="cite" data-cite="G" data-index="${i}">G${i + 1}</button> <strong>${escapeHtml(g.subject_name)}</strong> → ${escapeHtml(g.relation)} → <strong>${escapeHtml(g.object_name)}</strong></div>
        <div class="muted small">confidence ${Number(g.confidence || 0).toFixed(2)} · ${escapeHtml(g.evidence_kind || 'graph')}</div>
      </div>`).join('') || '<div class="muted">无图谱</div>';
  } else if (kind === 'neo4j') {
    const seeds = Array.isArray(payload.graph_seed_candidates) ? payload.graph_seed_candidates : [];
    const initialSeed = (seedOverride || seeds[0] || '').trim();
    body = `
      <div class="evidence-card">
        <div class="muted small">推荐 seed</div>
        <div id="neo4jSeedList" class="template-row" style="justify-content:flex-start; margin-top:10px;">
          ${seeds.map((s) => `<button class="template-pill" data-seed="${escapeHtml(String(s))}">${escapeHtml(String(s))}</button>`).join('') || '<span class="muted">暂无推荐 seed</span>'}
        </div>
        <div style="display:flex; gap:10px; margin-top:12px; align-items:center; flex-wrap:wrap;">
          <input id="neo4jSeedInput" value="${escapeHtml(initialSeed)}" placeholder="输入实体名 / 页面码" style="flex:1; min-width:220px; padding:10px 12px; border-radius:12px; border:1px solid rgba(0,0,0,.1); font:inherit;" />
          <button class="btn primary" id="loadNeo4jGraphBtn">加载图谱</button>
          <button class="btn" id="neo4jResetBtn">重置</button>
          <button class="btn" id="neo4jCenterBtn">居中</button>
          <button class="btn" id="neo4jZoomInBtn">放大</button>
          <button class="btn" id="neo4jZoomOutBtn">缩小</button>
        </div>
      </div>
      <div class="neo4j-shell graph-workbench">
        <aside id="neo4jFilterPanel" class="evidence-card graph-filter-panel">
          <div class="ref-title">图谱筛选</div>
          <div class="muted small graph-filter-hint">选择节点和关系类型，图谱会即时更新</div>
          <div class="graph-filter-group"><strong>节点类型</strong><div id="neo4jNodeFilters"></div></div>
          <div class="graph-filter-group"><strong>关系类型</strong><div id="neo4jRelationFilters"></div></div>
          <label class="graph-confidence">最小置信度 <output id="neo4jConfidenceValue">0.00</output>
            <input id="neo4jConfidenceFilter" type="range" min="0" max="1" step="0.05" value="0" />
          </label>
          <button class="btn" id="neo4jClearFiltersBtn">清除筛选</button>
        </aside>
        <div id="neo4jGraphCanvas" class="evidence-card graph-canvas">${escapeHtml('正在加载...')}</div>
        <aside id="neo4jSidePanel" class="evidence-card graph-detail-panel">
          <div class="ref-title" style="margin-bottom:10px">图谱概览</div>
          <div style="display:flex; gap:8px; margin-bottom:10px; flex-wrap:wrap;">
            <button class="btn" id="neo4jPathBtn">路径模式</button>
            <button class="btn" id="neo4jOverviewBtn">概览模式</button>
          </div>
          <div id="neo4jStats" class="muted small">加载后显示统计信息</div>
          <div id="neo4jNodeDetail" style="margin-top:14px"></div>
        </aside>
      </div>`;
  } else {
    body = (payload.figures || []).map((f, i) => renderFigureCard(f, `tool-${i}`)).join('') || '<div class="muted">无流程图</div>';
  }
  const drawerWide = kind === 'neo4j' ? ' drawer-panel-wide' : '';
  overlay.innerHTML = `
    <div class="drawer-panel${drawerWide}">
      <div class="drawer-header">
        <div style="display:flex;align-items:center;gap:8px;">
          ${kind === 'neo4j' ? '<button class="btn" id="neo4jBackTopBtn" title="返回" aria-label="返回" style="padding:8px 10px; min-width:40px; line-height:1; font-size:16px">←</button>' : ''}
          <strong>${escapeHtml(kind)}</strong>
        </div>
        <button class="btn" id="closeToolsDrawer">关闭</button>
      </div>
      <div class="drawer-content">${body}</div>
    </div>`;
  overlay.addEventListener('click', (e) => { if (e.target === overlay) overlay.remove(); });
  document.body.appendChild(overlay);
  document.getElementById('closeToolsDrawer')?.addEventListener('click', () => overlay.remove());
  overlay.querySelectorAll('[data-fig-open]').forEach((el) => {
    el.addEventListener('click', () => openLightbox(el.getAttribute('data-fig-open'), ''));
  });
  if (kind === 'neo4j') {
    const seedInput = overlay.querySelector('#neo4jSeedInput');
    const canvas = overlay.querySelector('#neo4jGraphCanvas');
    const loadBtn = overlay.querySelector('#loadNeo4jGraphBtn');
    const resetBtn = overlay.querySelector('#neo4jResetBtn');
    const centerBtn = overlay.querySelector('#neo4jCenterBtn');
    const zoomInBtn = overlay.querySelector('#neo4jZoomInBtn');
    const zoomOutBtn = overlay.querySelector('#neo4jZoomOutBtn');
    const backBtn = overlay.querySelector('#neo4jBackBtn');
    const backTopBtn = overlay.querySelector('#neo4jBackTopBtn');
    const homeBtn = overlay.querySelector('#neo4jHomeBtn');
    const pathBtn = overlay.querySelector('#neo4jPathBtn');
    const overviewBtn = overlay.querySelector('#neo4jOverviewBtn');
    const seedPills = overlay.querySelectorAll('[data-seed]');
    const statsEl = overlay.querySelector('#neo4jStats');
    const detailEl = overlay.querySelector('#neo4jNodeDetail');
    let currentSeed = '';
    let currentData = null;
    let currentScale = 1;
    let selectedNodeId = '';
    const historyStack = [];
    let mode = 'path';
    const filterState = { nodeTypes: null, relations: null, minConfidence: 0 };
    const nodeFiltersEl = overlay.querySelector('#neo4jNodeFilters');
    const relationFiltersEl = overlay.querySelector('#neo4jRelationFilters');
    const confidenceInput = overlay.querySelector('#neo4jConfidenceFilter');
    const confidenceValue = overlay.querySelector('#neo4jConfidenceValue');
    const renderFilterOptions = (data) => {
      const projected = projectClinicalGraph(data || {});
      const categories = [...new Set((projected.nodes || []).map((node) => graphNodeCategory(node.type, node.properties, node.id)))].sort();
      const relations = [...new Set((projected.edges || []).map((edge) => String(edge.label || edge.type || 'RELATED_TO')))].sort();
      if (!filterState.nodeTypes) filterState.nodeTypes = new Set(categories);
      if (!filterState.relations) filterState.relations = new Set(relations);
      const checkbox = (kind, value, checked) => `<label class="graph-filter-option"><input type="checkbox" data-filter-kind="${kind}" data-filter-value="${escapeHtml(value)}" ${checked ? 'checked' : ''}><span>${escapeHtml(value)}</span></label>`;
      if (nodeFiltersEl) nodeFiltersEl.innerHTML = categories.map((value) => checkbox('node', value, filterState.nodeTypes.has(value))).join('') || '<span class="muted small">暂无节点类型</span>';
      if (relationFiltersEl) relationFiltersEl.innerHTML = relations.map((value) => checkbox('relation', value, filterState.relations.has(value))).join('') || '<span class="muted small">暂无关系类型</span>';
      overlay.querySelectorAll('[data-filter-kind]').forEach((input) => input.addEventListener('change', () => {
        const target = input.dataset.filterKind === 'node' ? filterState.nodeTypes : filterState.relations;
        if (input.checked) target.add(input.dataset.filterValue); else target.delete(input.dataset.filterValue);
        paintCanvas();
      }));
    };
    const renderStats = (data) => {
      if (!statsEl || !data) return;
      const projected = projectClinicalGraph(data || {});
      const pNodes = projected.nodes || [];
      const pEdges = projected.edges || [];
      const typeCounts = pNodes.reduce((acc, n) => {
        const k = graphNodeCategory(n.type, n.properties, n.id);
        acc[k] = (acc[k] || 0) + 1;
        return acc;
      }, {});
      const relCounts = pEdges.reduce((acc, e) => {
        const k = String(e.label || e.type || 'EDGE');
        acc[k] = (acc[k] || 0) + 1;
        return acc;
      }, {});
      const centerLabel = pNodes.find((n) => String(n.id) === String(projected.center))?.displayLabel
        || projected.center
        || currentSeed
        || '';
      const pathCount = Array.isArray(window.__GF_GRAPH_FOCUS__) ? window.__GF_GRAPH_FOCUS__.length : 0;
      statsEl.innerHTML = `
        <div><strong>模式</strong> ${mode === 'path' ? '路径模式' : '概览模式'}</div>
        <div><strong>中心节点</strong> ${escapeHtml(String(centerLabel))}</div>
        <div><strong>概念节点</strong> ${pNodes.length} · <strong>临床关系</strong> ${pEdges.length}</div>
        <div><strong>高亮路径</strong> ${pathCount}</div>
        <div class="muted small" style="margin-top:6px">单击查看详情 · 双击展开邻域 · 点“返回”回退</div>
        <div style="margin-top:10px"><strong>节点类型</strong><br>${Object.entries(typeCounts).slice(0, 6).map(([k, v]) => `<span class="badge" style="margin-right:6px;margin-top:6px;display:inline-block">${escapeHtml(k)} ${v}</span>`).join('') || '<span class="muted">无</span>'}</div>
        <div style="margin-top:10px"><strong>关系类型</strong><br>${Object.entries(relCounts).slice(0, 8).map(([k, v]) => `<span class="badge" style="margin-right:6px;margin-top:6px;display:inline-block">${escapeHtml(k)} ${v}</span>`).join('') || '<span class="muted">无</span>'}</div>`;
    };
    const renderDetail = (node) => {
      if (!detailEl) return;
      if (!node) {
        detailEl.innerHTML = '<div class="muted">点击一个节点查看详情</div>';
        return;
      }
      const props = node.properties && typeof node.properties === 'object' ? node.properties : {};
      const preferKeys = ['name', 'title', 'relation', 'subject_name', 'object_name', 'evidence_text', 'text', 'ref_number', 'article_id', 'page_code', 'printed_page_code'];
      const entries = [];
      for (const k of preferKeys) {
        if (props[k] != null && String(props[k]).trim()) entries.push([k, props[k]]);
      }
      for (const [k, v] of Object.entries(props)) {
        if (preferKeys.includes(k) || k === 'original_ids') continue;
        if (entries.length >= 8) break;
        entries.push([k, v]);
      }
      const items = entries.map(([k, v]) => `<div><strong>${escapeHtml(k)}</strong>: ${escapeHtml(String(v).slice(0, 180))}</div>`).join('');
      detailEl.innerHTML = `
        <div class="ref-title">${escapeHtml(String(node.displayLabel || node.label || node.id || 'Node'))}</div>
        <div class="muted small">类型：${escapeHtml(String(node.type || ''))}</div>
        <div class="muted small">节点键：${escapeHtml(String(node.id || ''))}</div>
        <div style="margin-top:10px;display:flex;gap:8px;flex-wrap:wrap">
          <button class="btn primary" id="neo4jExpandNodeBtn">展开此节点</button>
        </div>
        <div style="margin-top:10px">${items || '<div class="muted">无属性</div>'}</div>`;
      detailEl.querySelector('#neo4jExpandNodeBtn')?.addEventListener('click', () => {
        navigateTo(node.displayLabel || node.id, 1, true);
      });
    };
    const paintCanvas = () => {
      if (!canvas || !currentData) return;
      const projected = projectClinicalGraph(currentData, Array.isArray(window.__GF_GRAPH_FOCUS__) ? window.__GF_GRAPH_FOCUS__ : []);
      selectedNodeId = selectedNodeId || projected.center || '';
      canvas.innerHTML = renderNeo4jGraph(currentData, selectedNodeId, filterState);
      canvas.style.transform = `scale(${currentScale})`;
      canvas.style.transformOrigin = 'top center';
      bindNeo4jGraphInteractions(
        canvas,
        (nodeId) => {
          selectedNodeId = nodeId;
          const p = projectClinicalGraph(currentData);
          const selected = (p.nodes || []).find((n) => String(n.id) === String(nodeId));
          paintCanvas();
          renderDetail(selected || null);
          renderStats(currentData);
        },
        (_nodeId, label) => {
          navigateTo(label || _nodeId, 1, true);
        },
      );
      const p = projectClinicalGraph(currentData);
      const selected = (p.nodes || []).find((n) => String(n.id) === String(selectedNodeId));
      renderDetail(selected || null);
      renderStats(currentData);
      if (backBtn) backBtn.disabled = historyStack.length === 0;
    };
    const renderFallbackGraph = (seedLabel = '') => {
      const fallback = payload.graph_triples || [];
      if (!fallback.length) {
        canvas.innerHTML = `<div class="muted" style="padding:16px">当前没有可用图谱数据。${seedLabel ? `（seed：${escapeHtml(seedLabel)}）` : ''}<br><span class="small">提示：请先让回答命中图谱证据，或在有 Neo4j 环境时再打开图谱工具。</span></div>`;
        return;
      }
      const center = seedLabel || fallback[0]?.subject_name || fallback[0]?.object_name || currentSeed || '';
      const nodes = [];
      const edges = [];
      const nodeMap = new Map();
      const addNode = (id, label, type = 'Concept') => {
        const key = String(id || label || 'node');
        if (nodeMap.has(key)) return nodeMap.get(key);
        const node = { id: key, label: label || key, displayLabel: label || key, type, properties: { name: label || key } };
        nodeMap.set(key, node);
        nodes.push(node);
        return node;
      };
      fallback.forEach((g, i) => {
        const s = addNode(`s-${i}-${g.subject_name || 'subject'}`, g.subject_name || 'Subject');
        const o = addNode(`o-${i}-${g.object_name || 'object'}`, g.object_name || 'Object');
        edges.push({
          id: `g-${i}`,
          source: s.id,
          target: o.id,
          label: g.relation || 'RELATED_TO',
          type: g.relation || 'RELATED_TO',
          properties: {
            confidence: g.confidence,
            evidence_text: g.evidence_text,
            validation_status: g.validation_status,
          },
        });
      });
      currentData = { center, nodes, edges };
      selectedNodeId = nodes[0]?.id || '';
      filterState.nodeTypes = null;
      filterState.relations = null;
      renderFilterOptions(currentData);
      paintCanvas();
      renderStats(currentData);
      renderDetail(nodes[0] || null);
      canvas.insertAdjacentHTML('afterbegin', '<div class="muted small" style="padding:12px 14px 0">当前使用回答内联图谱数据（本地回退模式）</div>');
    };
    const navigateTo = async (seed, depth = 1, pushHistory = false) => {
      if (!seedInput || !canvas) return;
      const next = String(seed || '').trim();
      if (!next) {
        renderFallbackGraph('');
        return;
      }
      if (pushHistory && currentSeed) historyStack.push({ seed: currentSeed, scale: currentScale, selectedNodeId });
      canvas.innerHTML = '<div class="muted" style="padding:16px">加载中...</div>';
      currentSeed = next;
      if (seedInput) seedInput.value = next;
      try {
        const depthOverride = mode === 'overview' ? Math.max(depth, 2) : depth;
        const limit = mode === 'overview' ? 120 : 60;
        const resp = await api(`/api/graph/neighborhood?seed=${encodeURIComponent(next)}&limit=${limit}&depth=${depthOverride}`, { method: 'GET' });
        const data = await resp.json();
        if (!resp.ok) throw new Error(formatApiDetail(data));
        currentData = data;
      filterState.nodeTypes = null;
        filterState.relations = null;
        renderFilterOptions(currentData);
        selectedNodeId = '';
        if (mode === 'path') {
          const first = (projectClinicalGraph(data).nodes || [])[0];
          if (first) selectedNodeId = first.id;
        }
        paintCanvas();
      } catch (err) {
        const msg = String(err?.message || 'unknown error');
        if (/NEO4J_PASSWORD is required|neo4j/i.test(msg)) {
          renderFallbackGraph(next);
          return;
        }
        canvas.innerHTML = `<div class="muted" style="padding:16px">加载失败：${escapeHtml(msg)}<br><span class="small">提示：请用临床实体名作 seed（DLBCL / Biopsy / TP53），不要点纯数字文献编号。</span></div>`;
      }
    };
    const goBack = () => {
      const prev = historyStack.pop();
      if (!prev) return;
      currentScale = prev.scale || 1;
      selectedNodeId = prev.selectedNodeId || '';
      void navigateTo(prev.seed, 1, false);
    };
    loadBtn?.addEventListener('click', () => navigateTo(seedInput?.value || '', 1, true));
    resetBtn?.addEventListener('click', () => { currentScale = 1; selectedNodeId = ''; historyStack.length = 0; navigateTo(currentSeed || (seedInput?.value || ''), 1, false); });
    centerBtn?.addEventListener('click', () => paintCanvas());
    homeBtn?.addEventListener('click', () => paintCanvas());
    backBtn?.addEventListener('click', goBack);
    backTopBtn?.addEventListener('click', goBack);
    pathBtn?.addEventListener('click', () => { mode = 'path'; navigateTo(currentSeed || seedInput?.value || '', 1, false); });
    overviewBtn?.addEventListener('click', () => { mode = 'overview'; navigateTo(currentSeed || seedInput?.value || '', 2, false); });
    zoomInBtn?.addEventListener('click', () => { currentScale = Math.min(1.8, currentScale + 0.1); if (canvas) canvas.style.transform = `scale(${currentScale})`; });
    zoomOutBtn?.addEventListener('click', () => { currentScale = Math.max(0.6, currentScale - 0.1); if (canvas) canvas.style.transform = `scale(${currentScale})`; });
    confidenceInput?.addEventListener('input', () => {
      filterState.minConfidence = Number(confidenceInput.value || 0);
      if (confidenceValue) confidenceValue.value = filterState.minConfidence.toFixed(2);
      paintCanvas();
    });
    overlay.querySelector('#neo4jClearFiltersBtn')?.addEventListener('click', () => {
      filterState.minConfidence = 0;
      if (confidenceInput) confidenceInput.value = '0';
      if (confidenceValue) confidenceValue.value = '0.00';
      renderFilterOptions(currentData || {});
      paintCanvas();
    });
    seedPills.forEach((pill) => pill.addEventListener('click', () => navigateTo(pill.dataset.seed || '', 1, true)));
    const payloadSeeds = Array.isArray(payload.graph_seed_candidates) ? payload.graph_seed_candidates.filter(Boolean) : [];
    if (payloadSeeds.length) {
      const seedList = overlay.querySelector('#neo4jSeedList');
      if (seedList) {
        seedList.innerHTML = payloadSeeds.map((s) => `<button class="template-pill" data-seed="${escapeHtml(String(s))}">${escapeHtml(String(s))}</button>`).join('');
        seedList.querySelectorAll('[data-seed]').forEach((pill) => pill.addEventListener('click', () => navigateTo(pill.dataset.seed || '', 1, true)));
      }
      if (seedInput && !seedInput.value.trim()) seedInput.value = payloadSeeds[0];
      void navigateTo(payloadSeeds[0], 1, false);
    } else {
      void navigateTo(seedInput?.value || '', 1, false);
    }
  }
}

// —— events ——
els.collapseSidebarBtn?.addEventListener('click', () => setSidebarCollapsed(true));
els.expandSidebarBtn?.addEventListener('click', () => setSidebarCollapsed(false));
els.sidebarBackdrop?.addEventListener('click', () => setSidebarCollapsed(true, { persist: false }));
els.newChatBtn?.addEventListener('click', () => newChat());
els.loginOpenBtn?.addEventListener('click', () => openAuthModal('login'));
els.authCloseBtn?.addEventListener('click', closeAuthModal);
// Only close when both press and release happen on the dimmed overlay
// (avoids closing when selecting text then releasing outside the card).
els.authModal?.addEventListener('mousedown', (e) => {
  state.authOverlayDown = e.target === els.authModal;
});
els.authModal?.addEventListener('mouseup', (e) => {
  if (state.authOverlayDown && e.target === els.authModal) closeAuthModal();
  state.authOverlayDown = false;
});
els.authToggleModeBtn?.addEventListener('click', () => {
  openAuthModal(state.authMode === 'login' ? 'register' : 'login');
});
els.authForgotBtn?.addEventListener('click', () => openAuthModal('reset'));
bindPasswordToggle(els.authPwToggle, els.authPassword);
bindPasswordToggle(els.authNewPwToggle, els.authNewPassword);
els.followUpInput?.addEventListener('input', () => resizeComposer());
els.dataSourceChip?.addEventListener('click', (e) => {
  e.stopPropagation();
  if (!els.dataSourceMenu) return;
  if (els.dataSourceMenu.hidden) openDataSourceMenu();
  else closeDataSourceMenu();
});
els.dataSourceMenu?.addEventListener('click', (e) => {
  const btn = e.target.closest('[data-source]');
  if (!btn || !els.dataSourceMenu.contains(btn)) return;
  e.stopPropagation();
  setDataSource(btn.getAttribute('data-source'), { animate: true });
  closeDataSourceMenu();
});
els.enableLiteratureChip?.addEventListener('click', () => {
  state.enableLiterature = saveEnableLiterature(!state.enableLiterature);
  syncLiteratureChip();
  if (state.enableLiterature) {
    pulseChipIcon(els.enableLiteratureChip?.querySelector('.chip-icon-globe'), 'is-spinning');
  }
});
document.addEventListener('click', (e) => {
  if (!els.dataSourceMenu || els.dataSourceMenu.hidden) return;
  if (els.dataSourceWrap?.contains(e.target)) return;
  closeDataSourceMenu();
});
document.addEventListener('keydown', (e) => {
  if (e.key === 'Escape') closeDataSourceMenu();
});
els.authForm?.addEventListener('submit', async (e) => {
  e.preventDefault();
  showAuthError('');
  const email = els.authEmail.value.trim();
  try {
    if (state.authMode === 'reset') {
      const newPassword = els.authNewPassword?.value || '';
      const resp = await api('/api/auth/reset-password', {
        method: 'POST',
        body: JSON.stringify({ email, new_password: newPassword }),
      });
      const data = await resp.json().catch(() => ({}));
      if (!resp.ok) {
        showAuthError(formatApiDetail(data));
        return;
      }
      setAuthHint(data.message || '密码已更新，请登录。');
      openAuthModal('login');
      setAuthHint(data.message || '密码已更新，请使用新密码登录。');
      return;
    }
    const body = { email, password: els.authPassword.value };
    const path = state.authMode === 'login' ? '/api/auth/login' : '/api/auth/register';
    const resp = await api(path, { method: 'POST', body: JSON.stringify(body) });
    const data = await resp.json().catch(() => ({}));
    if (!resp.ok) {
      showAuthError(formatApiDetail(data));
      return;
    }
    state.user = data;
    detachLocalActiveConversation();
    closeAuthModal();
    renderUserArea();
    await loadConversations();
    await restoreChatAfterLoad();
  } catch {
    showAuthError('网络错误');
  }
});

els.askBtn?.addEventListener('click', () => {
  if (state.isSubmitting) {
    stopGeneration();
    return;
  }
  askQuestion(els.followUpInput.value);
});
els.chatLog?.addEventListener('click', (e) => {
  const btn = e.target.closest('[data-act="open-feedback"]');
  if (!btn || !els.chatLog.contains(btn)) return;
  e.preventDefault();
  e.stopPropagation();
  const row = btn.closest('.msg-row');
  const msg = messageFromRow(row);
  if (msg?.role === 'assistant') openFeedbackModal(msg);
});
syncLiteratureChip();
syncDataSourceChip();
syncDataSourceMenu();
els.followUpInput?.addEventListener('keydown', (e) => {
  if (e.key === 'Enter' && !e.shiftKey) {
    e.preventDefault();
    if (state.isSubmitting) return;
    askQuestion(els.followUpInput.value);
  }
});

els.toolsBtn?.addEventListener('click', (e) => {
  e.stopPropagation();
  els.toolsMenu.hidden = !els.toolsMenu.hidden;
});
els.statsCloseBtn?.addEventListener('click', () => { if (els.statsModal) els.statsModal.hidden = true; });
els.caseOpenBtn?.addEventListener('click', openCaseModal);
els.caseCloseBtn?.addEventListener('click', closeCaseModal);
els.caseCancelBtn?.addEventListener('click', closeCaseModal);
els.caseForm?.addEventListener('submit', async (e) => {
  e.preventDefault();
  showCaseError('');
  const caseText = (els.caseText?.value || '').trim();
  const question = (els.caseQuestion?.value || '').trim() || '请结合指南分析该病例的诊疗路径和下一步建议。';
  const dataSource = els.caseDataSource?.value || state.dataSource || 'csco';
  if (caseText.length < 20) {
    showCaseError('请粘贴更完整的病例文本');
    els.caseText?.focus();
    return;
  }
  const submitBtn = els.caseForm.querySelector('button[type="submit"]');
  const oldText = submitBtn?.textContent || '开始分析';
  let pendingAssistant = null;
  if (submitBtn) {
    submitBtn.disabled = true;
    submitBtn.textContent = '分析中…';
  }
  try {
    closeCaseModal();
    pendingAssistant = beginCaseAnalysis({ question, dataSource });
    const resp = await api('/api/cases/analyze', {
      method: 'POST',
      body: JSON.stringify({ case_text: caseText, question, data_source: dataSource }),
    });
    const data = await resp.json().catch(() => ({}));
    if (!resp.ok) {
      if (pendingAssistant) {
        pendingAssistant.pending = false;
        if (pendingAssistant.caseProgressTimer) window.clearInterval(pendingAssistant.caseProgressTimer);
        pendingAssistant.content = formatApiDetail(data) || '病例分析失败';
        pendingAssistant.payload = emptyAnswerPayload(pendingAssistant.content);
        rebuildActivePath();
        renderChat();
      }
      showCaseError(formatApiDetail(data) || '病例分析失败');
      return;
    }
    const payload = data.qa_payload || {};
    payload.answer_markdown = [
      '## 临床问题',
      question,
      '',
      '## 病例结构化摘要',
      data.case_summary || '',
      '',
      '## 指南分析',
      data.answer_markdown || payload.answer_markdown || '',
    ].join('\n');
    payload.data_source = data.data_source || dataSource;
    appendCaseAnalysisResult({ question, payload, dataSource: payload.data_source, assistant: pendingAssistant });
  } catch {
    if (pendingAssistant) {
      pendingAssistant.pending = false;
      if (pendingAssistant.caseProgressTimer) window.clearInterval(pendingAssistant.caseProgressTimer);
      pendingAssistant.content = '病例分析失败，请稍后重试。';
      pendingAssistant.payload = emptyAnswerPayload(pendingAssistant.content);
      rebuildActivePath();
      renderChat();
    }
    showCaseError('网络错误，请稍后重试');
  } finally {
    if (submitBtn) {
      submitBtn.disabled = false;
      submitBtn.textContent = oldText;
    }
  }
});
els.statsBody?.addEventListener('click', async (e) => {
  const btn = e.target.closest('[data-feedback-act]');
  if (!btn) return;
  const act = btn.dataset.feedbackAct;
  if (act === 'export') {
    downloadFeedbackCsv(lastFeedbackList);
    return;
  }
  await openFeedbackList(feedbackFiltersFromModal());
});
els.statsBody?.addEventListener('keydown', async (e) => {
  if (e.key !== 'Enter' || !e.target.closest('[data-feedback-filter]')) return;
  e.preventDefault();
  await openFeedbackList(feedbackFiltersFromModal());
});
els.feedbackCloseBtn?.addEventListener('click', closeFeedbackModal);
els.feedbackCancelBtn?.addEventListener('click', closeFeedbackModal);
els.feedbackRatingChips?.addEventListener('click', (e) => {
  const btn = e.target.closest('[data-rating]');
  if (!btn || !els.feedbackRatingChips.contains(btn)) return;
  setFeedbackRating(btn.getAttribute('data-rating'));
});
els.feedbackCategoryChips?.addEventListener('click', (e) => {
  const btn = e.target.closest('[data-category]');
  if (!btn || !els.feedbackCategoryChips.contains(btn)) return;
  setFeedbackCategory(btn.getAttribute('data-category'));
});
els.feedbackForm?.addEventListener('submit', async (e) => {
  e.preventDefault();
  showFeedbackError('');
  const messageId = els.feedbackMessageId?.value || '';
  const comment = (els.feedbackComment?.value || '').trim();
  if (!comment) {
    showFeedbackError('请填写具体意见');
    els.feedbackComment?.focus();
    return;
  }
  const submitBtn = els.feedbackForm.querySelector('button[type="submit"]');
  const oldText = submitBtn?.textContent || '提交反馈';
  if (submitBtn) {
    submitBtn.disabled = true;
    submitBtn.textContent = '提交中…';
  }
  try {
    const resp = await api('/api/feedback', {
      method: 'POST',
      body: JSON.stringify({
        conversation_id: state.activeConversationId,
        message_id: messageId || null,
        question: els.feedbackQuestion?.value || '',
        answer: els.feedbackAnswer?.value || '',
        rating: Number(els.feedbackRating?.value || 5),
        category: els.feedbackCategory?.value || '其他',
        comment,
      }),
    });
    const data = await resp.json().catch(() => ({}));
    if (!resp.ok) {
      showFeedbackError(formatApiDetail(data) || '提交失败，请稍后重试');
      return;
    }
    closeFeedbackModal();
    alert('反馈已提交，感谢您的意见');
  } catch {
    showFeedbackError('网络错误，请稍后重试');
  } finally {
    if (submitBtn) {
      submitBtn.disabled = false;
      submitBtn.textContent = oldText;
    }
  }
});
document.addEventListener('click', () => { els.toolsMenu.hidden = true; });
els.toolsMenu?.addEventListener('click', async (e) => {
  const btn = e.target.closest('[data-tool]');
  if (!btn) return;
  els.toolsMenu.hidden = true;
  if (btn.dataset.tool === 'feedback-stats') {
    await openFeedbackStats();
    return;
  }
  if (btn.dataset.tool === 'feedback-list') {
    await openFeedbackList();
    return;
  }
  if (btn.dataset.tool === 'sources') {
    const lastAssistant = [...state.messages].reverse().find((m) => m.role === 'assistant' && m.payload);
    if (!lastAssistant) {
      alert('请先完成一次问答');
      return;
    }
    openEvidence(lastAssistant.serverId || lastAssistant.id || '');
    return;
  }
  openToolsDrawer(btn.dataset.tool);
});

els.evidenceDrawerCloseBtn?.addEventListener('click', closeEvidence);
els.evidenceBackdrop?.addEventListener('click', closeEvidence);
document.addEventListener('keydown', (e) => {
  if (e.key === 'Escape' && els.appRoot?.classList.contains('evidence-open')) closeEvidence();
});

if (els.shareChatBtn) {
  els.shareChatBtn.innerHTML = ICON.shareChat;
  els.shareChatBtn.addEventListener('click', async () => {
    const url = await createShareLink();
    if (!url) return;
    await copyShareLink(url, els.shareChatBtn, ICON.shareChat, '分享聊天');
  });
}

function molecularEvidenceHref() {
  const path = window.location.pathname || '/app/';
  const dir = path.endsWith('/') ? path : path.replace(/[^/]+$/, '');
  return `${dir}molecular-evidence.html`;
}
els.molecularEvidenceBtn?.addEventListener('click', (e) => {
  e.preventDefault();
  location.href = molecularEvidenceHref();
});
els.molecularEvidenceCloseBtn?.addEventListener('click', closeMolecularEvidenceModal);
els.molecularEvidenceCancelBtn?.addEventListener('click', closeMolecularEvidenceModal);
els.molecularEvidenceModal?.addEventListener('mousedown', (e) => {
  state.authOverlayDown = e.target === els.molecularEvidenceModal;
});
els.molecularEvidenceModal?.addEventListener('mouseup', (e) => {
  if (state.authOverlayDown && e.target === els.molecularEvidenceModal) closeMolecularEvidenceModal();
  state.authOverlayDown = false;
});
els.molecularEvidenceForm?.addEventListener('submit', async (e) => {
  e.preventDefault();
  showMolecularEvidenceError('');
  const variantsText = String(els.molecularVariantsText?.value || '').trim();
  if (!variantsText) {
    showMolecularEvidenceError('请输入变异文本');
    els.molecularVariantsText?.focus();
    return;
  }
  const submitBtn = els.molecularEvidenceForm.querySelector('button[type="submit"]');
  const oldText = submitBtn?.textContent || '查询';
  if (submitBtn) {
    submitBtn.disabled = true;
    submitBtn.textContent = '查询中…';
  }
  try {
    const resp = await api('/api/molecular-evidence/query', {
      method: 'POST',
      body: JSON.stringify({
        variants_text: variantsText,
        disease: els.molecularDisease?.value || 'DLBCL',
        sample_type: els.molecularSampleType?.value || 'tumor tissue',
        genome_build: (els.molecularGenomeBuild?.value || '').trim() || null,
        transcript: (els.molecularTranscript?.value || '').trim() || null,
        variant_type: (els.molecularVariantType?.value || '').trim() || null,
        question: (els.molecularQuestion?.value || '').trim() || null,
        provider_mode: els.molecularProviderMode?.value || 'mock',
      }),
    });
    const data = await resp.json().catch(() => ({}));
    if (!resp.ok) {
      showMolecularEvidenceError(formatApiDetail(data) || '查询失败');
      return;
    }
    closeMolecularEvidenceModal();
    appendMolecularEvidenceResult({
      queryLabel: variantsText,
      payload: data,
    });
  } catch {
    showMolecularEvidenceError('网络错误，请稍后重试');
  } finally {
    if (submitBtn) {
      submitBtn.disabled = false;
      submitBtn.textContent = oldText;
    }
  }
});

if (isMobileLayout()) {
  setSidebarCollapsed(true, { persist: false });
} else {
  setSidebarCollapsed(state.sidebarCollapsed);
}
mobileMQ.addEventListener('change', (e) => {
  if (e.matches) {
    setSidebarCollapsed(true, { persist: false });
  } else {
    setSidebarCollapsed(localStorage.getItem('gf_sidebar_collapsed') === '1');
    if (els.sidebarBackdrop) els.sidebarBackdrop.hidden = true;
  }
});
resizeComposer();
renderChat();
refreshMe();

// Deep link from the molecular evidence page: ?q=... prefills the composer
// (never auto-sends — the doctor reviews the question first).
(function applyQuestionDeepLink() {
  const params = new URLSearchParams(location.search || '');
  const q = (params.get('q') || '').trim();
  if (!q || !els.followUpInput) return;
  els.followUpInput.value = q;
  resizeComposer();
  els.followUpInput.focus();
})();
