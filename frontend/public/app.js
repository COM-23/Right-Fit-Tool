// Global Error Protection
window.onerror = function (msg, url, line, col, error) {
  console.warn("Global UI caught:", msg, "at line", line, col, error);
  return false;
};

// Global State
let currentStage = 'INTAKE'; // 'INTAKE' or 'DOSSIER'
let currentStudentId = null;
let currentStudent = null;
let allRecommendations = [];
let shortlistedIds = new Set();
let activeTierFilter = 'ALL';
let activeCountryFilter = 'All';
let activeRankingFilter = 'ALL';
let shortlistViewMode = 'cards';

function toTitleCaseName(str) {
  return String(str || '').trim().replace(/\b([a-z])/g, (_, ch) => ch.toUpperCase());
}
window.toTitleCaseName = toTitleCaseName;

function getHumanFitVerdict(cat, chance) {
  if (cat === 'SAFE') return chance >= 90 ? 'Strong Match' : 'Solid Safe Match';
  if (cat === 'MODERATE') return 'Good Target Fit';
  if (cat === 'AMBITIOUS' || cat === 'REACH' || cat === 'COMPETITIVE') return 'Stretch / Reach';
  return 'Conditional / 1 Step';
}

function getCounselorNote(courseId) {
  try {
    return localStorage.getItem(`lo_note_${currentStudentId || 'anon'}_${courseId}`) || '';
  } catch (_) { return ''; }
}

function saveCounselorNote(courseId, val) {
  try {
    localStorage.setItem(`lo_note_${currentStudentId || 'anon'}_${courseId}`, String(val || '').trim());
  } catch (_) { }
}
window.saveCounselorNote = saveCounselorNote;

function setShortlistViewMode() {
  shortlistViewMode = 'cards';
  if (typeof renderCards === 'function') renderCards();
}
window.setShortlistViewMode = setShortlistViewMode;
let visibleCardLimit = 5;
let showAllUniversities = false;
let activeRoadmapOwner = 'ALL';
let searchQuery = '';
let currentCurrency = 'INR';
let loanPrincipal = 1000000;
function safeStorageGet(k) { try { return localStorage.getItem(k); } catch (_) { return null; } }
function safeStorageSet(k, v) { try { localStorage.setItem(k, v); } catch (_) { } }
function safeStorageRemove(k) { try { localStorage.removeItem(k); } catch (_) { } }
let authToken = safeStorageGet('lo_token') || null;

// Simulated State for What-If Tuner
let simulated = {
  ug_pct: 78.5,
  ielts: 7.0,
  english_type: 'IELTS',
  raw_english: 7.0,
  budget: 4500000,
  backlogs: 0,
  total_backlogs: 0,
  aptitude_type: '',
  aptitude_score: null,
  work_exp: 0,
  gap_years: 0,
  loan_required: false,
  has_collateral: false,
  passport_combo: ''
};
window._officialRecommendationsBackup = null;
window._isSimulatedCatalogPreview = false;
window._tunerMatchesBackendSim = false;

// 4 Comprehensive Archetypes (Section 4 Stage 1)
const ARCHETYPES = {
  tech: {
    first: 'Dishik', last: 'Kumar', email: 'dishik.kumar@learnoverseas.demo',
    lead: 'LEAD-2027-DISHIK-01', qualification: 'BTECH_CS', tenth: 88.0, twelfth: 84.5, ug: 78.5, backlogs: 0,
    gap: 0.0, work_exp: 18, exam_type: 'IELTS', exam_status: 'COMPLETED',
    ielts: 7.0, subscore: 6.5, gre: 315, gre_quant: 163,
    course: 'MSc Data Science & Artificial Intelligence',
    country: 'United Kingdom', intake: 'FALL',
    budget: 4500000, loan_req: 'YES', collateral: 'YES', housing: 'PBSA',
    career: 'Senior Machine Learning Engineer in international tech hub'
  },
  mech: {
    first: 'Aarav', last: 'Mehta', email: 'aarav.mehta@example.com',
    lead: 'LEAD-2027-AARAV-02', qualification: 'BTECH_MECH', tenth: 82.0, twelfth: 79.0, ug: 72.0, backlogs: 1,
    gap: 1.0, work_exp: 24, exam_type: 'IELTS', exam_status: 'COMPLETED',
    ielts: 6.5, subscore: 6.0, gre: 310, gre_quant: 160,
    course: 'MSc Automotive & Mechanical Systems',
    country: 'Germany', intake: 'FALL',
    budget: 3000000, loan_req: 'YES', collateral: 'YES', housing: 'SHARED',
    career: 'Powertrain Simulation Engineer in German automotive sector'
  },
  ivy: {
    first: 'Ananya', last: 'Sen', email: 'ananya.sen@example.com',
    lead: 'LEAD-2027-ANANYA-03', qualification: 'BTECH_CS', tenth: 95.0, twelfth: 93.5, ug: 91.2, backlogs: 0,
    gap: 0.0, work_exp: 12, exam_type: 'IELTS', exam_status: 'COMPLETED',
    ielts: 8.0, subscore: 7.5, gre: 330, gre_quant: 168,
    course: 'MSc Computing & Machine Learning',
    country: 'United Kingdom', intake: 'FALL',
    budget: 6500000, loan_req: 'NO', collateral: 'YES', housing: 'ON_CAMPUS',
    career: 'AI Research Scientist at frontier AI lab'
  },
  borderline: {
    first: 'Rohan', last: 'Verma', email: 'rohan.verma@example.com',
    lead: 'LEAD-2027-ROHAN-04', qualification: 'BTECH_CS', tenth: 71.0, twelfth: 68.0, ug: 59.5, backlogs: 2,
    gap: 2.0, work_exp: 6, exam_type: 'IELTS', exam_status: 'COMPLETED',
    ielts: 6.0, subscore: 5.5, gre: 298, gre_quant: 152,
    course: 'MSc Applied Computer Science',
    country: 'Germany', intake: 'FALL',
    budget: 2200000, loan_req: 'YES', collateral: 'NO', housing: 'SHARED',
    career: 'Full Stack Software Developer in European SME'
  }
};

// ==================== LIVE REAL-TIME FOREX & MULTI-CURRENCY CONVERTER ====================
let liveFxRates = {
  base: 'USD',
  inr_per_usd: 93.0,
  rates_to_inr: {
    USD: 93.0,
    GBP: 121.2991,
    EUR: 101.5727,
    CAD: 64.7632,
    AUD: 61.6343,
    AED: 25.3233,
    SGD: 71.8147,
    NZD: 56.4320,
    CHF: 108.5181,
    SEK: 8.8995,
    INR: 1.0
  },
  last_updated: null
};

function getCurrencySymbol(cur) {
  switch (cur) {
    case 'INR': return '₹';
    case 'GBP': return '£';
    case 'EUR': return '€';
    case 'USD': return '$';
    case 'CAD': return 'CA$';
    case 'AUD': return 'A$';
    case 'AED': return 'AED ';
    case 'SGD': return 'S$';
    case 'NZD': return 'NZ$';
    case 'CHF': return 'CHF ';
    default: return cur ? (cur + ' ') : '₹';
  }
}

function convertFromINR(inrAmount, targetCurrency, nativeCurrency = 'GBP', nativeAmount = null) {
  if (!inrAmount || inrAmount <= 0) {
    return { amount: 0, formatted: targetCurrency === 'INR' ? '₹0' : '0', symbol: getCurrencySymbol(targetCurrency), code: targetCurrency };
  }
  if (targetCurrency === 'INR') {
    return {
      amount: inrAmount,
      formatted: formatINR(inrAmount),
      symbol: '₹',
      code: 'INR'
    };
  }
  if (targetCurrency === 'NATIVE') {
    const sym = getCurrencySymbol(nativeCurrency);
    const val = (nativeAmount && nativeAmount > 0) ? nativeAmount : (inrAmount / (liveFxRates.rates_to_inr[nativeCurrency] || 100));
    return {
      amount: val,
      formatted: sym + Math.round(val).toLocaleString('en-US'),
      symbol: sym,
      code: nativeCurrency
    };
  }
  const rateToINR = liveFxRates.rates_to_inr[targetCurrency] || (targetCurrency === 'USD' ? 93.0 : 1.0);
  const converted = inrAmount / rateToINR;
  const sym = getCurrencySymbol(targetCurrency);
  return {
    amount: converted,
    formatted: sym + Math.round(converted).toLocaleString('en-US'),
    symbol: sym,
    code: targetCurrency
  };
}

function toggleSidebar(forceState = null) {
  const aside = document.getElementById('app-sidebar');
  const btn = document.getElementById('btn-toggle-sidebar');
  if (!aside) return;
  const shouldCollapse = forceState !== null ? forceState : !aside.classList.contains('sidebar-collapsed');
  aside.classList.toggle('sidebar-collapsed', shouldCollapse);
  if (btn) btn.setAttribute('aria-expanded', shouldCollapse ? 'false' : 'true');
  try {
    localStorage.setItem('lo_sidebar_collapsed', shouldCollapse ? '1' : '0');
  } catch (e) { }
}
window.toggleSidebar = toggleSidebar;

async function loadLiveFxRates(showToastNotification = false) {
  try {
    const res = await fetch('/api/v1/financial/currency/rates');
    if (res.ok) {
      const data = await res.json();
      if (data && data.rates_to_inr) {
        liveFxRates = data;
        updateForexTickerUI();
        if (typeof renderCards === 'function') {
          renderCards();
        }
        if (showToastNotification) {
          showToast('Live Forex Synchronized', 'Real-time exchange rates updated from public Central Bank APIs.', 'success');
        }
      }
    }
  } catch (e) {
    console.warn('Could not load live forex rates, using cached baseline:', e);
  }
}

function updateForexTickerUI() {
  const el = document.getElementById('forex-ticker-text');
  if (!el || !liveFxRates || !liveFxRates.rates_to_inr) return;
  const r = liveFxRates.rates_to_inr;
  el.innerText = `1 GBP = ₹${(r.GBP || 121.3).toFixed(2)} • 1 EUR = ₹${(r.EUR || 101.57).toFixed(2)} • 1 USD = ₹${(r.USD || 93.0).toFixed(2)} • 1 CAD = ₹${(r.CAD || 64.76).toFixed(2)} • 1 AUD = ₹${(r.AUD || 61.63).toFixed(2)} • 1 AED = ₹${(r.AED || 25.32).toFixed(2)}`;
}

// Formatters
function formatINR(amt) {
  if (!amt) return '₹0';
  if (amt >= 10000000) return '₹' + (amt / 10000000).toFixed(2) + ' Cr';
  if (amt >= 100000) return '₹' + (amt / 100000).toFixed(1) + ' Lakhs';
  return '₹' + Number(amt).toLocaleString('en-IN');
}

function formatForeign(amt, cur = 'GBP') {
  const sym = getCurrencySymbol(cur);
  return sym + Number(amt || 0).toLocaleString('en-US');
}

// Toast Notifications
function showToast(title, msg, type = 'success') {
  const container = document.getElementById('toast-container');
  const toast = document.createElement('div');
  const border = type === 'success' ? 'border-[#7DC1B1] text-stone-900' : 'border-[#FC7133] text-stone-900';
  toast.className = `pointer-events-auto p-4 rounded-2xl shadow-xl bg-white border ${border} flex items-start space-x-3 min-w-[300px] transition duration-300 transform translate-y-2 opacity-0`;
  toast.innerHTML = `
        <div class="w-2 h-2 rounded-full ${type === 'success' ? 'bg-[#7DC1B1]' : 'bg-[#FC7133]'} mt-1.5 shrink-0"></div>
        <div>
          <p class="text-xs font-bold text-stone-900">${title}</p>
          <p class="text-[11px] text-stone-600 mt-0.5">${msg}</p>
        </div>
      `;
  container.appendChild(toast);
  setTimeout(() => toast.classList.remove('translate-y-2', 'opacity-0'), 10);
  setTimeout(() => {
    toast.classList.add('opacity-0', 'translate-y-2');
    setTimeout(() => toast.remove(), 300);
  }, 3500);
}

function showLoginGate(show) {
  const gate = document.getElementById('auth-login-gate');
  if (gate) {
    gate.classList.toggle('hidden', !show);
    gate.style.display = show ? 'flex' : 'none';
  }
}

async function updateLoggedOutGitVersion() {
  const el = document.getElementById('logged-out-git-version');
  if (!el) return;
  const verShort = (window.APP_CLIENT_VERSION || 'v83').split('-').pop() || 'v83';
  try {
    const res = await fetch('/api/v1/ai/status');
    if (res.ok) {
      const data = await res.json();
      const sha = data.git_version || '01fa82e';
      el.innerText = `${verShort} • Git ${sha}`;
      return;
    }
  } catch (_) { }
  el.innerText = `${verShort} • Git 01fa82e`;
}

function applyLoggedInUserUI(user) {
  if (!user) return;
  const name = user.full_name || user.email || 'Counselor';
  const rawRole = String(user.role || 'COUNSELLOR').toUpperCase();
  const roleLabels = {
    COUNSELLOR: 'Counselor',
    ADMISSION_HEAD: 'Admissions Lead',
    ADMIN: 'Admin',
  };
  const role = roleLabels[rawRole] || 'Counselor';
  window._currentUserFullName = name;
  const initials = name.split(/\s+/).map(p => p[0] || '').join('').slice(0, 2).toUpperCase() || 'CO';
  const nameEl = document.getElementById('sidebar-counsellor-name');
  const roleEl = document.getElementById('sidebar-counsellor-role');
  const avatarEl = document.getElementById('sidebar-user-avatar');
  const emailEl = document.getElementById('prof-email');
  if (nameEl) nameEl.innerText = name;
  if (roleEl) roleEl.innerText = role;
  if (avatarEl) avatarEl.innerText = initials;
  if (emailEl && user.email) emailEl.value = user.email;

  const heroTitleEl = document.getElementById('dashboard-hero-title');
  if (heroTitleEl) {
    const hr = new Date().getHours();
    const greet = hr < 12 ? 'Good morning' : (hr < 17 ? 'Good afternoon' : 'Good evening');
    const firstName = name.split(/\s+/)[0] || 'Counselor';
    heroTitleEl.innerText = `${greet}, ${firstName}`;
  }
  const bylineEl = document.getElementById('swot-counselor-byline');
  if (bylineEl) bylineEl.innerText = `Prepared by ${name}`;
}

async function initAuth() {
  const savedToken = safeStorageGet('lo_token') || authToken || '';
  if (!savedToken) {
    authToken = null;
    showLoginGate(true);
    updateLoggedOutGitVersion();
    return false;
  }
  try {
    const res = await fetch('/api/v1/auth/me', {
      headers: { 'Authorization': `Bearer ${savedToken}` }
    });
    if (res.ok) {
      const user = await res.json();
      authToken = savedToken;
      safeStorageSet('lo_token', authToken);
      applyLoggedInUserUI(user);
      showLoginGate(false);
      return true;
    }
  } catch (e) {
    console.warn('Auth session check:', e);
  }
  authToken = null;
  safeStorageRemove('lo_token');
  showLoginGate(true);
  updateLoggedOutGitVersion();
  return false;
}

async function handleLoginSubmit(event) {
  if (event && typeof event.preventDefault === 'function') event.preventDefault();
  if (window._loginInProgress) return;
  const userInp = document.getElementById('login-username');
  const pwdInp = document.getElementById('login-password');
  const errBox = document.getElementById('login-error-box');
  const btn = document.getElementById('btn-login-submit');

  const identifier = (userInp?.value || '').trim();
  const password = pwdInp?.value || '';
  if (errBox) errBox.classList.add('hidden');
  if (!identifier || !password) {
    if (errBox) {
      errBox.innerText = 'Please enter both username/email and password.';
      errBox.classList.remove('hidden');
    }
    return;
  }

  window._loginInProgress = true;
  if (btn) { btn.disabled = true; btn.innerText = 'Signing In...'; }
  try {
    const res = await fetch('/api/v1/auth/login', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ username: identifier, email: identifier, password })
    });
    const contentType = (res.headers && res.headers.get && res.headers.get('content-type')) || '';
    const data = contentType.includes('application/json') ? await res.json().catch(() => ({})) : {};
    if (!res.ok) {
      if (res.status === 404 || res.status >= 500 || !contentType.includes('application/json')) {
        throw new Error(`Backend API not connected (HTTP ${res.status}). On Netlify, host the Python backend and configure /api/* in netlify.toml.`);
      }
      throw new Error(data.detail || 'Invalid username/email or password.');
    }
    authToken = data.access_token;
    safeStorageSet('lo_token', authToken);
    applyLoggedInUserUI({ full_name: data.full_name, role: data.role, email: data.email || identifier });
    if (pwdInp) pwdInp.value = '';
    showLoginGate(false);
    await hydrateAuthenticatedWorkspace();
    showToast('Signed In', `Welcome back, ${data.full_name || identifier}.`, 'success');
  } catch (err) {
    if (errBox) {
      errBox.innerText = err.message || 'Sign in failed.';
      errBox.classList.remove('hidden');
    }
  } finally {
    window._loginInProgress = false;
    if (btn) { btn.disabled = false; btn.innerText = 'Sign In'; }
  }
}
window.handleLoginSubmit = handleLoginSubmit;

function logoutUser() {
  authToken = null;
  safeStorageRemove('lo_token');
  safeStorageRemove('lo_active_student_id');
  safeStorageRemove('lo_active_stage');
  const pwdInp = document.getElementById('login-password');
  if (pwdInp) pwdInp.value = '';
  const errBox = document.getElementById('login-error-box');
  if (errBox) errBox.classList.add('hidden');
  showLoginGate(true);
  updateLoggedOutGitVersion();
}
window.logoutUser = logoutUser;

function getAuthHeaders() {
  return {
    'Content-Type': 'application/json',
    'Authorization': `Bearer ${authToken || localStorage.getItem('lo_token') || ''}`
  };
}

// ==================== 1. SIDEBAR & ENTERPRISE ROUTING ====================
let currentNavView = 'dashboard';
let cachedStudents = [];

function switchNavView(viewName) {
  if (typeof closeCollegeDetailModal === 'function') {
    closeCollegeDetailModal();
  }
  currentNavView = viewName;

  // Update sidebar active buttons
  ['dashboard', 'consultation', 'students', 'loan', 'settings'].forEach(v => {
    const btn = document.getElementById('nav-btn-' + v);
    if (!btn) return;
    if (v === viewName) {
      btn.className = 'nav-item active w-full flex items-center justify-between px-3.5 py-3 rounded-2xl text-xs font-bold transition cursor-pointer';
    } else {
      btn.className = 'nav-item w-full flex items-center justify-between px-3.5 py-3 rounded-2xl text-xs font-bold transition cursor-pointer';
    }
  });

  // Toggle views visibility
  ['dashboard', 'consultation', 'students', 'loan', 'settings'].forEach(v => {
    const el = document.getElementById('view-' + v);
    if (el) {
      if (v === viewName) el.classList.remove('hidden');
      else el.classList.add('hidden');
    }
  });

  // Update Topbar Title
  const titles = {
    dashboard: { title: 'Home Dashboard', sub: 'Overview of students and saved courses' },
    consultation: { title: 'Student Application Form & Results', sub: '' },
    students: { title: 'All Students', sub: 'Saved student profiles and course shortlists' },
    loan: { title: 'Education Loan Calculator', sub: 'Estimate EMI, total interest, and secured vs unsecured loan options' },
    settings: { title: 'Settings', sub: 'Manage counselor accounts and portal rules' }
  };
  const t = titles[viewName] || titles.dashboard;
  const topTitle = document.getElementById('topbar-title');
  const topSub = document.getElementById('topbar-subtitle');
  if (topTitle) topTitle.innerText = t.title;
  if (topSub) {
    topSub.innerText = t.sub || '';
    topSub.classList.toggle('hidden', !t.sub);
  }

  // View-specific actions
  if (viewName === 'dashboard') {
    loadDashboardStats();
  } else if (viewName === 'students') {
    loadStudentsData();
  } else if (viewName === 'loan') {
    if (typeof syncLoanCalculatorContextBanner === 'function') syncLoanCalculatorContextBanner();
    if (typeof recalculateStandaloneLoan === 'function') recalculateStandaloneLoan();
  } else if (viewName === 'settings') {
    loadUsersRoster();
    loadRbacMatrix();
    loadAiSettings();
    loadBranchSettings();
    loadFiduciaryRules();
    loadSupportSettings();
    loadSecuritySettings();
  } else if (viewName === 'consultation') {
    if (currentStage === 'INTAKE') goToStage('INTAKE');
    else goToStage('DOSSIER');
  }

  window.scrollTo({ top: 0, behavior: 'smooth' });
}
window.switchNavView = switchNavView;

function onStandaloneLoanSlider(val) {
  const inp = document.getElementById('lc_amount');
  if (inp) inp.value = val;
  recalculateStandaloneLoan();
}
window.onStandaloneLoanSlider = onStandaloneLoanSlider;

function onStandaloneLoanTypeChange(loanType) {
  const lv = String(loanType || '').toUpperCase();
  const isSecured = lv === 'SECURED' || lv === 'FD';
  const rateEl = document.getElementById('lc_rate');
  const tenureEl = document.getElementById('lc_tenure');
  if (rateEl) {
    rateEl.value = isSecured ? '9' : '12';
  }
  if (tenureEl) {
    const minT = isSecured ? 15 : 14;
    tenureEl.min = String(minT);
    const curT = parseInt(tenureEl.value || '0', 10) || 0;
    if (curT < minT || curT === 15 || curT === 14 || curT === 10) {
      tenureEl.value = String(minT);
    }
  }
  recalculateStandaloneLoan();
}
window.onStandaloneLoanTypeChange = onStandaloneLoanTypeChange;

function setStandaloneLoanAmount(val) {
  const amtEl = document.getElementById('lc_amount');
  if (amtEl) amtEl.value = String(val);
  recalculateStandaloneLoan();
}
window.setStandaloneLoanAmount = setStandaloneLoanAmount;

function setStandaloneLoanTypePill(loanType) {
  const lv = String(loanType || 'SECURED').toUpperCase();
  const sel = document.getElementById('lc_loan_type');
  if (sel) sel.value = lv;
  document.querySelectorAll('.lc-type-pill').forEach(btn => {
    const active = btn.getAttribute('data-loan-type') === lv;
    btn.className = active
      ? 'lc-type-pill py-2.5 px-2 rounded-xl text-xs font-bold transition cursor-pointer bg-white text-stone-900 shadow-sm border border-[#E5DCD4]'
      : 'lc-type-pill py-2.5 px-2 rounded-xl text-xs font-semibold transition cursor-pointer text-stone-600 hover:text-stone-900 border border-transparent';
    const sub = btn.querySelector('span');
    if (sub) {
      sub.className = active
        ? 'block text-[11px] font-medium text-[#FC7133] tabular-nums'
        : 'block text-[11px] font-medium text-stone-500 tabular-nums';
    }
  });
  onStandaloneLoanTypeChange(lv);
}
window.setStandaloneLoanTypePill = setStandaloneLoanTypePill;

function _syncLoanUiControls(P, loanType) {
  const slider = document.getElementById('lc_slider');
  if (slider) {
    const min = slider.min || '300000';
    const max = slider.max || '15000000';
    const clamped = Math.min(Number(max), Math.max(Number(min), P));
    slider.value = String(clamped);
    slider.style.setProperty('--attr-min', min);
    slider.style.setProperty('--attr-max', max);
    slider.style.setProperty('--control-value', String(clamped));
    slider.setAttribute('aria-valuetext', formatINR(P));
  }
  document.querySelectorAll('.lc-preset').forEach(btn => {
    const active = Number(btn.getAttribute('data-val')) === Math.round(P);
    btn.className = active
      ? 'lc-preset px-3 py-1 rounded-full bg-[#FFF2EB] border border-[#FC7133] text-xs font-bold text-[#FC7133] tabular-nums cursor-pointer transition'
      : 'lc-preset px-3 py-1 rounded-full bg-[#FAF6F2] hover:bg-[#FFF2EB] border border-[#E5DCD4] hover:border-[#FC7133] text-xs font-semibold text-stone-700 tabular-nums cursor-pointer transition';
  });
  document.querySelectorAll('.lc-type-pill').forEach(btn => {
    const active = btn.getAttribute('data-loan-type') === loanType;
    btn.className = active
      ? 'lc-type-pill py-2.5 px-2 rounded-xl text-xs font-bold transition cursor-pointer bg-white text-stone-900 shadow-sm border border-[#E5DCD4]'
      : 'lc-type-pill py-2.5 px-2 rounded-xl text-xs font-semibold transition cursor-pointer text-stone-600 hover:text-stone-900 border border-transparent';
    const sub = btn.querySelector('span');
    if (sub) {
      sub.className = active
        ? 'block text-[11px] font-medium text-[#FC7133] tabular-nums'
        : 'block text-[11px] font-medium text-stone-500 tabular-nums';
    }
  });
}

function recalculateStandaloneLoan() {
  const P = Math.max(0, parseFloat(document.getElementById('lc_amount')?.value || '2500000') || 0);
  const disp = document.getElementById('lc_amount_display');
  if (disp) disp.innerText = formatINR(P);

  const loanType = (document.getElementById('lc_loan_type')?.value || 'SECURED').toUpperCase();
  _syncLoanUiControls(P, loanType);
  const isFd = loanType === 'FD';
  const isSecured = loanType === 'SECURED' || isFd;
  const minTenure = isSecured ? 15 : 14;
  const tenureEl = document.getElementById('lc_tenure');
  if (tenureEl) tenureEl.min = String(minTenure);

  const annualRate = Math.max(0.1, parseFloat(document.getElementById('lc_rate')?.value || (isSecured ? '9' : '12')) || (isSecured ? 9 : 12));
  const rawYears = parseInt(tenureEl?.value || String(minTenure), 10) || minTenure;
  const years = Math.max(minTenure, rawYears);
  if (tenureEl && rawYears < minTenure) tenureEl.value = String(minTenure);

  const moratoriumMonths = Math.max(0, parseInt(document.getElementById('lc_moratorium')?.value || '24', 10) || 0);
  const moratoriumMode = (document.getElementById('lc_moratorium_mode')?.value || 'CAPITALIZE').toUpperCase();
  const moratoriumFactor = (annualRate / 100) * (moratoriumMonths / 12);
  const moratoriumInterest = Math.round(P * moratoriumFactor);
  const monthlyStudySi = moratoriumMonths > 0 ? Math.round((P * (annualRate / 100)) / 12) : 0;

  const effectivePrincipal = moratoriumMode === 'CAPITALIZE' ? (P + moratoriumInterest) : P;
  const r = annualRate / 12 / 100;
  const n = years * 12;
  const emi = r > 0 ? Math.round((effectivePrincipal * r * Math.pow(1 + r, n)) / (Math.pow(1 + r, n) - 1)) : Math.round(effectivePrincipal / n);
  const postStudyPay = emi * n;
  const totalPay = moratoriumMode === 'SERVE_SI' ? (postStudyPay + moratoriumInterest) : postStudyPay;
  const totalInterest = Math.max(0, totalPay - P);

  const annualIncome = Math.max(0, parseFloat(document.getElementById('lc_income')?.value || '0') || 0);
  const existingEmi = Math.max(0, parseFloat(document.getElementById('lc_existing_emi')?.value || '0') || 0);
  const studentAge = Math.max(16, parseInt(document.getElementById('lc_student_age')?.value || '22', 10) || 22);
  const appCibil = Math.max(300, Math.min(900, parseInt(document.getElementById('lc_app_cibil')?.value || '750', 10) || 750));
  const coCibil = Math.max(300, Math.min(900, parseInt(document.getElementById('lc_co_cibil')?.value || '750', 10) || 750));

  const monthlyIncome = annualIncome / 12;
  const netMonthlyIncome = Math.max(0, monthlyIncome - existingEmi);
  const maxAffordableEmi = netMonthlyIncome * 0.60;
  const emiFactor = r > 0 ? ((Math.pow(1 + r, n) - 1) / (r * Math.pow(1 + r, n))) : n;
  const maxRepayPrincipal = maxAffordableEmi * emiFactor;
  const maxEligibleLoan = annualIncome > 0
    ? Math.max(0, Math.round(moratoriumMode === 'CAPITALIZE' ? (maxRepayPrincipal / (1 + moratoriumFactor)) : maxRepayPrincipal))
    : 0;

  const emiEl = document.getElementById('lc_emi');
  const studyNoteEl = document.getElementById('lc_study_pay_note');
  const prinEl = document.getElementById('lc_principal_out');
  const intEl = document.getElementById('lc_interest');
  const morOutEl = document.getElementById('lc_moratorium_out');
  const maxEl = document.getElementById('lc_max_eligible');
  const totEl = document.getElementById('lc_total');
  const preEl = document.getElementById('lc_preclosure_note');
  const noteEl = document.getElementById('lc_eligibility_note');

  if (emiEl) emiEl.innerText = `${formatINR(emi)} / mo`;
  if (studyNoteEl) {
    studyNoteEl.innerText = moratoriumMonths <= 0
      ? 'No moratorium selected: EMI starts immediately.'
      : (moratoriumMode === 'SERVE_SI'
        ? `During ${moratoriumMonths}m study/grace: pay ${formatINR(monthlyStudySi)}/mo simple interest.`
        : `During ${moratoriumMonths}m study/grace: pay ₹0/mo (${formatINR(moratoriumInterest)} simple interest added to principal).`);
  }
  if (prinEl) prinEl.innerText = formatINR(P);
  if (intEl) intEl.innerText = formatINR(totalInterest);
  if (morOutEl) morOutEl.innerText = formatINR(moratoriumInterest);
  if (maxEl) maxEl.innerText = annualIncome > 0 ? formatINR(maxEligibleLoan) : 'Enter Income';
  if (totEl) totEl.innerText = formatINR(totalPay);

  const prinPct = totalPay > 0 ? Math.max(5, Math.min(95, Math.round((P / totalPay) * 100))) : 55;
  const intPct = 100 - prinPct;
  const barP = document.getElementById('lc_bar_principal');
  const barI = document.getElementById('lc_bar_interest');
  const lblP = document.getElementById('lc_bar_prin_pct');
  const lblI = document.getElementById('lc_bar_int_pct');
  if (barP) barP.style.width = `${prinPct}%`;
  if (barI) barI.style.width = `${intPct}%`;
  if (lblP) lblP.innerText = `${prinPct}%`;
  if (lblI) lblI.innerText = `${intPct}%`;

  if (preEl) {
    const tenureYrs = Math.max(1, Math.round(n / 12));
    const milestoneYrs = [3, 5, 7, 10].filter(y => y < tenureYrs);
    if (!milestoneYrs.length && tenureYrs > 1) milestoneYrs.push(Math.max(1, Math.floor(tenureYrs / 2)));
    const selectedYr = milestoneYrs.includes(window._lcPrecloseYear)
      ? window._lcPrecloseYear
      : (milestoneYrs.includes(5) ? 5 : (milestoneYrs[0] || 1));
    window._lcPrecloseYear = selectedYr;

    if (n > 12 && r > 0 && effectivePrincipal > 0 && milestoneYrs.length > 0) {
      const k = Math.min(n - 1, selectedYr * 12);
      const balAtK = Math.max(0, Math.round(effectivePrincipal * Math.pow(1 + r, k) - emi * ((Math.pow(1 + r, k) - 1) / r)));
      const remainingEmisTotal = Math.round(emi * (n - k));
      const savedAfterK = Math.max(0, remainingEmisTotal - balAtK);
      const emiPaidSoFar = Math.round(emi * k);
      const totalIfClosed = emiPaidSoFar + balAtK + (moratoriumMode === 'SERVE_SI' ? moratoriumInterest : 0);

      const yrBtns = milestoneYrs.map(y => {
        const active = y === selectedYr;
        return `<button type="button" onclick="window._lcPrecloseYear=${y}; recalculateStandaloneLoan();" class="px-2 py-0.5 rounded-md text-[11px] font-bold transition cursor-pointer ${active ? 'bg-[#246b5c] text-white' : 'bg-white text-[#1f5c4e] border border-[#7DC1B1]/60 hover:bg-white/80'}">Yr ${y}</button>`;
      }).join('');

      preEl.innerHTML = `
        <div class="flex flex-wrap items-center justify-between gap-2 pb-2 border-b border-[#7DC1B1]/40">
          <div>
            <strong class="text-[#1f5c4e] block">Pre-Closure &amp; Part-Prepayment (Loan Vidya)</strong>
            <span class="text-[11px] text-[#246b5c]/90">0% foreclosure or part-prepayment penalty after 6 months from disbursement.</span>
          </div>
          <div class="flex items-center gap-1">${yrBtns}</div>
        </div>
        <div class="grid grid-cols-3 divide-x divide-[#7DC1B1]/40 pt-2.5 text-[11px] tabular-nums bg-white/75 rounded-lg border border-[#7DC1B1]/40">
          <div class="p-2">
            <span class="text-stone-500 block">Payoff at Yr ${selectedYr}</span>
            <strong class="text-stone-900 font-bold text-xs">${formatINR(balAtK)}</strong>
          </div>
          <div class="p-2">
            <span class="text-stone-500 block">Interest Saved</span>
            <strong class="text-[#246b5c] font-bold text-xs">${formatINR(savedAfterK)}</strong>
          </div>
          <div class="p-2">
            <span class="text-stone-500 block">Total Paid (Yr ${selectedYr})</span>
            <strong class="text-stone-900 font-bold text-xs">${formatINR(totalIfClosed)}</strong>
          </div>
        </div>
      `;
    } else {
      preEl.innerText = 'Pre-Closure Allowed After 6 Months: Zero foreclosure or part-prepayment penalty after 6 months of disbursement via Loan Vidya.';
    }
  }

  if (noteEl) {
    const foirPct = netMonthlyIncome > 0 ? Math.round((emi / netMonthlyIncome) * 100) : 0;
    if (netMonthlyIncome > 0 && netMonthlyIncome < 50000) {
      noteEl.innerText = `Net co-applicant monthly income (${formatINR(Math.round(netMonthlyIncome))} after existing EMIs) is below the ₹50,000/month minimum required for Loan Vidya.`;
      noteEl.className = 'p-3 rounded-xl bg-[#FFF2EB] border border-[#FC7133]/40 text-xs text-[#9a3b10] leading-relaxed font-medium';
    } else if (netMonthlyIncome > 0 && emi > netMonthlyIncome * 0.60) {
      const recIncome = Math.round((((emi / 0.60) + existingEmi) * 12) / 50000) * 50000;
      noteEl.innerText = `EMI (${formatINR(emi)}/mo) is ${foirPct}% of net monthly income (60% FOIR limit, max eligible ${formatINR(maxEligibleLoan)}). Suggested co-applicant income: ${formatINR(recIncome)}/yr or increase tenure.`;
      noteEl.className = 'p-3 rounded-xl bg-[#FFF2EB] border border-[#FC7133]/40 text-xs text-[#9a3b10] leading-relaxed font-medium';
    } else if (isFd) {
      noteEl.innerText = `FD / Liquid Security (9% p.a., min 15 yrs${netMonthlyIncome > 0 ? `, FOIR ${foirPct}%` : ''}): Germany (Blocked Account), UK (28-day liquid cash), and Canada (GIC) may not accept pledged FD; Loan Vidya can switch to Non-Collateral (12%, 14 yrs) or unpledged liquid savings.`;
      noteEl.className = 'p-3 rounded-xl bg-[#fef9e8] border border-[#F9D440]/70 text-xs text-[#7a5e00] leading-relaxed font-medium';
    } else {
      const baseMsg = isSecured
        ? 'Loan Vidya Property Collateral: 9% p.a. interest, minimum 15 years tenure.'
        : 'Loan Vidya Non-Collateral: 12% p.a. interest, minimum 14 years tenure.';
      noteEl.innerText = netMonthlyIncome > 0
        ? `${baseMsg} Net co-applicant income (${formatINR(Math.round(netMonthlyIncome))}/mo) supports this EMI (${foirPct}% FOIR within 60% limit).`
        : baseMsg;
      noteEl.className = 'p-3 rounded-xl bg-[#eff8f6] border border-[#7DC1B1]/50 text-xs text-[#246b5c] leading-relaxed font-medium';
    }
  }

  // Render live Loan Vidya Basic Eligibility Criteria checks
  const checksEl = document.getElementById('lc_criteria_checks');
  const overallEl = document.getElementById('lc_overall_elig_badge');
  if (checksEl) {
    const acad = currentStudent?.academics || {};
    const p10 = acad.tenth_percentage != null ? Number(acad.tenth_percentage) : null;
    const p12 = acad.twelfth_percentage != null ? Number(acad.twelfth_percentage) : null;
    const pUg = acad.undergraduate_percentage != null ? Number(acad.undergraduate_percentage) : null;
    const bl = acad.total_backlogs_history != null ? Number(acad.total_backlogs_history) : 0;

    const marksKnown = p10 != null || p12 != null || pUg != null;
    const marksOk = (!marksKnown) || ((p10 == null || p10 >= 60) && (p12 == null || p12 >= 60) && (pUg == null || pUg >= 60));
    const ageOk = studentAge < 30;
    const coCibilOk = coCibil >= 700;
    const appCibilOk = appCibil >= 700;
    const incomeOk = netMonthlyIncome >= 50000;
    const blOk = bl <= 10;

    const rules = [
      { ok: ageOk, label: `Age Below 30 yrs (${studentAge} yrs)` },
      { ok: marksOk, label: marksKnown ? 'Min 60% in 10th, 12th & Degree' : 'Min 60% in 10th, 12th & Degree (Check Profile)' },
      { ok: coCibilOk, label: `Co-applicant CIBIL 700+ (${coCibil})` },
      { ok: appCibilOk, label: `Applicant CIBIL 700+ (${appCibil})` },
      { ok: incomeOk, label: `Net Monthly Income ₹50,000+ (${formatINR(Math.round(netMonthlyIncome))})` },
      { ok: blOk, label: `Max 10 Backlogs (${bl} total)` },
      { ok: true, label: 'Degree completed within prescribed duration' }
    ];
    const allPass = rules.every(x => x.ok);
    if (overallEl) {
      overallEl.innerText = allPass ? 'Eligible for Loan Vidya' : 'Review Criteria';
      overallEl.className = allPass
        ? 'text-[11px] font-bold px-2.5 py-0.5 rounded-full bg-[#eff8f6] text-[#246b5c] border border-[#7DC1B1]/50'
        : 'text-[11px] font-bold px-2.5 py-0.5 rounded-full bg-[#FFF2EB] text-[#9a3b10] border border-[#FC7133]/40';
    }
    checksEl.innerHTML = rules.map(rule => `
      <div class="p-2.5 rounded-xl bg-white border ${rule.ok ? 'border-[#7DC1B1]/45 text-[#1f5c4e]' : 'border-[#FC7133]/50 text-[#9a3b10]'} flex items-center gap-2 font-semibold">
        <span class="w-4 h-4 rounded-full ${rule.ok ? 'bg-[#246b5c]' : 'bg-[#FC7133]'} text-white flex items-center justify-center text-[10px] shrink-0">${rule.ok ? '✓' : '!'}</span>
        <span class="truncate">${escapeHtml(rule.label)}</span>
      </div>
    `).join('');
  }

  window._lastStandaloneLoanCalc = {
    loan_amount_inr: P,
    effective_principal_inr: effectivePrincipal,
    loan_type: loanType,
    interest_rate: annualRate,
    tenure_years: years,
    moratorium_months: moratoriumMonths,
    moratorium_mode: moratoriumMode,
    moratorium_interest_inr: moratoriumInterest,
    co_applicant_income_inr: annualIncome,
    existing_monthly_emi_inr: existingEmi,
    net_monthly_income_inr: Math.round(netMonthlyIncome),
    student_age: studentAge,
    applicant_cibil: appCibil,
    co_applicant_cibil: coCibil,
    max_eligible_loan_inr: maxEligibleLoan,
    estimated_emi_inr: emi,
    total_interest_inr: totalInterest,
    total_repayment_inr: totalPay,
    preclosure_after_months: 6,
    partner: 'Loan Vidya'
  };
}
window.recalculateStandaloneLoan = recalculateStandaloneLoan;

function _getSelectedAnalysisCostSummary() {
  const budget = Number(simulated.budget ?? currentStudent?.financials?.total_family_budget_inr ?? 0);
  const rawRecs = Array.isArray(allRecommendations) ? allRecommendations : [];
  let refRec = rawRecs.find(r => String(r.id) === String(window._selectedFinUniId || ''));
  if (!refRec && rawRecs.length > 0) refRec = rawRecs[0];
  const tuitionINR = refRec ? Number(refRec.annual_tuition_fee_inr || 0) : 0;
  const livingINR = refRec ? Number(refRec.estimated_living_cost_inr || 0) : 0;
  const totalCOA = Math.max(0, tuitionINR + livingINR);
  const shortfall = totalCOA > 0 ? Math.max(0, totalCOA - budget) : 0;
  return { budget, refRec, totalCOA, shortfall };
}

function syncLoanCalculatorContextBanner() {
  const ctxEl = document.getElementById('lc_student_context');
  const txtEl = document.getElementById('lc_student_context_text');
  const fetchBtn = document.getElementById('lc_fetch_budget_btn');
  const saveBtn = document.getElementById('lc_save_btn');
  const savedBadge = document.getElementById('lc_saved_badge');
  const hasStudent = Boolean(currentStudent && currentStudentId);
  if (fetchBtn) fetchBtn.classList.toggle('hidden', !hasStudent);
  if (saveBtn) saveBtn.disabled = !hasStudent;
  if (!ctxEl || !txtEl) return;
  if (!hasStudent) {
    ctxEl.classList.add('hidden');
    return;
  }
  const st = currentStudent.student || currentStudent || {};
  const name = `${st.first_name || ''} ${st.last_name || ''}`.trim() || 'Active Student';
  const { budget, refRec, totalCOA, shortfall } = _getSelectedAnalysisCostSummary();
  const uniLabel = refRec ? `${refRec.university_name}` : 'Selected Profile';
  const costText = totalCOA > 0
    ? `1-Yr Cost: ${formatINR(totalCOA)} | Budget: ${formatINR(budget)} | Extra Needed: ${formatINR(shortfall)}`
    : `Declared Budget: ${formatINR(budget)}`;
  txtEl.innerText = `Student: ${name} (${uniLabel}) — ${costText}`;
  ctxEl.classList.remove('hidden');
  if (savedBadge) {
    savedBadge.classList.toggle('hidden', !currentStudent.financials?.loan_plan_details);
  }
}
window.syncLoanCalculatorContextBanner = syncLoanCalculatorContextBanner;

function openLoanCalculatorFromAnalysis() {
  const { budget, refRec, totalCOA, shortfall } = _getSelectedAnalysisCostSummary();
  const fin = currentStudent?.financials || {};
  let targetLoan = shortfall > 0 ? Math.round(shortfall) : Number(fin.loan_amount_needed_inr || 0);
  if (targetLoan <= 0) {
    targetLoan = totalCOA > 0 ? Math.round(totalCOA) : Math.max(300000, Math.round(budget));
  }
  targetLoan = Math.max(100000, targetLoan);

  const amtEl = document.getElementById('lc_amount');
  if (amtEl) amtEl.value = String(targetLoan);

  const formCol = (document.getElementById('inp_collateral')?.value || '').toUpperCase();
  const savedPlan = fin.loan_plan_details || null;
  const savedType = (savedPlan?.loan_type || '').toUpperCase();
  let loanType = 'UNSECURED';
  if (savedType === 'SECURED' || savedType === 'FD' || savedType === 'UNSECURED') {
    loanType = savedType;
  } else if (formCol === 'FD') {
    loanType = 'FD';
  } else if (formCol === 'YES' || fin.has_property_collateral) {
    loanType = 'SECURED';
  }
  const typeEl = document.getElementById('lc_loan_type');
  if (typeEl) typeEl.value = loanType;

  const incEl = document.getElementById('lc_income');
  const savedIncome = savedPlan?.co_applicant_income_inr ?? fin.sponsorship_capacity_inr;
  if (incEl && Number(savedIncome || 0) > 0) {
    incEl.value = String(Math.round(Number(savedIncome)));
  }

  const ageEl = document.getElementById('lc_student_age');
  const calcAge = savedPlan?.student_age ?? calculateAgeFromDob(currentStudent?.date_of_birth || document.getElementById('inp_dob')?.value || '');
  if (ageEl && calcAge != null && calcAge > 0) {
    ageEl.value = String(calcAge);
  }

  onStandaloneLoanTypeChange(loanType);
  if (savedPlan) {
    const rateEl = document.getElementById('lc_rate');
    const tenureEl = document.getElementById('lc_tenure');
    const morEl = document.getElementById('lc_moratorium');
    const modeEl = document.getElementById('lc_moratorium_mode');
    if (rateEl && Number(savedPlan.interest_rate || 0) > 0) rateEl.value = String(savedPlan.interest_rate);
    if (tenureEl && Number(savedPlan.tenure_years || 0) > 0) tenureEl.value = String(savedPlan.tenure_years);
    if (morEl && savedPlan.moratorium_months !== undefined && savedPlan.moratorium_months !== null) {
      morEl.value = String(savedPlan.moratorium_months);
    }
    if (modeEl && savedPlan.moratorium_mode) {
      modeEl.value = String(savedPlan.moratorium_mode).toUpperCase();
    }
    recalculateStandaloneLoan();
  }
  if (refRec) window._lcLinkedUniversity = refRec.university_name;
  syncLoanCalculatorContextBanner();
  const statusEl = document.getElementById('lc_save_status');
  if (statusEl && currentStudent) {
    const st = currentStudent.student || currentStudent || {};
    const sName = `${st.first_name || ''} ${st.last_name || ''}`.trim() || 'student';
    const uniPart = refRec ? ` (${refRec.university_name})` : '';
    statusEl.innerText = `Fetched ${formatINR(targetLoan)} from ${sName}'s budget${uniPart}.`;
    statusEl.className = 'text-[11px] font-bold text-[#246b5c] mt-2 block';
  }
  if (currentNavView !== 'loan') {
    switchNavView('loan');
  }
}
window.openLoanCalculatorFromAnalysis = openLoanCalculatorFromAnalysis;

async function saveLoanToStudent() {
  const statusEl = document.getElementById('lc_save_status');
  const btn = document.getElementById('lc_save_btn');
  if (!currentStudentId || !currentStudent) {
    if (statusEl) {
      statusEl.innerText = 'Open or submit a student profile first to save loan details.';
      statusEl.className = 'text-[11px] font-semibold text-[#9a3b10] mt-2 block';
    }
    return;
  }
  recalculateStandaloneLoan();
  const calc = window._lastStandaloneLoanCalc || {};
  const loanType = (calc.loan_type || 'SECURED').toUpperCase();
  const amount = Number(calc.loan_amount_inr || 0);
  const { refRec } = _getSelectedAnalysisCostSummary();
  const planDetails = {
    ...calc,
    university_name: window._lcLinkedUniversity || refRec?.university_name || null,
    updated_at: new Date().toISOString()
  };

  if (btn) {
    btn.disabled = true;
    btn.innerText = 'Saving...';
  }
  try {
    const res = await fetch(`/api/v1/students/${currentStudentId}`, {
      method: 'PATCH',
      headers: getAuthHeaders(),
      body: JSON.stringify({
        loan_required: amount > 0,
        loan_amount_needed_inr: amount,
        has_property_collateral: loanType !== 'UNSECURED',
        loan_plan_details: planDetails
      })
    });
    if (!res.ok) {
      const errData = await res.json().catch(() => ({}));
      throw new Error(errData.detail || `HTTP ${res.status}`);
    }
    const updated = await res.json();
    currentStudent = updated;
    if (currentStudent.financials) {
      currentStudent.financials.loan_plan_details = planDetails;
    }
    syncLoanCalculatorContextBanner();
    const st = currentStudent.student || currentStudent || {};
    const name = `${st.first_name || ''} ${st.last_name || ''}`.trim() || 'Student';
    if (statusEl) {
      statusEl.innerText = `Saved ${formatINR(amount)} (${formatINR(calc.estimated_emi_inr)}/mo EMI) to ${name}'s profile.`;
      statusEl.className = 'text-[11px] font-bold text-[#246b5c] mt-2 block';
    }
  } catch (err) {
    if (statusEl) {
      statusEl.innerText = `Failed to save loan details: ${err.message}`;
      statusEl.className = 'text-[11px] font-semibold text-red-600 mt-2 block';
    }
  } finally {
    if (btn) {
      btn.disabled = false;
      btn.innerText = 'Save Loan Plan to Student';
    }
  }
}
window.saveLoanToStudent = saveLoanToStudent;

let fiduciaryCutoffs = {
  tier1_cutoff_percentage: 65.0,
  pathway_trigger_percentage: 60.0,
  german_max_backlogs: 2,
  min_ielts_standard: 6.0,
  min_ielts_subscore: 5.5
};

let dashboardStudentFilter = 'ALL';
let dashboardCountryFilter = '';

function setDashboardStudentFilter(filterKey, countryVal = '') {
  dashboardStudentFilter = filterKey || 'ALL';
  dashboardCountryFilter = countryVal || '';
  document.querySelectorAll('.dash-filter-btn').forEach(btn => {
    btn.classList.remove('bg-[#FC7133]', 'text-white');
    btn.classList.add('text-stone-600');
  });
  const activeBtn = document.getElementById('dash-filter-' + dashboardStudentFilter);
  if (activeBtn) {
    activeBtn.classList.add('bg-[#FC7133]', 'text-white');
    activeBtn.classList.remove('text-stone-600');
  }
  renderDashboardRecentTable();
}
window.setDashboardStudentFilter = setDashboardStudentFilter;

function renderDashboardBreakdowns(students) {
  const countryWrap = document.getElementById('dashboard-country-bars');
  const pipeWrap = document.getElementById('dashboard-pipeline-bars');
  const totalPill = document.getElementById('dashboard-pipeline-total');
  const total = students.length;
  if (totalPill) totalPill.innerText = `${total} Total`;

  if (countryWrap) {
    if (total === 0) {
      countryWrap.innerHTML = '<p class="text-xs text-stone-400">Add a student to see destination breakdown.</p>';
    } else {
      const counts = {};
      students.forEach(s => {
        const c = (s.preferred_countries && s.preferred_countries.length > 0 && s.preferred_countries[0] !== 'AUTO')
          ? s.preferred_countries[0]
          : 'Auto / Best Fit';
        counts[c] = (counts[c] || 0) + 1;
      });
      const top = Object.entries(counts).sort((a, b) => b[1] - a[1]).slice(0, 4);
      countryWrap.innerHTML = top.map(([c, cnt]) => {
        const pct = Math.round((cnt / total) * 100);
        const safeC = escapeHtml(c);
        return `
          <button type="button" onclick="setDashboardStudentFilter('COUNTRY', '${safeC.replace(/'/g, "\\'")}')"
            class="w-full text-left group cursor-pointer space-y-1">
            <div class="flex items-center justify-between text-xs">
              <span class="font-bold text-stone-800 group-hover:text-[#FC7133] transition">${safeC}</span>
              <span class="tabular-nums font-bold text-stone-600">${cnt} (${pct}%)</span>
            </div>
            <div class="w-full h-2 bg-[#FAF6F2] rounded-full overflow-hidden border border-[#E5DCD4]/60">
              <div class="h-full bg-[#FC7133] rounded-full transition-all duration-500" style="width: ${pct}%"></div>
            </div>
          </button>`;
      }).join('');
    }
  }

  if (pipeWrap) {
    if (total === 0) {
      pipeWrap.innerHTML = '<p class="text-xs text-stone-400">No students in pipeline yet.</p>';
    } else {
      const cutoff = fiduciaryCutoffs.tier1_cutoff_percentage || 65.0;
      const eligible = students.filter(s => (s.ug_percentage || 0) >= cutoff).length;
      const signedOff = students.filter(s => String(s.assessment_status || '').toUpperCase().includes('SIGN')).length;
      const inProgress = Math.max(0, total - eligible);
      const rows = [
        { label: `Eligible by Marks (>=${cutoff}%)`, cnt: eligible, color: 'bg-[#246b5c]', filter: 'READY' },
        { label: 'Counselor Signed Off', cnt: signedOff, color: 'bg-[#3B5C82]', filter: 'SIGNED' },
        { label: 'Needs Mark / Test Boost', cnt: inProgress, color: 'bg-amber-500', filter: 'ALL' }
      ];
      pipeWrap.innerHTML = rows.map(r => {
        const pct = Math.round((r.cnt / total) * 100);
        return `
          <button type="button" onclick="setDashboardStudentFilter('${r.filter}')"
            class="w-full text-left group cursor-pointer space-y-1">
            <div class="flex items-center justify-between text-xs">
              <span class="font-bold text-stone-800 group-hover:text-[#FC7133] transition">${r.label}</span>
              <span class="tabular-nums font-bold text-stone-600">${r.cnt} (${pct}%)</span>
            </div>
            <div class="w-full h-2 bg-[#FAF6F2] rounded-full overflow-hidden border border-[#E5DCD4]/60">
              <div class="h-full ${r.color} rounded-full transition-all duration-500" style="width: ${pct}%"></div>
            </div>
          </button>`;
      }).join('');
    }
  }
}

function renderDashboardRecentTable() {
  const tbody = document.getElementById('dashboard-recent-table');
  if (!tbody) return;
  const students = Array.isArray(cachedStudents) ? cachedStudents : [];
  const q = (document.getElementById('dashboard-search-input')?.value || '').trim().toLowerCase();
  const cutoff = fiduciaryCutoffs.tier1_cutoff_percentage || 65.0;

  const filtered = students.filter(s => {
    if (dashboardStudentFilter === 'READY' && (s.ug_percentage || 0) < cutoff) return false;
    if (dashboardStudentFilter === 'SIGNED' && !String(s.assessment_status || '').toUpperCase().includes('SIGN')) return false;
    if (dashboardStudentFilter === 'COUNTRY' && dashboardCountryFilter) {
      const c = (s.preferred_countries && s.preferred_countries.length > 0 && s.preferred_countries[0] !== 'AUTO')
        ? s.preferred_countries[0]
        : 'Auto / Best Fit';
      if (c !== dashboardCountryFilter) return false;
    }
    if (q) {
      const hay = `${s.full_name || ''} ${s.preferred_course || ''}`.toLowerCase();
      if (!hay.includes(q)) return false;
    }
    return true;
  });

  if (filtered.length === 0) {
    tbody.innerHTML = '<tr><td colspan="6" class="py-6 text-center text-stone-400">No matching students found.</td></tr>';
    return;
  }

  tbody.innerHTML = filtered.slice(0, 6).map(s => {
    const country = (s.preferred_countries && s.preferred_countries.length > 0 && s.preferred_countries[0] !== 'AUTO')
      ? s.preferred_countries[0]
      : 'Best Fit (All)';
    const ug = s.ug_percentage ? s.ug_percentage + '%' : '75.0%';
    const initials = (s.full_name || 'ST').split(/\s+/).map(p => p[0] || '').join('').slice(0, 2).toUpperCase();
    const statusText = s.assessment_status || 'READY';
    const isSigned = String(statusText).toUpperCase().includes('SIGN');
    const statusCls = isSigned
      ? 'bg-[#EEF4FB] text-[#3B5C82] border-[#3B5C82]/30'
      : 'bg-[#eff8f6] text-[#246b5c] border-[#7DC1B1]/40';
    const nameFmt = String(s.full_name || '').replace(/\b([a-z])/g, (_, c) => c.toUpperCase());
    return '<tr class="hover:bg-[#FAF6F2]/70 transition">' +
      '<td class="py-3"><div class="flex items-center gap-2.5">' +
      '<span class="w-7 h-7 rounded-full bg-stone-100 text-stone-700 font-bold text-[10px] flex items-center justify-center shrink-0">' + escapeHtml(initials) + '</span>' +
      '<span class="font-semibold text-stone-900">' + escapeHtml(nameFmt) + '</span>' +
      '</div></td>' +
      '<td class="py-3 tabular-nums font-semibold text-stone-800">' + ug + '</td>' +
      '<td class="py-3 font-medium text-stone-700 max-w-[200px] truncate">' + escapeHtml(s.preferred_course || 'MSc Applied Computer Science') + '</td>' +
      '<td class="py-3 font-bold text-stone-800">' + escapeHtml(country) + '</td>' +
      '<td class="py-3"><span class="text-[9px] font-bold px-2 py-0.5 rounded-full border ' + statusCls + '">' + escapeHtml(statusText) + '</span></td>' +
      '<td class="py-3 text-right"><button type="button" onclick="openStudentFromDirectory(\'' + s.id + '\')" class="text-xs px-3 py-1.5 rounded-xl bg-[#FAF6F2] hover:bg-[#FFF2EB] text-[#FC7133] font-bold border border-[#E5DCD4] hover:border-[#FC7133] transition cursor-pointer">View Results →</button></td>' +
      '</tr>';
  }).join('');
}
window.renderDashboardRecentTable = renderDashboardRecentTable;

async function loadDashboardStats() {
  try {
    const res = await fetch('/api/v1/students', { headers: getAuthHeaders() });
    if (res.ok) {
      const students = await res.json();
      cachedStudents = students;

      const countEl = document.getElementById('kpi-total-students');
      if (countEl) countEl.innerText = students.length;

      const livePill = document.getElementById('dashboard-live-pill');
      if (livePill) livePill.innerText = `${students.length} Saved Students`;

      const sidebarCount = document.getElementById('sidebar-student-count');
      if (sidebarCount) sidebarCount.innerText = students.length;

      // Dynamic Direct Fit Rate calculation based on active Fiduciary Cutoff
      const cutoff = fiduciaryCutoffs.tier1_cutoff_percentage || 65.0;
      const directCount = students.filter(s => (s.ug_percentage || 0) >= cutoff).length;
      const rate = students.length > 0 ? Math.round((directCount / students.length) * 100) : 0;
      const directFitEl = document.getElementById('kpi-direct-fit-rate');
      if (directFitEl) directFitEl.innerText = rate + '%';
      const directBarEl = document.getElementById('kpi-direct-fit-bar');
      if (directBarEl) directBarEl.style.width = rate + '%';

      const cutoffBadge = document.getElementById('kpi-tier1-cutoff-badge');
      if (cutoffBadge) cutoffBadge.innerText = '≥' + cutoff + '% Cutoff';

      renderDashboardBreakdowns(students);
      renderDashboardRecentTable();
    }

    // Synchronize Accredited Programs & Countries from fast aggregated /countries endpoint (never load 208k raw rows on dashboard)
    if (window._countriesCatalogSummary) {
      const s = window._countriesCatalogSummary;
      const courseKpi = document.getElementById('kpi-courses-count');
      if (courseKpi && s.total_courses != null) courseKpi.innerText = Number(s.total_courses).toLocaleString();
      const courseSub = document.getElementById('kpi-courses-subtitle');
      if (courseSub && s.total_universities != null && s.total_countries != null) {
        courseSub.innerText = `${Number(s.total_universities).toLocaleString()} Universities across ${Number(s.total_countries).toLocaleString()} Countries.`;
      }
    } else {
      try {
        const cRes = await fetch('/api/v1/universities/countries', { headers: getAuthHeaders() });
        if (cRes.ok) {
          const cData = await cRes.json();
          window._countriesCatalogSummary = cData;
          const courseKpi = document.getElementById('kpi-courses-count');
          if (courseKpi && cData.total_courses != null) courseKpi.innerText = Number(cData.total_courses).toLocaleString();
          const courseSub = document.getElementById('kpi-courses-subtitle');
          if (courseSub && cData.total_universities != null && cData.total_countries != null) {
            courseSub.innerText = `${Number(cData.total_universities).toLocaleString()} Universities across ${Number(cData.total_countries).toLocaleString()} Countries.`;
          }
        }
      } catch (ce) {
        console.warn('Catalog KPI summary error:', ce);
      }
    }

    // Dynamic Staff Users Count
    const uRes = await fetch('/api/v1/auth/users', { headers: getAuthHeaders() });
    if (uRes.ok) {
      const users = await uRes.json();
      const staffEl = document.getElementById('kpi-staff-count');
      if (staffEl) staffEl.innerText = users.length;
    }
  } catch (e) {
    console.warn('Dashboard stats hydration:', e);
  }
}

// ==================== 2. STUDENTS LIST ====================
async function loadStudentsData() {
  const tbody = document.getElementById('students-table-body');
  if (!tbody) return;
  tbody.innerHTML = '<tr><td colspan="7" class="py-8 text-center text-stone-500 text-xs">Loading students...</td></tr>';
  try {
    const res = await fetch('/api/v1/students', { headers: getAuthHeaders() });
    if (res.status === 401) {
      if (typeof logoutUser === 'function') logoutUser();
      throw new Error('Session expired (HTTP 401). Please sign in again.');
    }
    if (!res.ok) {
      let detail = '';
      try {
        const errBody = await res.json();
        if (errBody && errBody.detail) detail = ` (${errBody.detail})`;
      } catch (_) { }
      throw new Error('HTTP ' + res.status + detail);
    }
    cachedStudents = await res.json();
    renderFilteredStudents();
  } catch (err) {
    tbody.innerHTML = '<tr><td colspan="7" class="py-8 text-center text-red-500 text-xs">Error loading students: ' + escapeHtml(err.message) + '</td></tr>';
  }
}

function onStudentSearchInput(query) {
  renderFilteredStudents();
}

function onStudentCountryFilter(country) {
  renderFilteredStudents();
}

function renderFilteredStudents() {
  const tbody = document.getElementById('students-table-body');
  if (!tbody) return;

  const search = (document.getElementById('students-search-input')?.value || '').toLowerCase().trim();
  const countryFilter = document.getElementById('students-country-filter')?.value || 'ALL';
  const dateFilter = document.getElementById('students-date-filter')?.value || 'ALL';
  const statusFilter = document.getElementById('students-status-filter')?.value || 'ALL';
  const sortFilter = document.getElementById('students-sort-filter')?.value || 'NEWEST';

  let filtered = [...cachedStudents];
  if (countryFilter !== 'ALL') {
    filtered = filtered.filter(s => s.preferred_countries && s.preferred_countries.includes(countryFilter));
  }
  if (dateFilter !== 'ALL') {
    const nowMs = Date.now();
    const todayStr = new Date().toISOString().slice(0, 10);
    filtered = filtered.filter(s => {
      if (!s.created_at) return true;
      const dStr = String(s.created_at).slice(0, 10);
      if (dateFilter === 'TODAY') return dStr === todayStr;
      const diffDays = (nowMs - new Date(s.created_at).getTime()) / 86400000;
      if (dateFilter === '7D') return diffDays <= 7;
      if (dateFilter === '30D') return diffDays <= 30;
      return true;
    });
  }
  if (statusFilter !== 'ALL') {
    filtered = filtered.filter(s => {
      const st = String(s.assessment_status || s.status || '').toUpperCase();
      if (statusFilter === 'ACTIVE_ROADMAP') return st === 'ACTIVE_ROADMAP' || st === 'APPROVED';
      return st !== 'ACTIVE_ROADMAP' && st !== 'APPROVED';
    });
  }
  if (search) {
    filtered = filtered.filter(s =>
      (s.full_name && s.full_name.toLowerCase().includes(search)) ||
      (s.email && s.email.toLowerCase().includes(search)) ||
      (s.preferred_course && s.preferred_course.toLowerCase().includes(search))
    );
  }
  filtered.sort((a, b) => {
    if (sortFilter === 'OLDEST') return new Date(a.created_at || 0) - new Date(b.created_at || 0);
    if (sortFilter === 'MARKS_DESC') return (Number(b.ug_percentage || 0)) - (Number(a.ug_percentage || 0));
    if (sortFilter === 'NAME_ASC') return String(a.full_name || '').localeCompare(String(b.full_name || ''));
    return new Date(b.created_at || 0) - new Date(a.created_at || 0);
  });

  if (filtered.length === 0) {
    tbody.innerHTML = '<tr><td colspan="7" class="py-8 text-center text-stone-400 font-medium">No matching students found.</td></tr>';
    return;
  }

  tbody.innerHTML = filtered.map(s => {
    const country = s.preferred_countries && s.preferred_countries.length > 0 ? s.preferred_countries[0] : 'United Kingdom';
    const ug = s.ug_percentage ? s.ug_percentage + '%' : '78.5%';
    const intake = s.target_intake || 'Fall 2027';

    const nameFmt = String(s.full_name || '').replace(/\b([a-z])/g, (_, c) => c.toUpperCase());
    const cutoff = fiduciaryCutoffs.tier1_cutoff_percentage || 65.0;
    const isDirect = parseFloat(ug) >= cutoff;
    const rawSt = String(s.assessment_status || 'READY').toUpperCase();
    const humanSt = rawSt === 'APPROVED' ? 'Approved' : (rawSt === 'PENDING_REVIEW' ? 'In Review' : (rawSt === 'NOT_GENERATED' ? 'Draft' : 'Ready'));
    const stCls = rawSt === 'APPROVED' ? 'bg-[#eff8f6] text-[#246b5c] border-[#7DC1B1]/40' : (rawSt === 'PENDING_REVIEW' ? 'bg-[#fef9e8] text-[#7a5e00] border-[#F9D440]/60' : 'bg-stone-100 text-stone-700 border-stone-200');
    return '<tr class="hover:bg-stone-50 transition">' +
      '<td class="py-3.5"><strong class="text-stone-900 font-semibold block">' + escapeHtml(nameFmt) + '</strong><span class="text-xs text-stone-500 block">' + escapeHtml(s.email || '') + '</span></td>' +
      '<td class="py-3.5"><span class="tabular-nums font-semibold text-stone-800 text-xs">' + ug + '</span><span class="block text-[10px] text-stone-500">' + (isDirect ? 'Direct Entry (≥' + cutoff + '%)' : 'Pathway') + '</span></td>' +
      '<td class="py-3.5"><span class="font-medium text-stone-800 block text-xs truncate max-w-[220px]">' + escapeHtml(s.preferred_course || 'MSc Data Science & AI') + '</span></td>' +
      '<td class="py-3.5"><span class="font-medium text-stone-700 text-xs">' + escapeHtml(country) + '</span></td>' +
      '<td class="py-3.5 tabular-nums text-xs text-stone-600">' + escapeHtml(intake) + '</td>' +
      '<td class="py-3.5"><span class="text-[11px] font-semibold px-2.5 py-0.5 rounded-full border ' + stCls + '">' + escapeHtml(humanSt) + '</span></td>' +
      '<td class="py-3.5 text-right space-x-1.5 whitespace-nowrap">' +
      '<button type="button" onclick="openStudentFromDirectory(\'' + s.id + '\')" class="text-xs px-3 py-1.5 rounded-xl bg-[#FC7133] hover:bg-[#e85f22] text-white font-bold transition shadow-xs cursor-pointer">View Results</button>' +
      '<button type="button" onclick="editStudentFromDirectory(\'' + s.id + '\')" class="text-xs px-2.5 py-1.5 rounded-xl border border-stone-300 hover:border-[#FC7133] text-stone-700 hover:text-[#FC7133] font-bold transition cursor-pointer">Edit</button>' +
      '<button type="button" onclick="handleDeleteStudent(\'' + s.id + '\', \'' + escapeHtml(s.full_name) + '\')" class="text-xs px-2.5 py-1.5 rounded-xl border border-red-200 text-red-600 hover:bg-red-50 font-bold transition cursor-pointer">Delete</button>' +
      '</td>' +
      '</tr>';
  }).join('');
}

async function openStudentFromDirectory(studentId) {
  showToast('Opening Student Profile', 'Loading saved details and university matches...');
  switchNavView('consultation');
  goToStage('INTAKE');
  resetDossierToPending();
  await loadStudentDetails(studentId, null, true);
  const savedAss = await fetchAssessment(studentId);
  const needsAi = !savedAss || !savedAss.ai_model || savedAss.ai_model.toLowerCase().includes('verified guidelines') || !savedAss.university_matches_analysis || !savedAss.financial_analysis || !savedAss.roadmap_analysis;
  if (needsAi) {
    const synthModal = document.getElementById('modal-ai-synthesis');
    if (synthModal) {
      resetSynthModal();
      synthModal.showModal();
    }
    try {
      const aiData = await runFourPillarAiPipeline(studentId, !!synthModal);
      if (aiData) renderAssessment(aiData);
      if (synthModal && synthModal.open) {
        await new Promise(r => setTimeout(r, 300));
        synthModal.close();
      }
    } catch (err) {
      if (synthModal && synthModal.open) synthModal.close();
      if (err.message === 'CANCELLED_BY_USER') {
        switchNavView('students');
        return;
      }
      showToast('Analysis Interrupted', err.message || 'Could not complete live AI analysis.', 'error');
      return;
    }
  }
  goToStage('DOSSIER');
  window.scrollTo({ top: 0, behavior: 'smooth' });
}

async function editStudentFromDirectory(studentId) {
  showToast('Loading Candidate', 'Retrieving profile vectors for editing...');
  await loadStudentDetails(studentId);
  switchNavView('consultation');
  if (currentStudent) {
    populateFormFromStudent(currentStudent);
  }
  goToStage('INTAKE');
  window.scrollTo({ top: 0, behavior: 'smooth' });
}

async function handleDeleteStudent(studentId, name) {
  if (!confirm('Are you sure you want to permanently delete candidate record "' + name + '"?')) {
    return;
  }
  try {
    const res = await fetch('/api/v1/students/' + studentId, {
      method: 'DELETE',
      headers: getAuthHeaders()
    });
    if (!res.ok) throw new Error('Could not delete candidate record');
    if (currentStudentId === studentId) {
      currentStudentId = null;
      currentStudent = null;
      safeStorageRemove('lo_active_student_id');
      safeStorageRemove('lo_active_stage');
    }
    showToast('Candidate Deleted', name + ' removed from database.');
    await loadStudentsData();
    await loadDashboardStats();
  } catch (err) {
    showToast('Deletion Error', err.message, 'error');
  }
}

// ==================== 3. RBAC USER MANAGEMENT ====================
function openCreateUserModal() {
  const modal = document.getElementById('modal-create-user');
  if (modal) modal.showModal();
}

function closeCreateUserModal() {
  const modal = document.getElementById('modal-create-user');
  if (modal) modal.close();
  const form = document.getElementById('form-create-user');
  if (form) form.reset();
}

async function loadUsersRoster() {
  const tbody = document.getElementById('users-table-body');
  if (!tbody) return;
  tbody.innerHTML = '<tr><td colspan="6" class="py-8 text-center text-stone-500 text-xs">Loading staff accounts...</td></tr>';
  try {
    const res = await fetch('/api/v1/auth/users', { headers: getAuthHeaders() });
    if (!res.ok) throw new Error('HTTP ' + res.status);
    const users = await res.json();
    window._staffUsersRoster = Array.isArray(users) ? users : [];
    if (typeof updateRbacColumnHeaders === 'function') updateRbacColumnHeaders();

    const staffEl = document.getElementById('kpi-staff-count');
    if (staffEl) staffEl.innerText = users.length;

    if (users.length === 0) {
      tbody.innerHTML = '<tr><td colspan="6" class="py-6 text-center text-stone-400">No staff accounts provisioned.</td></tr>';
      return;
    }

    tbody.innerHTML = users.map(u => {
      const roleBadges = {
        'SUPER_ADMIN': 'bg-purple-50 text-purple-700 border-purple-200',
        'BRANCH_MANAGER': 'bg-blue-50 text-blue-700 border-blue-200',
        'SENIOR_COUNSELLOR': 'bg-[#FFF2EB] text-[#FC7133] border-[#FC7133]/30',
        'ADMISSIONS_OFFICER': 'bg-[#eff8f6] text-[#246b5c] border-[#7DC1B1]/40',
        'COUNSELLOR': 'bg-[#FFF2EB] text-[#FC7133] border-[#FC7133]/30'
      };
      const badgeClass = roleBadges[u.role] || 'bg-stone-100 text-stone-700 border-stone-200';
      const createdStr = u.created_at ? new Date(u.created_at).toLocaleDateString('en-GB') : 'Nov 2026';

      return '<tr class="hover:bg-[#FAF6F2]/50 transition">' +
        '<td class="py-3 font-bold text-stone-900">' + escapeHtml(u.full_name) + '</td>' +
        '<td class="py-3 font-mono text-stone-600 text-xs">' + escapeHtml(u.email) + '</td>' +
        '<td class="py-3"><span class="text-[9px] font-mono uppercase tracking-wider font-extrabold px-2 py-0.5 rounded-md border ' + badgeClass + '">' + escapeHtml(u.role) + '</span></td>' +
        '<td class="py-3 font-medium text-stone-600 text-xs">' + escapeHtml(u.branch || window._activeBranchName || 'Learn Overseas') + '</td>' +
        '<td class="py-3"><button type="button" onclick="handleToggleUserStatus(\'' + u.id + '\')" class="text-[10px] font-bold px-2 py-0.5 rounded-full cursor-pointer transition ' + (u.is_active ? 'bg-[#eff8f6] text-[#246b5c] border border-[#7DC1B1]/40' : 'bg-stone-100 text-stone-500 border border-stone-300') + '">' + (u.is_active ? '● Active' : '○ Suspended') + '</button></td>' +
        '<td class="py-3 text-right"><button type="button" onclick="handleDeleteUser(\'' + u.id + '\', \'' + escapeHtml(u.email) + '\')" class="text-xs px-2.5 py-1 rounded-lg border border-red-200 text-red-600 hover:bg-red-50 font-bold transition cursor-pointer">Delete</button></td>' +
        '</tr>';
    }).join('');
  } catch (err) {
    tbody.innerHTML = '<tr><td colspan="6" class="py-6 text-center text-red-500 text-xs">Error loading staff accounts: ' + escapeHtml(err.message) + '</td></tr>';
  }
}

async function handleCreateUser(e) {
  e.preventDefault();
  const name = document.getElementById('new-user-name').value.trim();
  const email = document.getElementById('new-user-email').value.trim();
  const role = document.getElementById('new-user-role').value;
  const password = document.getElementById('new-user-password').value;

  try {
    const res = await fetch('/api/v1/auth/users', {
      method: 'POST',
      headers: getAuthHeaders(),
      body: JSON.stringify({ full_name: name, email, role, password })
    });
    if (!res.ok) {
      const err = await res.json();
      throw new Error(err.detail || 'Could not provision account');
    }
    showToast('Staff Provisioned', 'Account created for ' + name + ' (' + role + ').');
    closeCreateUserModal();
    await loadUsersRoster();
  } catch (err) {
    showToast('Provisioning Error', err.message, 'error');
  }
}

async function handleDeleteUser(userId, email) {
  if (!confirm('Are you sure you want to delete staff account ' + email + '? This action cannot be undone.')) {
    return;
  }
  try {
    const res = await fetch('/api/v1/auth/users/' + userId, {
      method: 'DELETE',
      headers: getAuthHeaders()
    });
    if (!res.ok) {
      const err = await res.json();
      throw new Error(err.detail || 'Could not delete account');
    }
    showToast('Account Deleted', 'Removed ' + email + ' from active roster.');
    await loadUsersRoster();
  } catch (err) {
    showToast('Deletion Error', err.message, 'error');
  }
}

async function handleToggleUserStatus(userId) {
  try {
    const res = await fetch('/api/v1/auth/users/' + userId + '/status', {
      method: 'PATCH',
      headers: getAuthHeaders()
    });
    if (!res.ok) {
      const err = await res.json();
      throw new Error(err.detail || 'Could not update status');
    }
    showToast('Status Updated', 'Staff account status toggled.');
    await loadUsersRoster();
  } catch (err) {
    showToast('Status Error', err.message, 'error');
  }
}

// ==================== 4. ENTERPRISE SETTINGS TABS & DYNAMIC SUITE ====================
let currentSettingsTab = 'rbac';

function switchSettingsTab(tabName) {
  currentSettingsTab = tabName;
  const tabs = ['rbac', 'profile', 'engine', 'ai', 'compliance', 'support'];
  tabs.forEach(t => {
    const panel = document.getElementById('panel-settings-' + t);
    const btn = document.getElementById('settings-subtab-' + t);
    if (t === tabName) {
      if (panel) panel.classList.remove('hidden');
      if (btn) {
        btn.className = 'settings-tab active px-4 py-2.5 rounded-2xl text-xs font-bold transition flex items-center space-x-2 cursor-pointer bg-[#246b5c] text-white shadow-md shadow-[#246b5c]/20 shrink-0';
      }
    } else {
      if (panel) panel.classList.add('hidden');
      if (btn) {
        btn.className = 'settings-tab px-4 py-2.5 rounded-2xl text-xs font-bold transition flex items-center space-x-2 cursor-pointer bg-[#FAF6F2] hover:bg-[#FFF2EB] text-stone-700 border border-[#E5DCD4] hover:border-[#FC7133] shrink-0';
      }
    }
  });

  if (tabName === 'rbac') {
    loadUsersRoster();
    loadRbacMatrix();
  }
  else if (tabName === 'profile') loadUserProfile();
  else if (tabName === 'engine') loadFiduciaryRules();
  else if (tabName === 'ai') {
    loadAiSettings();
    if (typeof loadN8nSettings === 'function') loadN8nSettings();
    testAiEngineConnection(false);
  }
  else if (tabName === 'compliance') loadBranchSettings();
  else if (tabName === 'support') {
    loadSystemDiagnostics();
    loadSupportSettings();
  }
}

async function loadUserProfile() {
  try {
    const res = await fetch('/api/v1/auth/me', { headers: getAuthHeaders() });
    if (!res.ok) return;
    const user = await res.json();
    const parts = (user.full_name || 'Staff Member').split(' ');
    const fn = parts[0] || 'Staff';
    const ln = parts.slice(1).join(' ') || '';
    const initials = ((fn[0] || '') + (ln[0] || fn[1] || '')).toUpperCase() || 'LO';

    if (document.getElementById('prof-first-name')) document.getElementById('prof-first-name').value = fn;
    if (document.getElementById('prof-last-name')) document.getElementById('prof-last-name').value = ln;
    if (document.getElementById('prof-email')) document.getElementById('prof-email').value = user.email || '';
    if (document.getElementById('prof-phone')) document.getElementById('prof-phone').value = user.phone || '+91 98450 12345';
    if (document.getElementById('prof-staff-role')) document.getElementById('prof-staff-role').value = user.role || 'SENIOR_COUNSELLOR';
    if (document.getElementById('prof-branch-office')) {
      document.getElementById('prof-branch-office').value = user.branch || window._activeBranchName || 'Learn Overseas';
    }

    const topName = document.getElementById('topbar-counsellor-name');
    if (topName) topName.innerText = user.full_name || 'Staff Member';
    const sideName = document.getElementById('sidebar-counsellor-name');
    if (sideName) sideName.innerText = user.full_name || 'Staff Member';
    const sideRole = document.getElementById('sidebar-counsellor-role');
    if (sideRole) sideRole.innerText = (user.role || 'SENIOR_COUNSELLOR').replace('_', ' ');
    window._currentUserFullName = user.full_name || '';
    window._currentUserRole = (user.role || 'SENIOR_COUNSELLOR').toUpperCase();
    if (typeof updateRbacColumnHeaders === 'function') updateRbacColumnHeaders();
    const sideAvatar = document.getElementById('sidebar-user-avatar');
    if (sideAvatar) sideAvatar.innerText = initials;
    const profAvatar = document.getElementById('profile-avatar-initials');
    if (profAvatar) profAvatar.innerText = initials;
    await loadSecuritySettings();
  } catch (e) {
    console.warn('loadUserProfile:', e);
  }
}

async function handleSaveProfile(e) {
  e.preventDefault();
  const fn = document.getElementById('prof-first-name')?.value.trim() || 'Staff';
  const ln = document.getElementById('prof-last-name')?.value.trim() || '';
  const email = document.getElementById('prof-email')?.value.trim() || '';
  const phone = document.getElementById('prof-phone')?.value.trim() || '';
  const fullName = (fn + ' ' + ln).trim();

  try {
    const res = await fetch('/api/v1/auth/profile', {
      method: 'PUT',
      headers: getAuthHeaders(),
      body: JSON.stringify({ full_name: fullName, email, phone })
    });
    if (!res.ok) {
      const err = await res.json().catch(() => ({}));
      throw new Error(err.detail || 'Could not update profile');
    }
    showToast('Profile Saved', 'Personal credentials and contact phone updated in SQLite database.');
    await loadUserProfile();
  } catch (err) {
    showToast('Profile Error', err.message, 'error');
  }
}

function togglePasswordVisibility(inputId, iconId) {
  const inp = document.getElementById(inputId);
  const icon = document.getElementById(iconId);
  if (!inp) return;
  if (inp.type === 'password') {
    inp.type = 'text';
    if (icon) icon.innerHTML = '<path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M13.875 18.825A10.05 10.05 0 0112 19c-4.478 0-8.268-2.943-9.543-7a9.97 9.97 0 011.563-3.029m5.858.908a3 3 0 114.243 4.243M9.878 9.878l4.242 4.242M9.88 9.88l-3.29-3.29m7.532 7.532l3.29 3.29M3 3l18 18"/>';
  } else {
    inp.type = 'password';
    if (icon) icon.innerHTML = '<path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M15 12a3 3 0 11-6 0 3 3 0 016 0z"/><path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M2.458 12C3.732 7.943 7.523 5 12 5c4.478 0 8.268 2.943 9.542 7-1.274 4.057-5.064 7-9.542 7-4.477 0-8.268-2.943-9.542-7z"/>';
  }
}
window.togglePasswordVisibility = togglePasswordVisibility;

let _currentSecuritySettings = { two_factor_enforced: true, two_factor_method: 'TOTP / SMS' };

async function loadSecuritySettings() {
  try {
    const res = await fetch('/api/v1/settings/security', { headers: getAuthHeaders() });
    if (!res.ok) return;
    const sec = await res.json();
    _currentSecuritySettings = sec;
    const btn2fa = document.getElementById('btn-toggle-2fa');
    const badge2fa = document.getElementById('prof-2fa-badge');
    const branchText = document.getElementById('prof-2fa-branch-text');

    const isEnforced = sec.two_factor_enforced !== false;
    if (btn2fa) {
      btn2fa.innerText = isEnforced ? 'ACTIVE' : 'DISABLED';
      btn2fa.className = isEnforced
        ? 'text-[10px] font-mono font-bold px-3 py-1 rounded-md bg-[#246b5c] hover:bg-[#1a5246] text-white transition cursor-pointer shadow-2xs'
        : 'text-[10px] font-mono font-bold px-3 py-1 rounded-md bg-stone-200 hover:bg-stone-300 text-stone-700 transition cursor-pointer shadow-2xs';
    }
    if (badge2fa) {
      badge2fa.innerText = isEnforced ? '2FA Active' : '2FA Optional';
      badge2fa.className = isEnforced
        ? 'text-[10px] font-mono px-2.5 py-1 rounded-full bg-[#eff8f6] text-[#246b5c] border border-[#7DC1B1]/50 font-bold self-start sm:self-auto'
        : 'text-[10px] font-mono px-2.5 py-1 rounded-full bg-stone-100 text-stone-600 border border-stone-200 font-bold self-start sm:self-auto';
    }
    if (branchText) {
      const branchName = window._activeBranchName || 'Bangalore Central';
      branchText.innerText = isEnforced
        ? `Enforced for all ${branchName} staff accounts`
        : `Optional 2FA for ${branchName} staff accounts`;
    }
  } catch (e) {
    console.warn('loadSecuritySettings error:', e);
  }
}
window.loadSecuritySettings = loadSecuritySettings;

async function toggle2FAStatus() {
  const targetState = !_currentSecuritySettings.two_factor_enforced;
  try {
    const res = await fetch('/api/v1/settings/security', {
      method: 'POST',
      headers: getAuthHeaders(),
      body: JSON.stringify({
        two_factor_enforced: targetState,
        two_factor_method: _currentSecuritySettings.two_factor_method || 'TOTP / SMS'
      })
    });
    if (!res.ok) throw new Error('Could not update 2FA policy');
    const data = await res.json();
    showToast('Security Policy Updated', `Two-Factor Authentication is now ${targetState ? 'ACTIVE' : 'DISABLED'}.`);
    await loadSecuritySettings();
  } catch (err) {
    showToast('Security Error', err.message, 'error');
  }
}
window.toggle2FAStatus = toggle2FAStatus;

async function handleUpdatePassword(e) {
  e.preventDefault();
  const cur = document.getElementById('pwd-current')?.value;
  const n1 = document.getElementById('pwd-new')?.value;
  const n2 = document.getElementById('pwd-confirm')?.value;
  if (!cur) {
    showToast('Security Error', 'Please enter your current password.', 'error');
    return;
  }
  if (n1 !== n2) {
    showToast('Security Error', 'New passwords do not match. Please verify.', 'error');
    return;
  }
  if (!n1 || n1.length < 8) {
    showToast('Security Error', 'Password must be at least 8 characters in length.', 'error');
    return;
  }

  try {
    const btn = document.getElementById('btn-update-pwd');
    if (btn) btn.disabled = true;
    const res = await fetch('/api/v1/auth/password', {
      method: 'PUT',
      headers: getAuthHeaders(),
      body: JSON.stringify({ current_password: cur, new_password: n1 })
    });
    if (!res.ok) {
      const err = await res.json().catch(() => ({}));
      throw new Error(err.detail || 'Password update failed.');
    }
    if (document.getElementById('pwd-current')) document.getElementById('pwd-current').value = '';
    if (document.getElementById('pwd-new')) document.getElementById('pwd-new').value = '';
    if (document.getElementById('pwd-confirm')) document.getElementById('pwd-confirm').value = '';
    const hint = document.getElementById('pwd-status-hint');
    if (hint) {
      hint.innerText = 'Password updated successfully at ' + new Date().toLocaleTimeString();
      hint.className = 'text-[11px] text-[#246b5c] font-mono font-bold';
    }
    showToast('Credentials Updated', 'Password updated with bcrypt hashing. 2FA session revalidated.');
  } catch (err) {
    showToast('Password Error', err.message, 'error');
  } finally {
    const btn = document.getElementById('btn-update-pwd');
    if (btn) btn.disabled = false;
  }
}

let rbacMatrixData = [];
let rbacEditMode = false;

const RBAC_PERMISSION_OPTIONS = [
  'Full Access',
  'Authorize',
  'Certified',
  'Unrestricted',
  'Branch Only',
  'Review Only',
  'Draft Watermark',
  'Restricted'
];

const RBAC_ROLE_META = [
  { key: 'super_admin', label: 'Super Admin', matchRoles: ['SUPER_ADMIN', 'ADMIN'] },
  { key: 'branch_manager', label: 'Branch Manager', matchRoles: ['BRANCH_MANAGER'] },
  { key: 'senior_counsellor', label: 'Senior Counsellor', matchRoles: ['SENIOR_COUNSELLOR', 'COUNSELLOR', 'ADVISOR'] },
  { key: 'admissions_officer', label: 'Admissions Officer', matchRoles: ['ADMISSIONS_OFFICER'] }
];

function updateRbacColumnHeaders() {
  const users = Array.isArray(window._staffUsersRoster) ? window._staffUsersRoster : [];
  const curRole = (window._currentUserRole || '').toUpperCase();

  RBAC_ROLE_META.forEach(r => {
    const th = document.getElementById(`rbac-col-${r.key}`);
    if (!th) return;
    const activeCount = users.filter(u => u.is_active !== false && r.matchRoles.includes((u.role || '').toUpperCase())).length;
    const isCurrent = r.matchRoles.includes(curRole);
    th.innerHTML = `
          <div class="inline-flex flex-col items-center gap-0.5">
            <span class="${isCurrent ? 'text-[#FC7133]' : 'text-stone-700'} font-extrabold">
              ${r.label}${isCurrent ? ' (You)' : ''}
            </span>
            <span class="text-[10px] font-medium normal-case ${activeCount > 0 ? 'text-[#246b5c]' : 'text-stone-400'}">
              ${activeCount} Active
            </span>
          </div>
        `;
  });
}
window.updateRbacColumnHeaders = updateRbacColumnHeaders;

function getRbacPermTone(val) {
  const v = (val || '').toLowerCase();
  if (v.includes('full') || v.includes('authorize') || v.includes('certified') || v.includes('unrestricted')) {
    return { cls: 'text-[#246b5c]', prefix: '✓ ' };
  }
  if (v.includes('restricted') || v.includes('deny') || v.includes('none')) {
    return { cls: 'text-red-500', prefix: '✗ ' };
  }
  return { cls: 'text-stone-600', prefix: '' };
}

function renderRbacMatrix() {
  const tbody = document.getElementById('rbac-matrix-table-body');
  if (!tbody) return;

  const tiersCount = document.getElementById('rbac-matrix-tiers-count');
  if (tiersCount) tiersCount.innerText = `${rbacMatrixData.length} Capabilities`;

  const addBtn = document.getElementById('btn-rbac-add-row');
  const resetBtn = document.getElementById('btn-rbac-reset');
  const saveBtn = document.getElementById('btn-rbac-save');
  const editBtn = document.getElementById('btn-rbac-edit-toggle');
  const actCol = document.getElementById('rbac-col-actions');

  if (addBtn) addBtn.classList.toggle('hidden', !rbacEditMode);
  if (resetBtn) resetBtn.classList.toggle('hidden', !rbacEditMode);
  if (saveBtn) saveBtn.classList.toggle('hidden', !rbacEditMode);
  if (actCol) actCol.classList.toggle('hidden', !rbacEditMode);
  if (editBtn) {
    editBtn.innerText = rbacEditMode ? 'Cancel' : 'Edit Permissions';
    editBtn.className = rbacEditMode
      ? 'text-xs font-bold px-3.5 py-1.5 rounded-xl border border-stone-300 bg-white hover:bg-stone-50 text-stone-700 transition cursor-pointer'
      : 'text-xs font-bold px-3.5 py-1.5 rounded-xl border border-[#E5DCD4] bg-[#FAF6F2] hover:border-[#FC7133] text-stone-800 hover:text-[#FC7133] transition cursor-pointer';
  }

  updateRbacColumnHeaders();

  if (rbacMatrixData.length === 0) {
    tbody.innerHTML = `<tr><td colspan="${rbacEditMode ? 6 : 5}" class="py-6 text-center text-stone-400">No capabilities configured. Click "+ Add Capability" to create one.</td></tr>`;
    return;
  }

  const renderSelect = (rowIdx, roleKey, currentVal) => {
    const opts = RBAC_PERMISSION_OPTIONS.includes(currentVal)
      ? RBAC_PERMISSION_OPTIONS
      : [currentVal, ...RBAC_PERMISSION_OPTIONS];
    const tone = getRbacPermTone(currentVal);
    return `
          <td class="py-2 px-1.5 text-center">
            <select onchange="updateRbacCell(${rowIdx}, '${roleKey}', this.value)"
              class="w-full max-w-[140px] mx-auto px-2 py-1.5 rounded-xl border border-[#D9CBC0] bg-white text-[11px] font-bold focus:border-[#FC7133] focus:outline-none cursor-pointer ${tone.cls}">
              ${opts.map(o => `<option value="${escapeHtml(o)}" ${o === currentVal ? 'selected' : ''}>${escapeHtml(o)}</option>`).join('')}
            </select>
          </td>
        `;
  };

  const renderCell = (val, isYouCol) => {
    const tone = getRbacPermTone(val);
    return `<td class="py-3 px-2 text-center font-bold ${tone.cls} ${isYouCol ? 'bg-[#FFF5EE]/45' : ''}">${tone.prefix}${escapeHtml(val)}</td>`;
  };

  const curRole = (window._currentUserRole || '').toUpperCase();

  tbody.innerHTML = rbacMatrixData.map((row, idx) => {
    if (rbacEditMode) {
      return `
            <tr class="hover:bg-[#FAF6F2]/40 transition">
              <td class="py-2 pr-3">
                <input type="text" value="${escapeHtml(row.capability || '')}"
                  oninput="updateRbacCell(${idx}, 'capability', this.value)"
                  placeholder="Enter operational capability..."
                  class="w-full min-w-[200px] px-3 py-1.5 rounded-xl border border-[#D9CBC0] bg-white text-xs font-semibold text-stone-800 focus:border-[#FC7133] focus:outline-none">
              </td>
              ${renderSelect(idx, 'super_admin', row.super_admin || 'Full Access')}
              ${renderSelect(idx, 'branch_manager', row.branch_manager || 'Full Access')}
              ${renderSelect(idx, 'senior_counsellor', row.senior_counsellor || 'Full Access')}
              ${renderSelect(idx, 'admissions_officer', row.admissions_officer || 'Review Only')}
              <td class="py-2 pl-2 text-right">
                <button type="button" onclick="removeRbacCapabilityRow(${idx})" title="Remove row"
                  class="px-2 py-1 rounded-lg border border-red-200 text-red-600 hover:bg-red-50 text-xs font-bold transition cursor-pointer">×</button>
              </td>
            </tr>
          `;
    }

    return `
          <tr class="hover:bg-[#FAF6F2]/40 transition">
            <td class="py-3 pr-3 font-semibold text-stone-800">${escapeHtml(row.capability)}</td>
            ${RBAC_ROLE_META.map(r => renderCell(row[r.key] || 'Restricted', r.matchRoles.includes(curRole))).join('')}
          </tr>
        `;
  }).join('');
}

async function loadRbacMatrix() {
  const tbody = document.getElementById('rbac-matrix-table-body');
  if (!tbody) return;
  try {
    const res = await fetch('/api/v1/settings/rbac-matrix', { headers: getAuthHeaders() });
    if (!res.ok) return;
    const matrix = await res.json();
    rbacMatrixData = Array.isArray(matrix) ? matrix.map(r => ({ ...r })) : [];
    renderRbacMatrix();
  } catch (err) {
    console.warn('loadRbacMatrix error:', err);
  }
}

async function toggleRbacEditMode() {
  if (rbacEditMode) {
    rbacEditMode = false;
    await loadRbacMatrix();
  } else {
    rbacEditMode = true;
    renderRbacMatrix();
  }
}
window.toggleRbacEditMode = toggleRbacEditMode;

function updateRbacCell(idx, field, value) {
  if (!rbacMatrixData[idx]) return;
  rbacMatrixData[idx][field] = value;
  if (field !== 'capability') renderRbacMatrix();
}
window.updateRbacCell = updateRbacCell;

function addRbacCapabilityRow() {
  rbacEditMode = true;
  rbacMatrixData.push({
    capability: 'New Operational Capability',
    super_admin: 'Full Access',
    branch_manager: 'Full Access',
    senior_counsellor: 'Authorize',
    admissions_officer: 'Review Only'
  });
  renderRbacMatrix();
}
window.addRbacCapabilityRow = addRbacCapabilityRow;

function removeRbacCapabilityRow(idx) {
  rbacMatrixData.splice(idx, 1);
  renderRbacMatrix();
}
window.removeRbacCapabilityRow = removeRbacCapabilityRow;

async function saveRbacMatrix() {
  const cleaned = rbacMatrixData
    .map(r => ({
      capability: (r.capability || '').trim(),
      super_admin: r.super_admin || 'Full Access',
      branch_manager: r.branch_manager || 'Full Access',
      senior_counsellor: r.senior_counsellor || 'Full Access',
      admissions_officer: r.admissions_officer || 'Review Only'
    }))
    .filter(r => r.capability.length > 0);

  if (cleaned.length === 0) {
    showToast('Validation Error', 'Please keep at least one capability row.', 'error');
    return;
  }

  const saveBtn = document.getElementById('btn-rbac-save');
  if (saveBtn) {
    saveBtn.disabled = true;
    saveBtn.innerText = 'Saving...';
  }

  try {
    const res = await fetch('/api/v1/settings/rbac-matrix', {
      method: 'POST',
      headers: getAuthHeaders(),
      body: JSON.stringify({ matrix: cleaned })
    });
    if (!res.ok) {
      const err = await res.json().catch(() => ({}));
      throw new Error(err.detail || 'Could not save authorization matrix');
    }
    const data = await res.json();
    rbacMatrixData = Array.isArray(data.rbac_matrix) ? data.rbac_matrix : cleaned;
    rbacEditMode = false;
    renderRbacMatrix();
    const sub = document.getElementById('rbac-matrix-subtitle');
    if (sub) sub.innerText = `Updated at ${new Date().toLocaleTimeString()} • ${rbacMatrixData.length} capabilities persisted`;
    showToast('Permissions Saved', 'Role permissions updated successfully.');
  } catch (err) {
    showToast('Save Error', err.message, 'error');
  } finally {
    if (saveBtn) {
      saveBtn.disabled = false;
      saveBtn.innerText = 'Save Matrix';
    }
  }
}
window.saveRbacMatrix = saveRbacMatrix;

async function resetRbacMatrixDefaults() {
  try {
    const res = await fetch('/api/v1/settings/rbac-matrix/reset', {
      method: 'POST',
      headers: getAuthHeaders()
    });
    if (!res.ok) throw new Error('Could not reset RBAC defaults');
    const data = await res.json();
    rbacMatrixData = Array.isArray(data.rbac_matrix) ? data.rbac_matrix : [];
    rbacEditMode = false;
    renderRbacMatrix();
    showToast('Defaults Restored', 'RBAC authorization matrix restored to default policy.');
  } catch (err) {
    showToast('Reset Error', err.message, 'error');
  }
}
window.resetRbacMatrixDefaults = resetRbacMatrixDefaults;

async function loadFiduciaryRules() {
  try {
    const res = await fetch('/api/v1/settings/fiduciary-rules', { headers: getAuthHeaders() });
    if (!res.ok) return;
    const rules = await res.json();
    fiduciaryCutoffs = rules;
    if (document.getElementById('rule-tier1-cutoff')) document.getElementById('rule-tier1-cutoff').value = rules.tier1_cutoff_percentage;
    if (document.getElementById('rule-pathway-trigger')) document.getElementById('rule-pathway-trigger').value = rules.pathway_trigger_percentage;
    if (document.getElementById('rule-german-backlogs')) document.getElementById('rule-german-backlogs').value = rules.german_max_backlogs;
    if (document.getElementById('rule-ielts-min')) document.getElementById('rule-ielts-min').value = rules.min_ielts_standard;
    if (document.getElementById('rule-ielts-subscore')) document.getElementById('rule-ielts-subscore').value = rules.min_ielts_subscore !== undefined ? rules.min_ielts_subscore : 5.5;

    const ugPill = document.getElementById('ug-status-pill');
    if (ugPill) ugPill.innerText = '≥' + rules.tier1_cutoff_percentage + '% Direct';

    const hint = document.getElementById('rule-last-updated-hint');
    if (hint && rules.last_updated) {
      hint.innerText = 'Last updated by ' + (rules.updated_by || 'Admin') + ' (' + new Date(rules.last_updated).toLocaleTimeString() + ')';
    }
  } catch (e) {
    console.warn('loadFiduciaryRules:', e);
  }
}

async function handleSaveFiduciaryRules(e) {
  e.preventDefault();
  const tier1 = parseFloat(document.getElementById('rule-tier1-cutoff')?.value) || 65.0;
  const pathway = parseFloat(document.getElementById('rule-pathway-trigger')?.value) || 60.0;
  const backlogs = parseInt(document.getElementById('rule-german-backlogs')?.value) || 2;
  const ielts = parseFloat(document.getElementById('rule-ielts-min')?.value) || 6.0;
  const subscore = parseFloat(document.getElementById('rule-ielts-subscore')?.value) || 5.5;

  try {
    const res = await fetch('/api/v1/settings/fiduciary-rules', {
      method: 'POST',
      headers: getAuthHeaders(),
      body: JSON.stringify({
        tier1_cutoff_percentage: tier1,
        pathway_trigger_percentage: pathway,
        german_max_backlogs: backlogs,
        min_ielts_standard: ielts,
        min_ielts_subscore: subscore
      })
    });
    if (!res.ok) throw new Error('Could not persist fiduciary rules');
    const data = await res.json();
    fiduciaryCutoffs = data.fiduciary_rules;
    showToast('Fiduciary Cutoffs Saved', 'Direct cutoff set to ' + tier1 + '%, subscore requirement ' + subscore + '. All engine evaluations updated.');
    await loadDashboardStats();
  } catch (err) {
    showToast('Save Error', err.message, 'error');
  }
}

async function loadBranchSettings() {
  try {
    const res = await fetch('/api/v1/settings/branch', { headers: getAuthHeaders() });
    if (!res.ok) return;
    const b = await res.json();
    if (document.getElementById('branch-name-input')) document.getElementById('branch-name-input').value = b.branch_name || 'Learn Overseas';
    if (document.getElementById('branch-code-input')) document.getElementById('branch-code-input').value = b.branch_code || '';
    if (document.getElementById('branch-state-input')) document.getElementById('branch-state-input').value = b.state_jurisdiction || 'Karnataka, India';
    if (document.getElementById('branch-officer-input')) document.getElementById('branch-officer-input').value = b.lead_compliance_officer || 'Priya Sharma';
    if (document.getElementById('branch-email-input')) document.getElementById('branch-email-input').value = b.official_email || 'info@learnoverseas.com';
    if (document.getElementById('branch-phone-input')) document.getElementById('branch-phone-input').value = b.phone || '+91 80 4567 8900';

    const fullBranch = b.branch_code ? ((b.branch_name || 'Learn Overseas') + ' (' + b.branch_code + ')') : (b.branch_name || 'Learn Overseas');
    window._activeBranchName = fullBranch;
    if (document.getElementById('prof-branch-office')) document.getElementById('prof-branch-office').value = fullBranch;
    const branch2fa = document.getElementById('prof-2fa-branch-text');
    if (branch2fa) {
      const isEnforced = _currentSecuritySettings.two_factor_enforced !== false;
      branch2fa.innerText = isEnforced
        ? 'Enforced for all ' + fullBranch + ' staff accounts'
        : 'Optional 2FA for ' + fullBranch + ' staff accounts';
    }

    if (document.getElementById('dpdp-status-badge')) document.getElementById('dpdp-status-badge').innerText = 'Status: ' + (b.dpdp_status || 'Fully Enforced');
    if (document.getElementById('ukvi-status-badge')) document.getElementById('ukvi-status-badge').innerText = 'Status: ' + (b.ukvi_status || 'Verified');
    if (document.getElementById('fiduciary-gate-status-badge')) document.getElementById('fiduciary-gate-status-badge').innerText = 'Status: ' + (b.fiduciary_gate_status || 'Active HITL');
  } catch (e) {
    console.warn('loadBranchSettings:', e);
  }
}

async function handleSaveBranchSettings(e) {
  e.preventDefault();
  const bName = document.getElementById('branch-name-input')?.value || 'Learn Overseas';
  const bCode = document.getElementById('branch-code-input')?.value || '';
  const bState = document.getElementById('branch-state-input')?.value || 'Karnataka, India';
  const bOfficer = document.getElementById('branch-officer-input')?.value || 'Priya Sharma';
  const bEmail = document.getElementById('branch-email-input')?.value || 'blr.central@learnoverseas.com';
  const bPhone = document.getElementById('branch-phone-input')?.value || '+91 80 4567 8900';

  try {
    const res = await fetch('/api/v1/settings/branch', {
      method: 'POST',
      headers: getAuthHeaders(),
      body: JSON.stringify({
        branch_name: bName,
        branch_code: bCode,
        state_jurisdiction: bState,
        lead_compliance_officer: bOfficer,
        official_email: bEmail,
        phone: bPhone
      })
    });
    if (!res.ok) throw new Error('Could not save branch configuration');
    showToast('Branch Saved', 'Office metadata and contact routes updated.');
    await loadBranchSettings();
  } catch (err) {
    showToast('Branch Error', err.message, 'error');
  }
}

async function loadSupportSettings() {
  try {
    const res = await fetch('/api/v1/settings/support', { headers: getAuthHeaders() });
    if (!res.ok) return;
    const sp = await res.json();
    const pLink = document.getElementById('support-portal-link');
    const pText = document.getElementById('support-portal-text');
    const eLink = document.getElementById('support-email-link');
    const eText = document.getElementById('support-email-text');
    const hText = document.getElementById('support-helpline-text');
    const dText = document.getElementById('support-desk-text');
    const slaText = document.getElementById('support-sla-text');

    if (pLink && sp.url) { pLink.href = sp.url; if (pText) pText.innerText = 'Open ' + sp.url; }
    if (eLink && sp.email) { eLink.href = 'mailto:' + sp.email; if (eText) eText.innerText = sp.email; }
    if (hText && sp.helpline) hText.innerText = sp.helpline;
    if (dText && sp.desk_name) dText.innerText = sp.desk_name;
    if (slaText && sp.sla) slaText.innerText = 'SLA: ' + sp.sla;

    if (document.getElementById('support-url-input')) document.getElementById('support-url-input').value = sp.url || 'https://it.learnoverseas.co.in';
    if (document.getElementById('support-email-input')) document.getElementById('support-email-input').value = sp.email || 'it.support@learnoverseas.co.in';
    if (document.getElementById('support-helpline-input')) document.getElementById('support-helpline-input').value = sp.helpline || '+91 80 4567 8900 (Ext. 404)';
    if (document.getElementById('support-desk-input')) document.getElementById('support-desk-input').value = sp.desk_name || 'Bangalore Central IT Desk';
    if (document.getElementById('support-sla-input')) document.getElementById('support-sla-input').value = sp.sla || '< 2 Hours Resolution';
    if (document.getElementById('support-status-input')) document.getElementById('support-status-input').value = sp.status || 'ONLINE';
  } catch (e) {
    console.warn('loadSupportSettings:', e);
  }
}

async function handleSaveSupportSettings(e) {
  e.preventDefault();
  const url = document.getElementById('support-url-input')?.value || 'https://it.learnoverseas.co.in';
  const email = document.getElementById('support-email-input')?.value || 'it.support@learnoverseas.co.in';
  const helpline = document.getElementById('support-helpline-input')?.value || '+91 80 4567 8900 (Ext. 404)';
  const desk_name = document.getElementById('support-desk-input')?.value || 'Bangalore Central IT Desk';
  const sla = document.getElementById('support-sla-input')?.value || '< 2 Hours Resolution';
  const status = document.getElementById('support-status-input')?.value || 'ONLINE';

  try {
    const res = await fetch('/api/v1/settings/support', {
      method: 'POST',
      headers: getAuthHeaders(),
      body: JSON.stringify({ url, email, helpline, desk_name, sla, status })
    });
    if (!res.ok) throw new Error('Could not save support portal configuration');
    showToast('Helpdesk Saved', 'IT routing and SLA parameters updated dynamically.');
    await loadSupportSettings();
  } catch (err) {
    showToast('Save Error', err.message, 'error');
  }
}

async function loadSystemDiagnostics() {
  const diagStatus = document.getElementById('diag-status-text');
  const diagText = document.getElementById('diag-telemetry-text');
  if (diagText) diagText.innerText = 'Pinging database & runtime...';
  try {
    const res = await fetch('/api/v1/settings/diagnostics', { headers: getAuthHeaders() });
    if (!res.ok) throw new Error('HTTP ' + res.status);
    const d = await res.json();
    if (diagStatus) diagStatus.innerText = d.status || 'OPERATIONAL';
    if (diagText) {
      const cCount = d.database.total_countries || 164;
      diagText.innerText = d.database.total_students + ' Candidates • ' + (d.database.total_accredited_courses || 0).toLocaleString() + ' Syllabi (' + cCount + ' Countries) • ' + d.database.total_staff_users + ' Staff Accounts • Up ' + d.uptime_seconds + 's';
    }
    if (d && d.database) {
      const catText = document.getElementById('header-catalog-text');
      const catDot = document.getElementById('header-catalog-dot');
      const courses = d.database.total_accredited_courses || 208700;
      const unis = d.database.total_universities || 8316;
      const countries = d.database.total_countries || 164;
      if (catText) catText.innerText = `${courses.toLocaleString()} Courses • ${countries} Countries`;
      if (catDot) catDot.className = 'w-2 h-2 rounded-full bg-emerald-500 animate-pulse';
    }
    if (d && d.support_portal) {
      const sp = d.support_portal;
      const pLink = document.getElementById('support-portal-link');
      const pText = document.getElementById('support-portal-text');
      const eLink = document.getElementById('support-email-link');
      const eText = document.getElementById('support-email-text');
      const hText = document.getElementById('support-helpline-text');
      const dText = document.getElementById('support-desk-text');
      const slaText = document.getElementById('support-sla-text');
      if (pLink && sp.url) { pLink.href = sp.url; if (pText) pText.innerText = 'Open ' + sp.url; }
      if (eLink && sp.email) { eLink.href = 'mailto:' + sp.email; if (eText) eText.innerText = sp.email; }
      if (hText && sp.helpline) hText.innerText = sp.helpline;
      if (dText && sp.desk_name) dText.innerText = sp.desk_name;
      if (slaText && sp.sla) slaText.innerText = 'SLA: ' + sp.sla;
    }
  } catch (e) {
    if (diagStatus) diagStatus.innerText = 'DEGRADED';
    if (diagText) diagText.innerText = 'Telemetry offline: ' + e.message;
  }
}

// ==================== INTAKE DESK HELPERS & TEMPLATES ====================
function generateFreshLeadId(silent = true) {
  const num = Math.floor(1000 + Math.random() * 9000);
  const leadId = 'LO-2027-' + num;
  return leadId;
}

// Previous Qualification & Major Mapping
const QUALIFICATION_MAP = {
  'CLASS_10': {
    degree: '10th Standard (SSLC / CBSE / ICSE / IGCSE)',
    stream: 'Secondary School Foundation',
    targetLevel: 'FOUNDATION',
    defaultCourse: 'International Foundation Programme',
    suggestedCourses: [
      'International Foundation Programme',
      'International Year Zero in Engineering & Computing',
      'International Year Zero in Business & Management',
      'Diploma of Higher Education (Pathway to Bachelor)'
    ],
    recommendedCountry: 'AUTO'
  },
  'PU_12_SCIENCE': {
    degree: '12th / PU Science (PCM / PCB)',
    stream: 'Pre-University Science & Mathematics',
    targetLevel: 'UNDERGRADUATE',
    defaultCourse: 'BSc Computer Science',
    suggestedCourses: [
      'BSc Computer Science',
      'Bachelor of Engineering (Mechanical & Automotive)',
      'BSc Artificial Intelligence & Data Science',
      'BSc Biotechnology & Biomedical Science',
      'Bachelor of Business Administration (BBA)'
    ],
    recommendedCountry: 'AUTO'
  },
  'PU_12_COMMERCE': {
    degree: '12th / PU Commerce (Accountancy & Business)',
    stream: 'Pre-University Commerce & Finance',
    targetLevel: 'UNDERGRADUATE',
    defaultCourse: 'Bachelor of Commerce (B.Com Honours)',
    suggestedCourses: [
      'Bachelor of Commerce (B.Com Honours)',
      'Bachelor of Business Administration (BBA)',
      'Bachelor of Commerce (Accounting & Finance)',
      'BSc Business Analytics',
      'BA Economics & International Business'
    ],
    recommendedCountry: 'AUTO'
  },
  'PU_12_ARTS': {
    degree: '12th / PU Arts & Humanities',
    stream: 'Pre-University Arts, Social Sciences & Design',
    targetLevel: 'UNDERGRADUATE',
    defaultCourse: 'BA International Business & Management',
    suggestedCourses: [
      'BA International Business & Management',
      'BSc Psychology & Behavioural Science',
      'BA Media, Journalism & Digital Communication',
      'LLB Honours (Law)',
      'BA Architecture & Design'
    ],
    recommendedCountry: 'AUTO'
  },
  'IB_ALEVEL': {
    degree: '12th International (IB Diploma / Cambridge A-Levels / NIOS)',
    stream: 'International Pre-University Baccalaureate & A-Levels',
    targetLevel: 'UNDERGRADUATE',
    defaultCourse: 'BSc Computer Science',
    suggestedCourses: [
      'BSc Computer Science',
      'Bachelor of Business Administration (BBA)',
      'BSc Economics & Finance',
      'BEng Mechanical Engineering',
      'LLB Honours (Law)'
    ],
    recommendedCountry: 'AUTO'
  },
  'DIPLOMA': {
    degree: 'Polytechnic Engineering Diploma',
    stream: 'Diploma Engineering & Applied Technology',
    targetLevel: 'UNDERGRADUATE',
    defaultCourse: 'BEng Mechanical / Computer Engineering (Top-Up)',
    suggestedCourses: [
      'BEng Computer Engineering (Top-Up)',
      'BEng Mechanical & Automotive Engineering',
      'BSc Software Engineering',
      'Bachelor of Technology Management'
    ],
    recommendedCountry: 'AUTO'
  },
  'BTECH_CS': {
    degree: 'Bachelor of Technology',
    stream: 'Computer Science & Engineering',
    targetLevel: 'POSTGRADUATE',
    defaultCourse: 'MSc Advanced Computer Science',
    suggestedCourses: [
      'MSc Advanced Computer Science',
      'MSc Computing (Artificial Intelligence and Machine Learning)',
      'MSc Data Science and Analytics',
      'MBA (Master of Business Administration)',
      'Master in Management (MiM)',
      'MSc Engineering Management'
    ],
    mbaCourses: [
      'MBA (Master of Business Administration)',
      'Master in Management (MiM)',
      'MSc Engineering Management',
      'MSc Business Analytics',
      'MSc Financial Technology (FinTech)'
    ],
    recommendedCountry: 'AUTO'
  },
  'BTECH_MECH': {
    degree: 'Bachelor of Technology',
    stream: 'Mechanical & Automotive Engineering',
    targetLevel: 'POSTGRADUATE',
    defaultCourse: 'MSc Automotive Engineering',
    suggestedCourses: [
      'MSc Automotive Engineering',
      'MSc Mechanical Engineering Design',
      'MSc Robotics & Autonomous Systems',
      'MSc Engineering Management',
      'MBA (Master of Business Administration)'
    ],
    mbaCourses: [
      'MSc Engineering Management',
      'MBA (Master of Business Administration)',
      'Master in Management (MiM)',
      'MSc Supply Chain & Operations Management'
    ],
    recommendedCountry: 'AUTO'
  },
  'BTECH_AERO': {
    degree: 'Bachelor of Technology',
    stream: 'Aeronautical & Aerospace Engineering',
    targetLevel: 'POSTGRADUATE',
    defaultCourse: 'MSc Aerospace Engineering',
    suggestedCourses: [
      'MSc Aerospace Engineering',
      'MSc Autonomous Vehicle & Aeronautical Systems',
      'MSc Robotics & Space Technology',
      'MSc Engineering Management',
      'MBA (Master of Business Administration)'
    ],
    mbaCourses: [
      'MSc Engineering Management',
      'MBA (Master of Business Administration)',
      'Master in Management (MiM)'
    ],
    recommendedCountry: 'AUTO'
  },
  'BTECH_ECE': {
    degree: 'Bachelor of Technology',
    stream: 'Electronics & Communication Engineering',
    targetLevel: 'POSTGRADUATE',
    defaultCourse: 'MSc Embedded Systems & IoT',
    suggestedCourses: [
      'MSc Embedded Systems & IoT',
      'MSc Computing (Artificial Intelligence and Machine Learning)',
      'MSc in Cloud Computing',
      'MSc Engineering Management',
      'MBA (Master of Business Administration)'
    ],
    mbaCourses: [
      'MSc Engineering Management',
      'MBA (Master of Business Administration)',
      'Master in Management (MiM)'
    ],
    recommendedCountry: 'AUTO'
  },
  'BTECH_CIVIL': {
    degree: 'Bachelor of Technology',
    stream: 'Civil & Environmental Engineering',
    targetLevel: 'POSTGRADUATE',
    defaultCourse: 'MSc Structural Engineering & Construction Management',
    suggestedCourses: [
      'MSc Structural Engineering & Construction Management',
      'MSc Sustainable Urban Infrastructure',
      'MSc Construction Project Management',
      'MBA (Master of Business Administration)'
    ],
    mbaCourses: [
      'MSc Construction Project Management',
      'MBA (Master of Business Administration)',
      'MSc Engineering Management'
    ],
    recommendedCountry: 'AUTO'
  },
  'BTECH_CHEM': {
    degree: 'Bachelor of Technology',
    stream: 'Chemical & Process Engineering',
    targetLevel: 'POSTGRADUATE',
    defaultCourse: 'MSc Chemical & Process Engineering',
    suggestedCourses: [
      'MSc Chemical & Process Engineering',
      'MSc Sustainable Energy & Materials',
      'MSc Engineering Management',
      'MBA (Master of Business Administration)'
    ],
    mbaCourses: [
      'MSc Engineering Management',
      'MBA (Master of Business Administration)',
      'MSc Supply Chain & Operations Management'
    ],
    recommendedCountry: 'AUTO'
  },
  'BTECH_BIOTECH': {
    degree: 'Bachelor of Technology',
    stream: 'Biotechnology & Biomedical Engineering',
    targetLevel: 'POSTGRADUATE',
    defaultCourse: 'MSc Biomedical Engineering',
    suggestedCourses: [
      'MSc Biomedical Engineering',
      'MSc Biotechnology & Bioinformatics',
      'MSc Bioprocessing & Pharmaceutical Engineering',
      'MBA Healthcare Management'
    ],
    mbaCourses: [
      'MBA Healthcare & Pharma Management',
      'Master in Management (MiM)',
      'MSc Engineering Management'
    ],
    recommendedCountry: 'AUTO'
  },
  'BCOM_FIN': {
    degree: 'Bachelor of Commerce (B.Com / B.Com Hons)',
    stream: 'Accounting, Banking, Finance & Taxation',
    targetLevel: 'POSTGRADUATE',
    defaultCourse: 'MSc Accounting & Finance',
    suggestedCourses: [
      'MSc Accounting & Finance',
      'MSc Financial Technology (FinTech)',
      'MSc International Business',
      'MSc Business Analytics',
      'MBA (Master of Business Administration)'
    ],
    mbaCourses: [
      'MBA (Master of Business Administration)',
      'Master in Management (MiM)',
      'MSc Finance & Investment'
    ],
    recommendedCountry: 'AUTO'
  },
  'BBA_COMMERCE': {
    degree: 'Bachelor of Business Administration / Management',
    stream: 'Business Administration, Marketing & Commerce',
    targetLevel: 'POSTGRADUATE',
    defaultCourse: 'MSc International Business',
    suggestedCourses: [
      'MSc International Business',
      'MBA (Master of Business Administration)',
      'Master in Management (MiM)',
      'MSc Financial Technology (FinTech)',
      'MSc Business Analytics'
    ],
    mbaCourses: [
      'MBA (Master of Business Administration)',
      'Master in Management (MiM)',
      'MSc International Business',
      'MSc Finance & Investment'
    ],
    recommendedCountry: 'AUTO'
  },
  'CA_CMA': {
    degree: 'Chartered Accountant / ACCA / CMA',
    stream: 'Corporate Finance, Audit & Accounting',
    targetLevel: 'POSTGRADUATE',
    defaultCourse: 'MSc Finance & Accounting',
    suggestedCourses: [
      'MSc Finance & Accounting',
      'MBA Finance & Banking',
      'MSc Quantitative Finance & Risk Management',
      'MSc Financial Technology (FinTech)'
    ],
    mbaCourses: [
      'MBA (Master of Business Administration)',
      'MBA Finance & Banking',
      'MSc International Accounting'
    ],
    recommendedCountry: 'AUTO'
  },
  'BSC_DATA': {
    degree: 'BCA / B.Sc (Computer Science / Data / Mathematics)',
    stream: 'Computing, Data Science & Statistics',
    targetLevel: 'POSTGRADUATE',
    defaultCourse: 'MSc Data Science and Analytics',
    suggestedCourses: [
      'MSc Data Science and Analytics',
      'MSc Advanced Computer Science',
      'MSc Computing (Artificial Intelligence and Machine Learning)',
      'Master in Management (MiM)',
      'MBA (Master of Business Administration)'
    ],
    mbaCourses: [
      'MSc Business Analytics',
      'MBA (Master of Business Administration)',
      'Master in Management (MiM)'
    ],
    recommendedCountry: 'AUTO'
  },
  'BSC_PURE': {
    degree: 'Bachelor of Science (Physics / Chemistry / Math)',
    stream: 'Applied Physics, Chemistry & Quantitative Sciences',
    targetLevel: 'POSTGRADUATE',
    defaultCourse: 'MSc Applied Data Analytics',
    suggestedCourses: [
      'MSc Applied Physics & Materials',
      'MSc Analytical Chemistry & Pharmaceutical Science',
      'MSc Data Science and Computational Modeling',
      'Master in Management (MiM)'
    ],
    mbaCourses: [
      'MBA (Master of Business Administration)',
      'Master in Management (MiM)',
      'MSc Business Analytics'
    ],
    recommendedCountry: 'AUTO'
  },
  'BSC_BIOTECH': {
    degree: 'B.Sc / B.Pharm (Biotechnology / Life Sciences / Pharmacy)',
    stream: 'Biotechnology, Pharmacy & Life Sciences',
    targetLevel: 'POSTGRADUATE',
    defaultCourse: 'MSc Biotechnology & Bioinformatics',
    suggestedCourses: [
      'MSc Biotechnology & Bioinformatics',
      'MSc Pharmaceutical Sciences & Drug Discovery',
      'MSc Biomedical Engineering',
      'MBA Healthcare & Pharma Management'
    ],
    mbaCourses: [
      'MBA Healthcare & Pharma Management',
      'Master in Management (MiM)'
    ],
    recommendedCountry: 'AUTO'
  },
  'MBBS_HEALTH': {
    degree: 'MBBS / BDS / BPT / Nursing',
    stream: 'Medicine, Public Health & Allied Health Sciences',
    targetLevel: 'POSTGRADUATE',
    defaultCourse: 'Master of Public Health (MPH)',
    suggestedCourses: [
      'Master of Public Health (MPH)',
      'MSc Global Health & Healthcare Management',
      'MSc Clinical Research & Pharmacology',
      'MBA Healthcare Administration (MHA)'
    ],
    mbaCourses: [
      'MBA Healthcare Administration (MHA)',
      'Master of Public Health (MPH)',
      'MSc International Healthcare Management'
    ],
    recommendedCountry: 'AUTO'
  },
  'BSC_AGRI': {
    degree: 'B.Sc Agriculture / Food Technology',
    stream: 'Agri-Tech, Food Science & Environmental Sustainability',
    targetLevel: 'POSTGRADUATE',
    defaultCourse: 'MSc Sustainable Agriculture & Food Security',
    suggestedCourses: [
      'MSc Sustainable Agriculture & Food Security',
      'MSc Food Science & Biotechnology',
      'MBA Agribusiness & Supply Chain'
    ],
    mbaCourses: [
      'MBA Agribusiness & Supply Chain',
      'Master in Management (MiM)'
    ],
    recommendedCountry: 'AUTO'
  },
  'BARCH_PLAN': {
    degree: 'B.Arch / B.Plan (Architecture & Urban Design)',
    stream: 'Architecture, Urbanism & Interior Environments',
    targetLevel: 'POSTGRADUATE',
    defaultCourse: 'MArch / MSc Urban Design & Sustainable Architecture',
    suggestedCourses: [
      'MArch Sustainable Architecture',
      'MSc Urban Design & City Planning',
      'MSc Real Estate & Construction Management',
      'MBA Infrastructure Management'
    ],
    mbaCourses: [
      'MSc Real Estate & Construction Management',
      'MBA (Master of Business Administration)'
    ],
    recommendedCountry: 'AUTO'
  },
  'BDES_MEDIA': {
    degree: 'B.Des / BFA (UX, Product & Creative Design)',
    stream: 'Human-Computer Interaction, UX & Industrial Design',
    targetLevel: 'POSTGRADUATE',
    defaultCourse: 'MSc User Experience (UX) & Interaction Design',
    suggestedCourses: [
      'MSc User Experience (UX) & Interaction Design',
      'MA Digital Media & Creative Direction',
      'MSc Strategic Design Management',
      'MBA Brand & Luxury Management'
    ],
    mbaCourses: [
      'MSc Strategic Design Management',
      'MBA Brand & Marketing Management'
    ],
    recommendedCountry: 'AUTO'
  },
  'LLB_LAW': {
    degree: 'LLB / BA LLB / BBA LLB',
    stream: 'Corporate, International & Technology Law',
    targetLevel: 'POSTGRADUATE',
    defaultCourse: 'LLM International Commercial & Corporate Law',
    suggestedCourses: [
      'LLM International Commercial & Corporate Law',
      'LLM Intellectual Property & Technology Law',
      'LLM International Human Rights Law',
      'MBA Corporate Governance & Strategy'
    ],
    mbaCourses: [
      'MBA (Master of Business Administration)',
      'LLM International Business Law'
    ],
    recommendedCountry: 'AUTO'
  },
  'BA_PSYCH_MEDIA': {
    degree: 'BA / BMM / BJMC (Psychology, Media & Humanities)',
    stream: 'Psychology, Economics, Media & International Relations',
    targetLevel: 'POSTGRADUATE',
    defaultCourse: 'MSc Organisational Psychology',
    suggestedCourses: [
      'MSc Organisational & Business Psychology',
      'MA Media, Journalism & Strategic Communication',
      'MSc International Relations & Public Policy',
      'Master in Management (MiM)'
    ],
    mbaCourses: [
      'Master in Management (MiM)',
      'MBA (Master of Business Administration)',
      'MSc Strategic Marketing'
    ],
    recommendedCountry: 'AUTO'
  },
  'BHM_HOSP': {
    degree: 'BHM / Culinary / Hospitality Management',
    stream: 'International Hospitality, Events & Tourism',
    targetLevel: 'POSTGRADUATE',
    defaultCourse: 'MSc International Hospitality & Tourism Management',
    suggestedCourses: [
      'MSc International Hospitality & Tourism Management',
      'MBA Hospitality & Luxury Brand Management',
      'Master in International Event Management'
    ],
    mbaCourses: [
      'MBA Hospitality & Luxury Brand Management',
      'Master in Management (MiM)'
    ],
    recommendedCountry: 'AUTO'
  },
  'MTECH_ENG': {
    degree: 'Master of Technology / Engineering (M.Tech / MS)',
    stream: 'Engineering, Computer Science & Technology Research',
    targetLevel: 'DOCTORATE',
    defaultCourse: 'PhD in Computer Science & Engineering',
    suggestedCourses: [
      'PhD in Computer Science & AI',
      'PhD in Mechanical & Aerospace Engineering',
      'PhD in Electrical & Electronics Engineering',
      'Doctor of Philosophy (Engineering)'
    ],
    recommendedCountry: 'AUTO'
  },
  'MSC_SCI': {
    degree: 'Master of Science (M.Sc / MS)',
    stream: 'Pure & Applied Sciences, Data & Life Sciences',
    targetLevel: 'DOCTORATE',
    defaultCourse: 'Doctor of Philosophy (Science & Data)',
    suggestedCourses: [
      'PhD in Data Science & Machine Learning',
      'PhD in Biotechnology & Life Sciences',
      'PhD in Physics & Materials Science',
      'Doctor of Philosophy (Mathematics)'
    ],
    recommendedCountry: 'AUTO'
  },
  'MBA_MCOM': {
    degree: 'MBA / M.Com / PGDM',
    stream: 'Business, Accounting, Economics & Finance Research',
    targetLevel: 'DOCTORATE',
    defaultCourse: 'Doctor of Philosophy (Business & Management)',
    suggestedCourses: [
      'PhD in Business & Management',
      'PhD in Accounting & Corporate Finance',
      'Doctor of Business Administration (DBA)',
      'PhD in Economics & Public Policy'
    ],
    recommendedCountry: 'AUTO'
  },
  'MA_LLM_ARCH': {
    degree: 'MA / LLM / M.Arch / MPH',
    stream: 'Law, Architecture, Design, Humanities & Public Health',
    targetLevel: 'DOCTORATE',
    defaultCourse: 'Doctor of Philosophy (Law / Humanities / Architecture)',
    suggestedCourses: [
      'PhD in Law & International Governance',
      'PhD in Architecture & Urban Design',
      'PhD in Public Health & Epidemiology',
      'PhD in Psychology & Cognitive Science'
    ],
    recommendedCountry: 'AUTO'
  },
  'OTHER': {
    degree: 'BA / B.Des / B.Arch / LLB / Hospitality',
    stream: 'Arts, Law, Design & Interdisciplinary Studies',
    targetLevel: 'POSTGRADUATE',
    defaultCourse: 'MSc International Business',
    suggestedCourses: [
      'MSc International Business',
      'Master in Management (MiM)',
      'MBA (Master of Business Administration)',
      'MA Digital Media & Strategic Communication',
      'LLM International Commercial Law'
    ],
    mbaCourses: [
      'MBA (Master of Business Administration)',
      'Master in Management (MiM)',
      'MSc Strategic Marketing'
    ],
    recommendedCountry: 'AUTO'
  }
};

QUALIFICATION_MAP['cs'] = QUALIFICATION_MAP['BTECH_CS'];
QUALIFICATION_MAP['mech'] = QUALIFICATION_MAP['BTECH_MECH'];
QUALIFICATION_MAP['ece'] = QUALIFICATION_MAP['BTECH_ECE'];
QUALIFICATION_MAP['civil'] = QUALIFICATION_MAP['BTECH_CIVIL'];
QUALIFICATION_MAP['business'] = QUALIFICATION_MAP['BBA_COMMERCE'];
QUALIFICATION_MAP['data_sci'] = QUALIFICATION_MAP['BSC_DATA'];
QUALIFICATION_MAP['biotech'] = QUALIFICATION_MAP['BSC_BIOTECH'];
QUALIFICATION_MAP['other'] = QUALIFICATION_MAP['OTHER'];
window.QUALIFICATION_MAP = QUALIFICATION_MAP;

function setSelectSelectedStyle(el) {
  if (!el) return;
  const hasVal = !!(el.value && String(el.value).trim());
  el.classList.toggle('text-stone-900', hasVal);
  el.classList.toggle('font-bold', hasVal);
  el.classList.toggle('text-stone-500', !hasVal);
}
window.setSelectSelectedStyle = setSelectSelectedStyle;

function normalizeTargetLevelBackend(uiLevel, targetDegreeVal = '') {
  const lv = String(uiLevel || '').trim().toUpperCase();
  const deg = String(targetDegreeVal || '').trim().toLowerCase();
  const stage = (document.getElementById('inp_edu_stage')?.value || '').trim().toUpperCase();
  if (lv === 'DIPLOMA' || lv === 'FOUNDATION') return stage === 'CLASS_10' ? 'FOUNDATION' : 'UNDERGRADUATE';
  if (lv === 'UG' || lv === 'UNDERGRADUATE') return 'UNDERGRADUATE';
  if (lv === 'PHD' || lv === 'DOCTORATE' || deg.includes('phd') || deg.includes('doctorate') || deg.includes('dphil') || deg.includes('doctor of philosophy')) return 'DOCTORATE';
  if (deg.includes('mba') || deg.includes('executive mba')) return 'MBA';
  if (lv === 'MBA') return 'MBA';
  if (lv === 'PG' || lv === 'POSTGRADUATE') return 'POSTGRADUATE';
  if (lv === 'NOT_DECIDED' || lv === 'OTHER' || !lv) {
    if (stage === 'CLASS_10') return 'FOUNDATION';
    if (stage === 'CLASS_12' || stage === 'DIPLOMA') return 'UNDERGRADUATE';
    if (stage === 'PG') return 'DOCTORATE';
    return 'POSTGRADUATE';
  }
  return 'POSTGRADUATE';
}
window.normalizeTargetLevelBackend = normalizeTargetLevelBackend;

function filterTargetDegreesByLevel(uiLevel) {
  const degSel = document.getElementById('inp_target_degree');
  if (!degSel) return;
  const lv = String(uiLevel || '').trim().toUpperCase();
  const isDiploma = lv === 'DIPLOMA' || lv === 'FOUNDATION';
  const isUg = lv === 'UG' || lv === 'UNDERGRADUATE';
  const isMba = lv === 'MBA';
  const isPhd = lv === 'PHD' || lv === 'DOCTORATE';
  const isPg = !isPhd && !isMba && (lv === 'PG' || lv === 'POSTGRADUATE');

  Array.from(degSel.options).forEach(opt => {
    if (!opt.value) {
      opt.hidden = false;
      opt.disabled = true;
      return;
    }
    const vLower = opt.value.toLowerCase();
    const isDipOpt = vLower === 'diploma' || vLower === 'other' || vLower.startsWith('bachelor');
    const isUgOpt = vLower.startsWith('bachelor') || vLower === 'bachelors' || vLower === 'diploma' || vLower === 'other';
    const isMbaOpt = vLower.includes('mba') || vLower.includes('management') || vLower === 'other';
    const isPhdOpt = vLower.includes('phd') || vLower.includes('doctor of philosophy') || vLower.includes('doctorate') || vLower === 'other';
    const isPgOpt = vLower.startsWith('master') || vLower.startsWith('doctor') || vLower.startsWith('executive') || vLower.startsWith('mba') || vLower === 'msc agriculture' || vLower === 'mvsc' || vLower === 'nursing' || vLower === 'masters' || vLower === 'mba' || vLower === 'diploma' || vLower === 'other';
    const allow = isDiploma ? isDipOpt : (isUg ? isUgOpt : (isMba ? isMbaOpt : (isPhd ? isPhdOpt : (isPg ? isPgOpt : true))));
    opt.hidden = !allow;
    opt.disabled = !allow;
  });

  if (degSel.value) {
    const chosen = Array.from(degSel.options).find(o => o.value === degSel.value);
    if (chosen && chosen.disabled) {
      degSel.value = '';
      setSelectSelectedStyle(degSel);
    }
  }
}
window.filterTargetDegreesByLevel = filterTargetDegreesByLevel;

function deriveLegacyQualKeyFromInputs() {
  const lv = (document.getElementById('inp_target_level')?.value || '').toUpperCase();
  const syllabus = (document.getElementById('inp_syllabus')?.value || '').toLowerCase();
  const ugDeg = (document.getElementById('inp_ug_degree')?.value || '').toLowerCase();
  const ugSpec = (document.getElementById('inp_ug_spec')?.value || '').toLowerCase();
  if (lv === 'UG' || lv === 'UNDERGRADUATE') {
    if (syllabus.includes('commerce')) return 'PU_12_COMMERCE';
    if (syllabus.includes('arts')) return 'PU_12_ARTS';
    return 'PU_12_SCIENCE';
  }
  if (ugDeg.includes('b.com') || ugSpec.includes('account') || ugSpec.includes('tax')) return 'BCOM_FIN';
  if (ugDeg.includes('bba') || ugDeg.includes('bms') || ugSpec.includes('finance') || ugSpec.includes('market') || ugSpec.includes('business')) return 'BBA_COMMERCE';
  if (ugDeg.includes('llb') || ugSpec.includes('law')) return 'LLB_LAW';
  if (ugDeg.includes('mbbs') || ugDeg.includes('bds') || ugDeg.includes('bpt') || ugDeg.includes('nursing') || ugDeg.includes('bams') || ugDeg.includes('bhms') || ugDeg.includes('b.pharm')) return 'MBBS_HEALTH';
  if (ugDeg.includes('b.des') || ugDeg.includes('bfa')) return 'BDES_MEDIA';
  if (ugDeg.includes('bhm') || ugDeg.includes('bts') || ugSpec.includes('hotel') || ugSpec.includes('tourism')) return 'BHM_HOSP';
  if (ugDeg.includes('agri') || ugDeg.includes('v.sc')) return 'BSC_AGRI';
  if (ugDeg.includes('b.a') || ugDeg.includes('bsw') || ugDeg.includes('bmm') || ugDeg.includes('bjmc')) return 'BA_PSYCH_MEDIA';
  if (ugSpec.includes('mech') || ugSpec.includes('industrial')) return 'BTECH_MECH';
  if (ugSpec.includes('aero')) return 'BTECH_AERO';
  if (ugSpec.includes('electr')) return 'BTECH_ECE';
  if (ugSpec.includes('civil')) return 'BTECH_CIVIL';
  if (ugSpec.includes('biotech') || ugSpec.includes('micro') || ugSpec.includes('bio')) return 'BSC_BIOTECH';
  if (ugSpec.includes('data')) return 'BSC_DATA';
  if (ugDeg.includes('b.tech') || ugDeg.includes('b.e') || ugDeg.includes('bca') || ugSpec.includes('computer') || ugSpec.includes('software') || ugSpec.includes('information tech')) return 'BTECH_CS';
  if (ugDeg.includes('b.sc')) return 'BSC_PURE';
  return 'OTHER';
}

function togglePgHistoryBlock(checked) {
  const wrap = document.getElementById('pg-education-fields');
  if (wrap) wrap.classList.toggle('hidden', !checked);
}
window.togglePgHistoryBlock = togglePgHistoryBlock;

function toggleDoubleMastersBlock(checked) {
  const wrap = document.getElementById('pg2-education-fields');
  if (wrap) wrap.classList.toggle('hidden', !checked);
}
window.toggleDoubleMastersBlock = toggleDoubleMastersBlock;

function updateMarksLabelsByStatus() {
  const stage = (document.getElementById('inp_edu_stage')?.value || '').trim().toUpperCase();
  const schoolSt = (document.getElementById('inp_school_status')?.value || '').trim().toLowerCase();
  const ugSt = (document.getElementById('inp_ug_status')?.value || '').trim().toLowerCase();
  const isSchoolPursuing = schoolSt === 'pursuing';
  const isUgPursuing = ugSt === 'pursuing';

  const lbl10 = document.getElementById('lbl-tenth-score');
  const inp10 = document.getElementById('inp_tenth_pct');
  if (lbl10 && inp10) {
    if (stage === 'CLASS_10' && isSchoolPursuing) {
      lbl10.innerText = 'Expected 10th Marks (%) *';
      inp10.placeholder = 'e.g. Expected 85 or 9.0';
    } else {
      lbl10.innerText = '10th Marks (%) *';
      inp10.placeholder = 'e.g. 85 or 9.0';
    }
  }

  const lbl12 = document.getElementById('lbl-twelfth-score');
  const inp12 = document.getElementById('inp_twelfth_pct');
  if (lbl12 && inp12) {
    if (stage === 'CLASS_12' && isSchoolPursuing) {
      lbl12.innerText = 'Expected 12th / PUC Marks (%) *';
      inp12.placeholder = 'e.g. Expected 82';
    } else {
      lbl12.innerText = '12th / PUC Marks (%) *';
      inp12.placeholder = 'e.g. 82';
    }
  }

  const lblDip = document.getElementById('lbl-diploma-score');
  const inpDip = document.getElementById('inp_diploma_pct');
  if (lblDip && inpDip) {
    if (stage === 'DIPLOMA' && isSchoolPursuing) {
      lblDip.innerText = 'Expected Diploma Marks (% or CGPA) *';
      inpDip.placeholder = 'e.g. Expected 78 or 8.0';
    } else {
      lblDip.innerText = 'Diploma Marks (% or CGPA) *';
      inpDip.placeholder = 'e.g. 78 or 8.0';
    }
  }

  const lblUg = document.getElementById('lbl-ug-score');
  const inpUg = document.getElementById('inp_ug_pct');
  if (lblUg && inpUg) {
    if ((stage === 'UG' || stage === 'PG') && isUgPursuing) {
      lblUg.innerText = 'Current / Expected CGPA or Marks (%) *';
      inpUg.placeholder = 'e.g. 7.8 or Expected 75';
    } else {
      lblUg.innerText = 'CGPA or Marks (%) *';
      inpUg.placeholder = 'e.g. 7.8 or 75';
    }
  }
}
window.updateMarksLabelsByStatus = updateMarksLabelsByStatus;

function onEducationDropdownChange() {
  ['inp_edu_stage', 'inp_board', 'inp_syllabus', 'inp_diploma_spec', 'inp_school_status', 'inp_ug_field', 'inp_ug_degree', 'inp_ug_spec', 'inp_ug_status', 'inp_pg_field', 'inp_pg_degree', 'inp_pg_spec', 'inp_pg_status', 'inp_exp_type'].forEach(id => {
    setSelectSelectedStyle(document.getElementById(id));
  });
  updateMarksLabelsByStatus();
  const qHidden = document.getElementById('inp_qualification');
  if (qHidden) qHidden.value = deriveLegacyQualKeyFromInputs();
}
window.onEducationDropdownChange = onEducationDropdownChange;

const SCHOOL_BOARD_OPTIONS = [
  ['', 'Choose Board...'],
  ['CBSE', 'CBSE'],
  ['ICSE', 'ICSE / ISC'],
  ['STATE', 'State Board (2nd PUC / SSLC / HSC / Inter)'],
  ['IBDP / IB', 'IB (IBDP / MYP)'],
  ['IGCSE', 'Cambridge IGCSE / O-Level'],
  ['CAIE / AS & A Level', 'Cambridge AS & A Level'],
  ['NIOS', 'NIOS (Open Schooling)'],
  ['International Board', 'Foreign / International High School'],
  ['Other', 'Other']
];

const DIPLOMA_BOARD_OPTIONS = [
  ['', 'Choose Diploma Board / Univ...'],
  ['SBTET / DTE', 'State Board of Technical Education (SBTET / DTE)'],
  ['MSBTE', 'MSBTE (Maharashtra)'],
  ['BTEUP', 'BTEUP (Uttar Pradesh)'],
  ['DOTE', 'DOTE (Tamil Nadu)'],
  ['DTE Karnataka', 'DTE Karnataka (Polytechnic)'],
  ['AICTE Polytechnic', 'AICTE Approved Polytechnic / Institute'],
  ['State / Central University', 'State / Central University'],
  ['Private / Deemed University', 'Private / Deemed University'],
  ['Autonomous Institute', 'Autonomous Polytechnic / Institute'],
  ['NIOS', 'NIOS / Open Polytechnic'],
  ['Foreign / International', 'Foreign / International Institution'],
  ['Other', 'Other']
];

function syncBoardOptionsForStage(isDiploma) {
  const sel = document.getElementById('inp_board');
  if (!sel) return;
  const targetMode = isDiploma ? 'diploma' : 'school';
  if (sel.dataset.boardMode === targetMode) return;
  const prevVal = sel.value || '';
  const opts = isDiploma ? DIPLOMA_BOARD_OPTIONS : SCHOOL_BOARD_OPTIONS;
  sel.innerHTML = opts.map(([val, lbl]) => {
    if (!val) return `<option value="" selected disabled>${lbl}</option>`;
    return `<option value="${val}" class="text-stone-900 font-bold">${lbl}</option>`;
  }).join('');
  sel.dataset.boardMode = targetMode;
  if (prevVal && Array.from(sel.options).some(o => o.value === prevVal)) {
    sel.value = prevVal;
  } else {
    sel.value = '';
  }
  setSelectSelectedStyle(sel);
}
window.syncBoardOptionsForStage = syncBoardOptionsForStage;

function onCurrentEduStageChange(stage) {
  const s = String(stage || '').trim().toUpperCase();
  setSelectSelectedStyle(document.getElementById('inp_edu_stage'));
  const levelSel = document.getElementById('inp_target_level');
  if (levelSel && s && (!levelSel.value || !window._targetLevelManuallySet)) {
    const autoTarget = (s === 'CLASS_12' || s === 'DIPLOMA') ? 'UG' : (s === 'PG' ? 'PHD' : 'PG');
    levelSel.value = autoTarget;
    setSelectSelectedStyle(levelSel);
  }
  syncEducationVisibility();
}
window.onCurrentEduStageChange = onCurrentEduStageChange;

function syncEducationVisibility() {
  const stage = (document.getElementById('inp_edu_stage')?.value || '').trim().toUpperCase();
  const uiLevel = (document.getElementById('inp_target_level')?.value || '').trim().toUpperCase();
  const hasAny = !!(stage || uiLevel);
  const effStage = stage || (uiLevel === 'UG' || uiLevel === 'DIPLOMA' ? 'CLASS_12' : ((uiLevel === 'PHD' || uiLevel === 'DOCTORATE') ? 'PG' : (uiLevel === 'PG' || uiLevel === 'MBA' ? 'UG' : '')));
  const is10th = effStage === 'CLASS_10';
  const is12th = effStage === 'CLASS_12';
  const isDiploma = effStage === 'DIPLOMA';
  const isPgStage = effStage === 'PG';
  const isSchoolOnly = is10th || is12th;
  const rawOrFallbackLevel = (uiLevel && uiLevel !== 'NOT_DECIDED' && uiLevel !== 'OTHER')
    ? uiLevel
    : (is10th ? 'DIPLOMA' : ((is12th || isDiploma) ? 'UG' : (isPgStage ? 'PHD' : (effStage ? 'PG' : ''))));
  const effLevel = rawOrFallbackLevel;

  const sec2Dep = document.getElementById('section2-dependent-fields');
  const sec3Prog = document.getElementById('section3-target-program');
  if (sec2Dep) sec2Dep.classList.toggle('hidden', !hasAny);
  if (sec3Prog) sec3Prog.classList.toggle('hidden', !hasAny);

  document.querySelectorAll('.edu-chip').forEach(btn => btn.classList.remove('active'));
  if (stage) {
    document.getElementById(`chip-edu-${stage}`)?.classList.add('active');
  }

  const trackPill = document.getElementById('track-guidance-pill');
  const isSchoolOrDiploma = is10th || is12th || isDiploma;
  const isCollegeStage = hasAny && !isSchoolOrDiploma;

  if (trackPill) {
    const stageLabels = {
      CLASS_12: '12th / PUC',
      DIPLOMA: 'Diploma',
      UG: "Bachelor's (UG)",
      PG: "Master's (PG)"
    };
    const targetLabels = {
      DIPLOMA: 'Diploma',
      UG: 'Undergraduate',
      PG: 'Post Graduate / Masters',
      MBA: 'MBA',
      PHD: 'PhD / Doctorate',
      NOT_DECIDED: 'Not Decided',
      OTHER: 'Others'
    };
    if (!hasAny) {
      trackPill.innerText = 'Choose highest qualification & degree objective';
    } else {
      const leftText = stageLabels[stage] || stageLabels[effStage] || 'Qualification';
      const rightText = targetLabels[uiLevel] || targetLabels[effLevel] || 'Degree Objective';
      trackPill.innerText = `${leftText} -> ${rightText}`;
    }
  }

  const schoolBlock = document.getElementById('school-education-block');
  const boardWrap = document.getElementById('board-wrap');
  const lblBoard = document.getElementById('lbl-board');
  const syllabusWrap = document.getElementById('syllabus-wrap');
  const diplomaSpecWrap = document.getElementById('diploma-spec-wrap');
  const schoolStatusWrap = document.getElementById('school-status-wrap');
  const lblSchoolStatus = document.getElementById('lbl-school-status');
  const tenthWrap = document.getElementById('tenth-field-wrap');
  const tenthYearWrap = document.getElementById('tenth-year-wrap');
  const twelfthWrap = document.getElementById('twelfth-field-wrap');
  const twelfthYearWrap = document.getElementById('twelfth-year-wrap');
  const diplomaScoreWrap = document.getElementById('diploma-score-wrap');
  const ugBlock = document.getElementById('ug-education-block');

  if (lblBoard) lblBoard.innerText = is10th ? '10th Board *' : (isDiploma ? 'Diploma Board / Univ *' : '12th Board *');
  syncBoardOptionsForStage(isDiploma);
  if (lblSchoolStatus) lblSchoolStatus.innerText = is10th ? '10th Status *' : (isDiploma ? 'Diploma Status *' : '12th Status *');

  const schoolHeader = document.getElementById('school-block-header');
  if (schoolBlock) schoolBlock.classList.toggle('hidden', !hasAny);
  if (schoolHeader) schoolHeader.classList.toggle('hidden', !hasAny || isSchoolOrDiploma);
  if (boardWrap) boardWrap.classList.toggle('hidden', !hasAny || !isSchoolOrDiploma);
  if (syllabusWrap) syllabusWrap.classList.toggle('hidden', !hasAny || !is12th);
  if (diplomaSpecWrap) diplomaSpecWrap.classList.toggle('hidden', !hasAny || !isDiploma);
  if (schoolStatusWrap) schoolStatusWrap.classList.toggle('hidden', !hasAny || !isSchoolOrDiploma);
  if (tenthWrap) {
    tenthWrap.classList.toggle('hidden', !hasAny);
    tenthWrap.classList.remove('sm:col-span-4', 'sm:col-span-6');
    tenthWrap.classList.add('sm:col-span-4');
  }
  if (tenthYearWrap) tenthYearWrap.classList.toggle('hidden', !hasAny);
  if (twelfthWrap) {
    twelfthWrap.classList.toggle('hidden', !hasAny || is10th || isDiploma);
    twelfthWrap.classList.remove('sm:col-span-4', 'sm:col-span-6');
    twelfthWrap.classList.add('sm:col-span-4');
  }
  if (twelfthYearWrap) twelfthYearWrap.classList.toggle('hidden', !hasAny || is10th || isDiploma);
  if (diplomaScoreWrap) diplomaScoreWrap.classList.toggle('hidden', !hasAny || !isDiploma);

  // Show College / UG CGPA block directly whenever student selected Bachelor's (UG) or Master's (PG)
  const showUgBlock = hasAny && isCollegeStage;
  if (ugBlock) ugBlock.classList.toggle('hidden', !showUgBlock);

  const chkPg = document.getElementById('chk_has_pg');
  const chkPgWrap = document.getElementById('chk-has-pg-wrap');
  if (chkPgWrap) chkPgWrap.classList.toggle('hidden', !!isPgStage);
  const pgPctEl = document.getElementById('inp_pg_pct');
  if (pgPctEl) pgPctEl.required = !!isPgStage;
  if (chkPg && isPgStage) {
    chkPg.checked = true;
    togglePgHistoryBlock(true);
  }

  const blActWrap = document.getElementById('active-backlog-wrap');
  const blClrWrap = document.getElementById('cleared-backlog-wrap');
  const expTypeWrap = document.getElementById('exp-type-wrap');
  const workWrap = document.getElementById('work-exp-wrap');
  const careerWrap = document.getElementById('career-goal-wrap');
  const hideCollExtras = !hasAny || isSchoolOnly;

  const compYearWrap = document.getElementById('completion-year-wrap');
  const hidePassYearDup = !hasAny || is10th || is12th;
  if (compYearWrap) compYearWrap.classList.toggle('hidden', hidePassYearDup);

  [blActWrap, blClrWrap, workWrap].forEach(el => {
    if (el) el.classList.toggle('hidden', hideCollExtras);
  });
  const workMo = parseInt(document.getElementById('inp_work_exp')?.value || '0') || 0;
  if (expTypeWrap) {
    expTypeWrap.classList.toggle('hidden', hideCollExtras || workMo <= 0);
  }
  if (careerWrap) {
    careerWrap.classList.remove('sm:col-span-9', 'sm:col-span-12');
  }

  const setReq = (id, req) => {
    const el = document.getElementById(id);
    if (el) el.required = !!req;
  };
  setReq('inp_board', hasAny && isSchoolOrDiploma);
  setReq('inp_syllabus', hasAny && is12th);
  setReq('inp_diploma_spec', hasAny && isDiploma);
  setReq('inp_school_status', hasAny && isSchoolOrDiploma);
  setReq('inp_tenth_pct', hasAny);
  setReq('inp_twelfth_pct', hasAny && !is10th && !isDiploma);
  setReq('inp_diploma_pct', hasAny && isDiploma);
  setReq('inp_completion_year', hasAny && !is10th && !is12th);
  setReq('inp_career', hasAny);
  setReq('inp_course', hasAny);
  setReq('inp_ug_field', showUgBlock);
  setReq('inp_ug_degree', showUgBlock);
  setReq('inp_ug_spec', showUgBlock);
  setReq('inp_ug_status', showUgBlock);
  setReq('inp_ug_pct', showUgBlock);

  if (hideCollExtras) {
    if (document.getElementById('inp_work_exp')) document.getElementById('inp_work_exp').value = '0';
    if (document.getElementById('inp_total_backlogs')) document.getElementById('inp_total_backlogs').value = '0';
    if (document.getElementById('inp_active_backlogs')) document.getElementById('inp_active_backlogs').value = '0';
  }

  filterTargetDegreesByLevel(effLevel);
  onEducationDropdownChange();
  syncCareerGateForCourse();
  if (typeof renderStep3DomainOptions === 'function') renderStep3DomainOptions(effLevel);

  const toggleBtn = document.getElementById('btn-course-dropdown-toggle');
  if (toggleBtn) toggleBtn.classList.toggle('hidden', !hasAny);
}
window.syncEducationVisibility = syncEducationVisibility;

const DOMAIN_PICKS_BY_LEVEL = {
  DIPLOMA: [
    { label: 'Engineering & Technology', goal: 'Engineering', domain: 'AUTOMOTIVE_MECH,ECE_EMBEDDED,CIVIL_STRUCTURAL,CHEMICAL_MATERIALS,ENGINEERING_GENERAL' },
    { label: 'Computer Science, Data & IT', goal: 'Computer Science', domain: 'CS_AI_DATA' },
    { label: 'Business, Management & Commerce', goal: 'Business Management', domain: 'MBA_MANAGEMENT,MCOM_COMMERCE,FINANCE_ECONOMICS,BUSINESS_ANALYTICS' },
    { label: 'Medicine & Allied Health', goal: 'Healthcare Nursing', domain: 'MEDICINE_CLINICAL,BIOTECH_HEALTH' },
    { label: 'Natural & Physical Sciences', goal: 'Natural Sciences', domain: 'PHYSICAL_SCIENCES,BIOTECH_HEALTH' },
    { label: 'Mathematics & Statistics', goal: 'Mathematics Statistics', domain: 'MATH_STATISTICS' },
    { label: 'Social Sciences & Economics', goal: 'Economics Psychology', domain: 'SOCIAL_SCIENCES,PSYCHOLOGY,FINANCE_ECONOMICS' },
    { label: 'Arts, Humanities & Languages', goal: 'Arts Humanities', domain: 'ARTS_HUMANITIES' },
    { label: 'Creative Arts, Design & Media', goal: 'Design Media', domain: 'DESIGN_MEDIA,ARCHITECTURE' },
    { label: 'Law & Legal Studies', goal: 'Law', domain: 'LAW_LEGAL' },
    { label: 'Education & Teaching', goal: 'Education Teaching', domain: 'EDUCATION_TEACHING' },
    { label: 'Agriculture, Environment & Hospitality', goal: 'Hospitality Agriculture', domain: 'AGRICULTURE_ENV,HOSPITALITY_TOURISM,AVIATION_AEROSPACE,SPORTS_SCIENCE' }
  ],
  UG: [
    { label: 'Engineering & Technology', goal: 'Engineering', domain: 'AUTOMOTIVE_MECH,ECE_EMBEDDED,CIVIL_STRUCTURAL,CHEMICAL_MATERIALS,ENGINEERING_GENERAL' },
    { label: 'Computer Science, Data & IT', goal: 'Computer Science', domain: 'CS_AI_DATA' },
    { label: 'Business, Management & Commerce', goal: 'Business Management', domain: 'MBA_MANAGEMENT,MCOM_COMMERCE,FINANCE_ECONOMICS,BUSINESS_ANALYTICS' },
    { label: 'Medicine, Healthcare & Allied Health', goal: 'Medicine Healthcare', domain: 'MEDICINE_CLINICAL,BIOTECH_HEALTH' },
    { label: 'Natural & Physical Sciences', goal: 'Physics Biology Chemistry', domain: 'PHYSICAL_SCIENCES,BIOTECH_HEALTH' },
    { label: 'Mathematics & Statistics', goal: 'Mathematics Statistics', domain: 'MATH_STATISTICS' },
    { label: 'Social Sciences & Economics', goal: 'Economics Psychology', domain: 'SOCIAL_SCIENCES,PSYCHOLOGY,FINANCE_ECONOMICS' },
    { label: 'Arts, Humanities & Languages', goal: 'Arts Humanities Languages', domain: 'ARTS_HUMANITIES' },
    { label: 'Creative Arts, Design & Media', goal: 'Design Architecture Media', domain: 'DESIGN_MEDIA,ARCHITECTURE' },
    { label: 'Law & Legal Studies', goal: 'Law', domain: 'LAW_LEGAL' },
    { label: 'Education & Teaching', goal: 'Education Teaching', domain: 'EDUCATION_TEACHING' },
    { label: 'Agriculture, Environment & Services', goal: 'Agriculture Environment Hospitality', domain: 'AGRICULTURE_ENV,HOSPITALITY_TOURISM,AVIATION_AEROSPACE,SPORTS_SCIENCE' }
  ],
  MBA: [
    { label: 'General Management', goal: 'MBA', domain: '' },
    { label: 'Finance, Banking & FinTech', goal: 'MBA Finance', domain: '' },
    { label: 'Business Analytics & AI', goal: 'MBA Business Analytics', domain: '' },
    { label: 'Marketing & Brand Management', goal: 'MBA Marketing', domain: '' },
    { label: 'Supply Chain & Logistics', goal: 'MBA Supply Chain', domain: '' },
    { label: 'Operations & Project Management', goal: 'MBA Operations', domain: '' },
    { label: 'Tech & Product Management', goal: 'MBA Product Management', domain: '' },
    { label: 'Entrepreneurship & Innovation', goal: 'MBA Entrepreneurship', domain: '' },
    { label: 'Healthcare Management', goal: 'Healthcare Management', domain: '' },
    { label: 'International Business', goal: 'International Business', domain: '' }
  ],
  PG: [
    { label: 'Engineering & Technology', goal: 'Engineering', domain: 'AUTOMOTIVE_MECH,ECE_EMBEDDED,CIVIL_STRUCTURAL,CHEMICAL_MATERIALS,ENGINEERING_GENERAL' },
    { label: 'Computer Science, Data & IT', goal: 'Computer Science', domain: 'CS_AI_DATA' },
    { label: 'Business, Management & Commerce', goal: 'Business Management', domain: 'MBA_MANAGEMENT,MCOM_COMMERCE,FINANCE_ECONOMICS,BUSINESS_ANALYTICS' },
    { label: 'Medicine, Healthcare & Allied Health', goal: 'Public Health', domain: 'MEDICINE_CLINICAL,BIOTECH_HEALTH' },
    { label: 'Natural & Physical Sciences', goal: 'Physics Biology Chemistry', domain: 'PHYSICAL_SCIENCES,BIOTECH_HEALTH' },
    { label: 'Mathematics & Statistics', goal: 'Mathematics Statistics', domain: 'MATH_STATISTICS' },
    { label: 'Social Sciences & Economics', goal: 'Economics Psychology', domain: 'SOCIAL_SCIENCES,PSYCHOLOGY,FINANCE_ECONOMICS' },
    { label: 'Arts, Humanities & Languages', goal: 'Arts Humanities Languages', domain: 'ARTS_HUMANITIES' },
    { label: 'Creative Arts, Design & Media', goal: 'Design Architecture Media', domain: 'DESIGN_MEDIA,ARCHITECTURE' },
    { label: 'Law & Legal Studies', goal: 'Law', domain: 'LAW_LEGAL' },
    { label: 'Education & Teaching', goal: 'Education Teaching', domain: 'EDUCATION_TEACHING' },
    { label: 'Agriculture, Environment & Services', goal: 'Agriculture Environment Hospitality', domain: 'AGRICULTURE_ENV,HOSPITALITY_TOURISM,AVIATION_AEROSPACE,SPORTS_SCIENCE' }
  ],
  PHD: [
    { label: 'Engineering & Technology', goal: 'PhD Engineering', domain: 'AUTOMOTIVE_MECH,ECE_EMBEDDED,CIVIL_STRUCTURAL,CHEMICAL_MATERIALS,ENGINEERING_GENERAL' },
    { label: 'Computer Science, Data & IT', goal: 'PhD Computer Science', domain: 'CS_AI_DATA' },
    { label: 'Business, Management & Commerce', goal: 'PhD Management Business', domain: 'MBA_MANAGEMENT,MCOM_COMMERCE,FINANCE_ECONOMICS,BUSINESS_ANALYTICS' },
    { label: 'Medicine, Healthcare & Allied Health', goal: 'PhD Biotechnology Medicine', domain: 'MEDICINE_CLINICAL,BIOTECH_HEALTH' },
    { label: 'Natural & Physical Sciences', goal: 'PhD Physics Biology Chemistry', domain: 'PHYSICAL_SCIENCES,BIOTECH_HEALTH' },
    { label: 'Mathematics & Statistics', goal: 'PhD Mathematics Statistics', domain: 'MATH_STATISTICS' },
    { label: 'Social Sciences & Economics', goal: 'PhD Economics Psychology', domain: 'SOCIAL_SCIENCES,PSYCHOLOGY,FINANCE_ECONOMICS' },
    { label: 'Arts, Humanities & Languages', goal: 'PhD History Literature Humanities', domain: 'ARTS_HUMANITIES' },
    { label: 'Creative Arts, Design & Media', goal: 'PhD Architecture Design Media', domain: 'DESIGN_MEDIA,ARCHITECTURE' },
    { label: 'Law & Legal Studies', goal: 'PhD Law Public Policy', domain: 'LAW_LEGAL,SOCIAL_SCIENCES' },
    { label: 'Education & Teaching', goal: 'PhD Education', domain: 'EDUCATION_TEACHING' },
    { label: 'Agriculture, Environment & Services', goal: 'PhD Agriculture Environmental', domain: 'AGRICULTURE_ENV,HOSPITALITY_TOURISM,AVIATION_AEROSPACE,SPORTS_SCIENCE' }
  ]
};

function renderStep3DomainOptions(effLevel) {
  const container = document.getElementById('step3-domain-picks');
  const hint = document.getElementById('step3-domain-hint');
  if (!container) return;
  let lvRaw = String(effLevel || document.getElementById('inp_target_level')?.value || '').trim().toUpperCase();
  if (!lvRaw || lvRaw === 'NOT_DECIDED' || lvRaw === 'OTHER') {
    const edu = String(document.getElementById('inp_edu_stage')?.value || '').trim().toUpperCase();
    lvRaw = (edu === 'CLASS_12' || edu === 'DIPLOMA') ? 'UG' : (edu === 'PG' ? 'PHD' : 'PG');
  }
  const bucket = (lvRaw === 'PHD' || lvRaw === 'DOCTORATE')
    ? 'PHD'
    : (lvRaw === 'DIPLOMA' || lvRaw === 'FOUNDATION')
      ? 'DIPLOMA'
      : (lvRaw === 'MBA')
        ? 'MBA'
        : (lvRaw === 'UG' || lvRaw === 'UNDERGRADUATE' ? 'UG' : 'PG');
  const items = DOMAIN_PICKS_BY_LEVEL[bucket] || DOMAIN_PICKS_BY_LEVEL.PG;
  const currentCareer = (document.getElementById('inp_career')?.value || '').trim().toLowerCase();

  if (hint) {
    hint.innerText = bucket === 'PHD'
      ? 'Showing PhD / Doctorate domains'
      : (bucket === 'DIPLOMA'
        ? 'Showing Diploma domains'
        : (bucket === 'MBA'
          ? 'Showing MBA specializations'
          : (bucket === 'UG' ? 'Showing Undergraduate domains' : 'Showing Post Graduate domains')));
  }

  container.innerHTML = items.map(item => {
    const isActive = currentCareer && currentCareer === item.goal.toLowerCase();
    const cls = isActive
      ? 'domain-pick-btn chip-btn active p-2.5 rounded-xl text-xs font-bold border transition cursor-pointer'
      : 'domain-pick-btn chip-btn p-2.5 rounded-xl text-xs font-bold bg-[#FAF6F2] hover:bg-[#FFF2EB] text-stone-800 hover:text-[#FC7133] border border-[#E5DCD4] transition cursor-pointer';
    return `<button type="button" data-goal="${escapeHtml(item.goal)}" data-domain="${escapeHtml(item.domain || '')}" onclick="pickQuickCourseGoal('${escapeHtml(item.goal)}', '${escapeHtml(item.domain || '')}')" class="${cls}">${escapeHtml(item.label)}</button>`;
  }).join('');
}
window.renderStep3DomainOptions = renderStep3DomainOptions;

function pickQuickCourseGoal(goalText, domainCodes = '') {
  const careerInp = document.getElementById('inp_career');
  if (!careerInp) return;
  window._activeDomainCodes = String(domainCodes || '').trim();
  careerInp.value = goalText;
  document.querySelectorAll('.domain-pick-btn').forEach(btn => {
    btn.classList.toggle('active', (btn.dataset?.goal || '').toLowerCase() === String(goalText || '').trim().toLowerCase());
  });
  onCareerGoalInput(goalText, true);
  careerInp.focus();
}
window.pickQuickCourseGoal = pickQuickCourseGoal;

function toggleAdvancedTaxonomyFields(forceOpen = null) {
  const wrap = document.getElementById('advanced-taxonomy-fields');
  const btn = document.getElementById('btn-toggle-advanced-tax');
  if (!wrap) return;
  const open = typeof forceOpen === 'boolean' ? forceOpen : wrap.classList.contains('hidden');
  wrap.classList.toggle('hidden', !open);
  if (btn) {
    btn.innerText = open
      ? '- Hide subject group / degree type'
      : '+ Change subject group or degree type (optional — auto-filled)';
  }
}
window.toggleAdvancedTaxonomyFields = toggleAdvancedTaxonomyFields;

function toggleOptionalTestsWrap(forceOpen = null) {
  const wrap = document.getElementById('optional-tests-wrap');
  const btn = document.getElementById('btn-toggle-optional-tests');
  if (!wrap) return;
  const open = typeof forceOpen === 'boolean' ? forceOpen : wrap.classList.contains('hidden');
  wrap.classList.toggle('hidden', !open);
  if (btn) {
    btn.innerText = open
      ? '- Hide extra tests'
      : '+ Add GRE, GMAT, SAT or another test (optional)';
  }
}
window.toggleOptionalTestsWrap = toggleOptionalTestsWrap;

function toggleUgFieldWrap(forceOpen = null) {
  const wrap = document.getElementById('ug-field-optional-wrap');
  const btn = document.getElementById('btn-toggle-ug-field');
  if (!wrap) return;
  const open = typeof forceOpen === 'boolean' ? forceOpen : wrap.classList.contains('hidden');
  wrap.classList.toggle('hidden', !open);
  const pickedField = document.getElementById('inp_ug_field')?.value || '';
  if (btn) {
    btn.innerText = open
      ? '- Hide Subject Group'
      : (pickedField ? `Change Subject Group (${pickedField})` : 'Change Subject Group (Auto)');
  }
}
window.toggleUgFieldWrap = toggleUgFieldWrap;

function inferUgMetaFromDegree(degVal) {
  const d = String(degVal || '').toLowerCase();
  if (!d) return { field: '', spec: '' };
  if (d.includes('bca') || d.includes('computer applications')) return { field: 'Science and Technology', spec: 'Computer Science' };
  if (d.includes('b.com') || d.includes('commerce')) return { field: 'Commerce and Management', spec: 'Accounting' };
  if (d.includes('bba') || d.includes('bms') || d.includes('business') || d.includes('management')) return { field: 'Commerce and Management', spec: 'International Business' };
  if (d.includes('b.tech') || d.includes('b.e') || d.includes('technology') || d.includes('engineering')) return { field: 'Science and Technology', spec: 'Computer Science' };
  if (d.includes('agriculture')) return { field: 'Agriculture and Veterinary', spec: 'Agriculture' };
  if (d.includes('veterinary') || d.includes('b.v.sc')) return { field: 'Agriculture and Veterinary', spec: 'Veterinary Science' };
  if (d.includes('b.sc') || d.includes('science')) {
    if (d.includes('nursing')) return { field: 'Medicine and Allied Health', spec: 'NA' };
    return { field: 'Science and Technology', spec: 'Mathematics' };
  }
  if (d.includes('mbbs') || d.includes('bds') || d.includes('bams') || d.includes('bhms') || d.includes('bpt') || d.includes('b.pharm') || d.includes('dental') || d.includes('nursing') || d.includes('surgery') || d.includes('pharmacy')) {
    return { field: 'Medicine and Allied Health', spec: 'NA' };
  }
  if (d.includes('llb') || d.includes('law')) return { field: 'Law', spec: 'Law' };
  if (d.includes('b.ed') || d.includes('bped') || d.includes('education')) return { field: 'Education', spec: 'NA' };
  if (d.includes('bhm') || d.includes('bts') || d.includes('hotel') || d.includes('tourism')) return { field: 'Hospitality Tourism and Events', spec: 'Hotel Management' };
  if (d.includes('bmm') || d.includes('bjmc') || d.includes('bpa') || d.includes('mass') || d.includes('journalism') || d.includes('performing')) return { field: 'Performing Arts and Media', spec: 'Journalism and Mass Communication' };
  if (d.includes('bfa') || d.includes('b.des') || d.includes('design') || d.includes('fine arts')) return { field: 'Arts Humanities and Social Sciences', spec: 'Graphic Design' };
  if (d.includes('ba') || d.includes('bsw') || d.includes('arts') || d.includes('social work')) return { field: 'Arts Humanities and Social Sciences', spec: 'Psychology' };
  return { field: 'Commerce and Management', spec: 'Others' };
}

function onUgDegreePicked(degVal, preserveSpec = false) {
  const { field, spec } = inferUgMetaFromDegree(degVal);
  const fieldSel = document.getElementById('inp_ug_field');
  const specSel = document.getElementById('inp_ug_spec');
  const btn = document.getElementById('btn-toggle-ug-field');
  const wrap = document.getElementById('ug-field-optional-wrap');
  if (fieldSel && field) {
    fieldSel.value = field;
    setSelectSelectedStyle(fieldSel);
  }
  // Keep Main Subject / Branch blank until counselor explicitly selects it
  if (btn && wrap && wrap.classList.contains('hidden')) {
    btn.innerText = field ? `Change Subject Group (${field})` : 'Change Subject Group (Auto)';
  }
  onEducationDropdownChange();
}
window.onUgDegreePicked = onUgDegreePicked;

function pickPassportStatusCard(val) {
  const sel = document.getElementById('inp_passport_status');
  if (sel) sel.value = val;
  onPassportStatusChange(val);
}
window.pickPassportStatusCard = pickPassportStatusCard;

function pickMaritalStatusCard(val) {
  const norm = String(val || '').toUpperCase();
  const sel = document.getElementById('inp_marital_status');
  if (sel) sel.value = norm;
  document.querySelectorAll('.marital-chip').forEach(btn => {
    btn.classList.remove('active', 'border-[#FC7133]', 'bg-[#FFF5EE]', 'text-[#c2410c]');
  });
  const activeBtn = document.getElementById('chip-marital-' + norm);
  if (activeBtn) activeBtn.classList.add('active', 'border-[#FC7133]', 'bg-[#FFF5EE]', 'text-[#c2410c]');
}
window.pickMaritalStatusCard = pickMaritalStatusCard;

function pickQuickEnglishChip(val) {
  const sel = document.getElementById('inp_exam_type');
  const stSel = document.getElementById('inp_exam_status');
  if (sel) sel.value = val;
  if (stSel) {
    stSel.value = val === 'Not Taken' ? 'NOT_ATTEMPTED' : 'COMPLETED';
    onExamStatusChange(stSel.value);
  }
  document.querySelectorAll('.eng-quick-chip').forEach(btn => {
    const match = btn.getAttribute('data-eng') === val;
    btn.classList.toggle('active', match);
    btn.classList.toggle('border-[#FC7133]', match);
    btn.classList.toggle('bg-[#FFF5EE]', match);
  });
  const detailsRow = document.getElementById('eng-details-row');
  if (detailsRow) detailsRow.classList.toggle('hidden', val === 'Not Taken');
  onPrimaryEnglishInput();
  if (val !== 'Not Taken') {
    const scoreEl = document.getElementById('inp_ielts');
    if (scoreEl && typeof scoreEl.focus === 'function') scoreEl.focus();
  }
}
window.pickQuickEnglishChip = pickQuickEnglishChip;

function toggleSimpleBacklogs(hasBacklogs) {
  const row = document.getElementById('simple-backlogs-row');
  const btnNo = document.getElementById('btn-bl-no');
  const btnYes = document.getElementById('btn-bl-yes');
  if (row) row.classList.toggle('hidden', !hasBacklogs);
  if (btnNo) {
    btnNo.classList.toggle('active', !hasBacklogs);
    btnNo.classList.toggle('border-[#FC7133]', !hasBacklogs);
    btnNo.classList.toggle('bg-[#FFF5EE]', !hasBacklogs);
  }
  if (btnYes) {
    btnYes.classList.toggle('active', hasBacklogs);
    btnYes.classList.toggle('border-[#FC7133]', hasBacklogs);
    btnYes.classList.toggle('bg-[#FFF5EE]', hasBacklogs);
  }
  if (!hasBacklogs) {
    const tEl = document.getElementById('inp_total_backlogs');
    const aEl = document.getElementById('inp_active_backlogs');
    const cEl = document.getElementById('inp_backlogs');
    if (tEl) tEl.value = '0';
    if (aEl) aEl.value = '0';
    if (cEl) cEl.value = '0';
    if (typeof onTotalBacklogsInput === 'function') onTotalBacklogsInput(0);
  }
}
window.toggleSimpleBacklogs = toggleSimpleBacklogs;

function toggleSimpleWorkExp(hasWork) {
  const row = document.getElementById('simple-work-exp-row');
  const btnNo = document.getElementById('btn-work-no');
  const btnYes = document.getElementById('btn-work-yes');
  if (row) row.classList.toggle('hidden', !hasWork);
  if (btnNo) {
    btnNo.classList.toggle('active', !hasWork);
    btnNo.classList.toggle('border-[#FC7133]', !hasWork);
    btnNo.classList.toggle('bg-[#FFF5EE]', !hasWork);
  }
  if (btnYes) {
    btnYes.classList.toggle('active', hasWork);
    btnYes.classList.toggle('border-[#FC7133]', hasWork);
    btnYes.classList.toggle('bg-[#FFF5EE]', hasWork);
  }
  if (!hasWork) {
    const wEl = document.getElementById('inp_work_exp');
    if (wEl) wEl.value = '0';
    if (typeof onWorkExpInput === 'function') onWorkExpInput(0);
  }
}
window.toggleSimpleWorkExp = toggleSimpleWorkExp;

function pickSourceOfFundCard(val) {
  const sel = document.getElementById('inp_source_of_fund');
  if (sel) sel.value = val;
  onSourceOfFundChange(val);
}
window.pickSourceOfFundCard = pickSourceOfFundCard;

function pickEduStageCard(stage) {
  const sel = document.getElementById('inp_edu_stage');
  if (sel) sel.value = stage;
  onCurrentEduStageChange(stage);
}
window.pickEduStageCard = pickEduStageCard;

function pickEnglishTestCard(testName) {
  const sel = document.getElementById('inp_exam_type');
  if (sel) sel.value = testName;
  const detailsRow = document.getElementById('eng-details-row');
  if (detailsRow) detailsRow.classList.toggle('hidden', val === 'Not Taken');
  onPrimaryEnglishInput();
  if (testName !== 'Not Taken') {
    document.getElementById('inp_ielts')?.focus();
  }
}
window.pickEnglishTestCard = pickEnglishTestCard;

const WIZARD_STEP_META = {
  1: { title: 'Who is the student?', subtitle: 'Just enter name, email, birthday, and passport.' },
  2: { title: 'Marks & Experience', subtitle: 'Enter grades or CGPA — percentages auto-calculate.' },
  3: { title: 'Course & Start Date', subtitle: 'Pick a domain, course, and intake.' },
  4: { title: 'Test & Budget', subtitle: 'Last step — pick your English score and budget.' }
};

function getCurrentWizardStep() {
  for (let i = 1; i <= 4; i++) {
    const panel = document.getElementById(`wizard-step-${i}`);
    if (panel && !panel.classList.contains('hidden')) return i;
  }
  return 1;
}

function validateWizardStep(stepNum) {
  const fail = (step, title, msg, focusId) => ({ ok: false, step, title, msg, focusId });
  if (stepNum === 1) {
    const fn = document.getElementById('inp_first_name')?.value?.trim() || '';
    const ln = document.getElementById('inp_last_name')?.value?.trim() || '';
    const em = document.getElementById('inp_email')?.value?.trim() || '';
    const ms = document.getElementById('inp_marital_status')?.value || '';
    const dob = document.getElementById('inp_dob')?.value || '';
    const ps = document.getElementById('inp_passport_status')?.value || '';
    const pv = document.getElementById('inp_passport_validity')?.value || '';
    const ed = document.getElementById('inp_edu_stage')?.value || '';
    const tl = document.getElementById('inp_target_level')?.value || '';
    if (!fn) return fail(1, 'First Name Required', 'Please enter the student first name.', 'inp_first_name');
    if (!ln) return fail(1, 'Last Name Required', 'Please enter the student last name.', 'inp_last_name');
    if (!em || !/^[^\s@]+@[^\s@]+\.[^\s@]+$/.test(em)) return fail(1, 'Valid Email Required', 'Please enter a valid email address.', 'inp_email');
    if (!ms) return fail(1, 'Marital Status Required', 'Please select the student marital status.', 'inp_marital_status');
    const ageVal = calculateAgeFromDob(dob);
    if (!dob || ageVal === null || ageVal < 14 || ageVal > 65) return fail(1, 'Valid Date of Birth Required', 'Please select a valid date of birth (age 14–65).', 'inp_dob');
    if (!ps) return fail(1, 'Passport Status Required', 'Tap Yes, No, or Renewing to continue.', 'chip-passport-VALID');
    if (ps === 'VALID' && !pv) return fail(1, 'Passport Validity Required', 'Please choose how long the passport is valid.', 'inp_passport_validity');
    if (!ed) return fail(1, 'Highest Qualification Required', 'Please choose the student\'s highest qualification.', 'inp_edu_stage');
    if (!tl) return fail(1, 'Degree Objective Required', 'Please choose the student\'s degree objective.', 'inp_target_level');
    return { ok: true };
  }

  if (stepNum === 2) {
    const stage = (document.getElementById('inp_edu_stage')?.value || '').trim().toUpperCase();
    const uiLevel = (document.getElementById('inp_target_level')?.value || '').trim().toUpperCase();
    if (!stage && !uiLevel) return fail(1, 'Education Required', 'Please choose Student\'s Previous / Current Education.', 'inp_edu_stage');
    const effStage = stage || (uiLevel === 'UG' ? 'CLASS_12' : 'UG');
    const is10th = effStage === 'CLASS_10';
    const is12th = effStage === 'CLASS_12';
    const isDiploma = effStage === 'DIPLOMA';
    const isSchoolOrDiploma = is10th || is12th || isDiploma;
    const isSchoolPursuing = (document.getElementById('inp_school_status')?.value || '').trim().toLowerCase() === 'pursuing';

    if (isSchoolOrDiploma) {
      if (!document.getElementById('inp_board')?.value) return fail(2, 'Board Required', 'Please choose your school or diploma board.', 'inp_board');
      if (is12th && !document.getElementById('inp_syllabus')?.value) return fail(2, '12th Subjects Required', 'Please choose your 12th stream / subjects.', 'inp_syllabus');
      if (isDiploma && !document.getElementById('inp_diploma_spec')?.value) return fail(2, 'Diploma Branch Required', 'Please choose your diploma branch.', 'inp_diploma_spec');
      if (!document.getElementById('inp_school_status')?.value) return fail(2, 'Status Required', 'Please select Completed or Studying.', 'inp_school_status');
      if (!document.getElementById('inp_tenth_pct')?.value) {
        return fail(2, (is10th && isSchoolPursuing) ? 'Expected 10th Marks Required' : '10th Marks Required', 'Please enter your 10th marks (%).', 'inp_tenth_pct');
      }
      if (is12th && !document.getElementById('inp_twelfth_pct')?.value) {
        return fail(2, isSchoolPursuing ? 'Expected 12th / PUC Marks Required' : '12th Marks Required', isSchoolPursuing ? 'Please enter expected 12th / PUC marks (%).' : 'Please enter your 12th marks (%).', 'inp_twelfth_pct');
      }
      if (isDiploma && !document.getElementById('inp_diploma_pct')?.value) {
        return fail(2, isSchoolPursuing ? 'Expected Diploma Marks Required' : 'Diploma Marks Required', 'Please enter your diploma marks.', 'inp_diploma_pct');
      }
    } else {
      const ugDeg = document.getElementById('inp_ug_degree')?.value || '';
      if (!ugDeg) return fail(2, 'College Degree Required', 'Please choose your college degree name.', 'inp_ug_degree');
      if (!document.getElementById('inp_ug_field')?.value) onUgDegreePicked(ugDeg, true);
      if (!document.getElementById('inp_ug_field')?.value) {
        toggleUgFieldWrap(true);
        return fail(2, 'Subject Group Required', 'Please choose your college subject group.', 'inp_ug_field');
      }
      if (!document.getElementById('inp_ug_spec')?.value) return fail(2, 'Main Subject Required', 'Please choose your main college subject or branch.', 'inp_ug_spec');
      if (!document.getElementById('inp_ug_status')?.value) return fail(2, 'Degree Status Required', 'Please select Passed or Studying.', 'inp_ug_status');
      if (!document.getElementById('inp_tenth_pct')?.value) return fail(2, '10th Marks Required', 'Please enter your 10th marks (%) — needed for Master\'s / MBA.', 'inp_tenth_pct');
      if (!document.getElementById('inp_twelfth_pct')?.value) return fail(2, '12th Marks Required', 'Please enter your 12th marks (%) — needed for Master\'s / MBA.', 'inp_twelfth_pct');
      if (!document.getElementById('inp_ug_pct')?.value) return fail(2, 'College Marks Required', 'Please enter your college CGPA or marks (%).', 'inp_ug_pct');
      if (effStage === 'PG') {
        if (!document.getElementById('inp_pg_degree')?.value) return fail(2, "Master's Degree Required", "Please choose your Master's degree.", 'inp_pg_degree');
        if (!document.getElementById('inp_pg_status')?.value) return fail(2, "Master's Status Required", "Please choose Completed or Pursuing for your Master's degree.", 'inp_pg_status');
        if (!document.getElementById('inp_pg_pct')?.value) return fail(2, "Master's Marks Required", "Please enter your Master's CGPA or marks (%) — required for PhD / Postgraduate entry.", 'inp_pg_pct');
      }
    }
    if (!is10th && !is12th && !document.getElementById('inp_completion_year')?.value) {
      return fail(2, 'Passing Year Required', 'Please enter the passing year (e.g. 2026).', 'inp_completion_year');
    }
    return { ok: true };
  }

  if (stepNum === 3) {
    const careerVal = document.getElementById('inp_career')?.value?.trim() || '';
    if (careerVal.length < 2) return fail(3, 'Course Wanted Required', 'Tap a course button or type the course you want.', 'inp_career');
    const uiLevel = document.getElementById('inp_target_level')?.value || 'PG';
    applyAutoTargetTaxonomyFromText(document.getElementById('inp_course')?.value?.trim() || careerVal, uiLevel);
    const courseInp = document.getElementById('inp_course');
    if (courseInp && !courseInp.value.trim()) {
      const degVal = document.getElementById('inp_target_degree')?.value || '';
      const degShort = degVal.replace(/\s*\([^)]*\)/g, '').trim();
      courseInp.value = degShort || careerVal;
      courseInp.dataset.autoFilled = '1';
    }
    if (!courseInp?.value?.trim()) return fail(3, 'Course Selection Required', 'Please pick or type the university course name.', 'inp_course');
    return { ok: true };
  }

  if (stepNum === 4) {
    const budget = parseFloat(document.getElementById('inp_budget')?.value || '');
    if (!budget || budget < 100000) return fail(4, 'Budget Required', 'Please tap a yearly budget card or enter an amount in Rupees.', 'inp_budget');
    const sof = document.getElementById('inp_source_of_fund')?.value || '';
    if (!sof) return fail(4, 'Funding Source Required', 'Please choose how you will pay for studies.', 'inp_source_of_fund');
    const needsLoan = sof === 'Education Loan' || sof === 'Loan + Savings';
    if (sof !== 'To Be Discussed' && !document.getElementById('inp_funding_detail')?.value) {
      return fail(4, 'Income / Funding Detail Required', 'Please select the source of income or scholarship option.', 'inp_funding_detail');
    }
    if (needsLoan && !document.getElementById('inp_collateral')?.value) {
      return fail(4, 'Collateral Option Required', 'Please choose With Collateral or Non-Collateral for the loan.', 'inp_collateral');
    }
    return { ok: true };
  }

  return { ok: true };
}
window.validateWizardStep = validateWizardStep;

function onSchoolPassYearChange() {
  const y10 = parseInt(document.getElementById('inp_tenth_year')?.value || '', 10);
  const y12 = parseInt(document.getElementById('inp_twelfth_year')?.value || '', 10);
  const stage = (document.getElementById('inp_edu_stage')?.value || '').trim().toUpperCase();
  const alertEl = document.getElementById('school-gap-alert');
  const gapInp = document.getElementById('inp_gap');
  const currentYear = 2026;
  const notes = [];

  if (!isNaN(y10) && !isNaN(y12) && y10 >= 1995 && y12 >= 1997) {
    const schoolSpan = y12 - y10;
    if (schoolSpan < 1) {
      notes.push('Check passing years: 12th passing year should be after 10th passing year.');
    } else if (schoolSpan > 3) {
      notes.push(`Gap of ${schoolSpan - 2} year(s) between 10th and 12th: universities may request a gap explanation or medical/school transfer record.`);
    }
  }

  if (!isNaN(y12) && y12 >= 1997 && y12 <= currentYear && (stage === 'CLASS_12' || stage === 'DIPLOMA')) {
    const post12Gap = Math.max(0, currentYear - y12);
    if (gapInp && !gapInp.value) {
      gapInp.value = String(post12Gap);
    }
    if (post12Gap > 5) {
      notes.push(`Long study gap (${post12Gap} years since 12th passout): UK CAS, Australia GS, Canada, and Ireland apply strict scrutiny for Undergraduate entry; documented work/training history or Mature Student (21+) route is usually required.`);
    } else if (post12Gap > 2) {
      notes.push(`Study gap (${post12Gap} years since 12th passout): UK, Australia, Ireland, and Canada universities typically ask for a Gap Justification Letter or employment/course proof.`);
    }
  }

  if (typeof syncGraduationYearFromSchool === 'function') syncGraduationYearFromSchool();
  if (alertEl) {
    if (notes.length > 0) {
      alertEl.innerText = notes.join(' ');
      alertEl.classList.remove('hidden');
    } else {
      alertEl.innerText = '';
      alertEl.classList.add('hidden');
    }
  }
}
window.onSchoolPassYearChange = onSchoolPassYearChange;

function goWizardStep(stepNum, validateCurrent = false) {
  const target = Math.max(1, Math.min(4, parseInt(stepNum, 10) || 1));
  const cur = getCurrentWizardStep();
  if (validateCurrent && target > cur) {
    for (let s = cur; s < target; s++) {
      const res = validateWizardStep(s);
      if (!res.ok) {
        if (s !== cur) goWizardStep(s, false);
        showToast(res.title, res.msg, 'error');
        const el = res.focusId ? document.getElementById(res.focusId) : null;
        if (el) el.focus();
        return false;
      }
    }
  }

  for (let i = 1; i <= 4; i++) {
    const panel = document.getElementById(`wizard-step-${i}`);
    if (panel) panel.classList.toggle('hidden', i !== target);
    const tab = document.getElementById(`wiz-tab-${i}`);
    if (tab) {
      if (i === target) {
        tab.className = 'wiz-step-tab px-2.5 py-2 rounded-xl text-xs font-bold border text-center transition cursor-pointer bg-[#FC7133] text-white border-[#FC7133] shadow-xs';
      } else if (i < target) {
        tab.className = 'wiz-step-tab px-2.5 py-2 rounded-xl text-xs font-bold border text-center transition cursor-pointer bg-[#FFF2EB] text-[#FC7133] border-[#FC7133]/40 hover:border-[#FC7133]';
      } else {
        tab.className = 'wiz-step-tab px-2.5 py-2 rounded-xl text-xs font-bold border text-center transition cursor-pointer bg-[#FAF6F2] text-stone-600 border-[#E5DCD4] hover:border-[#FC7133]';
      }
    }
  }

  const meta = WIZARD_STEP_META[target] || WIZARD_STEP_META[1];
  const kickerEl = document.getElementById('wizard-step-kicker');
  const titleEl = document.getElementById('wizard-step-title');
  const subEl = document.getElementById('wizard-step-subtitle');
  if (kickerEl) kickerEl.innerText = `Step ${target} of 4`;
  if (titleEl) titleEl.innerText = meta.title;
  if (subEl) subEl.innerText = meta.subtitle;

  if (typeof window.scrollTo === 'function') {
    window.scrollTo({ top: 0, behavior: 'smooth' });
  }
  return true;
}
window.goWizardStep = goWizardStep;

function onCollegeLevelSelect(uiLevel) {
  window._courseManuallyEdited = false;
  window._targetLevelManuallySet = !!String(uiLevel || '').trim();
  const levelSel = document.getElementById('inp_target_level');
  setSelectSelectedStyle(levelSel);
  const eduSel = document.getElementById('inp_edu_stage');
  if (eduSel && !eduSel.value && uiLevel) {
    const lv = String(uiLevel).toUpperCase();
    eduSel.value = (lv === 'UG' || lv === 'DIPLOMA') ? 'CLASS_12' : (lv === 'PHD' ? 'PG' : ((lv === 'PG' || lv === 'MBA') ? 'UG' : ''));
    setSelectSelectedStyle(eduSel);
  }
  syncEducationVisibility();
  const careerVal = document.getElementById('inp_career')?.value?.trim() || '';
  if (careerVal.length >= 2) {
    applyAutoTargetTaxonomyFromText(careerVal, uiLevel);
    onCareerGoalInput(careerVal, Boolean(window._activeDomainCodes));
  }
}
window.onCollegeLevelSelect = onCollegeLevelSelect;
window.onTargetLevelChange = onCollegeLevelSelect;

function syncFormFieldsForQualification(qualKey, targetLevel) {
  const stageSel = document.getElementById('inp_edu_stage');
  const levelSel = document.getElementById('inp_target_level');
  if (qualKey && stageSel) {
    if (qualKey === 'CLASS_10') stageSel.value = 'CLASS_10';
    else if (qualKey === 'DIPLOMA') stageSel.value = 'DIPLOMA';
    else if (qualKey.startsWith('PU_12') || qualKey === 'IB_ALEVEL') stageSel.value = 'CLASS_12';
    else if (['MTECH_ENG', 'MSC_SCI', 'MBA_MCOM', 'MA_LLM_ARCH'].includes(qualKey)) stageSel.value = 'PG';
    else stageSel.value = 'UG';
    setSelectSelectedStyle(stageSel);
  }
  if (targetLevel && levelSel) {
    const uiVal = String(targetLevel).toUpperCase().startsWith('U') || targetLevel === 'FOUNDATION' ? 'UG' : 'PG';
    levelSel.value = uiVal;
    setSelectSelectedStyle(levelSel);
  }
  syncEducationVisibility();
}

function inferTargetTaxonomyFromCareer(rawText, uiLevel) {
  const t = String(rawText || '').trim().toLowerCase();
  if (!t || t.length < 2) return null;
  const lv = String(uiLevel || '').toUpperCase();
  const isUg = lv === 'UG' || lv === 'UNDERGRADUATE';
  const isPhd = lv === 'PHD' || lv === 'DOCTORATE' || /\b(phd|ph\.d|doctorate|dphil|doctor of philosophy)\b/.test(t);

  const pick = (field, ugDeg, pgDeg, spec) => ({
    field,
    degree: isPhd ? 'Doctor of Philosophy (PhD)' : (isUg ? (ugDeg || pgDeg) : (pgDeg || ugDeg)),
    spec
  });

  if (isPhd && !/\b(mcom|bcom|bba|mba)\b/.test(t)) {
    if (/\b(cs|computer|ai|artificial|data|robotics|software|cyber)\b/.test(t)) {
      const sp = t.includes('ai') || t.includes('artificial') ? 'Artificial Intelligence' : (t.includes('data') ? 'Data Science' : 'Computer Science');
      return { field: 'Science and Technology', degree: 'Doctor of Philosophy (PhD)', spec: sp };
    }
    if (/\b(econ|finance|management|business|dba|commerce|account)\b/.test(t)) {
      const sp = t.includes('econ') ? 'Economics' : (t.includes('fin') ? 'Finance' : 'International Business');
      return { field: 'Commerce and Management', degree: 'Doctor of Philosophy (PhD)', spec: sp };
    }
    if (/\b(mech|civil|electr|ece|engineering)\b/.test(t)) {
      const sp = t.includes('mech') ? 'Mechanical' : (t.includes('civil') ? 'Civil' : 'Electrical');
      return { field: 'Science and Technology', degree: 'Doctor of Philosophy (PhD)', spec: sp };
    }
    if (/\b(bio|biotech|pharma|med|medicine|health)\b/.test(t)) {
      return { field: 'Medicine and Allied Health Sciences', degree: 'Doctor of Philosophy (PhD)', spec: t.includes('bio') ? 'Biotechnology' : 'Pharmacology' };
    }
    if (/\b(law|policy|legal)\b/.test(t)) {
      return { field: 'Law', degree: 'Doctor of Philosophy (PhD)', spec: 'International Law' };
    }
    if (/\b(psych|humanities)\b/.test(t)) {
      return { field: 'Arts Humanities and Social Sciences', degree: 'Doctor of Philosophy (PhD)', spec: 'Psychology' };
    }
    if (/\b(phys|chem|math)\b/.test(t)) {
      const sp = t.includes('phys') ? 'Physics' : (t.includes('chem') ? 'Chemistry' : 'Mathematics');
      return { field: 'Science and Technology', degree: 'Doctor of Philosophy (PhD)', spec: sp };
    }
    if (/\b(education|social)\b/.test(t)) {
      return { field: 'Education', degree: 'Doctor of Philosophy (PhD)', spec: 'Education' };
    }
  }

  if (/\b(mcom|m\.com|master of commerce)\b/.test(t)) {
    return { field: 'Commerce and Management', degree: 'Master of Commerce (M.Com)', spec: t.includes('tax') ? 'Taxation' : (t.includes('fin') ? 'Finance' : 'Accounting') };
  }
  if (/\b(bcom|b\.com|bachelor of commerce)\b/.test(t)) {
    return { field: 'Commerce and Management', degree: 'Bachelor of Commerce (B.Com)', spec: t.includes('tax') ? 'Taxation' : (t.includes('fin') ? 'Finance' : 'Accounting') };
  }
  if (/\b(bba|bachelor of business administration|bms)\b/.test(t)) {
    return { field: 'Commerce and Management', degree: 'Bachelor of Business Administration (BBA)', spec: t.includes('analyt') ? 'Business Analytics' : (t.includes('fin') ? 'Finance' : (t.includes('market') ? 'Marketing' : 'International Business')) };
  }
  if (/\b(emba|executive mba)\b/.test(t)) {
    return { field: 'Commerce and Management', degree: 'Executive MBA (EMBA)', spec: 'International Business' };
  }
  if (/\b(mba|master of business administration|pgdm|product management|pm)\b/.test(t)) {
    return { field: 'Commerce and Management', degree: 'Master of Business Administration (MBA)', spec: t.includes('analyt') ? 'Business Analytics' : (t.includes('fin') ? 'Finance' : (t.includes('market') ? 'Marketing' : (t.includes('hr') || t.includes('human') ? 'Human Resources' : 'International Business'))) };
  }
  if (/\b(account|chartered|ca|acca|cma|audit|taxation|commerce)\b/.test(t)) {
    return pick('Commerce and Management', 'Bachelor of Commerce (B.Com)', 'Master of Commerce (M.Com)', t.includes('tax') ? 'Taxation' : 'Accounting');
  }
  if (/\b(finance|fintech|banking|investment|actuarial)\b/.test(t)) {
    return pick('Commerce and Management', 'Bachelor of Business Administration (BBA)', 'Master of Science (M.Sc)', t.includes('bank') && isUg ? 'Banking' : 'Finance');
  }
  if (/\b(marketing|digital marketing|brand|hr|human resource|supply chain|operations|logistics|business analytics|management)\b/.test(t)) {
    const spec = t.includes('market') ? 'Marketing' : (t.includes('hr') || t.includes('human') ? 'Human Resources' : (t.includes('analyt') ? 'Business Analytics' : (t.includes('oper') || t.includes('supply') || t.includes('logist') ? 'Operations' : 'International Business')));
    return pick('Commerce and Management', 'Bachelor of Business Administration (BBA)', 'Master of Business Administration (MBA)', spec);
  }
  if (/\b(data science|data analyst|data analytics|machine learning|big data)\b/.test(t)) {
    return pick('Science and Technology', 'Bachelor of Science (B.Sc)', 'Master of Data Science (MDS)', isUg ? 'Data Analytics' : 'Data Science');
  }
  if (/\b(ai|artificial intelligence|deep learning)\b/.test(t)) {
    return pick('Science and Technology', 'Bachelor of Technology (B.Tech)', 'Master of Artificial Intelligence (MAI)', 'Artificial Intelligence');
  }
  if (/\b(cyber|cybersecurity|ethical hacking|infosec)\b/.test(t)) {
    return pick('Science and Technology', 'Bachelor of Technology (B.Tech)', 'Master of Science (M.Sc)', 'Cybersecurity');
  }
  if (/\b(mca)\b/.test(t)) {
    return { field: 'Science and Technology', degree: 'Master of Computer Applications (MCA)', spec: 'Computer Science' };
  }
  if (/\b(bca)\b/.test(t)) {
    return { field: 'Science and Technology', degree: 'Bachelor of Computer Applications (BCA)', spec: 'Computer Science' };
  }
  if (/\b(computer science|computer engineering|computer|software|coding|developer|sde|cloud|full stack|it|information technology|cs|btech|b\.tech)\b/.test(t)) {
    const spec = (t.includes('software') || t.includes('sde') || t.includes('developer')) ? (isUg ? 'Software Development' : 'Software Engineering') : (t.includes('information technology') ? 'Information Technology' : 'Computer Science');
    return pick('Science and Technology', 'Bachelor of Technology (B.Tech)', 'Master of Science (M.Sc)', spec);
  }
  if (/\b(mech|mechanical|automotive|automobile|robotics|mechatronics)\b/.test(t)) {
    return pick('Science and Technology', 'Bachelor of Engineering (B.E)', 'Master of Technology (M.Tech) / Master of Engineering (M.E)', t.includes('robot') && !isUg ? 'Robotics' : 'Mechanical');
  }
  if (/\b(aero|aerospace|aeronautical|aviation)\b/.test(t)) {
    return pick('Science and Technology', 'Bachelor of Technology (B.Tech)', 'Master of Technology (M.Tech) / Master of Engineering (M.E)', 'Aerospace');
  }
  if (/\b(ece|eee|electrical|electronics|vlsi|embedded)\b/.test(t)) {
    return pick('Science and Technology', 'Bachelor of Engineering (B.E)', 'Master of Technology (M.Tech) / Master of Engineering (M.E)', isUg ? 'Electronics / Electrical' : 'Electrical');
  }
  if (/\b(civil|construction|structural|architecture)\b/.test(t)) {
    return pick('Science and Technology', 'Bachelor of Engineering (B.E)', 'Master of Technology (M.Tech) / Master of Engineering (M.E)', isUg ? 'Civil / Construction' : 'Civil');
  }
  if (/\b(biotech|biotechnology|biology|microbiology|genetics|bio)\b/.test(t)) {
    return pick('Science and Technology', 'Bachelor of Science (B.Sc)', 'Master of Science (M.Sc)', t.includes('micro') && isUg ? 'Microbiology' : 'Biotechnology');
  }
  if (/\b(mbbs|medicine|doctor|medical|public health|mph)\b/.test(t)) {
    return pick('Medicine and Allied Health Sciences', 'Bachelor of Surgery (MBBS)', 'Master of Public Health (MPH)', isUg ? 'Primary degree for medical practitioners.' : 'Epidemiology');
  }
  if (/\b(nursing|b\.sc nursing|msc nursing)\b/.test(t)) {
    return pick('Medicine and Allied Health Sciences', 'Bachelor of Science in Nursing (B.Sc Nursing)', 'Master of Science in Nursing (M.Sc Nursing)', isUg ? 'Nursing-focused program' : 'Nursing');
  }
  if (/\b(pharma|pharmacy|pharmacist)\b/.test(t)) {
    return pick('Medicine and Allied Health Sciences', 'Bachelor of Pharmacy (B.Pharm)', 'Master of Pharmacy (M.Pharm)', isUg ? 'Pharmacy-focused program' : 'Pharmacology');
  }
  if (/\b(physio|physiotherapy|bpt|mpt)\b/.test(t)) {
    return pick('Medicine and Allied Health Sciences', 'Bachelor of Physiotherapy (BPT)', 'Master of Physiotherapy (MPT)', isUg ? 'Physiotherapy-focused program' : 'Sports Physiotherapy');
  }
  if (/\b(law|llb|llm|legal|advocate|corporate law)\b/.test(t)) {
    return pick('Law', 'Bachelor of Law (LLB)', 'Master of Laws (LLM)', t.includes('intl') || t.includes('international') ? 'International Law' : 'Corporate Law');
  }
  if (/\b(hospitality|hotel|culinary|tourism)\b/.test(t)) {
    return pick(isUg ? 'Hospitality Tourism and Events' : 'Hospitality Tourism and Media', 'Bachelor of Hotel Management (BHM)', 'Master of Hotel Management (MHM)', t.includes('tour') ? (isUg ? 'Tourism Studies' : 'Tourism Management') : 'Hotel Management');
  }
  if (/\b(journalism|media|mass communication|bjmc|mjmc)\b/.test(t)) {
    return pick(isUg ? 'Performing Arts and Media' : 'Hospitality Tourism and Media', 'Bachelor of Journalism and Mass Communication (BJMC)', 'Master of Journalism and Mass Communication (MJMC)', 'Journalism and Mass Communication');
  }
  if (/\b(ux|ui|graphic|fashion|interior|design|bdes|mdes|animation)\b/.test(t)) {
    const spec = t.includes('fashion') ? 'Fashion Design' : (t.includes('interior') ? 'Interior Design' : (t.includes('comm') ? 'Communication Design' : 'Graphic Design'));
    return pick('Arts Humanities and Social Sciences', 'Bachelor of Design (B.Des)', 'Master of Design (M.Des)', spec);
  }
  if (/\b(psychology|psychologist|counselling)\b/.test(t)) {
    return pick('Arts Humanities and Social Sciences', 'Bachelor of Arts (BA)', 'Master of Arts (MA)', 'Psychology');
  }
  if (/\b(physics|chemistry|mathematics|maths|environmental)\b/.test(t)) {
    const spec = t.includes('phys') ? 'Physics' : (t.includes('chem') ? 'Chemistry' : (t.includes('env') ? 'Environmental Science' : 'Mathematics'));
    return pick('Science and Technology', 'Bachelor of Science (B.Sc)', 'Master of Science (M.Sc)', spec);
  }
  if (/\b(agriculture|agri|veterinary)\b/.test(t)) {
    return pick('Agriculture and Veterinary Science', 'Bachelor of Agriculture (B.Sc Agriculture)', 'Msc Agriculture', t.includes('vet') ? 'Veterinary Science' : 'Agriculture');
  }
  if (/\b(education|teaching|bed|med|b\.ed|m\.ed)\b/.test(t)) {
    return pick('Education', 'Bachelor of Education (B.Ed)', 'Master of Education (M.Ed)', 'Education');
  }
  if (/\b(diploma|foundation)\b/.test(t)) {
    return { field: 'Interdisciplinary and Emerging Fields', degree: 'Diploma', spec: '' };
  }
  return null;
}
window.inferTargetTaxonomyFromCareer = inferTargetTaxonomyFromCareer;

function applyAutoTargetTaxonomyFromText(rawText, uiLevel) {
  if (window._targetTaxManuallyEdited) return;
  const inferred = inferTargetTaxonomyFromCareer(rawText, uiLevel);
  if (!inferred) return;
  const fSel = document.getElementById('inp_target_field');
  const dSel = document.getElementById('inp_target_degree');
  const sSel = document.getElementById('inp_target_spec');

  if (fSel && inferred.field) {
    matchSelectOptionBest('inp_target_field', inferred.field);
  }
  if (dSel && inferred.degree) {
    const opt = Array.from(dSel.options).find(o => o.value === inferred.degree);
    if (opt && !opt.disabled) {
      dSel.value = inferred.degree;
      setSelectSelectedStyle(dSel);
    } else {
      matchSelectOptionBest('inp_target_degree', inferred.degree);
    }
  }
  if (sSel && inferred.spec) {
    matchSelectOptionBest('inp_target_spec', inferred.spec);
  }
}

const TWO_CHAR_COURSE_TOKENS = new Set(['ai', 'cs', 'it', 'ml', 'ba', 'ma', 'ms', 'hr', 'ca', 'ui', 'ux', 'be']);

function isSpecificCourseQuery(q) {
  const clean = (q || '').trim().toLowerCase();
  return clean.length >= 3 || TWO_CHAR_COURSE_TOKENS.has(clean);
}

function scoreCourseRelevance(courseName, queries) {
  const cname = (courseName || '').toLowerCase();
  if (!cname) return 0;
  let score = 0;
  const stopWords = new Set(['of', 'in', 'and', 'for', 'the', 'with', 'to', 'on', '&']);
  queries.forEach(q => {
    const clean = (q || '').trim().toLowerCase();
    if (!clean) return;
    if (cname === clean) score += 100;
    else if (cname.startsWith(clean)) score += 40;
    const escaped = clean.replace(/[.*+?^${}()|[\]\\]/g, '\\$&');
    try {
      if (new RegExp(`\\b${escaped}\\b`, 'i').test(cname)) score += 30;
    } catch (_) { }
    clean.split(/[\s/&(),.-]+/).forEach(tok => {
      if (!tok || stopWords.has(tok) || tok.length < 2) return;
      const escTok = tok.replace(/[.*+?^${}()|[\]\\]/g, '\\$&');
      try {
        if (new RegExp(`\\b${escTok}\\b`, 'i').test(cname)) score += 12;
        else if (tok.length >= 4 && cname.includes(tok)) score += 4;
      } catch (_) { }
    });
  });
  return score;
}

function onTargetTaxonomyChange() {
  ['inp_target_field', 'inp_target_degree', 'inp_target_spec'].forEach(id => {
    setSelectSelectedStyle(document.getElementById(id));
  });
  const fieldVal = document.getElementById('inp_target_field')?.value || '';
  const degVal = document.getElementById('inp_target_degree')?.value || '';
  const specVal = document.getElementById('inp_target_spec')?.value || '';
  const uiLevel = document.getElementById('inp_target_level')?.value || '';

  const degShort = degVal.replace(/\s*\([^)]*\)/g, '').trim();
  const isGenericSpec = !specVal || specVal === 'NA' || specVal === 'Other' || specVal === 'Others';
  let searchQuery = !isGenericSpec ? specVal : (degShort || fieldVal);
  if (degVal.includes('M.Com')) searchQuery = !isGenericSpec ? `Master of Commerce ${specVal}` : 'Master of Commerce';
  else if (degVal.includes('MBA')) searchQuery = !isGenericSpec ? `MBA ${specVal}` : 'MBA';
  else if (degVal.includes('BBA')) searchQuery = !isGenericSpec ? `BBA ${specVal}` : 'Bachelor of Business Administration';
  else if (degVal.includes('LLM') || degVal.includes('LLB')) searchQuery = !isGenericSpec ? `${degShort} ${specVal}` : degShort;

  if (isSpecificCourseQuery(searchQuery)) {
    fetchCatalogSuggestionsForQuery(searchQuery, searchQuery, uiLevel, degVal);
  }
  const courseInp = document.getElementById('inp_course');
  if (courseInp && !window._courseManuallyEdited && (degVal || specVal)) {
    const autoTitle = degVal && !isGenericSpec ? `${degVal} - ${specVal}` : (degVal || specVal);
    if (autoTitle) {
      courseInp.value = autoTitle;
      courseInp.dataset.autoFilled = '1';
      const hint = document.getElementById('course-suggest-hint');
      if (hint) {
        hint.innerText = 'Auto-filled (click box to change)';
        hint.className = 'text-[11px] font-semibold text-[#246b5c] whitespace-nowrap truncate';
      }
    }
  }
}
window.onTargetTaxonomyChange = onTargetTaxonomyChange;

const FUNDING_DETAIL_OPTIONS = {
  'Fully Funded': {
    label: "Parent's Source of Income *",
    options: [
      'Salaried (Private / MNC)',
      'Salaried (Govt / PSU)',
      'Business / Self-Employed',
      'Agriculture / Rental Income',
      'Fixed Deposits / Investments',
      'Pension / Retirement Funds',
      'NRI / Overseas Sponsor'
    ]
  },
  'Education Loan': {
    label: "Co-applicant's Source of Income *",
    options: [
      'Salaried (Private / MNC)',
      'Salaried (Govt / PSU)',
      'Business / Self-Employed',
      'Pension / Rental Income'
    ]
  },
  'Loan + Savings': {
    label: "Parent's Source of Income *",
    options: [
      'Salaried (Private / MNC)',
      'Salaried (Govt / PSU)',
      'Business / Self-Employed',
      'Agriculture / Rental Income',
      'Fixed Deposits / Investments',
      'NRI / Overseas Sponsor'
    ]
  },
  'Looking for full scholarship': {
    label: 'Scholarship Target (Optional)',
    optional: true,
    options: [
      'Merit-Based University Scholarship',
      'Need-Based / Financial Aid (CSS Profile)',
      'Research / Teaching Assistantship (RA / TA)',
      'Sports / Arts / Leadership Scholarship',
      'Backup Loan / Self-Funding if Partial'
    ]
  },
  'Govt / Private Scholarship': {
    label: 'Scholarship Scheme / Sponsor (Optional)',
    optional: true,
    options: [
      'National Overseas Scholarship (Central Govt)',
      'State Govt Overseas Grant',
      'Chevening / Commonwealth / DAAD / Fulbright / Erasmus+',
      'Inlaks / JN Tata / KC Mahindra / Aga Khan',
      'Corporate / Employer Sponsorship'
    ]
  },
  'To Be Discussed': {
    label: "Parent's Source of Income (Optional)",
    optional: true,
    options: [
      'Salaried (Private / MNC)',
      'Salaried (Govt / PSU)',
      'Business / Self-Employed',
      'Savings / Investments',
      'Not Decided Yet'
    ]
  }
};

function onSourceOfFundChange(val) {
  setSelectSelectedStyle(document.getElementById('inp_source_of_fund'));
  document.querySelectorAll('.fund-quick-chip').forEach(btn => {
    const match = btn.getAttribute('data-fund') === val;
    btn.classList.toggle('active', match);
    btn.classList.toggle('border-[#FC7133]', match);
    btn.classList.toggle('bg-[#FFF5EE]', match);
  });
  const needsLoan = val === 'Education Loan' || val === 'Loan + Savings';
  const loanHidden = document.getElementById('inp_loan_req');
  if (loanHidden) loanHidden.value = needsLoan ? 'YES' : 'NO';

  const colWrap = document.getElementById('collateral-wrap');
  const colSel = document.getElementById('inp_collateral');
  if (colWrap) colWrap.classList.toggle('hidden', !needsLoan);
  if (colSel) {
    colSel.required = needsLoan;
    if (!needsLoan) colSel.value = 'NO';
    else if (!colSel.value) setSelectSelectedStyle(colSel);
  }
  onCollateralChange(needsLoan ? (colSel?.value || '') : 'NO');

  const detailWrap = document.getElementById('funding-detail-wrap');
  const detailLbl = document.getElementById('lbl-funding-detail');
  const detailSel = document.getElementById('inp_funding_detail');
  const cfg = FUNDING_DETAIL_OPTIONS[val];
  if (detailWrap && detailSel) {
    if (!cfg) {
      detailWrap.classList.add('hidden');
      detailSel.required = false;
    } else {
      detailWrap.classList.remove('hidden');
      if (detailLbl) detailLbl.innerText = cfg.label;
      detailSel.required = (val !== 'To Be Discussed' && !cfg.optional);
      const prev = detailSel.value;
      detailSel.innerHTML = `<option value="" selected disabled>Choose...</option>` +
        cfg.options.map(o => `<option value="${escapeHtml(o)}" class="text-stone-900 font-bold">${escapeHtml(o)}</option>`).join('');
      if (prev && cfg.options.includes(prev)) detailSel.value = prev;
      setSelectSelectedStyle(detailSel);
    }
  }
}
window.onSourceOfFundChange = onSourceOfFundChange;

function onSalariedToggle(checked) {
  const salInp = document.getElementById('inp_monthly_salary_inr');
  if (salInp) {
    salInp.classList.toggle('hidden', !checked);
    if (!checked) salInp.value = '';
  }
}
window.onSalariedToggle = onSalariedToggle;

function onCoApplicantChange(val) {
  const status = val || 'PARENTS_AVAILABLE';
  const salBox = document.getElementById('independent-salary-box');
  const guide = document.getElementById('co-applicant-guidance-panel');
  if (salBox) salBox.classList.toggle('hidden', status !== 'NONE_ORPHAN_OR_INDEPENDENT');
  if (guide) {
    if (status === 'LEGAL_GUARDIAN_OR_SIBLING') {
      guide.innerHTML = '<strong>Guardian / Sibling Co-Applicant:</strong> Lenders like SBI and Avanse accept an earning legal guardian, sibling, or spouse as co-applicant instead of parents.';
      guide.classList.remove('hidden');
    } else if (status === 'NONE_ORPHAN_OR_INDEPENDENT') {
      const ageText = (document.getElementById('inp_age_display')?.value || '').trim();
      const ageMatch = ageText.match(/(\d+)/);
      const ageNum = ageMatch ? parseInt(ageMatch[1], 10) : 21;
      const passportMsg = ageNum < 18
        ? '<strong>Passport (Minor &lt;18):</strong> Requires Court Guardianship Order + Annexure D.'
        : '<strong>Passport (18+ Adult):</strong> Apply independently using 10th certificate / Aadhaar (or Orphanage Head letterhead DOB declaration if birth certificate unavailable).';
      guide.innerHTML = `${passportMsg}<br><strong>Funding &amp; Visa Track:</strong> Routes to self-collateral, Prodigy Finance / MPOWER (no co-signer), self-income loan (if salaried ≥₹40k/mo), or low-tuition public universities (e.g. Germany €11,904 Sperrkonto).`;
      guide.classList.remove('hidden');
    } else {
      guide.classList.add('hidden');
      guide.innerHTML = '';
    }
  }
}
window.onCoApplicantChange = onCoApplicantChange;

function onCollateralChange(val) {
  const noteEl = document.getElementById('collateral-fd-note');
  if (noteEl) {
    noteEl.classList.toggle('hidden', val !== 'FD');
  }
}
window.onCollateralChange = onCollateralChange;

function hasCareerObjective() {
  const lv = (document.getElementById('inp_target_level')?.value || '').trim();
  const deg = (document.getElementById('inp_target_degree')?.value || '').trim();
  const spec = (document.getElementById('inp_target_spec')?.value || '').trim();
  const career = (document.getElementById('inp_career')?.value || '').trim();
  return !!(lv || deg || spec || career.length >= 2);
}
window.hasCareerObjective = hasCareerObjective;

function syncCareerGateForCourse() {
  const unlocked = hasCareerObjective();
  const courseInp = document.getElementById('inp_course');
  const toggleBtn = document.getElementById('btn-course-dropdown-toggle');
  const hint = document.getElementById('course-suggest-hint');
  if (toggleBtn) toggleBtn.classList.toggle('hidden', !unlocked);
  if (courseInp && !courseInp.value) {
    courseInp.placeholder = 'Type or select from matching university courses...';
  }
  if (!unlocked && hint) {
    hint.innerText = 'Type your goal above or pick from list';
    hint.className = 'text-[11px] font-medium text-stone-400 whitespace-nowrap truncate';
  }
  return unlocked;
}
window.syncCareerGateForCourse = syncCareerGateForCourse;

function onQualificationChange(qualKey) {
  syncFormFieldsForQualification(qualKey, '');
}
window.onQualificationChange = onQualificationChange;

function resolveCareerCatalogQuery(rawText, targetLevel) {
  const text = (rawText || '').trim().toLowerCase();
  const backendLevel = normalizeTargetLevelBackend(targetLevel, document.getElementById('inp_target_degree')?.value || '');
  const isUg = backendLevel === 'UNDERGRADUATE';
  const isFnd = backendLevel === 'FOUNDATION';
  const isMba = backendLevel === 'MBA';
  const isPhd = backendLevel === 'DOCTORATE';

  if (/\b(bcom|b\.com|mcom|m\.com|commerce|accounting|chartered|taxation|audit)\b/.test(text)) {
    return { domainLabel: 'Commerce & Accounting', catalogKeyword: isPhd ? 'Accounting' : (isUg ? 'Bachelor of Commerce' : (text.includes('mcom') || text.includes('m.com') ? 'Master of Commerce' : 'Accounting')) };
  }
  if (/\b(econ|economics|econometrics|actuarial)\b/.test(text)) {
    return { domainLabel: 'Economics & Actuarial Science', catalogKeyword: 'Economics' };
  }
  if (/\b(executive\s*mba|emba)\b/.test(text)) {
    return { domainLabel: 'Executive MBA', catalogKeyword: 'Executive MBA' };
  }
  if (/\b(agricult|agronomy|horticulture|forestry|food science|environmental|sustainability|hospitality|hotel|culinary|aviation|tourism|sports science|defense)\b/.test(text) && !/\bmba\b/.test(text)) {
    const kw = text.includes('hospitality') || text.includes('hotel') ? 'Hospitality'
      : (text.includes('culinary') ? 'Culinary'
        : (text.includes('tourism') ? 'Tourism'
          : (text.includes('aviation') ? 'Aviation'
            : (text.includes('food') ? 'Food'
              : (text.includes('sport') ? 'Sport'
                : (text.includes('sustain') ? 'Sustainability'
                  : (text.includes('agricult') || text.includes('agronomy') ? 'Agriculture'
                    : (text.includes('horticult') ? 'Horticulture'
                      : (text.includes('forest') ? 'Forestry' : 'Environmental')))))))));
    return {
      domainLabel: 'Agriculture, Environment & Services',
      catalogKeyword: kw
    };
  }
  if (/\b(mbbs|bds|bpt|medical|medicine|public health|mph|mha|nursing|pharma|pharmacy|biotech|biotechnology|biology|healthcare)\b/.test(text) && !/\bmba\b/.test(text)) {
    const kw = text.includes('biotech') ? 'Biotechnology'
      : (text.includes('biology') ? 'Biology'
        : (text.includes('nurs') ? 'Nursing'
          : (text.includes('pharm') ? 'Pharmacy'
            : (text.includes('dent') || text.includes('bds') ? 'Dental'
              : (text.includes('physio') || text.includes('bpt') ? 'Physiotherapy'
                : (text.includes('healthcare') ? 'Healthcare'
                  : (text.includes('medicin') || text.includes('mbbs') ? 'Medicine' : (isUg ? 'Biomedical' : 'Public Health'))))))));
    return { domainLabel: 'Medical, Health & Biotech', catalogKeyword: kw };
  }
  if (/\b(design|ux|ui|fashion|animation|media|journalism|film|theatre|music|fine arts)\b/.test(text) && !/\bmba\b/.test(text) && !/\bvlsi\b/.test(text)) {
    const kw = text.includes('fashion') ? 'Fashion'
      : (text.includes('animat') ? 'Animation'
        : (text.includes('journal') ? 'Journalism'
          : (text.includes('film') ? 'Film'
            : (text.includes('music') ? 'Music'
              : (text.includes('media') ? 'Media'
                : (text.includes('theatre') ? 'Theatre'
                  : (text.includes('fine art') ? 'Fine Art' : 'Design')))))));
    return { domainLabel: 'Creative Arts, Design & Media', catalogKeyword: kw };
  }
  if (/\b(bba|bbm|bms|business|management|finance|marketing|entrepreneur|mba|mim|hr|human resource|supply chain|logistics|operations|product)\b/.test(text)) {
    let kw = isPhd ? (text.includes('fin') ? 'Finance' : 'Management') : (isUg ? 'Business' : (isFnd ? 'Foundation Business' : 'Business'));
    if (text.includes('mba')) {
      if (text.includes('finance') || text.includes('fintech') || text.includes('bank')) kw = 'MBA Finance';
      else if (text.includes('analytic')) kw = 'MBA Analytics';
      else if (text.includes('marketing')) kw = 'MBA Marketing';
      else if (text.includes('supply chain') || text.includes('logistics')) kw = 'MBA Supply Chain';
      else if (text.includes('operation') || text.includes('project')) kw = 'MBA Operations';
      else if (text.includes('product') || text.includes('tech')) kw = 'MBA Technology';
      else if (text.includes('entrepreneur') || text.includes('innovation')) kw = 'MBA Entrepreneurship';
      else kw = 'MBA';
    }
    else if (text.includes('mim') || text.includes('master in management')) kw = 'Management';
    else if (text.includes('supply chain') || text.includes('logistics')) kw = 'Supply Chain';
    else if (text.includes('human resource') || /\bhr\b/.test(text)) kw = 'Human Resource';
    else if (text.includes('marketing')) kw = 'Marketing';
    else if (text.includes('finance') || text.includes('financial') || text.includes('fintech')) kw = text.includes('fintech') ? 'FinTech' : 'Finance';
    else if (text.includes('entrepreneur')) kw = 'Entrepreneurship';
    else if (text.includes('bba')) kw = 'bba';
    return {
      domainLabel: isPhd ? 'PhD Business & Finance' : (isUg ? 'Business & BBA' : (isMba ? 'MBA & Management' : 'Business & Management')),
      catalogKeyword: kw
    };
  }
  if (/\b(cs|computer|software|coding|ai|artificial|ml|machine learning|data science|data|cyber|cybersecurity|cloud|it|bca|mca)\b/.test(text)) {
    const kw = (text.includes('data science') || text.includes('data analytics')) ? 'Data Science'
      : ((text.includes('artificial intelligence') || /\b(ai|ml|machine learning)\b/.test(text)) ? 'Artificial Intelligence'
        : (text.includes('cyber') ? 'Cybersecurity'
          : (text.includes('cloud') ? 'Cloud Computing'
            : (text.includes('software') ? 'Software' : 'Computer Science'))));
    return {
      domainLabel: isPhd ? 'PhD Computer Science & AI' : 'Computer Science, AI & Data',
      catalogKeyword: kw
    };
  }
  if (/\b(mech|mechanical|automotive|automobile|aero|aerospace|robotics|mechatronics)\b/.test(text)) {
    const kw = text.includes('auto') ? 'Automotive'
      : (text.includes('aero') ? 'Aerospace'
        : (text.includes('robot') ? 'Robotics'
          : (text.includes('mechatron') ? 'Mechatronics' : 'Mechanical Engineering')));
    return {
      domainLabel: 'Mechanical, Auto & Aerospace',
      catalogKeyword: kw
    };
  }
  if (/\b(ece|eee|electrical|electronic|electronics|vlsi|embedded|iot|telecom)\b/.test(text)) {
    const kw = text.includes('vlsi') ? 'VLSI'
      : (text.includes('embedded') ? 'Embedded'
        : (text.includes('telecom') ? 'Telecommunication' : 'Electrical'));
    return { domainLabel: 'Electrical & Electronics', catalogKeyword: kw };
  }
  if (/\b(civil|structural|construction|urban|architect|architecture|b\.arch|barch)\b/.test(text)) {
    const kw = text.includes('arch') ? 'Architecture'
      : (text.includes('construct') ? 'Construction'
        : (text.includes('structur') ? 'Structural' : 'Civil'));
    return { domainLabel: 'Architecture & Civil', catalogKeyword: kw };
  }
  if (/\b(btech|b\.tech|be|b\.e\.|engineering)\b/.test(text)) {
    return { domainLabel: 'Engineering & Technology', catalogKeyword: isUg ? 'btech' : 'Engineering' };
  }
  if (/\b(law|llb|llm|legal|corporate law)\b/.test(text)) {
    return { domainLabel: 'Law & Legal Studies', catalogKeyword: (isUg || isPhd) ? 'Law' : 'LLM' };
  }
  if (/\b(mbbs|bds|bpt|medical|medicine|public health|mph|mha|nursing|pharma|pharmacy|biotech|biotechnology|biology)\b/.test(text)) {
    const kw = text.includes('biotech') ? 'Biotechnology'
      : (text.includes('biology') ? 'Biology'
        : (text.includes('nurs') ? 'Nursing'
          : (text.includes('pharm') ? 'Pharmacy'
            : (text.includes('dent') || text.includes('bds') ? 'Dental'
              : (text.includes('physio') || text.includes('bpt') ? 'Physiotherapy'
                : (text.includes('medicin') || text.includes('mbbs') ? 'Medicine' : (isUg ? 'Biomedical' : 'Public Health')))))));
    return { domainLabel: 'Medical, Health & Biotech', catalogKeyword: kw };
  }
  if (/\b(design|ux|ui|fashion|animation|media|journalism|film|theatre|music|fine arts)\b/.test(text)) {
    const kw = text.includes('fashion') ? 'Fashion'
      : (text.includes('animat') ? 'Animation'
        : (text.includes('journal') ? 'Journalism'
          : (text.includes('film') ? 'Film'
            : (text.includes('music') ? 'Music'
              : (text.includes('media') ? 'Media'
                : (text.includes('theatre') ? 'Theatre'
                  : (text.includes('fine art') ? 'Fine Art' : 'Design')))))));
    return { domainLabel: 'Creative Arts, Design & Media', catalogKeyword: kw };
  }
  if (/\b(psycholog|sociology|anthropology|criminology|political|international relations|public policy|economics)\b/.test(text)) {
    const kw = text.includes('econ') ? 'Economics'
      : (text.includes('sociolog') ? 'Sociology'
        : (text.includes('anthropolog') ? 'Anthropology'
          : (text.includes('criminolog') ? 'Criminology'
            : (text.includes('political') ? 'Political'
              : (text.includes('international relations') ? 'International Relations'
                : (text.includes('public policy') ? 'Public Policy' : 'Psychology'))))));
    return { domainLabel: 'Social Sciences & Economics', catalogKeyword: kw };
  }
  if (/\b(history|philosophy|literature|linguistics|humanities|theology|classics|archaeology|languages)\b/.test(text)) {
    const kw = text.includes('lit') ? 'Literature'
      : (text.includes('philosoph') ? 'Philosophy'
        : (text.includes('linguist') ? 'Linguistics'
          : (text.includes('theolog') ? 'Theology'
            : (text.includes('archaeolog') ? 'Archaeology'
              : (text.includes('classics') ? 'Classics' : 'History')))));
    return { domainLabel: 'Arts, Humanities & Languages', catalogKeyword: kw };
  }
  if (/\b(education|teaching|tesol|tefl|edtech|pedagogy|curriculum)\b/.test(text)) {
    const kw = text.includes('tesol') ? 'TESOL'
      : (text.includes('tefl') ? 'TEFL' : 'Education');
    return { domainLabel: 'Education & Teaching', catalogKeyword: kw };
  }
  if (/\b(agricult|agronomy|horticulture|forestry|food science|environmental|sustainability|hospitality|hotel|culinary|aviation|tourism|sports science|defense)\b/.test(text)) {
    const kw = text.includes('hospitality') || text.includes('hotel') ? 'Hospitality'
      : (text.includes('culinary') ? 'Culinary'
        : (text.includes('tourism') ? 'Tourism'
          : (text.includes('aviation') ? 'Aviation'
            : (text.includes('food') ? 'Food'
              : (text.includes('sport') ? 'Sport'
                : (text.includes('sustain') ? 'Sustainability'
                  : (text.includes('agricult') || text.includes('agronomy') ? 'Agriculture'
                    : (text.includes('horticult') ? 'Horticulture'
                      : (text.includes('forest') ? 'Forestry' : 'Environmental')))))))));
    return {
      domainLabel: 'Agriculture, Environment & Services',
      catalogKeyword: kw
    };
  }
  if (/\b(math|mathematics|statistics|actuarial|quantitative|cryptography)\b/.test(text)) {
    const kw = text.includes('stat') ? 'Statistics'
      : (text.includes('actuarial') ? 'Actuarial'
        : (text.includes('cryptograph') ? 'Cryptography' : 'Mathematics'));
    return { domainLabel: 'Mathematics & Statistics', catalogKeyword: kw };
  }
  if (/\b(physics|chemistry|biology|biochem|neuroscience|geology|astronomy|forensic|natural science|physical science)\b/.test(text)) {
    const kw = text.includes('biochem') ? 'Biochemistry'
      : (text.includes('bio') ? 'Biology'
        : (text.includes('chem') ? 'Chemistry'
          : (text.includes('neuro') ? 'Neuroscience'
            : (text.includes('geolog') ? 'Geology'
              : (text.includes('astronom') ? 'Astronomy'
                : (text.includes('forensic') ? 'Forensic' : 'Physics'))))));
    return { domainLabel: 'Natural & Physical Sciences', catalogKeyword: kw };
  }
  return { domainLabel: rawText.trim(), catalogKeyword: rawText.trim() };
}
window.resolveCareerCatalogQuery = resolveCareerCatalogQuery;

function renderVerifiedCourseChips(rows) {
  const container = document.getElementById('course-suggestion-chips');
  const wrapper = document.getElementById('course-suggestions-wrapper');
  if (!container || !wrapper) return;

  const uniqueNames = [...new Set((rows || []).map(r => (r.course_name || '').trim()).filter(Boolean))].slice(0, 5);
  if (uniqueNames.length === 0) {
    container.innerHTML = '';
    wrapper.classList.add('hidden');
    return;
  }
  container.innerHTML = uniqueNames.map(c =>
    `<button type="button" onclick="setCourseSuggestion('${c.replace(/'/g, "\\'")}')" class="px-2.5 py-1 rounded-lg text-[11px] font-semibold bg-white border border-[#E5DCD4] hover:border-[#FC7133] hover:text-[#FC7133] text-stone-700 transition cursor-pointer shadow-2xs">${escapeHtml(c)}</button>`
  ).join('');
  wrapper.classList.remove('hidden');
}

function fetchCatalogSuggestionsForQuery(searchTerm, rawLabel, uiLevel, degVal = '', domainCodes = '') {
  const effDomain = String(domainCodes || '').trim();
  if (!effDomain && !isSpecificCourseQuery(searchTerm) && !isSpecificCourseQuery(rawLabel)) {
    return;
  }
  window._courseFetchSeq = (window._courseFetchSeq || 0) + 1;
  const reqSeq = window._courseFetchSeq;

  const hint = document.getElementById('course-suggest-hint');
  if (hint) {
    hint.innerText = `Searching courses: ${rawLabel}...`;
    hint.className = 'text-[11px] font-semibold text-[#246b5c] whitespace-nowrap truncate';
  }
  clearTimeout(window._goalSyncTimer);
  window._goalSyncTimer = setTimeout(async () => {
    if (reqSeq !== window._courseFetchSeq) return;
    const backendLevel = normalizeTargetLevelBackend(uiLevel, degVal);
    const dlParam = backendLevel === 'MBA' ? 'POSTGRADUATE' : backendLevel;
    const degShort = (degVal || '').replace(/\s*\([^)]*\)/g, '').trim();
    const goalText = (document.getElementById('inp_career')?.value || '').trim();
    const domQuery = effDomain ? `&domain=${encodeURIComponent(effDomain)}` : '';
    try {
      const primaryUrl = effDomain
        ? `/api/v1/universities/courses?degree_level=${encodeURIComponent(dlParam)}${domQuery}&unique_names=true&limit=1500`
        : `/api/v1/universities/courses?degree_level=${encodeURIComponent(dlParam)}&search=${encodeURIComponent(searchTerm)}&unique_names=true&limit=1500`;
      let res = await fetch(primaryUrl, { headers: getAuthHeaders() });
      if (reqSeq !== window._courseFetchSeq) return;
      let usedQuery = effDomain ? '' : searchTerm;
      let totalCount = parseInt(res.headers.get('X-Total-Count') || '0', 10) || 0;
      let uniqueCount = parseInt(res.headers.get('X-Unique-Count') || '0', 10) || 0;
      let matchedRows = res.ok ? await res.json() : [];
      if ((!matchedRows || matchedRows.length === 0) && !effDomain && rawLabel && rawLabel !== searchTerm) {
        res = await fetch(`/api/v1/universities/courses?degree_level=${encodeURIComponent(dlParam)}&search=${encodeURIComponent(rawLabel)}&unique_names=true&limit=500`, { headers: getAuthHeaders() });
        if (reqSeq !== window._courseFetchSeq) return;
        usedQuery = rawLabel;
        totalCount = parseInt(res.headers.get('X-Total-Count') || '0', 10) || 0;
        uniqueCount = parseInt(res.headers.get('X-Unique-Count') || '0', 10) || 0;
        matchedRows = res.ok ? await res.json() : [];
      }
      if ((!matchedRows || matchedRows.length === 0) && !effDomain && degShort) {
        res = await fetch(`/api/v1/universities/courses?degree_level=${encodeURIComponent(dlParam)}&search=${encodeURIComponent(degShort)}&unique_names=true&limit=500`, { headers: getAuthHeaders() });
        if (reqSeq !== window._courseFetchSeq) return;
        usedQuery = degShort;
        totalCount = parseInt(res.headers.get('X-Total-Count') || '0', 10) || 0;
        uniqueCount = parseInt(res.headers.get('X-Unique-Count') || '0', 10) || 0;
        matchedRows = res.ok ? await res.json() : [];
      }
      const queriesForScore = [goalText, searchTerm, degShort, rawLabel].filter(Boolean);
      const rankedMatched = (matchedRows || []).slice().sort((a, b) => {
        return scoreCourseRelevance(b.course_name, queriesForScore) - scoreCourseRelevance(a.course_name, queriesForScore);
      });

      window._careerCatalogCourses = rankedMatched;
      window.allCatalogCourses = rankedMatched;
      window._catalogLoadedLevel = dlParam;
      window._courseCatalogMeta = {
        search: usedQuery,
        domain: effDomain,
        dlParam,
        totalCount: totalCount || rankedMatched.length,
        uniqueCount: uniqueCount || rankedMatched.length,
        loadedLimit: 1500,
      };
      window._courseDropdownVisibleCap = 120;
      if (hint) {
        const displayCnt = (uniqueCount || rankedMatched.length).toLocaleString();
        hint.innerText = rankedMatched.length > 0
          ? `${displayCnt} matching courses (${rawLabel})`
          : `Type any course name`;
        hint.className = 'text-[11px] font-semibold text-[#246b5c] whitespace-nowrap truncate';
      }
      renderVerifiedCourseChips(rankedMatched);
      const courseInp = document.getElementById('inp_course');
      const canAutoFill = courseInp && !window._courseManuallyEdited && (!courseInp.value || courseInp.dataset.autoFilled === '1');
      if (canAutoFill) {
        if (rankedMatched.length > 0) {
          courseInp.value = rankedMatched[0].course_name;
          courseInp.dataset.autoFilled = '1';
        } else if (degShort) {
          courseInp.value = degShort;
          courseInp.dataset.autoFilled = '1';
        }
      }
      const dd = document.getElementById('course-custom-dropdown');
      if (dd && !dd.classList.contains('hidden')) {
        renderCourseDropdownItems(rankedMatched, '', true);
      }
    } catch (e) {
      console.warn('fetchCatalogSuggestionsForQuery error:', e);
    }
  }, 180);
}

function updateStep3CriteriaGuide() {
  const box = document.getElementById('step3-criteria-box');
  const titleEl = document.getElementById('step3-criteria-title');
  const textEl = document.getElementById('step3-criteria-text');
  if (!box || !titleEl || !textEl) return;

  const career = (document.getElementById('inp_career')?.value || '').trim();
  const course = (document.getElementById('inp_course')?.value || '').trim();
  const stage = (document.getElementById('inp_edu_stage')?.value || '').trim().toUpperCase();
  const ugDeg = (document.getElementById('inp_ug_degree')?.value || '').trim();
  const targetLevel = (document.getElementById('inp_target_level')?.value || '').trim().toUpperCase();
  const combo = `${career} ${course}`.toLowerCase();

  if (!career && !course) {
    box.classList.add('hidden');
    return;
  }

  let title = 'Entry Rules Check';
  let text = '';
  if (stage === 'CLASS_10') {
    title = 'Criteria for 10th Pass Pathway';
    text = '10th marks (55%-75%+) qualify for International Foundation Year / Diploma routes into Bachelor\'s degrees abroad. Requires English test (IELTS 5.5-6.0 or PTE/TOEFL) for direct unconditional offer.';
  } else if (targetLevel === 'PHD' || targetLevel === 'DOCTORATE' || /\b(phd|ph\.d|doctorate|dphil|doctor of philosophy)\b/.test(combo)) {
    title = 'Criteria for PhD / Doctorate Research Abroad';
    text = 'Requires Master\'s (60%-75%+) or Honours Bachelor\'s, 10th & 12th transcripts, research proposal / supervisor alignment, 0 pending backlogs, and English test (IELTS 6.5-7.5 / TOEFL 90+ / PTE 65+). GRE optional except select US programs.';
  } else if (targetLevel === 'UG' || stage === 'CLASS_12' || stage === 'DIPLOMA') {
    title = 'Criteria for Bachelor\'s Abroad';
    text = 'Requires 10th & 12th/Diploma marks (55%-80%+), matching stream/subjects, and English test (IELTS 6.0-6.5 / PTE / TOEFL / Duolingo). Without an English test yet, colleges show "Needs 1 Step".';
  } else if (/\bmba\b|master of business administration|mim\b|engineering management/.test(combo)) {
    const isTechGrad = /b\.?\s*tech|b\.?\s*e\b|bca|b\.?\s*sc|mbbs|b\.?\s*pharm/i.test(ugDeg);
    title = isTechGrad ? 'Criteria for B.Tech / Non-Business Graduate -> MBA Abroad' : 'Criteria for MBA / Management Abroad';
    text = '1) Any Bachelor\'s degree qualifies directly (10th, 12th & UG marks all checked). 2) UG Marks: 55%-65%+ standard (68%-75%+ Top 100); 0 pending backlogs. 3) Work Exp: 0 months works for Early-Career MBA / MiM / Engineering Management; 24+ months for Senior/Executive MBA. 4) English Test: IELTS 6.0-7.0 (or PTE/TOEFL/Duolingo) — without it, all colleges show "Needs 1 Step". GMAT optional at most universities.';
  } else if (/m\.?\s*com|master of commerce|actuarial|accounting/.test(combo)) {
    title = 'Criteria for M.Com / Commerce & Accounting Abroad';
    text = 'Bachelor\'s (55%-68%+) + 10th & 12th marksheets + 0 pending backlogs. Matches MCom, Master of Accounting, Finance & Actuarial Science abroad. English test (IELTS 6.0-6.5+ or PTE/TOEFL) required.';
  } else {
    title = 'Criteria for Master\'s Abroad (MSc / MS / LLM)';
    text = 'Requires Bachelor\'s marks (55%-75%+), 10th & 12th marksheets, 0 pending backlogs, and English test (IELTS 6.0-7.0 / PTE / TOEFL / Duolingo). Without an English test yet, colleges appear under "Needs 1 Step".';
  }

  titleEl.innerText = title;
  textEl.innerText = text;
  box.classList.remove('hidden');
}
window.updateStep3CriteriaGuide = updateStep3CriteriaGuide;

function onCareerGoalInput(val, fromDomainButton = false) {
  const raw = (val || '').trim();
  const text = raw.toLowerCase();
  if (!fromDomainButton) {
    window._activeDomainCodes = '';
  }
  window._courseManuallyEdited = false;
  window._targetTaxManuallyEdited = false;

  const courseInp = document.getElementById('inp_course');
  if (courseInp && courseInp.dataset.autoFilled === '1') {
    courseInp.value = '';
  }

  const targetLevel = document.getElementById('inp_target_level')?.value || 'PG';
  if (!isSpecificCourseQuery(text)) {
    clearTimeout(window._goalSyncTimer);
    window._courseFetchSeq = (window._courseFetchSeq || 0) + 1;
    window._careerCatalogCourses = [];
    renderVerifiedCourseChips([]);
    syncCareerGateForCourse();
    updateStep3CriteriaGuide();
    return;
  }

  window._lastSyncedCareer = text;
  applyAutoTargetTaxonomyFromText(raw, targetLevel);
  const degVal = document.getElementById('inp_target_degree')?.value || '';
  const degShort = degVal.replace(/\s*\([^)]*\)/g, '').trim();
  if (courseInp && !courseInp.value && degShort) {
    courseInp.value = degShort;
    courseInp.dataset.autoFilled = '1';
  }
  syncCareerGateForCourse();
  updateStep3CriteriaGuide();
  const { domainLabel, catalogKeyword } = resolveCareerCatalogQuery(raw, targetLevel);
  fetchCatalogSuggestionsForQuery(catalogKeyword || raw, domainLabel, targetLevel, degVal, window._activeDomainCodes || '');
}
window.onCareerGoalInput = onCareerGoalInput;

function toggleCourseDropdown(e) {
  if (e) e.stopPropagation();
  const dd = document.getElementById('course-custom-dropdown');
  if (!dd) return;
  if (dd.classList.contains('hidden')) {
    openCourseDropdown(true);
  } else {
    closeCourseDropdown();
  }
}
window.toggleCourseDropdown = toggleCourseDropdown;

function openCourseDropdown(browseAllForCareer = false) {
  closeCountryDropdown();
  const dd = document.getElementById('course-custom-dropdown');
  const chevron = document.getElementById('course-dropdown-chevron');
  if (dd) {
    dd.classList.remove('hidden');
    if (chevron) chevron.classList.add('rotate-180');
  }

  const rawVal = (document.getElementById('inp_course')?.value || '').trim();
  const careerVal = (document.getElementById('inp_career')?.value || '').trim();
  const targetLevel = document.getElementById('inp_target_level')?.value || 'PG';
  const degVal = document.getElementById('inp_target_degree')?.value || '';
  const { catalogKeyword } = resolveCareerCatalogQuery(careerVal || degVal, targetLevel);

  const courseInp = document.getElementById('inp_course');
  const isAutoFilled = Boolean(courseInp && courseInp.dataset && courseInp.dataset.autoFilled === '1');
  const fullList = (window._careerCatalogCourses && window._careerCatalogCourses.length > 0)
    ? window._careerCatalogCourses
    : window.allCatalogCourses;
  const rawLow = rawVal.toLowerCase();
  const isExactExistingCourse = Boolean(
    rawLow && Array.isArray(fullList) && fullList.some(c => String(c.course_name || '').trim().toLowerCase() === rawLow)
  );

  // When opening the dropdown on an empty, auto-filled, or already-selected course,
  // show ALL courses for the selected domain/career instead of filtering down to 7 matches.
  if (browseAllForCareer || !rawVal || isAutoFilled || isExactExistingCourse) {
    if (fullList && fullList.length > 0) {
      window._courseCatalogFetching = false;
      renderCourseDropdownItems(fullList, '', true);
    } else {
      renderCourseDropdownItems([], '', true);
      loadCoursesCatalog(catalogKeyword || careerVal || degVal, false);
    }
  } else {
    loadCoursesCatalog(rawVal, false);
  }
}
window.openCourseDropdown = openCourseDropdown;

function closeCourseDropdown() {
  const dd = document.getElementById('course-custom-dropdown');
  const chevron = document.getElementById('course-dropdown-chevron');
  if (dd) {
    dd.classList.add('hidden');
    if (chevron) chevron.classList.remove('rotate-180');
  }
}
window.closeCourseDropdown = closeCourseDropdown;

function selectCourseFromDropdown(courseName, country) {
  window._courseManuallyEdited = true;
  if (courseName === 'AUTO') {
    selectFormCourseCard('AUTO', true);
    closeCourseDropdown();
    showToast('Course Selected', 'Auto Best Match');
    return;
  }
  const inp = document.getElementById('inp_course');
  if (inp) {
    if (inp.dataset) delete inp.dataset.autoFilled;
    inp.value = courseName;
    onCourseTextInput(courseName, false);
  }
  window._targetTaxManuallyEdited = false;
  applyAutoTargetTaxonomyFromText(courseName, document.getElementById('inp_target_level')?.value || 'PG');
  const cHidden = document.getElementById('inp_country');
  if (cHidden) cHidden.value = 'AUTO';
  closeCourseDropdown();
  showToast('Course Selected', courseName);
}
window.selectCourseFromDropdown = selectCourseFromDropdown;

function renderCourseDropdownItems(courses, query = '', skipClientFilter = false) {
  const itemsContainer = document.getElementById('course-custom-dropdown-items');
  const countEl = document.getElementById('course-custom-dropdown-count');
  if (!itemsContainer) return;

  if (window._courseCatalogFetching) {
    itemsContainer.innerHTML = '<div class="p-3 text-center text-stone-400 text-xs sm:text-sm">Searching verified university catalog...</div>';
    if (countEl) countEl.innerText = '...';
    return;
  }

  if (!courses || courses.length === 0) {
    const cleanEmpty = (query || '').trim();
    if (cleanEmpty) {
      itemsContainer.innerHTML = `
            <div class="p-3.5 text-center text-stone-600 space-y-2">
              <span class="text-xs sm:text-sm block">No exact catalog match for "<strong>${escapeHtml(cleanEmpty)}</strong>"</span>
              <button type="button"
                onclick="selectCourseFromDropdown('${escapeHtml(cleanEmpty).replace(/'/g, "\\'")}', '')"
                class="w-full py-2 px-3 rounded-xl bg-[#FFF5EE] text-[#FC7133] hover:bg-[#FC7133] hover:text-white font-bold text-xs sm:text-sm transition cursor-pointer">
                Use "${escapeHtml(cleanEmpty)}" as Target Program
              </button>
            </div>
          `;
      if (countEl) countEl.innerText = '0 matches';
    } else {
      itemsContainer.innerHTML = '<div class="p-3 text-center text-stone-400 text-xs sm:text-sm">Loading accredited programs catalog...</div>';
      if (countEl) countEl.innerText = '';
    }
    return;
  }

  const clean = (query || '').trim();
  const lower = clean.toLowerCase();
  const isSpecial = skipClientFilter || !clean || lower.includes('auto') || lower.includes('best');

  const filtered = isSpecial
    ? courses
    : courses.filter(c => {
      const cName = (c.course_name || '').toLowerCase();
      return cName.includes(lower);
    });

  const seenCourseNames = new Set();
  const uniqueCourses = [];
  for (const c of filtered) {
    const rawName = String(c.course_name || '').trim();
    const key = rawName.toLowerCase();
    if (!key || seenCourseNames.has(key)) continue;
    seenCourseNames.add(key);
    uniqueCourses.push(c);
  }

  const meta = window._courseCatalogMeta || {};
  const loadedUniqueCount = uniqueCourses.length;
  const serverUniqueCount = (isSpecial && meta.uniqueCount > loadedUniqueCount) ? meta.uniqueCount : loadedUniqueCount;
  const visibleCap = Math.max(120, Number(window._courseDropdownVisibleCap || 120));

  if (countEl) {
    countEl.innerText = serverUniqueCount > loadedUniqueCount
      ? `${serverUniqueCount.toLocaleString()} courses (loaded ${loadedUniqueCount.toLocaleString()})`
      : `${serverUniqueCount.toLocaleString()} courses`;
  }

  if (uniqueCourses.length === 0) {
    itemsContainer.innerHTML = `
          <div class="p-3.5 text-center text-stone-600 space-y-2">
            <span class="text-xs sm:text-sm block">No catalog match for "<strong>${escapeHtml(clean)}</strong>"</span>
            <button type="button"
              onclick="selectCourseFromDropdown('${escapeHtml(clean).replace(/'/g, "\\'")}', '')"
              class="w-full py-2 px-3 rounded-xl bg-[#FFF5EE] text-[#FC7133] hover:bg-[#FC7133] hover:text-white font-bold text-xs sm:text-sm transition cursor-pointer">
              Use "${escapeHtml(clean)}" as Target Program
            </button>
          </div>
        `;
    return;
  }

  const shown = uniqueCourses.slice(0, visibleCap);
  const remainingLoaded = uniqueCourses.length - shown.length;
  const remainingServer = Math.max(0, serverUniqueCount - shown.length);
  let footerHtml = '';
  if (remainingLoaded > 0) {
    footerHtml = `
        <button type="button"
          onclick="event.stopPropagation(); showMoreCourseDropdownItems()"
          class="w-full py-2.5 px-3 mt-1 rounded-lg bg-[#FFF5EE] text-[#FC7133] hover:bg-[#FC7133] hover:text-white font-bold text-xs transition cursor-pointer text-center">
          Show more (${remainingLoaded.toLocaleString()} more loaded${remainingServer > remainingLoaded ? ` / ${remainingServer.toLocaleString()} total` : ''})
        </button>`;
  } else if (isSpecial && serverUniqueCount > loadedUniqueCount) {
    footerHtml = `
        <button type="button"
          onclick="event.stopPropagation(); loadAllMatchingCourses()"
          class="w-full py-2.5 px-3 mt-1 rounded-lg bg-[#FFF5EE] text-[#FC7133] hover:bg-[#FC7133] hover:text-white font-bold text-xs transition cursor-pointer text-center">
          Load all ${serverUniqueCount.toLocaleString()} matching courses
        </button>`;
  }

  itemsContainer.innerHTML = shown.map(c => `
        <button type="button"
          onclick="selectCourseFromDropdown('${c.course_name.replace(/'/g, "\\'")}', '')"
          class="w-full text-left px-3 py-2.5 rounded-lg hover:bg-[#FFF5EE] hover:text-[#FC7133] transition flex items-center justify-between cursor-pointer group">
          <span class="font-bold text-stone-800 group-hover:text-[#FC7133] block truncate text-xs sm:text-sm">${escapeHtml(c.course_name)}</span>
        </button>
      `).join('') + footerHtml;
}
window.renderCourseDropdownItems = renderCourseDropdownItems;

function showMoreCourseDropdownItems() {
  window._courseDropdownVisibleCap = (window._courseDropdownVisibleCap || 120) + 200;
  const list = (window.allCatalogCourses && window.allCatalogCourses.length > 0) ? window.allCatalogCourses : (window._careerCatalogCourses || []);
  renderCourseDropdownItems(list, '', true);
}
window.showMoreCourseDropdownItems = showMoreCourseDropdownItems;

async function loadAllMatchingCourses() {
  const meta = window._courseCatalogMeta || {};
  const q = meta.search || '';
  const dom = meta.domain || '';
  const targetLimit = Math.min(15000, Math.max(2500, Number(meta.uniqueCount || 3000)));
  await loadCoursesCatalog(q, false, targetLimit, dom);
}
window.loadAllMatchingCourses = loadAllMatchingCourses;

// Country Dropdown Helpers matching Course Dropdown Design
function toggleCountryDropdown(e) {
  if (e) e.stopPropagation();
  const dd = document.getElementById('country-custom-dropdown');
  const chevron = document.getElementById('country-dropdown-chevron');
  if (!dd) return;
  const isHidden = dd.classList.contains('hidden');
  if (isHidden) {
    openCountryDropdown();
  } else {
    closeCountryDropdown();
  }
}
window.toggleCountryDropdown = toggleCountryDropdown;

function openCountryDropdown() {
  closeCourseDropdown();
  const dd = document.getElementById('country-custom-dropdown');
  const chevron = document.getElementById('country-dropdown-chevron');
  if (dd) {
    dd.classList.remove('hidden');
    if (chevron) chevron.classList.add('rotate-180');
  }
  const val = document.getElementById('inp_country_input')?.value || '';
  renderCountryDropdownItems(window._allCountries, val);
}
window.openCountryDropdown = openCountryDropdown;

function closeCountryDropdown() {
  const dd = document.getElementById('country-custom-dropdown');
  const chevron = document.getElementById('country-dropdown-chevron');
  if (dd) {
    dd.classList.add('hidden');
    if (chevron) chevron.classList.remove('rotate-180');
  }
}
window.closeCountryDropdown = closeCountryDropdown;

function selectCountryFromDropdown(countryVal) {
  selectFormCountryCard(countryVal, true);
  closeCountryDropdown();
  showToast('Destination Selected', countryVal === 'AUTO' ? 'Global Evaluation (All 164 Countries)' : countryVal);
}
window.selectCountryFromDropdown = selectCountryFromDropdown;

function renderCountryDropdownItems(countries, query = '') {
  const itemsContainer = document.getElementById('country-custom-dropdown-items');
  const countEl = document.getElementById('country-custom-dropdown-count');
  if (!itemsContainer) return;
  if (!countries || countries.length === 0) {
    itemsContainer.innerHTML = '<div class="p-3 text-center text-stone-400 text-xs sm:text-sm">Loading worldwide destinations...</div>';
    if (countEl) countEl.innerText = '';
    return;
  }

  const clean = (query || '').trim();
  const lower = clean.toLowerCase();
  const isSpecial = !clean || lower.includes('auto') || lower.includes('global');

  const filtered = isSpecial
    ? countries
    : countries.filter(c => c.country.toLowerCase().includes(lower));

  if (countEl) {
    countEl.innerText = isSpecial ? `${countries.length} countries` : `${filtered.length} matches`;
  }

  if (filtered.length === 0) {
    itemsContainer.innerHTML = `
          <div class="p-3.5 text-center text-stone-600 space-y-2">
            <span class="text-xs sm:text-sm block">No catalog country match for "<strong>${escapeHtml(clean)}</strong>"</span>
            <button type="button"
              onclick="selectCountryFromDropdown('${escapeHtml(clean).replace(/'/g, "\\'")}')"
              class="w-full py-2 px-3 rounded-xl bg-[#FFF5EE] text-[#FC7133] hover:bg-[#FC7133] hover:text-white font-bold text-xs sm:text-sm transition cursor-pointer">
              Use "${escapeHtml(clean)}" as Destination
            </button>
          </div>
        `;
    return;
  }

  itemsContainer.innerHTML = filtered.slice(0, 60).map(c => `
        <button type="button" onclick="selectCountryFromDropdown('${c.country.replace(/'/g, "\\'")}')"
          class="w-full text-left px-2.5 py-2 rounded-lg hover:bg-[#FFF5EE] hover:text-[#FC7133] transition flex items-center justify-between cursor-pointer group">
          <div class="truncate pr-2">
            <span class="font-bold text-stone-800 group-hover:text-[#FC7133] block truncate text-xs sm:text-sm">${escapeHtml(c.country)}</span>
            <span class="text-[11px] sm:text-xs text-stone-500 block truncate mt-0.5">${(c.universities_count || 0)} universities</span>
          </div>
          <span class="text-[11px] text-[#246b5c] bg-[#eff8f6] border border-[#7DC1B1]/40 px-2 py-0.5 rounded-md font-semibold tabular-nums shrink-0">${(c.courses_count || 0).toLocaleString()} courses</span>
        </button>
      `).join('');
}
window.renderCountryDropdownItems = renderCountryDropdownItems;

function onCountryTextInput(val, autoOpen = true) {
  const clean = (val || '').trim();
  const lower = clean.toLowerCase();

  const map = {
    'auto': 'AUTO',
    'global': 'AUTO',
    'united kingdom': 'United Kingdom',
    'uk': 'United Kingdom',
    'great britain': 'United Kingdom',
    'germany': 'Germany',
    'ireland': 'Ireland',
    'canada': 'Canada',
    'united states': 'United States',
    'usa': 'United States',
    'us': 'United States',
    'australia': 'Australia'
  };

  if (!clean || lower.includes('auto') || lower.includes('global')) {
    selectFormCountryCard('AUTO', false);
  } else if (map[lower]) {
    selectFormCountryCard(map[lower], false);
  } else {
    selectFormCountryWorldwide(clean, false);
  }

  // Filter custom dropdown items live
  renderCountryDropdownItems(window._allCountries, clean);

  if (autoOpen) {
    const dd = document.getElementById('country-custom-dropdown');
    const chevron = document.getElementById('country-dropdown-chevron');
    if (dd && dd.classList.contains('hidden')) {
      closeCourseDropdown();
      dd.classList.remove('hidden');
      if (chevron) chevron.classList.add('rotate-180');
    }
  }
}
window.onCountryTextInput = onCountryTextInput;

// Close course & country dropdowns when clicking outside
document.addEventListener('click', (e) => {
  const courseContainer = document.getElementById('course-dropdown-container');
  if (courseContainer && !courseContainer.contains(e.target)) {
    closeCourseDropdown();
  }
  const countryContainer = document.getElementById('country-dropdown-container');
  if (countryContainer && !countryContainer.contains(e.target)) {
    closeCountryDropdown();
  }
});

async function loadCoursesCatalog(searchQuery = '', strictFilter = false, requestedLimit = 0, domainCodes = '') {
  const clean = (searchQuery || '').trim();
  const effDomain = String(domainCodes || (!clean ? (window._activeDomainCodes || '') : '')).trim();
  const uiLevel = document.getElementById('inp_target_level')?.value || 'PG';
  const degVal = document.getElementById('inp_target_degree')?.value || '';
  const targetLevel = normalizeTargetLevelBackend(uiLevel, degVal);
  const dlParam = targetLevel === 'MBA' ? 'POSTGRADUATE' : targetLevel;

  if (!requestedLimit && !clean && !effDomain && window.allCatalogCourses && window.allCatalogCourses.length > 0 && window._catalogLoadedLevel === dlParam) {
    renderCourseDropdownItems(window.allCatalogCourses, '', true);
    return;
  }
  window._courseCatalogFetching = true;
  renderCourseDropdownItems([], clean, true);
  try {
    const effectiveSearch = effDomain ? '' : (clean || (targetLevel === 'MBA' ? 'MBA' : ''));
    const effLimit = requestedLimit > 0 ? Math.min(15000, requestedLimit) : 1500;
    const domQuery = effDomain ? `&domain=${encodeURIComponent(effDomain)}` : '';
    const url = effectiveSearch
      ? `/api/v1/universities/courses?degree_level=${encodeURIComponent(dlParam)}&search=${encodeURIComponent(effectiveSearch)}${domQuery}&unique_names=true&limit=${effLimit}`
      : `/api/v1/universities/courses?degree_level=${encodeURIComponent(dlParam)}${domQuery}&unique_names=true&limit=${effLimit}`;
    const res = await fetch(url, { headers: getAuthHeaders() });
    window._courseCatalogFetching = false;
    if (res.ok) {
      const totalCount = parseInt(res.headers.get('X-Total-Count') || '0', 10) || 0;
      const uniqueCount = parseInt(res.headers.get('X-Unique-Count') || '0', 10) || 0;
      const rows = await res.json();
      window.allCatalogCourses = rows || [];
      window._catalogLoadedLevel = dlParam;
      window._courseCatalogMeta = {
        search: effectiveSearch,
        domain: effDomain,
        dlParam,
        totalCount: totalCount || (rows || []).length,
        uniqueCount: uniqueCount || (rows || []).length,
        loadedLimit: effLimit,
      };
      window._courseDropdownVisibleCap = requestedLimit > 0 ? Math.max(200, (rows || []).length) : 120;
      renderCourseDropdownItems(rows || [], clean, !strictFilter);
    } else {
      renderCourseDropdownItems([], clean, true);
    }
  } catch (err) {
    window._courseCatalogFetching = false;
    console.warn('loadCoursesCatalog error:', err);
    renderCourseDropdownItems([], clean, true);
  }
}
window.loadCoursesCatalog = loadCoursesCatalog;

function setCourseSuggestion(courseName) {
  window._courseManuallyEdited = true;
  const courseInp = document.getElementById('inp_course');
  if (courseInp) {
    courseInp.value = courseName;
    onCourseTextInput(courseName, false);
    window._targetTaxManuallyEdited = false;
    applyAutoTargetTaxonomyFromText(courseName, document.getElementById('inp_target_level')?.value || 'PG');
    showToast('Course Selected', courseName);
  }
}
window.setCourseSuggestion = setCourseSuggestion;

function selectFormCourseCard(courseVal, updateInput = true) {
  document.querySelectorAll('.form-course-card').forEach(el => el.classList.remove('active'));
  const courseInp = document.getElementById('inp_course');
  const hint = document.getElementById('course-suggest-hint');

  const cardMap = {
    'AUTO': 'auto',
    'MSc Advanced Computer Science': 'cs',
    'MSc Computer Science': 'cs',
    'MSc Data Science and Analytics': 'ds',
    'MSc in Cloud Computing': 'cloud',
    'MSc Automotive Engineering': 'mech',
    'MSc Mechanical Engineering Design': 'mech',
    'MSc International Business': 'biz',
    'MSc Financial Technology (FinTech)': 'biz',
    'MSc Bioinformatics & Computational Biology': 'bio'
  };

  if (courseVal === 'AUTO') {
    const qualSelect = document.getElementById('inp_qualification');
    const qualKey = qualSelect?.value || '';
    const q = qualKey ? QUALIFICATION_MAP[qualKey] : null;
    const hasGoal = hasCareerObjective();

    if (q && hasGoal) {
      const defaultCourse = q.defaultCourse || 'MSc Advanced Computer Science';
      if (updateInput && courseInp) {
        courseInp.value = defaultCourse;
      }
      if (hint) {
        hint.innerText = 'Auto (' + q.stream + ')';
        hint.className = 'text-[11px] font-semibold text-[#246b5c] whitespace-nowrap truncate';
        hint.classList.remove('hidden');
      }
      const autoSub = document.getElementById('form-course-auto-sub');
      if (autoSub) autoSub.innerText = 'Matches ' + q.stream;
    } else {
      // Keep Target Course empty until Career Objective is filled
      if (updateInput && courseInp) {
        courseInp.value = '';
      }
      if (hint) {
        hint.innerText = q ? 'Fill career objective above' : 'Select degree';
        hint.className = 'text-[11px] font-medium text-stone-400 whitespace-nowrap truncate';
        hint.classList.remove('hidden');
      }
      const autoSub = document.getElementById('form-course-auto-sub');
      if (autoSub) autoSub.innerText = q ? 'Fill Career Objective' : 'Select Degree Above';
    }
    const autoCard = document.getElementById('form-course-auto');
    if (autoCard) autoCard.classList.add('active');
    return;
  }

  if (updateInput && courseInp) {
    courseInp.value = courseVal;
  }

  const activeId = cardMap[courseVal];
  if (activeId) {
    const card = document.getElementById('form-course-' + activeId);
    if (card) card.classList.add('active');
  }

  if (hint) {
    hint.innerText = 'Selected';
    hint.className = 'text-[11px] font-semibold text-[#FC7133] whitespace-nowrap truncate';
    hint.classList.remove('hidden');
  }
}
window.selectFormCourseCard = selectFormCourseCard;

function onCourseTextInput(val, autoOpen = true) {
  if (autoOpen) {
    window._courseManuallyEdited = !!((val || '').trim());
  }
  document.querySelectorAll('.form-course-card').forEach(el => el.classList.remove('active'));
  const clean = (val || '').trim();
  const lower = clean.toLowerCase();

  let matched = false;
  if (lower.includes('data') || lower.includes('ai') || lower.includes('analytics')) {
    document.getElementById('form-course-ds')?.classList.add('active');
    matched = true;
  } else if (lower.includes('cloud')) {
    document.getElementById('form-course-cloud')?.classList.add('active');
    matched = true;
  } else if (lower.includes('computer') || lower.includes('software')) {
    document.getElementById('form-course-cs')?.classList.add('active');
    matched = true;
  } else if (lower.includes('automotive') || lower.includes('mechanical') || lower.includes('robot')) {
    document.getElementById('form-course-mech')?.classList.add('active');
    matched = true;
  } else if (lower.includes('business') || lower.includes('fintech') || lower.includes('mba') || lower.includes('commerce')) {
    document.getElementById('form-course-biz')?.classList.add('active');
    matched = true;
  } else if (lower.includes('bio') || lower.includes('health') || lower.includes('pharmacy')) {
    document.getElementById('form-course-bio')?.classList.add('active');
    matched = true;
  }

  const hint = document.getElementById('course-suggest-hint');
  if (matched || clean) {
    if (hint) {
      hint.innerText = 'Selected';
      hint.className = 'text-[11px] font-semibold text-[#FC7133] whitespace-nowrap truncate';
    }
  } else if (!clean) {
    document.getElementById('form-course-auto')?.classList.add('active');
    if (hint) {
      hint.innerText = 'Pick a course or type to search';
      hint.className = 'text-[11px] font-semibold text-[#246b5c] whitespace-nowrap truncate';
    }
  }

  clearTimeout(window._courseSearchTimer);
  if (clean.length >= 2 && autoOpen) {
    window._courseCatalogFetching = true;
    renderCourseDropdownItems([], clean, true);
    window._courseSearchTimer = setTimeout(() => {
      loadCoursesCatalog(clean, false);
    }, 160);
  } else if (!clean && autoOpen) {
    const careerVal = document.getElementById('inp_career')?.value?.trim() || '';
    const degVal = document.getElementById('inp_target_degree')?.value || '';
    const targetLevel = document.getElementById('inp_target_level')?.value || 'PG';
    const { catalogKeyword } = resolveCareerCatalogQuery(careerVal || degVal, targetLevel);
    const list = (window._careerCatalogCourses && window._careerCatalogCourses.length > 0) ? window._careerCatalogCourses : window.allCatalogCourses;
    if (list && list.length > 0) {
      renderCourseDropdownItems(list, '', true);
    } else {
      loadCoursesCatalog(catalogKeyword || careerVal || degVal, false);
    }
  }

  if (autoOpen) {
    const dd = document.getElementById('course-custom-dropdown');
    const chevron = document.getElementById('course-dropdown-chevron');
    if (dd && dd.classList.contains('hidden')) {
      closeCountryDropdown();
      dd.classList.remove('hidden');
      if (chevron) chevron.classList.add('rotate-180');
    }
  }
}
window.onCourseTextInput = onCourseTextInput;

function formatAiModelName(rawModel) {
  const m = (rawModel || 'qwen2.5:7b').toLowerCase();
  if (m.includes('qwen2.5:14b')) return 'Qwen 2.5 (14B)';
  if (m.includes('qwen2.5:7b')) return 'Qwen 2.5 (7B)';
  if (m.includes('qwen2.5:3b')) return 'Qwen 2.5 (3B)';
  if (m.includes('qwen2.5')) return 'Qwen 2.5';
  if (m.includes('phi4')) return 'Phi-4 (14B)';
  if (m.includes('llama3.2')) return 'Llama 3.2';
  if (m.includes('llama3.1')) return 'Llama 3.1';
  if (m.includes('llama3')) return 'Llama 3';
  if (m.includes('mistral')) return 'Mistral';
  return rawModel || 'Local AI Engine';
}
window.formatAiModelName = formatAiModelName;

function resetSynthModal() {
  ['ingest', 'matrix', 'neural', 'roadmap'].forEach(step => updateSynthStep(step, 'pending'));
  const engineLabel = document.getElementById('ai-synthesis-modal-engine');
  if (engineLabel) {
    engineLabel.innerText = 'Checking university eligibility, costs, and admission timeline';
  }
}

function updateSynthStep(stepName, state, customText = null) {
  const stepEl = document.getElementById('ai-step-' + stepName);
  const iconEl = document.getElementById('ai-icon-' + stepName);
  const statusEl = document.getElementById('ai-status-' + stepName);
  if (!stepEl || !iconEl || !statusEl) return;

  const activeLabels = {
    ingest: 'Matching courses...',
    matrix: 'Checking profile...',
    neural: 'Calculating costs...',
    roadmap: 'Checking visa steps...'
  };

  if (state === 'active') {
    stepEl.className = 'flex items-center justify-between px-3.5 py-2.5 bg-[#FFF9F5] transition-colors';
    iconEl.className = 'w-4 h-4 rounded-full border-2 border-[#FC7133] border-t-transparent animate-spin inline-block shrink-0';
    iconEl.innerHTML = '';
    statusEl.className = 'text-xs text-[#FC7133] font-semibold';
    statusEl.innerText = customText || activeLabels[stepName] || 'Checking...';
  } else if (state === 'done') {
    stepEl.className = 'flex items-center justify-between px-3.5 py-2.5 bg-white transition-colors';
    iconEl.className = 'w-4 h-4 rounded-full bg-emerald-50 text-emerald-700 flex items-center justify-center font-bold text-[10px] shrink-0';
    iconEl.innerHTML = '✓';
    statusEl.className = 'text-xs text-emerald-700 font-semibold';
    statusEl.innerText = customText || 'Ready';
  } else if (state === 'pending') {
    stepEl.className = 'flex items-center justify-between px-3.5 py-2.5 bg-white opacity-60 transition-colors';
    iconEl.className = 'w-4 h-4 rounded-full bg-stone-100 text-stone-400 flex items-center justify-center font-bold text-[10px] shrink-0';
    iconEl.innerHTML = '○';
    statusEl.className = 'text-xs text-stone-400 font-medium';
    statusEl.innerText = customText || 'Waiting';
  }
}

function selectFormCountryCard(countryVal, updateInput = true) {
  const sel = document.getElementById('inp_country');
  if (sel) sel.value = countryVal;

  const worldwideSel = document.getElementById('inp_country_worldwide');
  if (worldwideSel) worldwideSel.value = '';

  const inp = document.getElementById('inp_country_input');
  if (inp && updateInput) {
    inp.value = countryVal === 'AUTO' ? 'Auto (Global Evaluation - All Countries)' : countryVal;
  }

  const codeMap = {
    'AUTO': 'auto',
    'United Kingdom': 'uk',
    'Germany': 'de',
    'Ireland': 'ie',
    'Canada': 'ca',
    'United States': 'us',
    'Australia': 'au'
  };

  document.querySelectorAll('.form-country-card').forEach(el => el.classList.remove('active'));
  const activeCode = codeMap[countryVal];
  if (activeCode) {
    const targetCard = document.getElementById('form-country-' + activeCode);
    if (targetCard) targetCard.classList.add('active');
  }

  const hint = document.getElementById('country-suggest-hint');
  if (hint) {
    if (countryVal === 'AUTO') {
      hint.innerText = 'All Destinations';
      hint.className = 'text-[10px] font-semibold text-[#246b5c]';
    } else {
      hint.innerText = countryVal;
      hint.className = 'text-[10px] font-semibold text-[#FC7133]';
    }
  }
}
window.selectFormCountryCard = selectFormCountryCard;

function selectFormCountryWorldwide(countryVal, updateInput = true) {
  if (!countryVal) {
    selectFormCountryCard('AUTO', updateInput);
    return;
  }
  const sel = document.getElementById('inp_country');
  if (sel) {
    let optExists = false;
    for (let i = 0; i < sel.options.length; i++) {
      if (sel.options[i].value === countryVal) { optExists = true; break; }
    }
    if (!optExists) {
      const newOpt = document.createElement('option');
      newOpt.value = countryVal;
      newOpt.text = countryVal;
      sel.appendChild(newOpt);
    }
    sel.value = countryVal;
  }

  const inp = document.getElementById('inp_country_input');
  if (inp && updateInput) {
    inp.value = countryVal;
  }

  document.querySelectorAll('.form-country-card').forEach(el => el.classList.remove('active'));
  const codeMap = {
    'United Kingdom': 'uk',
    'Germany': 'de',
    'Ireland': 'ie',
    'Canada': 'ca',
    'United States': 'us',
    'Australia': 'au'
  };
  if (codeMap[countryVal]) {
    document.getElementById('form-country-' + codeMap[countryVal])?.classList.add('active');
  }

  const hint = document.getElementById('country-suggest-hint');
  if (hint) {
    hint.innerText = 'Target: ' + countryVal;
    hint.className = 'text-[10px] font-mono text-[#FC7133] bg-[#FFF2EB] border border-[#FC7133]/40 px-2.5 py-0.5 rounded-full font-bold';
  }
}
window.selectFormCountryWorldwide = selectFormCountryWorldwide;

async function loadCountriesCatalog() {
  try {
    const res = await fetch('/api/v1/universities/countries', { headers: getAuthHeaders() });
    if (!res.ok) return;
    const data = await res.json();
    const countries = data.countries || [];
    window._allCountries = countries;
    window._countriesCatalogSummary = data;

    const courseKpi = document.getElementById('kpi-courses-count');
    if (courseKpi && data.total_courses != null) {
      courseKpi.innerText = Number(data.total_courses).toLocaleString();
    }
    const courseSub = document.getElementById('kpi-courses-subtitle');
    if (courseSub && data.total_universities != null && data.total_countries != null) {
      courseSub.innerText = `${Number(data.total_universities).toLocaleString()} Universities across ${Number(data.total_countries).toLocaleString()} Countries.`;
    }

    // 1. Populate Drawer 3 Country Filter Select (#country-filter-select)
    const d3Select = document.getElementById('country-filter-select');
    if (d3Select) {
      const currentVal = d3Select.value || 'All';
      d3Select.innerHTML = '<option value="All">Global (All 164 Countries)</option>';

      const topGroup = document.createElement('optgroup');
      topGroup.label = 'Top Priority Study Destinations';
      const topList = ['United Kingdom', 'United States', 'Canada', 'Australia', 'Germany', 'Ireland', 'United Arab Emirates'];
      topList.forEach(cName => {
        const found = countries.find(c => c.country.toLowerCase() === cName.toLowerCase());
        const opt = document.createElement('option');
        opt.value = found ? found.country : cName;
        opt.text = found ? `${found.country} (${found.courses_count.toLocaleString()} courses)` : cName;
        topGroup.appendChild(opt);
      });
      d3Select.appendChild(topGroup);

      const allGroup = document.createElement('optgroup');
      allGroup.label = `All ${countries.length} Worldwide Destinations`;
      countries.forEach(c => {
        const opt = document.createElement('option');
        opt.value = c.country;
        opt.text = `${c.country} (${c.courses_count.toLocaleString()} courses • ${c.universities_count} unis)`;
        allGroup.appendChild(opt);
      });
      d3Select.appendChild(allGroup);
      d3Select.value = currentVal;
    }

    // 2. Populate Intake Desk Worldwide Select (#inp_country_worldwide)
    const intakeSelect = document.getElementById('inp_country_worldwide');
    if (intakeSelect) {
      intakeSelect.innerHTML = '<option value="">Or choose from all 164 countries worldwide...</option>';
      countries.forEach(c => {
        const opt = document.createElement('option');
        opt.value = c.country;
        opt.text = `${c.country} (${c.courses_count.toLocaleString()} courses • ${c.universities_count} unis)`;
        intakeSelect.appendChild(opt);
      });
    }

    // 3. Populate Custom Interactive Dropdown Items (#country-custom-dropdown-items)
    if (typeof renderCountryDropdownItems === 'function') {
      renderCountryDropdownItems(countries);
    }
  } catch (e) {
    console.warn('loadCountriesCatalog error:', e);
  }
}
window.loadCountriesCatalog = loadCountriesCatalog;

function initDobDropdowns() {
  const daySel = document.getElementById('inp_dob_day');
  const yrSel = document.getElementById('inp_dob_year');
  if (daySel && daySel.options.length <= 1) {
    for (let d = 1; d <= 31; d++) {
      const val = String(d).padStart(2, '0');
      const opt = document.createElement('option');
      opt.value = val;
      opt.text = val;
      opt.className = 'text-stone-900 font-bold';
      daySel.appendChild(opt);
    }
  }
  if (yrSel && yrSel.options.length <= 1) {
    const curYear = new Date().getFullYear();
    for (let y = curYear - 14; y >= curYear - 65; y--) {
      const opt = document.createElement('option');
      opt.value = String(y);
      opt.text = String(y);
      opt.className = 'text-stone-900 font-bold';
      yrSel.appendChild(opt);
    }
  }
}
window.initDobDropdowns = initDobDropdowns;

function onDobPartsChange() {
  initDobDropdowns();
  const dSel = document.getElementById('inp_dob_day');
  const mSel = document.getElementById('inp_dob_month');
  const ySel = document.getElementById('inp_dob_year');
  const dobEl = document.getElementById('inp_dob');
  if (!dSel || !mSel || !ySel || !dobEl) return;
  let d = dSel.value;
  const m = mSel.value;
  const y = ySel.value;
  if (d && m && y) {
    const maxDay = new Date(parseInt(y, 10), parseInt(m, 10), 0).getDate();
    if (parseInt(d, 10) > maxDay) {
      d = String(maxDay).padStart(2, '0');
      dSel.value = d;
    }
    const iso = `${y}-${m}-${d}`;
    dobEl.value = iso;
    onDobChange(iso);
  } else {
    dobEl.value = '';
    onDobChange('');
  }
}
window.onDobPartsChange = onDobPartsChange;

function syncDobDropdownsFromIso(isoStr) {
  initDobDropdowns();
  const dSel = document.getElementById('inp_dob_day');
  const mSel = document.getElementById('inp_dob_month');
  const ySel = document.getElementById('inp_dob_year');
  if (!dSel || !mSel || !ySel) return;
  const m = String(isoStr || '').trim().match(/^(\d{4})-(\d{2})-(\d{2})$/);
  if (m) {
    ySel.value = m[1];
    mSel.value = m[2];
    dSel.value = m[3];
  } else {
    ySel.value = '';
    mSel.value = '';
    dSel.value = '';
  }
  [dSel, mSel, ySel].forEach(el => setSelectSelectedStyle(el));
}
window.syncDobDropdownsFromIso = syncDobDropdownsFromIso;

function calculateAgeFromDob(dobStr) {
  if (!dobStr) return null;
  const d = new Date(dobStr);
  if (isNaN(d.getTime())) return null;
  const now = new Date();
  let age = now.getFullYear() - d.getFullYear();
  const m = now.getMonth() - d.getMonth();
  if (m < 0 || (m === 0 && now.getDate() < d.getDate())) age--;
  return age;
}
window.calculateAgeFromDob = calculateAgeFromDob;

function onDobChange(dobStr) {
  const disp = document.getElementById('inp_age_display');
  const age = calculateAgeFromDob(dobStr);
  if (disp) {
    if (age === null || age < 0 || age > 100) {
      disp.innerText = 'Age shows automatically';
      disp.className = 'text-[11px] font-semibold px-2.5 py-0.5 rounded-full bg-[#FAF6F2] text-stone-500 border border-[#E5DCD4]';
    } else if (age >= 30) {
      disp.innerText = `${age} Years (Loan Vidya limit: < 30 yrs)`;
      disp.className = 'text-[11px] font-bold px-2.5 py-0.5 rounded-full bg-[#FFF2EB] text-[#9a3b10] border border-[#FC7133]/40';
    } else if (age < 18) {
      disp.innerText = `${age} Years (Under 18)`;
      disp.className = 'text-[11px] font-bold px-2.5 py-0.5 rounded-full bg-[#fef9e8] text-[#7a5e00] border border-[#F9D440]/60';
    } else {
      disp.innerText = `${age} Years • Eligible`;
      disp.className = 'text-[11px] font-bold px-2.5 py-0.5 rounded-full bg-[#eff8f6] text-[#246b5c] border border-[#7DC1B1]/50';
    }
  }
  const lcAge = document.getElementById('lc_student_age');
  if (lcAge && age !== null && age >= 14 && age <= 65) {
    lcAge.value = String(age);
    if (typeof recalculateStandaloneLoan === 'function') recalculateStandaloneLoan();
  }
  // Auto-calculate 10th (+16 yrs), 12th (+18 yrs), and Graduation/Passing Year from DOB unless manually edited
  const el10 = document.getElementById('inp_tenth_year');
  const el12 = document.getElementById('inp_twelfth_year');
  const elCy = document.getElementById('inp_completion_year');
  if (!dobStr || !/^\d{4}-\d{2}-\d{2}$/.test(String(dobStr).trim())) {
    if (el10 && el10.dataset?.manualEdit !== '1') el10.value = '';
    if (el12 && el12.dataset?.manualEdit !== '1') el12.value = '';
    if (elCy && elCy.dataset?.manualEdit !== '1') {
      elCy.value = '';
      if (typeof onCompletionYearInput === 'function') onCompletionYearInput('');
    }
    if (typeof onSchoolPassYearChange === 'function') onSchoolPassYearChange();
  } else {
    const birthYear = parseInt(String(dobStr).slice(0, 4), 10);
    if (!isNaN(birthYear) && birthYear >= 1975 && birthYear <= 2018) {
      if (el10 && el10.dataset?.manualEdit !== '1') {
        el10.value = String(birthYear + 16);
      }
      if (el12 && el12.dataset?.manualEdit !== '1') {
        el12.value = String(birthYear + 18);
      }
      if (typeof syncGraduationYearFromSchool === 'function') syncGraduationYearFromSchool();
      if (typeof onSchoolPassYearChange === 'function') onSchoolPassYearChange();
    }
  }
}
window.onDobChange = onDobChange;

function syncGraduationYearFromSchool() {
  const elCy = document.getElementById('inp_completion_year');
  if (!elCy || elCy.dataset?.manualEdit === '1') return;
  const y10 = parseInt(document.getElementById('inp_tenth_year')?.value || '', 10);
  const y12 = parseInt(document.getElementById('inp_twelfth_year')?.value || '', 10);
  const stage = (document.getElementById('inp_edu_stage')?.value || '').trim().toUpperCase();
  const ugDeg = (document.getElementById('inp_ug_degree')?.value || '').trim();
  const hasPg = Boolean(document.getElementById('chk_has_pg')?.checked);
  let gradYear = null;
  if (stage === 'CLASS_10' && !isNaN(y10)) {
    gradYear = y10;
  } else if (stage === 'CLASS_12' && !isNaN(y12)) {
    gradYear = y12;
  } else if (stage === 'DIPLOMA' && !isNaN(y10)) {
    gradYear = y10 + 3;
  } else if (!isNaN(y12)) {
    const isFourYr = /(b\.?tech|b\.?e\b|b\.?arch|b\.?pharm|mbbs|bds|b\.?des|engineering)/i.test(ugDeg);
    gradYear = y12 + (isFourYr ? 4 : 3) + (hasPg ? 2 : 0);
  }
  if (gradYear && gradYear >= 1995 && gradYear <= 2032) {
    elCy.value = String(gradYear);
    if (typeof onCompletionYearInput === 'function') onCompletionYearInput(elCy.value);
  }
}
window.syncGraduationYearFromSchool = syncGraduationYearFromSchool;

function toggleMiddleNameField(show) {
  const row = document.getElementById('name-email-row');
  const midWrap = document.getElementById('middle-name-wrap');
  const midBtn = document.getElementById('btn-show-middle-name');
  const on = Boolean(show);
  if (midWrap) midWrap.classList.toggle('hidden', !on);
  if (midBtn) midBtn.classList.toggle('hidden', on);
  if (row) {
    row.classList.toggle('sm:grid-cols-4', on);
    row.classList.toggle('sm:grid-cols-3', !on);
  }
}
window.toggleMiddleNameField = toggleMiddleNameField;

function resetConsultationForm() {
  window._gradingManuallyChanged = false;
  window._courseManuallyEdited = false;
  window._targetTaxManuallyEdited = false;
  if (document.getElementById('inp_first_name')) document.getElementById('inp_first_name').value = '';
  if (document.getElementById('inp_middle_name')) document.getElementById('inp_middle_name').value = '';
  toggleMiddleNameField(false);
  if (document.getElementById('inp_last_name')) document.getElementById('inp_last_name').value = '';
  if (document.getElementById('inp_email')) document.getElementById('inp_email').value = '';
  if (document.getElementById('inp_dob')) document.getElementById('inp_dob').value = '';
  ['inp_tenth_year', 'inp_twelfth_year', 'inp_completion_year'].forEach(id => {
    const yEl = document.getElementById(id);
    if (yEl) {
      yEl.value = '';
      if (yEl.dataset) delete yEl.dataset.manualEdit;
    }
  });
  syncDobDropdownsFromIso('');
  onDobChange('');
  if (document.getElementById('inp_country')) document.getElementById('inp_country').value = 'AUTO';
  if (document.getElementById('inp_passport_validity')) {
    document.getElementById('inp_passport_validity').value = '';
    setSelectSelectedStyle(document.getElementById('inp_passport_validity'));
  }
  if (document.getElementById('inp_passport_plan')) {
    document.getElementById('inp_passport_plan').value = '';
    setSelectSelectedStyle(document.getElementById('inp_passport_plan'));
  }
  if (document.getElementById('inp_passport_status')) {
    document.getElementById('inp_passport_status').value = '';
    onPassportStatusChange('');
  }

  [
    'inp_qualification', 'inp_edu_stage', 'inp_board', 'inp_syllabus', 'inp_diploma_spec', 'inp_school_status',
    'inp_ug_field', 'inp_ug_degree', 'inp_ug_spec', 'inp_ug_status',
    'inp_pg_field', 'inp_pg_degree', 'inp_pg_spec', 'inp_pg_status',
    'inp_exp_type', 'inp_work_domain', 'inp_target_field', 'inp_target_degree', 'inp_target_spec',
    'inp_exam_type', 'inp_exam_status', 'inp_aptitude_type', 'inp_aptitude_status',
    'inp_source_of_fund', 'inp_collateral', 'inp_housing', 'inp_marital_status'
  ].forEach(id => {
    const el = document.getElementById(id);
    if (el) {
      el.value = '';
      if (el.tagName === 'SELECT') setSelectSelectedStyle(el);
    }
  });
  const extraWorkDomainsEl = document.getElementById('extra-work-domains-list');
  if (extraWorkDomainsEl) extraWorkDomainsEl.innerHTML = '';

  const chkPg = document.getElementById('chk_has_pg');
  if (chkPg) chkPg.checked = false;
  const coAppSel = document.getElementById('inp_co_applicant_status');
  if (coAppSel) coAppSel.value = 'PARENTS_AVAILABLE';
  const chkSal = document.getElementById('chk_is_salaried');
  if (chkSal) chkSal.checked = false;
  onSalariedToggle(false);
  onCoApplicantChange('PARENTS_AVAILABLE');
  togglePgHistoryBlock(false);
  onCollateralChange('');
  window._lcLinkedUniversity = null;
  const lcSaveStatus = document.getElementById('lc_save_status');
  if (lcSaveStatus) lcSaveStatus.classList.add('hidden');

  const levelSel = document.getElementById('inp_target_level');
  if (levelSel) {
    levelSel.value = '';
    setSelectSelectedStyle(levelSel);
  }
  if (document.getElementById('inp_grading_scheme')) document.getElementById('inp_grading_scheme').value = 'CBSE_95';
  if (document.getElementById('inp_loan_req')) document.getElementById('inp_loan_req').value = 'YES';
  if (document.getElementById('inp_course')) document.getElementById('inp_course').value = '';

  const chipWrapper = document.getElementById('course-suggestions-wrapper');
  if (chipWrapper) chipWrapper.classList.add('hidden');
  const chipContainer = document.getElementById('course-suggestion-chips');
  if (chipContainer) chipContainer.innerHTML = '';

  const courseHint = document.getElementById('course-suggest-hint');
  if (courseHint) {
    courseHint.innerText = 'Type your goal above or pick from list';
    courseHint.className = 'text-[11px] font-medium text-stone-400 whitespace-nowrap truncate';
  }
  if (document.getElementById('inp_target_intake')) {
    document.getElementById('inp_target_intake').value = 'FALL|2027';
  }
  syncEducationVisibility();

  if (document.getElementById('inp_tenth_pct')) document.getElementById('inp_tenth_pct').value = '';
  if (document.getElementById('inp_twelfth_pct')) document.getElementById('inp_twelfth_pct').value = '';
  if (document.getElementById('inp_diploma_pct')) document.getElementById('inp_diploma_pct').value = '';
  if (document.getElementById('inp_ug_pct')) {
    document.getElementById('inp_ug_pct').value = '';
    onUgInput('');
  }
  if (document.getElementById('inp_completion_year')) {
    document.getElementById('inp_completion_year').value = '';
    onCompletionYearInput('');
  }
  if (document.getElementById('inp_total_backlogs')) document.getElementById('inp_total_backlogs').value = '0';
  if (document.getElementById('inp_active_backlogs')) document.getElementById('inp_active_backlogs').value = '0';
  if (document.getElementById('inp_backlogs')) document.getElementById('inp_backlogs').value = '0';
  if (typeof syncBacklogControls === 'function') syncBacklogControls('init');

  if (document.getElementById('inp_work_exp')) {
    document.getElementById('inp_work_exp').value = '0';
    onWorkExpInput(0);
  }
  if (document.getElementById('inp_career')) document.getElementById('inp_career').value = '';
  syncCareerGateForCourse();

  if (document.getElementById('inp_ielts')) document.getElementById('inp_ielts').value = '';
  if (document.getElementById('inp_subscore')) document.getElementById('inp_subscore').value = '';
  if (document.getElementById('inp_exam_date')) document.getElementById('inp_exam_date').value = '';
  if (typeof syncEnglishDetailVisibility === 'function') syncEnglishDetailVisibility(false);
  if (typeof updateExamValidityBadge === 'function') updateExamValidityBadge('eng');
  if (document.getElementById('inp_gre')) document.getElementById('inp_gre').value = '';
  if (document.getElementById('inp_gre_quant')) document.getElementById('inp_gre_quant').value = '';
  if (document.getElementById('inp_aptitude_date')) document.getElementById('inp_aptitude_date').value = '';
  if (typeof updateExamValidityBadge === 'function') updateExamValidityBadge('apt');
  const extraWrap = document.getElementById('extra-tests-list');
  if (extraWrap) extraWrap.innerHTML = '';
  if (typeof toggleAdvancedTaxonomyFields === 'function') toggleAdvancedTaxonomyFields(false);
  if (typeof toggleUgFieldWrap === 'function') toggleUgFieldWrap(false);

  if (document.getElementById('inp_budget')) document.getElementById('inp_budget').value = '';
  if (document.getElementById('inp_budget_slider')) document.getElementById('inp_budget_slider').value = 2500000;
  const bHint = document.getElementById('budget-hint');
  if (bHint) bHint.innerText = 'Enter amount in INR';
  if (typeof updateBudgetChips === 'function') updateBudgetChips(0);

  const returnBtn = document.getElementById('btn-return-dossier');
  if (returnBtn) returnBtn.classList.add('hidden');
  const statusHint = document.getElementById('intake-desk-status-hint');
  if (statusHint) statusHint.innerText = 'Fill out all required fields (*)';
  const submitBtn = document.getElementById('btn-submit-form');
  if (submitBtn) {
    submitBtn.innerHTML = `<span>Find Matching Universities</span><svg class="w-4 h-4" fill="none" stroke="currentColor" viewBox="0 0 24 24"><path stroke-linecap="round" stroke-linejoin="round" stroke-width="2.5" d="M13 7l5 5m0 0l-5 5m5-5H6"></path></svg>`;
  }

  document.querySelectorAll('.archetype-btn').forEach(b => b.classList.remove('active'));
  if (typeof goWizardStep === 'function') goWizardStep(1, false);
  showToast('Form Cleared', 'Form is ready for new student details.');
}

function matchSelectOptionBest(selectId, queryStr) {
  const sel = document.getElementById(selectId);
  if (!sel || !queryStr) return '';
  const q = String(queryStr).trim().toLowerCase();
  const opts = Array.from(sel.options).filter(o => o.value);
  let hit = opts.find(o => o.value.toLowerCase() === q);
  if (!hit) hit = opts.find(o => o.value.toLowerCase().includes(q) || q.includes(o.value.toLowerCase()));
  if (hit) {
    sel.value = hit.value;
    setSelectSelectedStyle(sel);
    return hit.value;
  }
  return '';
}

function mapBackendStatusToUi(status) {
  const s = String(status || '').toUpperCase();
  if (s === 'COMPLETED') return 'COMPLETED';
  if (s === 'BOOKED' || s === 'PLANNED' || s === 'RETAKING') return s === 'RETAKING' ? 'RETAKING' : 'PLANNED';
  if (s === 'NOT_ATTEMPTED' || s === 'WAIVER_NA' || s === 'EXEMPTED') return 'WAIVER_NA';
  return '';
}

window._formSnapshotByStudent = window._formSnapshotByStudent || {};

function captureFormSnapshot() {
  const form = document.getElementById('intake-form');
  if (!form) return null;
  const fields = {};
  form.querySelectorAll('input[id], select[id], textarea[id]').forEach(el => {
    if (!el.id || el.type === 'file') return;
    fields[el.id] = el.type === 'checkbox' ? Boolean(el.checked) : el.value;
  });
  const extraRows = Array.from(document.querySelectorAll('#extra-tests-list > div')).map(row => ({
    type: row.querySelector('.extra-exam-type')?.value || '',
    status: row.querySelector('.extra-exam-status')?.value || '',
    score: row.querySelector('.extra-exam-score')?.value || '',
    quant: row.querySelector('.extra-exam-quant')?.value || '',
    date: row.querySelector('.extra-exam-date')?.value || ''
  }));
  const extraWorkRows = Array.from(document.querySelectorAll('#extra-work-domains-list > div')).map(row => ({
    months: row.querySelector('.extra-work-months-input')?.value || '',
    jobType: row.querySelector('.extra-work-type-select')?.value || '',
    domain: row.querySelector('.extra-work-domain-select')?.value || ''
  }));
  return {
    fields,
    extraRows,
    extraWorkRows,
    flags: {
      grading: Boolean(window._gradingManuallyChanged),
      course: Boolean(window._courseManuallyEdited),
      tax: Boolean(window._targetTaxManuallyEdited)
    }
  };
}

function restoreFormSnapshot(snap) {
  if (!snap || !snap.fields) return false;
  const f = snap.fields;
  const setVal = (id, v) => {
    const el = document.getElementById(id);
    if (!el || v === undefined || v === null) return;
    if (el.type === 'checkbox') el.checked = Boolean(v);
    else el.value = String(v);
    if (el.tagName === 'SELECT') setSelectSelectedStyle(el);
  };

  setVal('inp_first_name', f.inp_first_name);
  setVal('inp_middle_name', f.inp_middle_name);
  setVal('inp_last_name', f.inp_last_name);
  setVal('inp_email', f.inp_email);
  setVal('inp_marital_status', f.inp_marital_status);
  setVal('inp_dob', f.inp_dob);
  setVal('inp_dob_day', f.inp_dob_day);
  setVal('inp_dob_month', f.inp_dob_month);
  setVal('inp_dob_year', f.inp_dob_year);
  if (f.inp_dob) {
    if (typeof syncDobDropdownsFromIso === 'function') syncDobDropdownsFromIso(f.inp_dob);
    if (typeof onDobChange === 'function') onDobChange(f.inp_dob);
  }
  setVal('inp_country', f.inp_country);
  setVal('inp_passport_status', f.inp_passport_status);
  if (f.inp_passport_status) onPassportStatusChange(f.inp_passport_status);
  setVal('inp_passport_validity', f.inp_passport_validity);
  setVal('inp_passport_plan', f.inp_passport_plan);

  setVal('inp_edu_stage', f.inp_edu_stage);
  setVal('inp_target_level', f.inp_target_level);
  syncEducationVisibility();
  if (typeof onEducationDropdownChange === 'function') onEducationDropdownChange();

  if (f.chk_has_pg !== undefined) {
    const chk = document.getElementById('chk_has_pg');
    if (chk) chk.checked = Boolean(f.chk_has_pg);
    if (typeof togglePgHistoryBlock === 'function') togglePgHistoryBlock(Boolean(f.chk_has_pg));
  }
  if (f.chk_double_masters !== undefined) {
    const chkDm = document.getElementById('chk_double_masters');
    if (chkDm) chkDm.checked = Boolean(f.chk_double_masters);
    if (typeof toggleDoubleMastersBlock === 'function') toggleDoubleMastersBlock(Boolean(f.chk_double_masters));
  }

  [
    'inp_board', 'inp_syllabus', 'inp_diploma_spec', 'inp_school_status',
    'inp_tenth_pct', 'inp_tenth_year', 'inp_twelfth_pct', 'inp_twelfth_year', 'inp_diploma_pct',
    'inp_ug_field', 'inp_ug_degree', 'inp_ug_spec', 'inp_ug_status', 'inp_grading_scheme', 'inp_ug_pct',
    'inp_pg_field', 'inp_pg_degree', 'inp_pg_spec', 'inp_pg_status', 'inp_pg_pct', 'inp_pg_year',
    'inp_pg2_field', 'inp_pg2_degree', 'inp_pg2_spec', 'inp_pg2_status', 'inp_pg2_pct', 'inp_pg2_year',
    'inp_completion_year', 'inp_total_backlogs', 'inp_active_backlogs', 'inp_backlogs',
    'inp_work_exp', 'inp_exp_type', 'inp_work_domain'
  ].forEach(id => {
    if (id === 'inp_ug_degree' && f[id]) {
      setVal(id, f[id]);
      if (typeof onUgDegreePicked === 'function') onUgDegreePicked(f[id], true);
    } else if (id === 'inp_pg_degree' && f[id]) {
      setVal(id, f[id]);
      if (typeof onPgDegreePicked === 'function') onPgDegreePicked(f[id], true);
    } else {
      setVal(id, f[id]);
    }
  });
  if (typeof onUgInput === 'function' && f.inp_ug_pct) onUgInput(f.inp_ug_pct);
  if (typeof onCompletionYearInput === 'function' && f.inp_completion_year) onCompletionYearInput(f.inp_completion_year);
  if (typeof syncBacklogControls === 'function') syncBacklogControls('init');
  if (typeof onWorkExpInput === 'function') onWorkExpInput(f.inp_work_exp || 0);
  setVal('inp_exp_type', f.inp_exp_type);
  setVal('inp_work_domain', f.inp_work_domain);
  const extraWorkDomainsEl = document.getElementById('extra-work-domains-list');
  if (extraWorkDomainsEl) {
    extraWorkDomainsEl.innerHTML = '';
    const savedWorkRows = Array.isArray(snap.extraWorkRows) ? snap.extraWorkRows : snap.extraWorkDomains;
    if (Array.isArray(savedWorkRows) && typeof addWorkExpDomainRow === 'function') {
      savedWorkRows.forEach(item => addWorkExpDomainRow(item));
    }
  }

  if (typeof renderStep3DomainOptions === 'function') renderStep3DomainOptions(f.inp_target_level);
  setVal('inp_career', f.inp_career);
  if (typeof onCareerGoalInput === 'function' && f.inp_career) onCareerGoalInput(f.inp_career);
  setVal('inp_target_field', f.inp_target_field);
  setVal('inp_target_degree', f.inp_target_degree);
  setVal('inp_target_spec', f.inp_target_spec);
  if (typeof onTargetTaxonomyChange === 'function' && (f.inp_target_field || f.inp_target_degree || f.inp_target_spec)) {
    onTargetTaxonomyChange();
  }
  setVal('inp_course', f.inp_course);
  setVal('inp_target_intake', f.inp_target_intake);

  setVal('inp_exam_type', f.inp_exam_type);
  setVal('inp_exam_status', f.inp_exam_status);
  setVal('inp_ielts', f.inp_ielts);
  setVal('inp_exam_date', f.inp_exam_date);
  if (typeof onPrimaryEnglishInput === 'function') onPrimaryEnglishInput();
  if (typeof updateExamValidityBadge === 'function') updateExamValidityBadge('eng');

  setVal('inp_aptitude_type', f.inp_aptitude_type);
  setVal('inp_aptitude_status', f.inp_aptitude_status);
  setVal('inp_gre', f.inp_gre);
  setVal('inp_gre_quant', f.inp_gre_quant);
  setVal('inp_aptitude_date', f.inp_aptitude_date);
  if (typeof onAptitudeInputChange === 'function') onAptitudeInputChange();
  if (typeof updateExamValidityBadge === 'function') updateExamValidityBadge('apt');

  const extraListEl = document.getElementById('extra-tests-list');
  if (extraListEl) extraListEl.innerHTML = '';
  (snap.extraRows || []).forEach(r => {
    if (typeof addExtraTestRow === 'function') {
      addExtraTestRow({
        exam_type: r.type,
        status: r.status,
        overall_score: r.score,
        score_sub_quant: r.quant !== '' && r.quant != null ? r.quant : null,
        exam_date: r.date
      });
    }
  });

  if (f.inp_budget && typeof setBudgetPreset === 'function') setBudgetPreset(Number(f.inp_budget) || 2500000);
  setVal('inp_source_of_fund', f.inp_source_of_fund);
  if (f.inp_source_of_fund && typeof onSourceOfFundChange === 'function') onSourceOfFundChange(f.inp_source_of_fund);
  setVal('inp_funding_detail', f.inp_funding_detail);
  setVal('inp_collateral', f.inp_collateral);
  if (typeof onCollateralChange === 'function') onCollateralChange(f.inp_collateral || '');
  if (f.inp_co_applicant_status) {
    setVal('inp_co_applicant_status', f.inp_co_applicant_status);
    if (typeof onCoApplicantChange === 'function') onCoApplicantChange(f.inp_co_applicant_status);
  }
  if (f.chk_is_salaried !== undefined) {
    const chkSal = document.getElementById('chk_is_salaried');
    if (chkSal) chkSal.checked = Boolean(f.chk_is_salaried);
    if (typeof onSalariedToggle === 'function') onSalariedToggle(Boolean(f.chk_is_salaried));
  }
  setVal('inp_monthly_salary_inr', f.inp_monthly_salary_inr);
  setVal('inp_housing', f.inp_housing);

  window._gradingManuallyChanged = Boolean(snap.flags?.grading);
  window._courseManuallyEdited = Boolean(snap.flags?.course);
  window._targetTaxManuallyEdited = Boolean(snap.flags?.tax);
  return true;
}

function detectQualificationLevel(qualStr) {
  const q = String(qualStr || '').toLowerCase().trim();
  if (!q) return 'UG';
  if (/\b(master|masters|mba|mca|m\.tech|mtech|m\.sc|msc|m\.com|mcom|ma|llm|mph|phd|doctorate|post\s*graduate|pg)\b/i.test(q)) {
    return 'PG';
  }
  if (/\b(bachelor|bachelors|b\.tech|btech|b\.e|b\.sc|bsc|b\.com|bcom|bba|bca|llb|mbbs|bds|b\.arch|barch|b\.pharm|undergraduate)\b/i.test(q)) {
    return 'UG';
  }
  if (/\b(10th|sslc|ssc|matric)\b/i.test(q)) return 'CLASS_10';
  if (/\bdiploma\b/i.test(q)) return 'DIPLOMA';
  if (/\b(12th|pu|puc|hsc|intermediate|higher secondary|a-level|ib diploma)\b/i.test(q) || q.includes('ib ')) {
    return 'CLASS_12';
  }
  return 'UG';
}
window.detectQualificationLevel = detectQualificationLevel;

function populateFormFromStudent(student) {
  if (!student) return;

  let snap = window._formSnapshotByStudent?.[student.id] || null;
  if (!snap && student.id) {
    try {
      const raw = (typeof sessionStorage !== 'undefined' && sessionStorage.getItem(`lo_form_snap_${student.id}`))
        || (typeof localStorage !== 'undefined' && localStorage.getItem(`lo_form_snap_${student.id}`));
      if (raw) snap = JSON.parse(raw);
    } catch (_) { }
  }

  // Always hydrate authoritative DB fields first, then overlay UI-only snapshot fields below.

  const fullFirst = (student.first_name || '').trim();
  const firstParts = fullFirst.split(/\s+/);
  if (document.getElementById('inp_first_name')) document.getElementById('inp_first_name').value = firstParts[0] || '';
  if (document.getElementById('inp_middle_name')) {
    const midVal = firstParts.slice(1).join(' ');
    document.getElementById('inp_middle_name').value = midVal;
    toggleMiddleNameField(Boolean(midVal));
  }
  if (document.getElementById('inp_last_name')) document.getElementById('inp_last_name').value = student.last_name || '';
  if (document.getElementById('inp_email')) document.getElementById('inp_email').value = student.email || '';
  if (document.getElementById('inp_marital_status')) {
    const msVal = (student.marital_status || 'SINGLE').toUpperCase();
    document.getElementById('inp_marital_status').value = msVal;
    setSelectSelectedStyle(document.getElementById('inp_marital_status'));
    pickMaritalStatusCard(msVal);
  }
  ['inp_tenth_year', 'inp_twelfth_year', 'inp_completion_year'].forEach(id => {
    const yEl = document.getElementById(id);
    if (yEl) {
      yEl.value = '';
      if (yEl.dataset) delete yEl.dataset.manualEdit;
    }
  });
  if (document.getElementById('inp_dob')) {
    let dobVal = student.date_of_birth ? String(student.date_of_birth).slice(0, 10) : '';
    if (!dobVal && snap?.fields) {
      if (snap.fields.inp_dob) {
        dobVal = String(snap.fields.inp_dob).slice(0, 10);
      } else if (snap.fields.inp_dob_year && snap.fields.inp_dob_month && snap.fields.inp_dob_day) {
        dobVal = `${snap.fields.inp_dob_year}-${snap.fields.inp_dob_month}-${snap.fields.inp_dob_day}`;
      }
    }
    document.getElementById('inp_dob').value = dobVal;
    syncDobDropdownsFromIso(dobVal);
    onDobChange(dobVal);
  }
  if (document.getElementById('inp_country')) document.getElementById('inp_country').value = 'AUTO';
  const pStat = (student.passport_status && student.passport_status !== 'UNKNOWN') ? student.passport_status : '';
  if (document.getElementById('inp_passport_validity')) {
    document.getElementById('inp_passport_validity').value = pStat === 'VALID' ? (student.passport_validity || '') : '';
    setSelectSelectedStyle(document.getElementById('inp_passport_validity'));
  }
  if (document.getElementById('inp_passport_plan')) {
    document.getElementById('inp_passport_plan').value = pStat === 'NOT_AVAILABLE' ? (student.passport_validity || '') : '';
    setSelectSelectedStyle(document.getElementById('inp_passport_plan'));
  }
  if (document.getElementById('inp_passport_status')) {
    document.getElementById('inp_passport_status').value = pStat;
    onPassportStatusChange(pStat);
  }

  const acad = student.academics || {};
  const pref = student.preferences || {};
  const highQ = (acad.highest_qualification || '').toLowerCase();
  const prefC = (pref.preferred_course || '').toLowerCase();
  const detStage = detectQualificationLevel(highQ);
  const is10th = detStage === 'CLASS_10';
  const isDip = detStage === 'DIPLOMA';
  const is12th = detStage === 'CLASS_12';
  const isPgStage = detStage === 'PG';
  const isPhdTarget = prefC.includes('phd') || prefC.includes('ph.d') || prefC.includes('doctor') || prefC.includes('dphil');
  const isMbaTarget = prefC.includes('mba') || prefC.includes('master of business administration');
  const isDipTarget = !isPhdTarget && !isMbaTarget && prefC.includes('diploma');
  const isUgTarget = !isPhdTarget && !isMbaTarget && !isDipTarget && (is10th || is12th || isDip) && !(prefC.startsWith('m') || prefC.includes('master'));

  const eduStage = is10th ? 'CLASS_10' : (isDip ? 'DIPLOMA' : (is12th ? 'CLASS_12' : (isPgStage ? 'PG' : 'UG')));
  const uiLevel = isPhdTarget ? 'PHD' : (isMbaTarget ? 'PG' : (isDipTarget ? 'DIPLOMA' : (isUgTarget ? 'UG' : 'PG')));
  if (document.getElementById('inp_edu_stage')) {
    document.getElementById('inp_edu_stage').value = eduStage;
    setSelectSelectedStyle(document.getElementById('inp_edu_stage'));
  }
  if (document.getElementById('inp_target_level')) {
    document.getElementById('inp_target_level').value = uiLevel;
    setSelectSelectedStyle(document.getElementById('inp_target_level'));
  }
  syncEducationVisibility();
  if (typeof renderStep3DomainOptions === 'function') renderStep3DomainOptions(uiLevel);

  matchSelectOptionBest('inp_board', acad.highest_qualification);
  if (is12th || eduStage === 'UG' || eduStage === 'PG') {
    matchSelectOptionBest('inp_syllabus', acad.stream_specialisation);
  }
  if (isDip) {
    matchSelectOptionBest('inp_diploma_spec', acad.stream_specialisation);
    if (document.getElementById('inp_diploma_pct')) document.getElementById('inp_diploma_pct').value = acad.undergraduate_percentage || '';
  }
  if (is10th || is12th || isDip) {
    if (document.getElementById('inp_school_status')) {
      const cy = parseInt(acad.completion_year) || 2025;
      const savedSt = (acad.academic_status || '').toUpperCase();
      const detLow = (acad.work_experience_details || '').toLowerCase();
      const isPurs = savedSt ? (savedSt === 'PURSUING') : (detLow.includes(': pursuing') ? true : (detLow.includes(': completed') ? false : cy > new Date().getFullYear()));
      document.getElementById('inp_school_status').value = isPurs ? 'Pursuing' : 'Completed';
      setSelectSelectedStyle(document.getElementById('inp_school_status'));
    }
  } else {
    matchSelectOptionBest('inp_ug_degree', acad.highest_qualification);
    if (typeof onUgDegreePicked === 'function') {
      onUgDegreePicked(document.getElementById('inp_ug_degree')?.value || '', true);
    }
    matchSelectOptionBest('inp_ug_spec', acad.stream_specialisation);
    if (document.getElementById('inp_ug_status')) {
      const cy = parseInt(acad.completion_year) || 2025;
      const savedSt = (acad.academic_status || '').toUpperCase();
      const detLow = (acad.work_experience_details || '').toLowerCase();
      const isPurs = savedSt ? (savedSt === 'PURSUING') : (detLow.includes(': pursuing') ? true : (detLow.includes(': completed') ? false : cy > new Date().getFullYear()));
      document.getElementById('inp_ug_status').value = isPurs ? 'Pursuing' : 'Completed';
      setSelectSelectedStyle(document.getElementById('inp_ug_status'));
    }
  }
  onEducationDropdownChange();

  if (document.getElementById('inp_tenth_pct')) document.getElementById('inp_tenth_pct').value = acad.tenth_percentage || '';
  if (document.getElementById('inp_twelfth_pct')) document.getElementById('inp_twelfth_pct').value = acad.twelfth_percentage || '';
  if (document.getElementById('inp_ug_pct')) {
    const hasSavedGpa = !isUgTarget && acad.undergraduate_gpa != null && Number(acad.undergraduate_gpa) > 0;
    const ugVal = isUgTarget
      ? (acad.twelfth_percentage || acad.tenth_percentage || '')
      : (hasSavedGpa ? acad.undergraduate_gpa : (acad.undergraduate_percentage || ''));
    const schemeSel = document.getElementById('inp_grading_scheme');
    if (schemeSel) {
      if (hasSavedGpa) {
        const sc = Number(acad.undergraduate_scale || 10.0);
        const pctNum = Number(acad.undergraduate_percentage || 0);
        const gpaNum = Number(acad.undergraduate_gpa);
        if (sc === 4.0) schemeSel.value = 'SCALE_4';
        else if (sc === 5.0) schemeSel.value = 'SCALE_5';
        else if (pctNum > 0 && Math.abs(pctNum - gpaNum * 10.0) < 0.2) schemeSel.value = 'DIRECT_10';
        else schemeSel.value = 'CBSE_95';
        window._gradingManuallyChanged = true;
      } else if (ugVal !== '' && Number(ugVal) > 10.0) {
        schemeSel.value = 'PERCENTAGE';
        window._gradingManuallyChanged = true;
      } else {
        schemeSel.value = 'CBSE_95';
        window._gradingManuallyChanged = false;
      }
      setSelectSelectedStyle(schemeSel);
    }
    document.getElementById('inp_ug_pct').value = ugVal;
    if (typeof onUgInput === 'function') onUgInput(ugVal);
  }
  if (document.getElementById('inp_completion_year')) {
    const cyVal = acad.completion_year || 2025;
    document.getElementById('inp_completion_year').value = cyVal;
    if (typeof onCompletionYearInput === 'function') onCompletionYearInput(cyVal);
  }
  // Ensure 10th/12th pass years are populated even if DOB was null in legacy DB records
  const el10 = document.getElementById('inp_tenth_year');
  const el12 = document.getElementById('inp_twelfth_year');
  const cyNum = parseInt(acad.completion_year, 10);
  if (el10 && !el10.value) {
    if (snap?.fields?.inp_tenth_year) {
      el10.value = String(snap.fields.inp_tenth_year);
    } else if (!isNaN(cyNum) && cyNum >= 1995 && cyNum <= 2032) {
      if (is10th) el10.value = String(cyNum);
      else if (is12th) el10.value = String(cyNum - 2);
      else el10.value = String(cyNum - (highQ.includes('b.tech') || highQ.includes('b.e') ? 6 : 5));
    }
  }
  if (el12 && !el12.value) {
    if (snap?.fields?.inp_twelfth_year) {
      el12.value = String(snap.fields.inp_twelfth_year);
    } else if (!isNaN(cyNum) && cyNum >= 1997 && cyNum <= 2032 && !is10th) {
      if (is12th) el12.value = String(cyNum);
      else el12.value = String(cyNum - (highQ.includes('b.tech') || highQ.includes('b.e') ? 4 : 3));
    }
  }
  if (typeof onSchoolPassYearChange === 'function') onSchoolPassYearChange();

  const totBacklogs = acad.total_backlogs_history != null ? acad.total_backlogs_history : 0;
  const actBacklogs = acad.active_backlogs != null ? acad.active_backlogs : 0;
  const effectiveTotal = Math.max(totBacklogs, actBacklogs);
  const clearedOnly = Math.max(0, effectiveTotal - actBacklogs);
  if (document.getElementById('inp_total_backlogs')) document.getElementById('inp_total_backlogs').value = effectiveTotal;
  if (document.getElementById('inp_active_backlogs')) document.getElementById('inp_active_backlogs').value = actBacklogs;
  if (document.getElementById('inp_backlogs')) document.getElementById('inp_backlogs').value = clearedOnly;
  toggleSimpleBacklogs(effectiveTotal > 0 || actBacklogs > 0);
  syncBacklogControls('init');

  const workMonths = acad.work_experience_months || 0;
  const extraDomainsList = document.getElementById('extra-work-domains-list');
  if (extraDomainsList) extraDomainsList.innerHTML = '';
  const primaryDomainEl = document.getElementById('inp_work_domain');
  if (primaryDomainEl) { primaryDomainEl.value = ''; setSelectSelectedStyle(primaryDomainEl); }

  let restoredWorkRows = [];
  if (acad.work_experience_details) {
    const entMatch = String(acad.work_experience_details).match(/Entries:\s*([^|]+)/i);
    if (entMatch && entMatch[1]) {
      restoredWorkRows = entMatch[1].split(',').map(tok => {
        const idx = tok.lastIndexOf(':');
        if (idx === -1) return null;
        const jType = tok.slice(0, idx).trim();
        const mo = Math.max(0, parseInt(tok.slice(idx + 1).replace(/[^0-9]/g, ''), 10) || 0);
        return { jobType: jType === 'Unspecified' ? '' : jType, months: mo };
      }).filter(Boolean);
    }
    const domMatch = String(acad.work_experience_details).match(/Domains:\s*([^|]+)/i);
    let parsedDomains = [];
    if (domMatch && domMatch[1]) {
      const rawDom = domMatch[1].trim();
      if (rawDom.includes(';')) {
        parsedDomains = rawDom.split(';').map(s => s.trim()).filter(Boolean);
      } else {
        // Legacy comma-joined rows: match known dropdown options longest-first so "Computer Science, Data & IT" stays 1 domain
        const optTexts = primaryDomainEl
          ? Array.from(primaryDomainEl.options).map(o => (o.value || o.text || '').trim()).filter(Boolean).sort((a, b) => b.length - a.length)
          : [];
        let rem = rawDom;
        const matched = [];
        for (let guard = 0; guard < 12 && rem.trim(); guard++) {
          const remTrim = rem.trim().replace(/^,\s*/, '');
          const hit = optTexts.find(t => remTrim.toLowerCase().startsWith(t.toLowerCase()));
          if (hit) {
            matched.push(hit);
            rem = remTrim.slice(hit.length);
          } else {
            const nextComma = remTrim.indexOf(',');
            if (nextComma === -1) {
              matched.push(remTrim);
              rem = '';
            } else {
              matched.push(remTrim.slice(0, nextComma).trim());
              rem = remTrim.slice(nextComma + 1);
            }
          }
        }
        parsedDomains = matched.filter(Boolean);
      }
    }

    const primaryMo = restoredWorkRows.length ? restoredWorkRows[0].months : workMonths;
    if (document.getElementById('inp_work_exp')) {
      document.getElementById('inp_work_exp').value = primaryMo;
      onWorkExpInput(primaryMo);
    }
    if (restoredWorkRows.length && restoredWorkRows[0].jobType) {
      matchSelectOptionBest('inp_exp_type', restoredWorkRows[0].jobType);
    } else {
      matchSelectOptionBest('inp_exp_type', acad.work_experience_details);
    }
    if (parsedDomains[0] && primaryDomainEl) {
      matchSelectOptionBest('inp_work_domain', parsedDomains[0]);
    }
    const extraCount = restoredWorkRows.length > 0
      ? Math.max(0, restoredWorkRows.length - 1)
      : Math.max(0, parsedDomains.length - 1);
    for (let i = 0; i < extraCount; i++) {
      const rw = restoredWorkRows[i + 1] || {};
      const dm = parsedDomains[i + 1] || '';
      if (typeof addWorkExpDomainRow === 'function') {
        addWorkExpDomainRow({ months: rw.months || '', jobType: rw.jobType || '', domain: dm });
      }
    }
  } else if (document.getElementById('inp_work_exp')) {
    document.getElementById('inp_work_exp').value = workMonths;
    onWorkExpInput(workMonths);
    toggleSimpleWorkExp(workMonths > 0);
  }

  const extraListEl = document.getElementById('extra-tests-list');
  if (extraListEl) extraListEl.innerHTML = '';
  ['inp_exam_type', 'inp_exam_status'].forEach(id => {
    const el = document.getElementById(id);
    if (el) { el.value = ''; setSelectSelectedStyle(el); }
  });
  ['inp_ielts', 'inp_exam_date'].forEach(id => {
    const el = document.getElementById(id);
    if (el) el.value = '';
  });

  const exams = student.examinations || [];
  const engTypes = new Set(['IELTS', 'TOEFL', 'PTE', 'DUOLINGO', 'OET']);
  const engExams = exams.filter(e => engTypes.has(normalizeExamNameClient(e.exam_type)));
  const nonEngExams = exams.filter(e => !engTypes.has(normalizeExamNameClient(e.exam_type)));

  const primaryExam = engExams[0] || null;
  if (primaryExam) {
    const isNotAttempted = (primaryExam.status || '').toUpperCase() === 'NOT_ATTEMPTED' && primaryExam.overall_score == null;
    if (document.getElementById('inp_exam_type')) {
      if (isNotAttempted) document.getElementById('inp_exam_type').value = 'Not Taken';
      else matchSelectOptionBest('inp_exam_type', primaryExam.exam_type);
      setSelectSelectedStyle(document.getElementById('inp_exam_type'));
    }
    if (document.getElementById('inp_exam_status')) {
      const uiSt = mapBackendStatusToUi(primaryExam.status);
      document.getElementById('inp_exam_status').value = uiSt;
      setSelectSelectedStyle(document.getElementById('inp_exam_status'));
    }
    if (document.getElementById('inp_ielts')) document.getElementById('inp_ielts').value = primaryExam.overall_score != null ? primaryExam.overall_score : '';
    if (document.getElementById('inp_exam_date')) {
      document.getElementById('inp_exam_date').value = primaryExam.exam_date ? String(primaryExam.exam_date).slice(0, 10) : '';
    }
  } else if (nonEngExams.length > 0 && document.getElementById('inp_exam_type')) {
    document.getElementById('inp_exam_type').value = 'Not Taken';
    setSelectSelectedStyle(document.getElementById('inp_exam_type'));
  }
  if (typeof onPrimaryEnglishInput === 'function') onPrimaryEnglishInput();
  if (typeof updateExamValidityBadge === 'function') updateExamValidityBadge('eng');

  ['inp_aptitude_type', 'inp_aptitude_status'].forEach(id => {
    const el = document.getElementById(id);
    if (el) { el.value = ''; setSelectSelectedStyle(el); }
  });
  ['inp_gre', 'inp_gre_quant', 'inp_aptitude_date'].forEach(id => {
    const el = document.getElementById(id);
    if (el) el.value = '';
  });

  const primaryApt = nonEngExams[0] || null;
  if (primaryApt) {
    if (document.getElementById('inp_aptitude_type')) {
      matchSelectOptionBest('inp_aptitude_type', primaryApt.exam_type);
      setSelectSelectedStyle(document.getElementById('inp_aptitude_type'));
    }
    if (document.getElementById('inp_aptitude_status')) {
      document.getElementById('inp_aptitude_status').value = mapBackendStatusToUi(primaryApt.status);
      setSelectSelectedStyle(document.getElementById('inp_aptitude_status'));
    }
    if (document.getElementById('inp_gre')) document.getElementById('inp_gre').value = primaryApt.overall_score != null ? primaryApt.overall_score : '';
    if (document.getElementById('inp_gre_quant')) document.getElementById('inp_gre_quant').value = primaryApt.score_sub_quant != null ? primaryApt.score_sub_quant : '';
    if (document.getElementById('inp_aptitude_date')) {
      document.getElementById('inp_aptitude_date').value = primaryApt.exam_date ? String(primaryApt.exam_date).slice(0, 10) : '';
    }
  }
  if (typeof onAptitudeInputChange === 'function') onAptitudeInputChange();
  if (typeof updateExamValidityBadge === 'function') updateExamValidityBadge('apt');

  const remainingExams = [...engExams.slice(1), ...nonEngExams.slice(1)];
  remainingExams.forEach(ex => addExtraTestRow(ex));

  if (document.getElementById('inp_career')) {
    const rawCareer = pref.career_objectives || pref.preferred_specialisation || pref.preferred_course || '';
    const cleanedCareer = String(rawCareer).replace(/^(?:CLASS_10|CLASS_12|DIPLOMA|UG|PG):\s*[^|]+\|\s*/gi, '').trim();
    const isOldPlaceholder = workMonths === 0 && cleanedCareer.startsWith('Senior practitioner in ');
    const careerVal = isOldPlaceholder ? '' : cleanedCareer;
    document.getElementById('inp_career').value = careerVal;
    if (careerVal && typeof onCareerGoalInput === 'function') onCareerGoalInput(careerVal);
  }
  const tfSel = document.getElementById('inp_target_field');
  if (tfSel && (pref.preferred_specialisation || pref.preferred_course)) {
    const hintText = `${pref.preferred_specialisation || ''} ${pref.preferred_course || ''}`.toLowerCase();
    let bestField = '';
    if (/\b(computer|data|ai|software|cyber|cloud|it|engineering|mechanical|civil|electrical|aerospace|robotics|science|tech)\b/.test(hintText)) bestField = 'Science and Technology';
    else if (/\b(mba|business|finance|management|accounting|marketing|commerce|econ)\b/.test(hintText)) bestField = 'Commerce and Management';
    else if (/\b(medicine|health|nursing|pharma|bio|life science|public health)\b/.test(hintText)) bestField = 'Medicine and Allied Health Sciences';
    else if (/\b(law|llm|llb|legal)\b/.test(hintText)) bestField = 'Law';
    else if (/\b(design|architecture|media|film|music)\b/.test(hintText)) bestField = 'Performing Arts and Media';
    else if (/\b(arts|humanities|psychology|sociology|history|literature)\b/.test(hintText)) bestField = 'Arts Humanities and Social Sciences';
    else if (/\b(education|teaching)\b/.test(hintText)) bestField = 'Education';
    else if (/\b(hospitality|tourism|hotel|culinary|event)\b/.test(hintText)) bestField = 'Hospitality Tourism and Events';
    if (bestField) {
      matchSelectOptionBest('inp_target_field', bestField);
    }
  }
  if (pref.preferred_course) {
    matchSelectOptionBest('inp_target_degree', pref.preferred_course);
    if (typeof onTargetTaxonomyChange === 'function') onTargetTaxonomyChange();
    const courseInp = document.getElementById('inp_course');
    if (courseInp) courseInp.value = pref.preferred_course;
    if (typeof onCourseTextInput === 'function') onCourseTextInput(pref.preferred_course, false);
  }
  if (pref.preferred_specialisation) {
    matchSelectOptionBest('inp_target_spec', pref.preferred_specialisation);
  }

  const intakeSel = document.getElementById('inp_target_intake');
  if (intakeSel) {
    const sSeason = (pref.target_intake_season || 'FALL').toUpperCase();
    const rawYear = parseInt(pref.target_intake_year) || 2027;
    const sYear = rawYear < 2027 ? 2027 : rawYear;
    const valKey = `${sSeason}|${sYear}`;
    if (!Array.from(intakeSel.options).some(o => o.value === valKey)) {
      const opt = document.createElement('option');
      opt.value = valKey;
      opt.text = `${sSeason.charAt(0) + sSeason.slice(1).toLowerCase()} ${sYear}`;
      intakeSel.appendChild(opt);
    }
    intakeSel.value = valKey;
  }

  // 5. Financials
  const fin = student.financials || {};
  const budget = fin.total_family_budget_inr != null ? fin.total_family_budget_inr : 4000000;
  if (typeof setBudgetPreset === 'function') setBudgetPreset(budget);
  if (document.getElementById('inp_loan_req')) document.getElementById('inp_loan_req').value = fin.loan_required ? 'YES' : 'NO';
  const sfSel = document.getElementById('inp_source_of_fund');
  if (sfSel) {
    const sp = (fin.financial_sponsor || '').toUpperCase();
    sfSel.value = fin.loan_required
      ? (sp === 'MIXED' ? 'Loan + Savings' : 'Education Loan')
      : (sp === 'GOVERNMENT' ? 'Govt / Private Scholarship' : 'Fully Funded');
    setSelectSelectedStyle(sfSel);
    if (typeof onSourceOfFundChange === 'function') onSourceOfFundChange(sfSel.value);
  }
  if (document.getElementById('inp_collateral')) {
    const savedColType = (fin.loan_plan_details?.loan_type || '').toUpperCase();
    const colVal = savedColType === 'FD' ? 'FD' : (fin.has_property_collateral ? 'YES' : 'NO');
    document.getElementById('inp_collateral').value = colVal;
    setSelectSelectedStyle(document.getElementById('inp_collateral'));
    if (typeof onCollateralChange === 'function') onCollateralChange(colVal);
  }

  if (document.getElementById('inp_co_applicant_status')) {
    const coVal = fin.student_co_applicant_status || (fin.is_orphan_applicant ? 'NONE_ORPHAN_OR_INDEPENDENT' : 'PARENTS_AVAILABLE');
    document.getElementById('inp_co_applicant_status').value = coVal;
    setSelectSelectedStyle(document.getElementById('inp_co_applicant_status'));
    if (typeof onCoApplicantChange === 'function') onCoApplicantChange(coVal);
  }
  if (document.getElementById('inp_funding_detail')) {
    const savedDetail = fin.loan_plan_details?.funding_detail || '';
    if (savedDetail) {
      matchSelectOptionBest('inp_funding_detail', savedDetail);
    }
  }

  const pers = student.personal_preferences || {};
  if (document.getElementById('inp_housing')) {
    document.getElementById('inp_housing').value = pers.accommodation_preference || 'PBSA';
    setSelectSelectedStyle(document.getElementById('inp_housing'));
  }

  // Overlay UI-only granularity fields from saved snapshot (without overwriting DB truth with blanks)
  if (snap && snap.fields) {
    const sf = snap.fields;
    const setIfNonEmpty = (id, v) => {
      if (v === undefined || v === null || v === '') return;
      const el = document.getElementById(id);
      if (!el) return;
      if (el.type === 'checkbox') el.checked = Boolean(v);
      else el.value = String(v);
      if (el.tagName === 'SELECT') setSelectSelectedStyle(el);
    };
    setIfNonEmpty('inp_middle_name', sf.inp_middle_name);
    if (sf.inp_middle_name) toggleMiddleNameField(true);
    setIfNonEmpty('inp_board', sf.inp_board);
    setIfNonEmpty('inp_syllabus', sf.inp_syllabus);
    setIfNonEmpty('inp_diploma_spec', sf.inp_diploma_spec);
    setIfNonEmpty('inp_school_status', sf.inp_school_status);
    setIfNonEmpty('inp_tenth_year', sf.inp_tenth_year);
    setIfNonEmpty('inp_twelfth_year', sf.inp_twelfth_year);
    setIfNonEmpty('inp_ug_field', sf.inp_ug_field);
    if (sf.inp_ug_degree) {
      setIfNonEmpty('inp_ug_degree', sf.inp_ug_degree);
      if (typeof onUgDegreePicked === 'function') onUgDegreePicked(sf.inp_ug_degree, true);
    }
    setIfNonEmpty('inp_ug_spec', sf.inp_ug_spec);
    setIfNonEmpty('inp_ug_status', sf.inp_ug_status);
    if (sf.inp_grading_scheme && sf.inp_ug_pct) {
      setIfNonEmpty('inp_grading_scheme', sf.inp_grading_scheme);
      setIfNonEmpty('inp_ug_pct', sf.inp_ug_pct);
    } else if (sf.inp_grading_scheme) {
      const curUgNum = parseFloat(document.getElementById('inp_ug_pct')?.value || '0');
      if (curUgNum > 10 && ['CBSE_95', 'DIRECT_10', 'SCALE_4', 'SCALE_5', 'VTU_NEW', 'VTU_OLD', 'ANNA_KL', 'GTU', 'MUMBAI'].includes(sf.inp_grading_scheme)) {
        if (sf.inp_grading_scheme === 'DIRECT_10' || sf.inp_grading_scheme === 'VTU_NEW' || sf.inp_grading_scheme === 'ANNA_KL') {
          setIfNonEmpty('inp_grading_scheme', sf.inp_grading_scheme);
          setIfNonEmpty('inp_ug_pct', (curUgNum / 10.0).toFixed(2).replace(/\.?0+$/, ''));
        } else {
          setIfNonEmpty('inp_grading_scheme', 'PERCENTAGE');
        }
      } else {
        setIfNonEmpty('inp_grading_scheme', sf.inp_grading_scheme);
      }
    }
    if (sf.chk_has_pg) {
      const chkPg = document.getElementById('chk_has_pg');
      if (chkPg) chkPg.checked = true;
      if (typeof togglePgHistoryBlock === 'function') togglePgHistoryBlock(true);
      ['inp_pg_field', 'inp_pg_degree', 'inp_pg_spec', 'inp_pg_status', 'inp_pg_pct', 'inp_pg_year'].forEach(k => setIfNonEmpty(k, sf[k]));
    }
    if (sf.chk_double_masters) {
      const chkDm = document.getElementById('chk_double_masters');
      if (chkDm) chkDm.checked = true;
      if (typeof toggleDoubleMastersBlock === 'function') toggleDoubleMastersBlock(true);
      ['inp_pg2_field', 'inp_pg2_degree', 'inp_pg2_spec', 'inp_pg2_status', 'inp_pg2_pct', 'inp_pg2_year'].forEach(k => setIfNonEmpty(k, sf[k]));
    }
    setIfNonEmpty('inp_exp_type', sf.inp_exp_type);
    setIfNonEmpty('inp_career', sf.inp_career);
    setIfNonEmpty('inp_target_field', sf.inp_target_field);
    setIfNonEmpty('inp_target_degree', sf.inp_target_degree);
    setIfNonEmpty('inp_target_spec', sf.inp_target_spec);
    if (sf.inp_course) setIfNonEmpty('inp_course', sf.inp_course);
    if (!document.getElementById('inp_gre_quant')?.value) {
      setIfNonEmpty('inp_gre_quant', sf.inp_gre_quant);
    }
    setIfNonEmpty('inp_funding_detail', sf.inp_funding_detail);
    if (sf.chk_is_salaried !== undefined) {
      const chkSal = document.getElementById('chk_is_salaried');
      if (chkSal) chkSal.checked = Boolean(sf.chk_is_salaried);
      if (typeof onSalariedToggle === 'function') onSalariedToggle(Boolean(sf.chk_is_salaried));
    }
    setIfNonEmpty('inp_monthly_salary_inr', sf.inp_monthly_salary_inr);
    if (Array.isArray(snap.extraWorkRows) && snap.extraWorkRows.length > 0 && typeof addWorkExpDomainRow === 'function') {
      const ewd = document.getElementById('extra-work-domains-list');
      if (ewd) {
        ewd.innerHTML = '';
        snap.extraWorkRows.forEach(item => addWorkExpDomainRow(item));
      }
    }
    window._gradingManuallyChanged = Boolean(snap.flags?.grading) || (document.getElementById('inp_grading_scheme')?.value && document.getElementById('inp_grading_scheme').value !== 'CBSE_95');
    window._courseManuallyEdited = Boolean(snap.flags?.course);
    window._targetTaxManuallyEdited = Boolean(snap.flags?.tax);
    if (typeof onUgInput === 'function') onUgInput();
  }

  const returnBtn = document.getElementById('btn-return-dossier');
  if (returnBtn) returnBtn.classList.remove('hidden');

  const statusHint = document.getElementById('intake-desk-status-hint');
  if (statusHint) {
    statusHint.innerHTML = `<span class="text-[#FC7133] font-bold">Editing Student:</span> <strong>${escapeHtml(student.first_name)} ${escapeHtml(student.last_name)}</strong>`;
  }

  const submitBtn = document.getElementById('btn-submit-form');
  if (submitBtn) {
    submitBtn.innerHTML = `<span>Update Details &amp; Find Universities</span><svg class="w-4 h-4" fill="none" stroke="currentColor" viewBox="0 0 24 24"><path stroke-linecap="round" stroke-linejoin="round" stroke-width="2.5" d="M13 7l5 5m0 0l-5 5m5-5H6"></path></svg>`;
  }
  if (typeof goWizardStep === 'function') goWizardStep(1, false);
}
window.populateFormFromStudent = populateFormFromStudent;

function editStudentProfile() {
  if (!currentStudent) {
    showToast('No Active Student', 'Select a student from the directory or create a new consultation.');
    switchNavView('consultation');
    goToStage('INTAKE');
    if (typeof goWizardStep === 'function') goWizardStep(1, false);
    return;
  }
  switchNavView('consultation');
  populateFormFromStudent(currentStudent);
  goToStage('INTAKE');
  if (typeof goWizardStep === 'function') goWizardStep(1, false);
  window.scrollTo({ top: 0, behavior: 'smooth' });
  showToast('Editing Profile', `Loaded profile vectors for ${currentStudent.first_name} ${currentStudent.last_name}`);
}
window.editStudentProfile = editStudentProfile;

function escapeHtml(str) {
  if (!str) return '';
  return String(str)
    .replace(/&/g, '&amp;')
    .replace(/</g, '&lt;')
    .replace(/>/g, '&gt;')
    .replace(/"/g, '&quot;')
    .replace(/'/g, '&#039;');
}

// ==================== STAGE & WORKSPACE MANAGEMENT ====================
function goToStage(stage) {
  currentStage = stage;
  try {
    if (stage && currentStudentId) localStorage.setItem('lo_active_stage', stage);
  } catch (_) { }
  if (stage === 'INTAKE') {
    document.getElementById('stage-intake')?.classList.remove('hidden');
    document.getElementById('stage-dossier')?.classList.add('hidden');
    document.getElementById('persistent-dock')?.classList.add('hidden');
    const hMode = document.getElementById('header-mode-text');
    if (hMode) {
      if (currentStudent) {
        hMode.innerText = 'Editing Profile: ' + currentStudent.first_name + ' ' + currentStudent.last_name;
      } else {
        hMode.innerText = 'Intake Desk';
      }
    }
    const hBtn = document.getElementById('header-btn-text');
    if (hBtn) hBtn.innerText = 'New Consultation';
    window.scrollTo({ top: 0, behavior: 'smooth' });
  } else if (stage === 'DOSSIER') {
    document.getElementById('stage-intake')?.classList.add('hidden');
    document.getElementById('stage-dossier')?.classList.remove('hidden');
    document.getElementById('persistent-dock')?.classList.remove('hidden');
    const name = currentStudent ? (currentStudent.first_name + ' ' + currentStudent.last_name) : 'Dishik Kumar';
    const hMode = document.getElementById('header-mode-text');
    if (hMode) hMode.innerText = 'Active Student: ' + name;
    const hBtn = document.getElementById('header-btn-text');
    if (hBtn) hBtn.innerText = 'New Consultation';

    // Open Matching Colleges drawer by default so students see results right away
    toggleSectionAccordion('matches', true);
    ['swot', 'finances', 'roadmap'].forEach(sec => toggleSectionAccordion(sec, false));

    window.scrollTo({ top: 0, behavior: 'smooth' });
  }
}

function handleHeaderStageClick() {
  if (currentStage === 'DOSSIER') {
    editStudentProfile();
  } else {
    document.getElementById('inp_first_name')?.focus();
    showToast('Consultation Intake', 'Enter student vectors or select a case file.');
  }
}

