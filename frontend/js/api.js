// ── API Configuration ──────────────────────────────────────────────────────
const API_BASE = 'http://localhost:8000/api';

// ── Token helpers ──────────────────────────────────────────────────────────
const Auth = {
  getToken: () => localStorage.getItem('access_token'),
  getRefresh: () => localStorage.getItem('refresh_token'),
  getApiKey: () => localStorage.getItem('api_key'),
  setTokens: (access, refresh) => {
    localStorage.setItem('access_token', access);
    localStorage.setItem('refresh_token', refresh);
  },
  setApiKey: (key) => localStorage.setItem('api_key', key),
  clear: () => {
    localStorage.removeItem('access_token');
    localStorage.removeItem('refresh_token');
    localStorage.removeItem('api_key');
    localStorage.removeItem('user');
  },
  getUser: () => {
    try { return JSON.parse(localStorage.getItem('user')); } catch { return null; }
  },
  setUser: (u) => localStorage.setItem('user', JSON.stringify(u)),
  isLoggedIn: () => !!localStorage.getItem('access_token'),
};

// ── Core fetch wrapper ─────────────────────────────────────────────────────
async function apiFetch(path, options = {}, withApiKey = false) {
  const headers = {
    'Content-Type': 'application/json',
    ...options.headers,
  };

  const token = Auth.getToken();
  if (token) headers['Authorization'] = `Bearer ${token}`;

  if (withApiKey) {
    const key = Auth.getApiKey();
    if (key) headers['X-API-Key'] = key;
  }

  let res = await fetch(`${API_BASE}${path}`, { ...options, headers });

  // Auto-refresh on 401
  if (res.status === 401 && Auth.getRefresh()) {
    const refreshed = await tryRefresh();
    if (refreshed) {
      headers['Authorization'] = `Bearer ${Auth.getToken()}`;
      res = await fetch(`${API_BASE}${path}`, { ...options, headers });
    } else {
      Auth.clear();
      window.location.href = '/pages/login.html';
      return;
    }
  }

  const data = await res.json().catch(() => ({}));
  if (!res.ok) throw new ApiError(res.status, data.detail || 'Request failed');
  return data;
}

async function tryRefresh() {
  try {
    const res = await fetch(`${API_BASE}/auth/refresh`, {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ refresh_token: Auth.getRefresh() }),
    });
    if (!res.ok) return false;
    const data = await res.json();
    Auth.setTokens(data.access_token, data.refresh_token);
    return true;
  } catch { return false; }
}

class ApiError extends Error {
  constructor(status, message) {
    super(message);
    this.status = status;
  }
}

// ── API Endpoints ──────────────────────────────────────────────────────────
const api = {
  // Auth
  register: (data) => apiFetch('/auth/register', { method: 'POST', body: JSON.stringify(data) }),
  login: async (data) => {
    const res = await apiFetch('/auth/login', { method: 'POST', body: JSON.stringify(data) });
    Auth.setTokens(res.access_token, res.refresh_token);
    const user = await api.me();
    Auth.setUser(user);
    return user;
  },
  me: () => apiFetch('/auth/me'),
  updateMe: (data) => apiFetch('/auth/me', { method: 'PUT', body: JSON.stringify(data) }),
  logout: () => { Auth.clear(); window.location.href = '/pages/login.html'; },

  // Subscription
  getPlans: () => apiFetch('/subscription/plans'),
  getMySubscription: () => apiFetch('/subscription/my'),
  subscribe: (plan, days = 30) => apiFetch('/subscription/subscribe', {
    method: 'POST', body: JSON.stringify({ plan, duration_days: days })
  }),
  cancelSubscription: () => apiFetch('/subscription/cancel', { method: 'POST' }),

  // API Keys
  generateApiKey: (name) => apiFetch('/api-keys/generate', { method: 'POST', body: JSON.stringify({ name }) }),
  listApiKeys: () => apiFetch('/api-keys/'),
  revokeApiKey: (id) => apiFetch(`/api-keys/${id}`, { method: 'DELETE' }),

  // Content
  listContent: (params = {}) => {
    const q = new URLSearchParams(params).toString();
    return apiFetch(`/content/${q ? '?' + q : ''}`);
  },
  getContent: (id) => apiFetch(`/content/${id}`),
  uploadContent: (formData) => {
    const token = Auth.getToken();
    return fetch(`${API_BASE}/content/upload`, {
      method: 'POST',
      headers: { 'Authorization': `Bearer ${token}` },
      body: formData,
    }).then(async r => {
      const d = await r.json();
      if (!r.ok) throw new ApiError(r.status, d.detail || 'Upload failed');
      return d;
    });
  },
  updateContent: (id, data) => apiFetch(`/content/${id}`, { method: 'PUT', body: JSON.stringify(data) }),
  deleteContent: (id) => apiFetch(`/content/${id}`, { method: 'DELETE' }),

  // Streaming (requires JWT + API key)
  streamVideoUrl: (id) => `${API_BASE}/stream/video/${id}`,
  streamMusicUrl: (id) => `${API_BASE}/stream/music/${id}`,
  updateProgress: (contentId, progressSeconds, completed = false) =>
    apiFetch(`/stream/progress?content_id=${contentId}&progress_seconds=${progressSeconds}&completed=${completed}`,
      { method: 'PUT' }, true),

  // Profile
  getHistory: () => apiFetch('/profile/history'),
  deleteHistory: (id) => apiFetch(`/profile/history/${id}`, { method: 'DELETE' }),
  getFavorites: () => apiFetch('/profile/favorites'),
  addFavorite: (id) => apiFetch(`/profile/favorites/${id}`, { method: 'POST' }),
  removeFavorite: (id) => apiFetch(`/profile/favorites/${id}`, { method: 'DELETE' }),

  // Admin
  adminStats: () => apiFetch('/admin/stats'),
  adminUsers: () => apiFetch('/admin/users'),
  adminContent: () => apiFetch('/admin/content'),
  toggleUser: (id) => apiFetch(`/admin/users/${id}/toggle-active`, { method: 'POST' }),
};

// ── Toast notifications ────────────────────────────────────────────────────
function showToast(message, type = 'info') {
  let container = document.getElementById('toast-container');
  if (!container) {
    container = document.createElement('div');
    container.id = 'toast-container';
    document.body.appendChild(container);
  }
  const icons = { success: '✓', error: '✕', info: 'ℹ' };
  const toast = document.createElement('div');
  toast.className = `toast toast-${type}`;
  toast.innerHTML = `<span>${icons[type] || 'ℹ'}</span> ${message}`;
  container.appendChild(toast);
  setTimeout(() => { toast.style.opacity = '0'; setTimeout(() => toast.remove(), 300); }, 3500);
}

// ── Route guard ────────────────────────────────────────────────────────────
function requireAuth() {
  if (!Auth.isLoggedIn()) {
    window.location.href = '/pages/login.html';
    return false;
  }
  return true;
}

function requireAdmin() {
  const user = Auth.getUser();
  if (!user || user.role !== 'admin') {
    window.location.href = '/pages/dashboard.html';
    return false;
  }
  return true;
}

// ── Navbar builder ─────────────────────────────────────────────────────────
function buildNavbar(activePage = '') {
  const user = Auth.getUser();
  const isAdmin = user?.role === 'admin';

  const navLinks = [
    { href: 'dashboard.html', label: 'Dashboard', icon: '⊞', key: 'dashboard' },
    { href: 'browse.html', label: 'Browse', icon: '▤', key: 'browse' },
    { href: 'subscription.html', label: 'Plans', icon: '★', key: 'subscription' },
    ...(isAdmin ? [{ href: 'admin.html', label: 'Admin', icon: '⚙', key: 'admin' }] : []),
  ];

  return `
  <nav class="navbar">
    <a href="dashboard.html" class="navbar-brand">
      <div class="brand-icon">▶</div>
      <span>Arctic<span>Stream</span></span>
    </a>
    <ul class="navbar-nav">
      ${navLinks.map(l => `
        <li><a href="${l.href}" class="nav-link ${activePage === l.key ? 'active' : ''}">
          <span>${l.icon}</span> ${l.label}
        </a></li>
      `).join('')}
    </ul>
    <div class="navbar-actions">
      <a href="profile.html" class="nav-avatar" title="${user?.username || 'Profile'}">
        ${(user?.full_name || user?.username || 'U')[0].toUpperCase()}
      </a>
      <button onclick="api.logout()" class="btn btn-ghost btn-sm">Sign out</button>
    </div>
  </nav>
  <div id="toast-container"></div>`;
}

// ── Helpers ────────────────────────────────────────────────────────────────
function planBadge(plan) {
  const map = { free: 'badge-free', basic: 'badge-basic', premium: 'badge-premium' };
  return `<span class="content-badge ${map[plan] || ''}">${plan}</span>`;
}

function formatDuration(seconds) {
  if (!seconds) return '—';
  const m = Math.floor(seconds / 60), s = seconds % 60;
  return m > 60 ? `${Math.floor(m / 60)}h ${m % 60}m` : `${m}m ${s}s`;
}

function formatDate(dateStr) {
  return dateStr ? new Date(dateStr).toLocaleDateString('en-IN', { year: 'numeric', month: 'short', day: 'numeric' }) : '—';
}

function typeIcon(type) {
  return type === 'music' ? '🎵' : type === 'series' ? '📺' : '🎬';
}
