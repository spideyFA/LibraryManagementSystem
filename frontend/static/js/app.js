/**
 * LibraryOS — Frontend Application
 * Vanilla JS SPA communicating with the FastAPI backend.
 */

const API = 'http://localhost:8000';

// ── State ────────────────────────────────────────────────────────────────────
const state = {
  books: [],
  members: [],
  loans: [],
  currentSection: 'dashboard',
  editingBookId: null,
  editingMemberId: null,
};

// ── API helpers ───────────────────────────────────────────────────────────────
async function apiFetch(path, options = {}) {
  try {
    const res = await fetch(API + path, {
      headers: { 'Content-Type': 'application/json' },
      ...options,
    });
    const json = await res.json();
    if (!res.ok) throw new Error(json.detail || 'Request failed');
    return json;
  } catch (err) {
    throw err;
  }
}

// ── Toast ─────────────────────────────────────────────────────────────────────
function showToast(message, type = 'info') {
  const container = document.getElementById('toastContainer');
  const icons = { success: '✓', error: '✗', info: 'ℹ' };
  const toast = document.createElement('div');
  toast.className = `toast ${type}`;
  toast.innerHTML = `<span>${icons[type] || 'ℹ'}</span> ${message}`;
  container.appendChild(toast);
  setTimeout(() => { toast.style.opacity = '0'; toast.style.transform = 'translateX(100%)'; toast.style.transition = '0.3s'; setTimeout(() => toast.remove(), 300); }, 3500);
}

// ── Navigation ────────────────────────────────────────────────────────────────
function navigate(section) {
  document.querySelectorAll('.nav-item').forEach(el => el.classList.remove('active'));
  document.querySelectorAll('.page-section').forEach(el => el.classList.remove('active'));
  document.querySelector(`[data-section="${section}"]`)?.classList.add('active');
  document.getElementById(`section-${section}`)?.classList.add('active');
  state.currentSection = section;

  const loaders = {
    dashboard: loadDashboard,
    books: loadBooks,
    members: loadMembers,
    loans: loadLoans,
  };
  loaders[section]?.();
}

// ── Dashboard ─────────────────────────────────────────────────────────────────
async function loadDashboard() {
  try {
    const [booksRes, membersRes, loansRes, statsRes] = await Promise.all([
      apiFetch('/api/books/?limit=1'),
      apiFetch('/api/members/?limit=1'),
      apiFetch('/api/loans/'),
      apiFetch('/api/loans/stats'),
    ]);

    document.getElementById('stat-books').textContent   = booksRes.pagination?.total ?? 0;
    document.getElementById('stat-members').textContent = membersRes.pagination?.total ?? 0;
    document.getElementById('stat-active').textContent  = statsRes.data?.active_loans ?? 0;
    document.getElementById('stat-overdue').textContent = statsRes.data?.overdue_loans ?? 0;

    // Recent activity
    const loans = loansRes.data?.slice(0, 5) ?? [];
    const tbody = document.getElementById('recent-loans');
    if (!loans.length) {
      tbody.innerHTML = `<tr class="loading-row"><td colspan="5"><div class="empty-state"><div class="empty-icon">📭</div><p>No loans yet.</p></div></td></tr>`;
      return;
    }
    tbody.innerHTML = loans.map(l => `
      <tr>
        <td>${esc(l.book_title)}</td>
        <td>${esc(l.member_name)}</td>
        <td>${formatDate(l.borrowed_at)}</td>
        <td>${formatDate(l.due_date)}</td>
        <td>${statusBadge(l.status)}</td>
      </tr>
    `).join('');
  } catch (err) {
    showToast('Could not load dashboard: ' + err.message, 'error');
  }
}

// ── Books ─────────────────────────────────────────────────────────────────────
async function loadBooks(query = '') {
  const tbody = document.getElementById('books-tbody');
  tbody.innerHTML = `<tr class="loading-row"><td colspan="7"><span class="spinner"></span> Loading books…</td></tr>`;
  try {
    const endpoint = query ? `/api/books/search?q=${encodeURIComponent(query)}` : '/api/books/?limit=50';
    const res = await apiFetch(endpoint);
    const books = Array.isArray(res.data) ? res.data : [];
    state.books = books;

    if (!books.length) {
      tbody.innerHTML = `<tr><td colspan="7"><div class="empty-state"><div class="empty-icon">📚</div><p>No books found.</p></div></td></tr>`;
      return;
    }

    tbody.innerHTML = books.map(b => `
      <tr>
        <td><strong style="color:var(--cream)">${esc(b.title)}</strong><br><small style="color:var(--text-dim)">${esc(b.isbn)}</small></td>
        <td>${esc(b.author)}</td>
        <td><span class="badge badge-dim">${esc(b.genre)}</span></td>
        <td>${b.year_published}</td>
        <td>
          <span class="badge ${b.is_available ? 'badge-green' : 'badge-red'}">
            ${b.available_copies}/${b.total_copies}
          </span>
        </td>
        <td>${b.is_available ? '<span class="badge badge-green">Available</span>' : '<span class="badge badge-red">Unavailable</span>'}</td>
        <td>
          <div style="display:flex;gap:6px;">
            <button class="btn btn-ghost btn-sm" onclick="openEditBook('${b.id}')">Edit</button>
            <button class="btn btn-danger btn-sm" onclick="deleteBook('${b.id}', '${esc(b.title)}')">Del</button>
          </div>
        </td>
      </tr>
    `).join('');
  } catch (err) {
    tbody.innerHTML = `<tr class="loading-row"><td colspan="7">Error: ${err.message}</td></tr>`;
  }
}

function openAddBook() {
  state.editingBookId = null;
  document.getElementById('bookModalTitle').textContent = 'Add New Book';
  document.getElementById('bookForm').reset();
  openModal('bookModal');
}

async function openEditBook(id) {
  const book = state.books.find(b => b.id === id);
  if (!book) return;
  state.editingBookId = id;
  document.getElementById('bookModalTitle').textContent = 'Edit Book';
  document.getElementById('book-title').value   = book.title;
  document.getElementById('book-author').value  = book.author;
  document.getElementById('book-year').value    = book.year_published;
  document.getElementById('book-isbn').value    = book.isbn;
  document.getElementById('book-genre').value   = book.genre;
  document.getElementById('book-copies').value  = book.total_copies;
  openModal('bookModal');
}

async function saveBook() {
  const payload = {
    title: document.getElementById('book-title').value,
    author: document.getElementById('book-author').value,
    year_published: parseInt(document.getElementById('book-year').value),
    isbn: document.getElementById('book-isbn').value,
    genre: document.getElementById('book-genre').value || 'General',
    total_copies: parseInt(document.getElementById('book-copies').value) || 1,
  };

  try {
    if (state.editingBookId) {
      await apiFetch(`/api/books/${state.editingBookId}`, { method: 'PUT', body: JSON.stringify(payload) });
      showToast('Book updated!', 'success');
    } else {
      await apiFetch('/api/books/', { method: 'POST', body: JSON.stringify(payload) });
      showToast('Book added!', 'success');
    }
    closeModal('bookModal');
    loadBooks();
  } catch (err) {
    showToast(err.message, 'error');
  }
}

async function deleteBook(id, title) {
  if (!confirm(`Delete "${title}"? This cannot be undone.`)) return;
  try {
    await apiFetch(`/api/books/${id}`, { method: 'DELETE' });
    showToast('Book deleted', 'success');
    loadBooks();
  } catch (err) {
    showToast(err.message, 'error');
  }
}

// ── Members ───────────────────────────────────────────────────────────────────
async function loadMembers(query = '') {
  const tbody = document.getElementById('members-tbody');
  tbody.innerHTML = `<tr class="loading-row"><td colspan="6"><span class="spinner"></span> Loading members…</td></tr>`;
  try {
    const endpoint = query ? `/api/members/search?q=${encodeURIComponent(query)}` : '/api/members/?limit=50';
    const res = await apiFetch(endpoint);
    const members = Array.isArray(res.data) ? res.data : [];
    state.members = members;

    if (!members.length) {
      tbody.innerHTML = `<tr><td colspan="6"><div class="empty-state"><div class="empty-icon">👥</div><p>No members found.</p></div></td></tr>`;
      return;
    }

    tbody.innerHTML = members.map(m => `
      <tr>
        <td><strong style="color:var(--cream)">${esc(m.name)}</strong></td>
        <td style="color:var(--text-dim);font-size:0.8rem">${esc(m.email)}</td>
        <td>${m.membership_type === 'premium' ? '<span class="badge badge-amber">⭐ Premium</span>' : '<span class="badge badge-dim">Regular</span>'}</td>
        <td>${m.borrow_limit} books</td>
        <td>${m.is_active ? '<span class="badge badge-green">Active</span>' : '<span class="badge badge-red">Inactive</span>'}</td>
        <td>
          <div style="display:flex;gap:6px;">
            <button class="btn btn-ghost btn-sm" onclick="openEditMember('${m.id}')">Edit</button>
            <button class="btn btn-danger btn-sm" onclick="deleteMember('${m.id}', '${esc(m.name)}')">Del</button>
          </div>
        </td>
      </tr>
    `).join('');
  } catch (err) {
    tbody.innerHTML = `<tr class="loading-row"><td colspan="6">Error: ${err.message}</td></tr>`;
  }
}

function openAddMember() {
  state.editingMemberId = null;
  document.getElementById('memberModalTitle').textContent = 'Register Member';
  document.getElementById('memberForm').reset();
  openModal('memberModal');
}

async function openEditMember(id) {
  const m = state.members.find(m => m.id === id);
  if (!m) return;
  state.editingMemberId = id;
  document.getElementById('memberModalTitle').textContent = 'Edit Member';
  document.getElementById('member-name').value  = m.name;
  document.getElementById('member-email').value = m.email;
  document.getElementById('member-phone').value = m.phone;
  document.getElementById('member-type').value  = m.membership_type;
  openModal('memberModal');
}

async function saveMember() {
  const payload = {
    name:            document.getElementById('member-name').value,
    email:           document.getElementById('member-email').value,
    phone:           document.getElementById('member-phone').value,
    membership_type: document.getElementById('member-type').value,
  };

  try {
    if (state.editingMemberId) {
      await apiFetch(`/api/members/${state.editingMemberId}`, { method: 'PUT', body: JSON.stringify(payload) });
      showToast('Member updated!', 'success');
    } else {
      await apiFetch('/api/members/', { method: 'POST', body: JSON.stringify(payload) });
      showToast('Member registered!', 'success');
    }
    closeModal('memberModal');
    loadMembers();
  } catch (err) {
    showToast(err.message, 'error');
  }
}

async function deleteMember(id, name) {
  if (!confirm(`Remove member "${name}"?`)) return;
  try {
    await apiFetch(`/api/members/${id}`, { method: 'DELETE' });
    showToast('Member removed', 'success');
    loadMembers();
  } catch (err) {
    showToast(err.message, 'error');
  }
}

// ── Loans ─────────────────────────────────────────────────────────────────────
async function loadLoans() {
  const tbody = document.getElementById('loans-tbody');
  tbody.innerHTML = `<tr class="loading-row"><td colspan="7"><span class="spinner"></span> Loading loans…</td></tr>`;
  try {
    const res = await apiFetch('/api/loans/');
    const loans = Array.isArray(res.data) ? res.data : [];
    state.loans = loans;

    if (!loans.length) {
      tbody.innerHTML = `<tr><td colspan="7"><div class="empty-state"><div class="empty-icon">📋</div><p>No loans yet.</p></div></td></tr>`;
      return;
    }

    tbody.innerHTML = loans.map(l => {
      const fine = l.fine_amount > 0
        ? `<span class="fine-amount has-fine">$${l.fine_amount.toFixed(2)}</span>`
        : `<span class="fine-amount no-fine">—</span>`;
      return `
        <tr>
          <td>${esc(l.book_title)}</td>
          <td>${esc(l.member_name)}</td>
          <td>${formatDate(l.borrowed_at)}</td>
          <td>${formatDate(l.due_date)}</td>
          <td>${fine}</td>
          <td>${statusBadge(l.status)}</td>
          <td>
            ${l.status === 'active'
              ? `<button class="btn btn-primary btn-sm" onclick="returnBook('${l.id}', '${esc(l.book_title)}')">Return</button>`
              : `<span style="color:var(--text-faint);font-size:0.8rem">Returned</span>`}
          </td>
        </tr>
      `;
    }).join('');
  } catch (err) {
    tbody.innerHTML = `<tr class="loading-row"><td colspan="7">Error: ${err.message}</td></tr>`;
  }
}

async function openBorrowModal() {
  // Populate selects
  const bookSel   = document.getElementById('loan-book');
  const memberSel = document.getElementById('loan-member');
  bookSel.innerHTML   = '<option value="">Loading books…</option>';
  memberSel.innerHTML = '<option value="">Loading members…</option>';

  const [bRes, mRes] = await Promise.all([
    apiFetch('/api/books/available'),
    apiFetch('/api/members/?limit=100'),
  ]);
  const books   = bRes.data ?? [];
  const members = mRes.data ?? [];

  bookSel.innerHTML = books.length
    ? books.map(b => `<option value="${b.id}">${b.title} — ${b.author} (${b.available_copies} left)</option>`).join('')
    : '<option value="">No books available</option>';

  memberSel.innerHTML = members.length
    ? members.map(m => `<option value="${m.id}">${m.name} (${m.membership_type})</option>`).join('')
    : '<option value="">No members</option>';

  openModal('loanModal');
}

async function saveLoan() {
  const payload = {
    book_id:   document.getElementById('loan-book').value,
    member_id: document.getElementById('loan-member').value,
  };
  if (!payload.book_id || !payload.member_id) {
    showToast('Please select a book and a member.', 'error');
    return;
  }
  try {
    const res = await apiFetch('/api/loans/borrow', { method: 'POST', body: JSON.stringify(payload) });
    showToast(res.message || 'Book borrowed!', 'success');
    closeModal('loanModal');
    loadLoans();
  } catch (err) {
    showToast(err.message, 'error');
  }
}

async function returnBook(loanId, title) {
  if (!confirm(`Return "${title}"?`)) return;
  try {
    const res = await apiFetch(`/api/loans/return/${loanId}`, { method: 'PUT' });
    showToast(res.message || 'Book returned!', 'success');
    loadLoans();
  } catch (err) {
    showToast(err.message, 'error');
  }
}

// ── Modals ────────────────────────────────────────────────────────────────────
function openModal(id)  { document.getElementById(id).classList.add('open'); }
function closeModal(id) { document.getElementById(id).classList.remove('open'); }

// ── Helpers ───────────────────────────────────────────────────────────────────
function esc(str) {
  if (!str) return '';
  return String(str).replace(/&/g,'&amp;').replace(/</g,'&lt;').replace(/>/g,'&gt;').replace(/"/g,'&quot;');
}

function formatDate(isoStr) {
  if (!isoStr) return '—';
  const d = new Date(isoStr);
  return d.toLocaleDateString('en-US', { month: 'short', day: 'numeric', year: 'numeric' });
}

function statusBadge(status) {
  const map = {
    active:   '<span class="badge badge-blue">Active</span>',
    returned: '<span class="badge badge-green">Returned</span>',
    overdue:  '<span class="badge badge-red">Overdue</span>',
  };
  return map[status] ?? `<span class="badge badge-dim">${status}</span>`;
}

// ── Health Check ──────────────────────────────────────────────────────────────
async function checkHealth() {
  const dot = document.getElementById('statusDot');
  const label = document.getElementById('statusLabel');
  try {
    await apiFetch('/health');
    dot.className = 'status-dot';
    label.textContent = 'API Connected';
  } catch {
    dot.className = 'status-dot offline';
    label.textContent = 'API Offline';
  }
}

// ── Init ──────────────────────────────────────────────────────────────────────
document.addEventListener('DOMContentLoaded', () => {
  checkHealth();
  navigate('dashboard');
  setInterval(checkHealth, 30000);
});
