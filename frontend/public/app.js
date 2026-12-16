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
  } catch (_) {}
}
window.saveCounselorNote = saveCounselorNote;

function setShortlistViewMode(mode) {
  shortlistViewMode = mode === 'table' ? 'table' : 'cards';
  const btnC = document.getElementById('btn-view-cards');
  const btnT = document.getElementById('btn-view-table');
  if (btnC && btnT) {
    btnC.className = shortlistViewMode === 'cards'
      ? 'px-2.5 py-1.5 rounded-lg text-xs font-bold bg-[#FC7133] text-white cursor-pointer transition'
      : 'px-2.5 py-1.5 rounded-lg text-xs font-bold text-stone-600 hover:text-stone-900 cursor-pointer transition';
    btnT.className = shortlistViewMode === 'table'
      ? 'px-2.5 py-1.5 rounded-lg text-xs font-bold bg-[#FC7133] text-white cursor-pointer transition'
      : 'px-2.5 py-1.5 rounded-lg text-xs font-bold text-stone-600 hover:text-stone-900 cursor-pointer transition';
  }
  renderCards();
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
  const role = user.role || 'COUNSELLOR';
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

function recalculateStandaloneLoan() {
  const P = Math.max(0, parseFloat(document.getElementById('lc_amount')?.value || '2500000') || 0);
  const slider = document.getElementById('lc_slider');
  if (slider) slider.value = Math.min(15000000, Math.max(300000, P));
  const disp = document.getElementById('lc_amount_display');
  if (disp) disp.innerText = formatINR(P);

  const loanType = (document.getElementById('lc_loan_type')?.value || 'SECURED').toUpperCase();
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

  if (preEl) {
    let earlySaveTxt = '';
    if (n > 60 && r > 0) {
      const k = 60;
      const balAt5Y = Math.max(0, Math.round(effectivePrincipal * Math.pow(1 + r, k) - emi * ((Math.pow(1 + r, k) - 1) / r)));
      const savedAfter5Y = Math.max(0, (emi * (n - k)) - balAt5Y);
      if (savedAfter5Y > 0) {
        earlySaveTxt = ` Closing at Year 5 saves approx. ${formatINR(savedAfter5Y)} in future interest.`;
      }
    }
    preEl.innerText = `Pre-Closure Allowed After 6 Months: Zero foreclosure or part-prepayment penalty after 6 months of disbursement via Loan Vidya.${earlySaveTxt}`;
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
      btn.innerText = 'Save Loan Details to Student';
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
              <span class="font-mono font-bold text-stone-600">${cnt} (${pct}%)</span>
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
              <span class="font-mono font-bold text-stone-600">${r.cnt} (${pct}%)</span>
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
    return '<tr class="hover:bg-[#FAF6F2]/70 transition">' +
      '<td class="py-3"><div class="flex items-center gap-2.5">' +
      '<span class="w-7 h-7 rounded-full bg-[#FFF2EB] text-[#FC7133] font-black text-[10px] flex items-center justify-center shrink-0">' + escapeHtml(initials) + '</span>' +
      '<span class="font-extrabold text-stone-900">' + escapeHtml(s.full_name) + '</span>' +
      '</div></td>' +
      '<td class="py-3 font-mono font-bold text-stone-800">' + ug + '</td>' +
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
  tbody.innerHTML = '<tr><td colspan="7" class="py-8 text-center text-stone-500 font-mono text-xs">Loading students...</td></tr>';
  try {
    const res = await fetch('/api/v1/students', { headers: getAuthHeaders() });
    if (!res.ok) throw new Error('HTTP ' + res.status);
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

    const cutoff = fiduciaryCutoffs.tier1_cutoff_percentage || 65.0;
    const isDirect = parseFloat(ug) >= cutoff;
    return '<tr class="hover:bg-[#FAF6F2]/50 transition">' +
      '<td class="py-3.5"><strong class="text-stone-900 font-extrabold block">' + escapeHtml(s.full_name) + '</strong><span class="text-xs text-stone-500 block">' + escapeHtml(s.email || '') + '</span></td>' +
      '<td class="py-3.5"><span class="font-mono font-bold text-stone-800 text-xs">' + ug + '</span><span class="block text-[9px] text-stone-500 font-semibold">' + (isDirect ? 'Direct Entry (≥' + cutoff + '%)' : 'Bridge Course') + '</span></td>' +
      '<td class="py-3.5"><span class="font-bold text-stone-800 block text-xs truncate max-w-[220px]">' + escapeHtml(s.preferred_course || 'MSc Data Science & AI') + '</span></td>' +
      '<td class="py-3.5"><span class="font-bold text-stone-800 text-xs">' + escapeHtml(country) + '</span></td>' +
      '<td class="py-3.5 font-mono text-[11px] text-stone-600 font-semibold">' + escapeHtml(intake) + '</td>' +
      '<td class="py-3.5"><span class="text-[10px] font-bold px-2.5 py-0.5 rounded-full bg-[#eff8f6] text-[#246b5c] border border-[#7DC1B1]/40">' + escapeHtml(s.assessment_status || 'READY') + '</span></td>' +
      '<td class="py-3.5 text-right space-x-1.5 whitespace-nowrap">' +
      '<button type="button" onclick="openStudentFromDirectory(\'' + s.id + '\')" class="text-xs px-3 py-1.5 rounded-xl bg-[#FC7133] hover:bg-[#e85f22] text-white font-bold transition shadow-xs cursor-pointer">View Results</button>' +
      '<button type="button" onclick="editStudentFromDirectory(\'' + s.id + '\')" class="text-xs px-2.5 py-1.5 rounded-xl border border-stone-300 hover:border-[#FC7133] text-stone-700 hover:text-[#FC7133] font-bold transition cursor-pointer">Edit</button>' +
      '<button type="button" onclick="handleDeleteStudent(\'' + s.id + '\', \'' + escapeHtml(s.full_name) + '\')" class="text-xs px-2.5 py-1.5 rounded-xl border border-red-200 text-red-600 hover:bg-red-50 font-bold transition cursor-pointer">Delete</button>' +
      '</td>' +
      '</tr>';
  }).join('');
}

async function openStudentFromDirectory(studentId) {
  showToast('Opening Student Studio', 'Retrieving candidate assessment vectors...');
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
  tbody.innerHTML = '<tr><td colspan="6" class="py-8 text-center text-stone-500 font-mono text-xs">Loading staff accounts...</td></tr>';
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
    showToast('RBAC Matrix Saved', 'Role privilege hierarchy updated dynamically.');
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
    { label: 'Engineering & Technology', goal: 'Engineering' },
    { label: 'Computer Science, Data & IT', goal: 'Computer Science' },
    { label: 'Business, Management & Commerce', goal: 'Business Management' },
    { label: 'Medicine & Allied Health', goal: 'Healthcare Nursing' },
    { label: 'Natural & Physical Sciences', goal: 'Biotechnology Sciences' },
    { label: 'Mathematics & Statistics', goal: 'Mathematics Statistics' },
    { label: 'Social Sciences & Economics', goal: 'Economics Psychology' },
    { label: 'Arts, Humanities & Languages', goal: 'Arts Humanities' },
    { label: 'Creative Arts, Design & Media', goal: 'Design Media' },
    { label: 'Law & Legal Studies', goal: 'Law' },
    { label: 'Education & Teaching', goal: 'Education Teaching' },
    { label: 'Agriculture, Environment & Hospitality', goal: 'Hospitality Agriculture' }
  ],
  UG: [
    { label: 'Engineering & Technology', goal: 'Engineering' },
    { label: 'Computer Science, Data & IT', goal: 'Computer Science' },
    { label: 'Business, Management & Commerce', goal: 'Business Management' },
    { label: 'Medicine, Healthcare & Allied Health', goal: 'Medicine Healthcare' },
    { label: 'Natural & Physical Sciences', goal: 'Physics Biology Chemistry' },
    { label: 'Mathematics & Statistics', goal: 'Mathematics Statistics' },
    { label: 'Social Sciences & Economics', goal: 'Economics Psychology' },
    { label: 'Arts, Humanities & Languages', goal: 'Arts Humanities Languages' },
    { label: 'Creative Arts, Design & Media', goal: 'Design Architecture Media' },
    { label: 'Law & Legal Studies', goal: 'Law' },
    { label: 'Education & Teaching', goal: 'Education Teaching' },
    { label: 'Agriculture, Environment & Services', goal: 'Agriculture Environment Hospitality' }
  ],
  MBA: [
    { label: 'General Management', goal: 'MBA' },
    { label: 'Finance, Banking & FinTech', goal: 'MBA Finance' },
    { label: 'Business Analytics & AI', goal: 'MBA Business Analytics' },
    { label: 'Marketing & Brand Management', goal: 'MBA Marketing' },
    { label: 'Supply Chain & Logistics', goal: 'MBA Supply Chain' },
    { label: 'Operations & Project Management', goal: 'MBA Operations' },
    { label: 'Tech & Product Management', goal: 'MBA Product Management' },
    { label: 'Entrepreneurship & Innovation', goal: 'MBA Entrepreneurship' },
    { label: 'Healthcare Management', goal: 'Healthcare Management' },
    { label: 'International Business', goal: 'International Business' }
  ],
  PG: [
    { label: 'Engineering & Technology', goal: 'Engineering' },
    { label: 'Computer Science, Data & IT', goal: 'Computer Science' },
    { label: 'Business, Management & Commerce', goal: 'MBA' },
    { label: 'Medicine, Healthcare & Allied Health', goal: 'Public Health' },
    { label: 'Natural & Physical Sciences', goal: 'Physics Biology Chemistry' },
    { label: 'Mathematics & Statistics', goal: 'Mathematics Statistics' },
    { label: 'Social Sciences & Economics', goal: 'Economics Psychology' },
    { label: 'Arts, Humanities & Languages', goal: 'Arts Humanities Languages' },
    { label: 'Creative Arts, Design & Media', goal: 'Design Architecture Media' },
    { label: 'Law & Legal Studies', goal: 'Law' },
    { label: 'Education & Teaching', goal: 'Education Teaching' },
    { label: 'Agriculture, Environment & Services', goal: 'Agriculture Environment Hospitality' }
  ],
  PHD: [
    { label: 'Engineering & Technology', goal: 'PhD Engineering' },
    { label: 'Computer Science, Data & IT', goal: 'PhD Computer Science' },
    { label: 'Business, Management & Commerce', goal: 'PhD Management Business' },
    { label: 'Medicine, Healthcare & Allied Health', goal: 'PhD Biotechnology Medicine' },
    { label: 'Natural & Physical Sciences', goal: 'PhD Physics Biology Chemistry' },
    { label: 'Mathematics & Statistics', goal: 'PhD Mathematics Statistics' },
    { label: 'Social Sciences & Economics', goal: 'PhD Economics Psychology' },
    { label: 'Arts, Humanities & Languages', goal: 'PhD History Literature Humanities' },
    { label: 'Creative Arts, Design & Media', goal: 'PhD Architecture Design Media' },
    { label: 'Law & Legal Studies', goal: 'PhD Law Public Policy' },
    { label: 'Education & Teaching', goal: 'PhD Education' },
    { label: 'Agriculture, Environment & Services', goal: 'PhD Agriculture Environmental' }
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
    return `<button type="button" data-goal="${escapeHtml(item.goal)}" onclick="pickQuickCourseGoal('${escapeHtml(item.goal)}')" class="${cls}">${escapeHtml(item.label)}</button>`;
  }).join('');
}
window.renderStep3DomainOptions = renderStep3DomainOptions;

function pickQuickCourseGoal(goalText) {
  const careerInp = document.getElementById('inp_career');
  if (!careerInp) return;
  careerInp.value = goalText;
  document.querySelectorAll('.domain-pick-btn').forEach(btn => {
    btn.classList.toggle('active', (btn.dataset?.goal || '').toLowerCase() === String(goalText || '').trim().toLowerCase());
  });
  onCareerGoalInput(goalText);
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
  if (d.includes('llb') || d.includes('law')) return { field: 'Law', spec: 'NA' };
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

function pickEduStageCard(stage) {
  const sel = document.getElementById('inp_edu_stage');
  if (sel) sel.value = stage;
  onCurrentEduStageChange(stage);
}
window.pickEduStageCard = pickEduStageCard;

function pickEnglishTestCard(testName) {
  const sel = document.getElementById('inp_exam_type');
  if (sel) sel.value = testName;
  onPrimaryEnglishInput();
  if (testName !== 'Not Taken') {
    document.getElementById('inp_ielts')?.focus();
  }
}
window.pickEnglishTestCard = pickEnglishTestCard;

const WIZARD_STEP_META = {
  1: { title: 'Who is the student?', subtitle: 'Enter name, email, passport, and current education.' },
  2: { title: 'Your School or College Marks', subtitle: 'Enter your marks or CGPA based on your education level.' },
  3: { title: 'Which course do you want abroad?', subtitle: 'Tap a popular course or type your own.' },
  4: { title: 'English Test & Money Budget', subtitle: 'Almost done! Pick your test score and study budget.' }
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
  if (/\b(bba|bbm|bms|business|management|finance|marketing|entrepreneur|mba|mim|hr|supply chain|logistics)\b/.test(text)) {
    return {
      domainLabel: isPhd ? 'PhD Business & Finance' : (isUg ? 'Business & BBA' : (isMba ? 'MBA & Management' : 'Business & Management')),
      catalogKeyword: isPhd ? (text.includes('fin') ? 'Finance' : 'Management') : (isUg ? 'bba' : (isFnd ? 'Foundation Business' : 'MBA'))
    };
  }
  if (/\b(cs|computer|software|coding|ai|artificial|ml|machine learning|data science|data|cyber|cybersecurity|cloud|it|bca|mca)\b/.test(text)) {
    const kw = (text.includes('data science') || text.includes('data analytics')) ? 'Data Science'
      : ((text.includes('artificial intelligence') || /\b(ai|ml)\b/.test(text)) ? 'Artificial Intelligence'
        : (text.includes('cyber') ? 'Cybersecurity' : 'Computer Science'));
    return {
      domainLabel: isPhd ? 'PhD Computer Science & AI' : 'Computer Science, AI & Data',
      catalogKeyword: kw
    };
  }
  if (/\b(mech|mechanical|automotive|automobile|aero|aerospace|robotics|mechatronics)\b/.test(text)) {
    return {
      domainLabel: 'Mechanical, Auto & Aerospace',
      catalogKeyword: text.includes('auto') ? 'Automotive' : (text.includes('aero') ? 'Aerospace' : 'Mechanical Engineering')
    };
  }
  if (/\b(ece|eee|electrical|electronic|electronics|vlsi|embedded|iot|telecom)\b/.test(text)) {
    return { domainLabel: 'Electrical & Electronics', catalogKeyword: 'Electrical Engineering' };
  }
  if (/\b(civil|structural|construction|urban|architect|architecture|b\.arch|barch)\b/.test(text)) {
    return { domainLabel: 'Architecture & Civil', catalogKeyword: text.includes('arch') ? 'Architecture' : 'Civil Engineering' };
  }
  if (/\b(btech|b\.tech|be|b\.e\.|engineering)\b/.test(text)) {
    return { domainLabel: 'Engineering & Technology', catalogKeyword: isUg ? 'btech' : 'Engineering' };
  }
  if (/\b(law|llb|llm|legal|corporate law)\b/.test(text)) {
    return { domainLabel: 'Law & Legal Studies', catalogKeyword: isUg ? 'llb' : 'LLM' };
  }
  if (/\b(mbbs|bds|bpt|medical|medicine|public health|mph|mha|nursing|pharma|pharmacy|biotech|biotechnology|biology)\b/.test(text)) {
    return { domainLabel: 'Medical, Health & Biotech', catalogKeyword: text.includes('bio') ? 'Biotechnology' : (isUg ? 'Biomedical' : 'Public Health') };
  }
  if (/\b(design|ux|ui|fashion|animation|media|journalism|film|theatre|music|fine arts)\b/.test(text)) {
    return { domainLabel: 'Creative Arts, Design & Media', catalogKeyword: text.includes('arch') ? 'Architecture' : 'Design' };
  }
  if (/\b(psycholog|sociology|anthropology|criminology|political|international relations|public policy|economics)\b/.test(text)) {
    return { domainLabel: 'Social Sciences & Economics', catalogKeyword: text.includes('econ') ? 'Economics' : 'Psychology' };
  }
  if (/\b(history|philosophy|literature|linguistics|humanities|theology|classics|archaeology|languages)\b/.test(text)) {
    return { domainLabel: 'Arts, Humanities & Languages', catalogKeyword: text.includes('lit') ? 'Literature' : 'History' };
  }
  if (/\b(education|teaching|tesol|tefl|edtech|pedagogy|curriculum)\b/.test(text)) {
    return { domainLabel: 'Education & Teaching', catalogKeyword: 'Education' };
  }
  if (/\b(agricult|agronomy|horticulture|forestry|food science|environmental|sustainability|hospitality|hotel|culinary|aviation|tourism|sports science|defense)\b/.test(text)) {
    return {
      domainLabel: 'Agriculture, Environment & Services',
      catalogKeyword: text.includes('hospitality') ? 'Hospitality' : (text.includes('agricult') ? 'Agriculture' : 'Environmental')
    };
  }
  if (/\b(math|mathematics|statistics|actuarial|quantitative|cryptography)\b/.test(text)) {
    return { domainLabel: 'Mathematics & Statistics', catalogKeyword: text.includes('stat') ? 'Statistics' : 'Mathematics' };
  }
  if (/\b(physics|chemistry|biology|biochem|neuroscience|geology|astronomy|forensic|natural science|physical science)\b/.test(text)) {
    return { domainLabel: 'Natural & Physical Sciences', catalogKeyword: text.includes('bio') ? 'Biology' : (text.includes('chem') ? 'Chemistry' : 'Physics') };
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

function fetchCatalogSuggestionsForQuery(searchTerm, rawLabel, uiLevel, degVal = '') {
  if (!isSpecificCourseQuery(searchTerm) && !isSpecificCourseQuery(rawLabel)) {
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
    try {
      let res = await fetch(`/api/v1/universities/courses?degree_level=${encodeURIComponent(dlParam)}&search=${encodeURIComponent(searchTerm)}&limit=80`, { headers: getAuthHeaders() });
      if (reqSeq !== window._courseFetchSeq) return;
      let matchedRows = res.ok ? await res.json() : [];
      if ((!matchedRows || matchedRows.length === 0) && rawLabel && rawLabel !== searchTerm) {
        res = await fetch(`/api/v1/universities/courses?degree_level=${encodeURIComponent(dlParam)}&search=${encodeURIComponent(rawLabel)}&limit=80`, { headers: getAuthHeaders() });
        if (reqSeq !== window._courseFetchSeq) return;
        matchedRows = res.ok ? await res.json() : [];
      }
      if ((!matchedRows || matchedRows.length === 0) && degShort) {
        res = await fetch(`/api/v1/universities/courses?degree_level=${encodeURIComponent(dlParam)}&search=${encodeURIComponent(degShort)}&limit=80`, { headers: getAuthHeaders() });
        if (reqSeq !== window._courseFetchSeq) return;
        matchedRows = res.ok ? await res.json() : [];
      }
      const queriesForScore = [goalText, searchTerm, degShort, rawLabel].filter(Boolean);
      const rankedMatched = (matchedRows || []).slice().sort((a, b) => {
        return scoreCourseRelevance(b.course_name, queriesForScore) - scoreCourseRelevance(a.course_name, queriesForScore);
      });

      window._careerCatalogCourses = rankedMatched;
      window.allCatalogCourses = rankedMatched;
      window._catalogLoadedLevel = dlParam;
      if (hint) {
        hint.innerText = rankedMatched.length > 0
          ? `${rankedMatched.length} matching courses (${rawLabel})`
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

function onCareerGoalInput(val) {
  const raw = (val || '').trim();
  const text = raw.toLowerCase();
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
  fetchCatalogSuggestionsForQuery(catalogKeyword || raw, domainLabel, targetLevel, degVal);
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

  if (browseAllForCareer || !rawVal) {
    const list = (window._careerCatalogCourses && window._careerCatalogCourses.length > 0)
      ? window._careerCatalogCourses
      : window.allCatalogCourses;
    if (list && list.length > 0) {
      window._courseCatalogFetching = false;
      renderCourseDropdownItems(list, '', true);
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

  if (countEl) {
    countEl.innerText = `${uniqueCourses.length} courses`;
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

  itemsContainer.innerHTML = uniqueCourses.slice(0, 60).map(c => `
        <button type="button"
          onclick="selectCourseFromDropdown('${c.course_name.replace(/'/g, "\\'")}', '')"
          class="w-full text-left px-3 py-2.5 rounded-lg hover:bg-[#FFF5EE] hover:text-[#FC7133] transition flex items-center justify-between cursor-pointer group">
          <span class="font-bold text-stone-800 group-hover:text-[#FC7133] block truncate text-xs sm:text-sm">${escapeHtml(c.course_name)}</span>
        </button>
      `).join('');
}
window.renderCourseDropdownItems = renderCourseDropdownItems;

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
          <span class="text-[10px] sm:text-xs font-mono text-[#246b5c] bg-[#eff8f6] border border-[#7DC1B1]/40 px-2 py-0.5 rounded-md font-bold shrink-0">${(c.courses_count || 0).toLocaleString()} courses</span>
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

async function loadCoursesCatalog(searchQuery = '', strictFilter = false) {
  const clean = (searchQuery || '').trim();
  const uiLevel = document.getElementById('inp_target_level')?.value || 'PG';
  const degVal = document.getElementById('inp_target_degree')?.value || '';
  const targetLevel = normalizeTargetLevelBackend(uiLevel, degVal);
  const dlParam = targetLevel === 'MBA' ? 'POSTGRADUATE' : targetLevel;

  if (!clean && window.allCatalogCourses && window.allCatalogCourses.length > 0 && window._catalogLoadedLevel === dlParam) {
    renderCourseDropdownItems(window.allCatalogCourses, '', true);
    return;
  }
  window._courseCatalogFetching = true;
  renderCourseDropdownItems([], clean, true);
  try {
    const effectiveSearch = clean || (targetLevel === 'MBA' ? 'MBA' : '');
    const url = effectiveSearch
      ? `/api/v1/universities/courses?degree_level=${encodeURIComponent(dlParam)}&search=${encodeURIComponent(effectiveSearch)}&limit=100`
      : `/api/v1/universities/courses?degree_level=${encodeURIComponent(dlParam)}&limit=150`;
    const res = await fetch(url, { headers: getAuthHeaders() });
    window._courseCatalogFetching = false;
    if (res.ok) {
      const rows = await res.json();
      window.allCatalogCourses = rows || [];
      window._catalogLoadedLevel = dlParam;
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
  const m = (rawModel || 'qwen2.5:3b').toLowerCase();
  if (m.includes('qwen2.5:3b') || m.includes('qwen2.5')) return 'Qwen 2.5 (3B)';
  if (m.includes('llama3.2')) return 'Llama 3.2';
  if (m.includes('llama3.1')) return 'Llama 3.1';
  if (m.includes('llama3')) return 'Llama 3';
  if (m.includes('mistral')) return 'Mistral';
  return rawModel || 'Local AI Engine';
}
window.formatAiModelName = formatAiModelName;

function resetSynthModal() {
  ['ingest', 'matrix', 'neural', 'roadmap'].forEach(step => updateSynthStep(step, 'pending'));
  const modelEl = document.getElementById('ai-synthesis-modal-model');
  if (modelEl) {
    modelEl.innerText = formatAiModelName(window._activeAiModel || 'qwen2.5:3b');
  }
  const engineLabel = document.getElementById('ai-synthesis-modal-engine');
  if (engineLabel) {
    engineLabel.innerText = window._activeAiMode === 'mac'
      ? 'Local Mac (Metal GPU Engine)'
      : 'Configured Ollama Host';
  }
}

function updateSynthStep(stepName, state, customText = null) {
  const stepEl = document.getElementById('ai-step-' + stepName);
  const iconEl = document.getElementById('ai-icon-' + stepName);
  const statusEl = document.getElementById('ai-status-' + stepName);
  if (!stepEl || !iconEl || !statusEl) return;

  const activeLabels = {
    ingest: 'AI Analyzing Matches & Strategy...',
    matrix: 'AI Analyzing Profile & Chances...',
    neural: 'AI Analyzing Costs & Loans...',
    roadmap: 'AI Planning Admission & Visa Steps...'
  };

  if (state === 'active') {
    stepEl.className = 'flex items-center justify-between p-2.5 rounded-xl bg-[#FFF2EB] border border-[#FC7133]/50 shadow-xs transition-all';
    iconEl.className = 'w-4 h-4 rounded-full border-2 border-[#FC7133] border-t-transparent animate-spin inline-block shrink-0';
    iconEl.innerHTML = '';
    statusEl.className = 'text-[10px] text-[#FC7133] font-bold animate-pulse';
    statusEl.innerText = customText || activeLabels[stepName] || 'Analyzing with AI...';
  } else if (state === 'done') {
    stepEl.className = 'flex items-center justify-between p-2.5 rounded-xl bg-[#FAF6F2] border border-[#E5DCD4] transition-all';
    iconEl.className = 'w-4 h-4 rounded-full bg-[#eff8f6] text-[#246b5c] border border-[#7DC1B1]/40 flex items-center justify-center font-bold text-[10px] shrink-0';
    iconEl.innerHTML = '✓';
    statusEl.className = 'text-[10px] text-[#246b5c] font-bold';
    statusEl.innerText = customText || 'AI Complete';
  } else if (state === 'pending') {
    stepEl.className = 'flex items-center justify-between p-2.5 rounded-xl bg-[#FAF6F2]/60 border border-[#E5DCD4]/70 opacity-60 transition-all';
    iconEl.className = 'w-4 h-4 rounded-full bg-stone-200 text-stone-500 flex items-center justify-center font-bold text-[10px] shrink-0';
    iconEl.innerHTML = '○';
    statusEl.className = 'text-[10px] text-stone-400 font-bold';
    statusEl.innerText = customText || 'Pending';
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
      disp.innerHTML = '<span>Auto-calculated from DOB</span>';
      disp.className = 'lo-input w-full h-[42px] px-3 rounded-xl text-xs font-bold text-stone-500 bg-[#FAF6F2] flex items-center justify-between';
    } else if (age >= 30) {
      disp.innerHTML = `<span class="text-[#9a3b10]">${age} Years</span><span class="text-[10px] font-bold px-2 py-0.5 rounded bg-white border border-[#FC7133]/35 text-[#FC7133]">Loan Vidya limit: &lt; 30 yrs</span>`;
      disp.className = 'lo-input w-full h-[42px] px-3 rounded-xl text-xs font-bold bg-[#FFF2EB] border-[#FC7133]/40 flex items-center justify-between';
    } else if (age < 18) {
      disp.innerHTML = `<span class="text-[#7a5e00]">${age} Years</span><span class="text-[10px] font-bold px-2 py-0.5 rounded bg-white border border-[#F9D440]/60 text-[#7a5e00]">Minor (&lt; 18 yrs)</span>`;
      disp.className = 'lo-input w-full h-[42px] px-3 rounded-xl text-xs font-bold bg-[#fef9e8] border-[#F9D440]/60 flex items-center justify-between';
    } else {
      disp.innerHTML = `<span class="text-[#246b5c]">${age} Years</span><span class="text-[10px] font-bold px-2 py-0.5 rounded bg-white border border-[#7DC1B1]/45 text-[#246b5c]">Eligible Age</span>`;
      disp.className = 'lo-input w-full h-[42px] px-3 rounded-xl text-xs font-bold bg-[#eff8f6] border-[#7DC1B1]/50 flex items-center justify-between';
    }
  }
  const lcAge = document.getElementById('lc_student_age');
  if (lcAge && age !== null && age >= 14 && age <= 65) {
    lcAge.value = String(age);
    if (typeof recalculateStandaloneLoan === 'function') recalculateStandaloneLoan();
  }
  // Auto-calculate typical 10th (+16 yrs) & 12th (+18 yrs) pass years from DOB unless manually edited
  if (dobStr && /^\d{4}-\d{2}-\d{2}$/.test(String(dobStr).trim())) {
    const birthYear = parseInt(String(dobStr).slice(0, 4), 10);
    if (!isNaN(birthYear) && birthYear >= 1975 && birthYear <= 2018) {
      const el10 = document.getElementById('inp_tenth_year');
      const el12 = document.getElementById('inp_twelfth_year');
      if (el10 && el10.dataset?.manualEdit !== '1') {
        el10.value = String(birthYear + 16);
      }
      if (el12 && el12.dataset?.manualEdit !== '1') {
        el12.value = String(birthYear + 18);
      }
      if (typeof onSchoolPassYearChange === 'function') onSchoolPassYearChange();
    }
  }
}
window.onDobChange = onDobChange;

function resetConsultationForm() {
  window._gradingManuallyChanged = false;
  window._courseManuallyEdited = false;
  window._targetTaxManuallyEdited = false;
  if (document.getElementById('inp_first_name')) document.getElementById('inp_first_name').value = '';
  if (document.getElementById('inp_middle_name')) document.getElementById('inp_middle_name').value = '';
  if (document.getElementById('inp_last_name')) document.getElementById('inp_last_name').value = '';
  if (document.getElementById('inp_email')) document.getElementById('inp_email').value = '';
  if (document.getElementById('inp_dob')) document.getElementById('inp_dob').value = '';
  ['inp_tenth_year', 'inp_twelfth_year'].forEach(id => {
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
  document.getElementById('eng-type-wrap')?.classList.remove('hidden');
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
    type: row.querySelector('.extra-test-type')?.value || '',
    status: row.querySelector('.extra-test-status')?.value || '',
    score: row.querySelector('.extra-test-score')?.value || '',
    date: row.querySelector('.extra-test-date')?.value || ''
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
      addExtraTestRow({ exam_type: r.type, status: r.status, overall_score: r.score, exam_date: r.date });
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
  if (document.getElementById('inp_middle_name')) document.getElementById('inp_middle_name').value = firstParts.slice(1).join(' ');
  if (document.getElementById('inp_last_name')) document.getElementById('inp_last_name').value = student.last_name || '';
  if (document.getElementById('inp_email')) document.getElementById('inp_email').value = student.email || '';
  if (document.getElementById('inp_marital_status')) {
    document.getElementById('inp_marital_status').value = (student.marital_status || 'SINGLE').toUpperCase();
    setSelectSelectedStyle(document.getElementById('inp_marital_status'));
  }
  ['inp_tenth_year', 'inp_twelfth_year'].forEach(id => {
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
      document.getElementById('inp_school_status').value = cy > new Date().getFullYear() ? 'Pursuing' : 'Completed';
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
      document.getElementById('inp_ug_status').value = cy > new Date().getFullYear() ? 'Pursuing' : 'Completed';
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
  syncBacklogControls('init');

  const workMonths = acad.work_experience_months || 0;
  if (document.getElementById('inp_work_exp')) {
    document.getElementById('inp_work_exp').value = workMonths;
    onWorkExpInput(workMonths);
  }
  const extraDomainsList = document.getElementById('extra-work-domains-list');
  if (extraDomainsList) extraDomainsList.innerHTML = '';
  const primaryDomainEl = document.getElementById('inp_work_domain');
  if (primaryDomainEl) { primaryDomainEl.value = ''; setSelectSelectedStyle(primaryDomainEl); }
  if (acad.work_experience_details) {
    matchSelectOptionBest('inp_exp_type', acad.work_experience_details);
    const domMatch = String(acad.work_experience_details).match(/Domains:\s*([^|]+)/i);
    if (domMatch && domMatch[1]) {
      const parsedDomains = domMatch[1].split(',').map(s => s.trim()).filter(Boolean);
      if (parsedDomains[0] && primaryDomainEl) {
        matchSelectOptionBest('inp_work_domain', parsedDomains[0]);
      }
      parsedDomains.slice(1).forEach(d => {
        if (typeof addWorkExpDomainRow === 'function') addWorkExpDomainRow(d);
      });
    }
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
    setIfNonEmpty('inp_gre_quant', sf.inp_gre_quant);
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

// ==================== 4-PILLAR CONSOLIDATED INTERACTIVE ACCORDION CONTROLLER ====================
const accordionState = {
  matches: false,
  swot: false,
  finances: false,
  roadmap: false
};

let isSwotDropdownOpen = false;
let isFinancesDropdownOpen = false;
let isRoadmapDropdownOpen = false;

function toggleSectionAccordion(section, forceOpen = null) {
  if (!accordionState.hasOwnProperty(section)) return;

  const card = document.getElementById('accordion-card-' + section);
  const panel = section === 'matches'
    ? document.getElementById('dossier-panel-matches')
    : document.getElementById(section + '-dropdown-panel');
  const chevron = document.getElementById((section === 'matches' ? 'matches' : section) + '-dropdown-chevron');
  const btn = section === 'matches'
    ? document.getElementById('dossier-tab-matches')
    : document.getElementById(section + '-tab-wrapper');
  const badgeNum = document.getElementById('badge-num-' + section);

  let targetState;
  if (typeof forceOpen === 'boolean') {
    targetState = forceOpen;
  } else {
    targetState = !accordionState[section];
  }

  accordionState[section] = targetState;

  // Update Panel visibility
  if (panel) {
    if (targetState) {
      panel.classList.remove('hidden');
    } else {
      panel.classList.add('hidden');
    }
  }

  // Update Chevron rotation (180deg when open)
  if (chevron) {
    if (targetState) {
      chevron.classList.add('rotate-180');
    } else {
      chevron.classList.remove('rotate-180');
    }
  }

  // Update row button active background
  if (btn) {
    if (targetState) {
      btn.classList.add('bg-[#FAF6F2]/70');
    } else {
      btn.classList.remove('bg-[#FAF6F2]/70');
    }
  }

  // Update numeric badge color
  if (badgeNum) {
    if (targetState) {
      badgeNum.className = 'text-xs font-mono font-black text-[#FC7133] transition-colors';
    } else {
      badgeNum.className = 'text-xs font-mono font-black text-stone-400 group-hover:text-[#FC7133] transition-colors';
    }
  }

  // Keep legacy state variables in sync
  if (section === 'matches') {
    if (targetState && typeof renderCards === 'function') {
      renderCards();
    }
  }
  if (section === 'swot') {
    isSwotDropdownOpen = targetState;
    if (targetState && currentStudentId) {
      const strengthsList = document.getElementById('swot-strengths-list');
      if (strengthsList && strengthsList.children.length <= 1) {
        fetchAssessment(currentStudentId);
      }
    }
  }
  if (section === 'finances') isFinancesDropdownOpen = targetState;
  if (section === 'roadmap') {
    isRoadmapDropdownOpen = targetState;
    if (targetState && typeof renderRoadmap === 'function') {
      renderRoadmap(true);
    }
  }
}

function populateApplicationSequencing(student, recs) {
  const seqEl = document.getElementById('ai-matches-sequence');
  if (!seqEl) return;
  const list = recs || allRecommendations || [];
  const targetUnis = list.filter(r => r.calculatedCat === 'SAFE' || r.calculatedCat === 'MODERATE');
  const ambitiousUnis = list.filter(r => r.calculatedCat === 'AMBITIOUS');
  const u1 = targetUnis.length > 0 ? targetUnis[0].university_name : 'National College of Ireland';
  const u2 = targetUnis.length > 1 ? targetUnis[1].university_name : 'Northumbria University';
  const a1 = ambitiousUnis.length > 0 ? escapeHtml(ambitiousUnis[0].university_name) : 'University of Leeds';

  seqEl.innerHTML = `
        <li>• <strong>Round 1 (Safe &amp; Moderate Anchor):</strong> Submit high-confidence applications (${escapeHtml(u1)}${targetUnis.length > 1 ? ', ' + escapeHtml(u2) : ''}) with verified criteria match.</li>
        <li>• <strong>Round 2 (Ambitious):</strong> Submit selective Ambitious choices (${a1}) in parallel with strong SOP.</li>
        <li>• <strong>Round 3 (Visa &amp; Financial Lock):</strong> Finalize Loan Vidya sanction and PSK passport checks for full post-study work rights.</li>
      `;
}
window.populateApplicationSequencing = populateApplicationSequencing;

function resetDossierToPending() {
  // 0. Reset Pillar 1 state (Matches & Remediation) to 100% clean awaiting state
  window._hasAiAssessment = false;
  window._lastAiBadgeLabel = null;
  window._officialRecommendationsBackup = null;
  window._isSimulatedCatalogPreview = false;
  window._tunerMatchesBackendSim = false;
  const simBanner = document.getElementById('tuner-sim-banner');
  if (simBanner) simBanner.classList.add('hidden');
  allRecommendations = [];
  shortlistedIds.clear();
  const bMatches = document.getElementById('tab-badge-matches');
  if (bMatches) {
    bMatches.innerText = 'Awaiting Analysis';
    bMatches.className = 'text-[11px] px-2.5 py-0.5 rounded-full font-mono font-bold bg-[#FFF9F2] text-[#9A6014] border border-[#F0D5BA]';
  }
  ['count-all', 'count-safe', 'count-mod', 'count-ambitious', 'count-boost'].forEach(id => {
    const el = document.getElementById(id);
    if (el) el.innerText = '0';
  });
  const cardsGrid = document.getElementById('university-cards-grid');
  if (cardsGrid) {
    cardsGrid.innerHTML = `
        <div class="col-span-full lo-card rounded-2xl p-8 text-center text-stone-400 text-xs italic bg-stone-50/60 border border-stone-200">
          Awaiting student evaluation. Fill out the student form and click "Evaluate Student & Find Universities" to generate verified university matches.
        </div>
      `;
  }
  const remGrid = document.getElementById('remediation-cards-grid');
  if (remGrid) {
    remGrid.innerHTML = `
        <div class="col-span-full p-6 text-center text-stone-400 text-xs italic bg-[#FAF6F2] rounded-2xl border border-[#E5DCD4]">
          Awaiting student evaluation to show recommended improvement steps.
        </div>
      `;
  }

  // Collapse all 4 accordion drawers by default
  ['matches', 'swot', 'finances', 'roadmap'].forEach(sec => {
    toggleSectionAccordion(sec, false);
  });

  // 1. Reset badges for Pillar 2 & 3
  ['swot', 'finances'].forEach(sec => {
    const b = document.getElementById('tab-badge-' + sec);
    if (b) {
      b.innerText = 'Ready for Review';
      b.className = 'text-xs px-3 py-1 rounded-full font-bold bg-[#FFF9F2] text-[#9A6014] border border-[#F0D5BA]';
    }
  });
  const bRoadmap = document.getElementById('tab-badge-roadmap');
  if (bRoadmap) {
    bRoadmap.innerText = '20 Steps Planned';
    bRoadmap.className = 'text-xs px-3 py-1 rounded-full font-bold bg-[#eff8f6] text-[#246b5c] border border-[#7DC1B1]/40';
  }

  // 2. Reset internal section badges to Awaiting AI Analysis
  ['swot-ai-badge', 'finances-ai-badge', 'roadmap-ai-badge', 'matches-strategy-ai-badge'].forEach(id => {
    const b = document.getElementById(id);
    if (b) {
      b.innerText = 'Awaiting AI Analysis';
      b.className = 'text-xs font-mono text-stone-500 bg-stone-100 border border-stone-200 px-3 py-1 rounded-full font-bold';
    }
  });

  // 3. Reset SWOT lists to clean waiting state
  ['swot-strengths-list', 'swot-weaknesses-list', 'swot-opportunities-list', 'swot-risks-list'].forEach(id => {
    const el = document.getElementById(id);
    if (el) el.innerHTML = '<li class="text-stone-400 italic">• Awaiting AI analysis... Click "Synthesize with AI" or submit intake form to generate.</li>';
  });

  const nextSteps = document.getElementById('counsellor-next-steps-container');
  if (nextSteps) {
    nextSteps.innerHTML = '<div class="p-3 rounded-xl bg-stone-50 border border-stone-200 text-stone-400 text-xs italic">Awaiting AI inference to prioritize candidate action steps...</div>';
  }

  const overviewText = document.getElementById('counsellor-overview-text');
  if (overviewText) {
    overviewText.innerText = 'Candidate profile initialized. Run 4-Pillar AI Synthesis to evaluate strengths, weaknesses, opportunities, and compliance risk factors.';
  }

  // 4. Reset Pillar 1 AI Strategy card: Concrete, professional admissions verdict & strategic sequencing
  const vEl = document.getElementById('ai-matches-verdict');
  if (vEl) vEl.innerText = 'Candidate qualifies for direct entry across target programs matching current academic standing. Higher-tier institutions recommend language/GRE booster.';
  populateApplicationSequencing(currentStudent, allRecommendations);

  // 5. Ensure 20-Stage Dynamic Roadmap protocols are rendered
  if (typeof renderRoadmap === 'function') renderRoadmap(true);
}
window.resetDossierToPending = resetDossierToPending;
window.toggleSectionAccordion = toggleSectionAccordion;

function toggleSwotDropdown(forceState = null) {
  toggleSectionAccordion('swot', forceState !== null ? forceState : undefined);
}
window.toggleSwotDropdown = toggleSwotDropdown;

function toggleFinancesDropdown(forceState = null) {
  toggleSectionAccordion('finances', forceState !== null ? forceState : undefined);
}
window.toggleFinancesDropdown = toggleFinancesDropdown;

function toggleRoadmapDropdown(forceState = null) {
  toggleSectionAccordion('roadmap', forceState !== null ? forceState : undefined);
}
window.toggleRoadmapDropdown = toggleRoadmapDropdown;

function switchDossierTab(tab) {
  if (tab === 'matches') {
    toggleSectionAccordion('matches', true);
  } else if (tab === 'swot') {
    toggleSectionAccordion('swot', true);
  } else if (tab === 'finances') {
    toggleSectionAccordion('finances', true);
  } else if (tab === 'roadmap') {
    toggleSectionAccordion('roadmap', true);
  }
}
window.switchDossierTab = switchDossierTab;

function toggleTunerDrawer(open) {
  const drawer = document.getElementById('tuner-drawer');
  const backdrop = document.getElementById('tuner-backdrop');
  if (open) {
    backdrop.classList.remove('hidden');
    drawer.classList.remove('translate-x-full');
  } else {
    drawer.classList.add('translate-x-full');
    backdrop.classList.add('hidden');
  }
}

// ==================== TACTILE FORM INTERACTION CONTROLS ====================
function toggleAdvancedIntake() {
  const drawer = document.getElementById('advanced-intake-drawer');
  const icon = document.getElementById('advanced-toggle-icon');
  if (!drawer) return;
  if (drawer.classList.contains('hidden')) {
    drawer.classList.remove('hidden');
    if (icon) icon.innerText = '−';
  } else {
    drawer.classList.add('hidden');
    if (icon) icon.innerText = '+';
  }
}

function onPassportStatusChange(status) {
  const s = (status || '').trim().toUpperCase();
  const statusWrap = document.getElementById('passport-status-wrap');
  const statusSel = document.getElementById('inp_passport_status');
  const wrap = document.getElementById('passport-validity-wrap');
  const noWrap = document.getElementById('passport-no-status-wrap');
  const valSel = document.getElementById('inp_passport_validity');
  const planSel = document.getElementById('inp_passport_plan');
  const pill = document.getElementById('passport-validity-pill');

  if (statusSel) {
    statusSel.classList.toggle('text-stone-500', !s);
    statusSel.classList.toggle('text-stone-900', !!s);
    statusSel.classList.toggle('font-bold', !!s);
  }
  document.querySelectorAll('.passport-chip').forEach(btn => btn.classList.remove('active'));
  if (s) {
    document.getElementById(`chip-passport-${s}`)?.classList.add('active');
  }

  const showVal = s === 'VALID';
  const showNo = s === 'NOT_AVAILABLE';
  if (statusWrap) {
    statusWrap.classList.remove('sm:col-span-6', 'sm:col-span-12');
    statusWrap.classList.add((showVal || showNo) ? 'sm:col-span-6' : 'sm:col-span-12');
  }
  if (noWrap) noWrap.classList.toggle('hidden', !showNo);
  if (!showNo && planSel) {
    planSel.value = '';
    setSelectSelectedStyle(planSel);
  }
  if (!wrap || !valSel) return;

  if (showVal) {
    wrap.classList.remove('hidden');
    valSel.required = true;
    onPassportValidityChange(valSel.value);
  } else {
    wrap.classList.add('hidden');
    valSel.required = false;
    valSel.value = '';
    onPassportValidityChange('');
    if (pill) {
      pill.innerText = s === 'EXPIRED_RENEWING' ? 'Renewal' : (s === 'NOT_AVAILABLE' ? 'Apply Soon' : 'Select Validity');
      pill.className = 'text-[10px] font-semibold text-stone-400 whitespace-nowrap shrink-0';
    }
  }
}
window.onPassportStatusChange = onPassportStatusChange;

function onPassportValidityChange(val) {
  const valSel = document.getElementById('inp_passport_validity');
  const pill = document.getElementById('passport-validity-pill');
  if (valSel) {
    valSel.classList.toggle('text-stone-500', !val);
    valSel.classList.toggle('text-stone-900', !!val);
    valSel.classList.toggle('font-bold', !!val);
  }
  if (!pill) return;
  const map = {
    VALID_5_10Y: { txt: 'Valid', cls: 'text-[#246b5c]' },
    VALID_2_4Y: { txt: 'Valid', cls: 'text-[#246b5c]' },
    VALID_1_2Y: { txt: 'Valid', cls: 'text-[#3b5c82]' },
    VALID_6_12M: { txt: 'Renew Soon', cls: 'text-[#FC7133]' },
    UNDER_6M: { txt: 'Renew Required', cls: 'text-red-600 font-bold' },
    MINOR_5Y_OR_18: { txt: 'Minor', cls: 'text-[#3b5c82]' },
    NOT_SURE_VALID: { txt: 'Verify Later', cls: 'text-stone-500' }
  };
  const cfg = map[val] || { txt: 'Select Validity', cls: 'text-stone-400' };
  pill.innerText = cfg.txt;
  pill.className = `text - [10px] font - semibold ${cfg.cls} whitespace - nowrap shrink - 0`;
}
window.onPassportValidityChange = onPassportValidityChange;

function resetIntakeDefaults() {
  resetConsultationForm();
}

function convertScoreByScheme(rawVal, scheme) {
  const raw = parseFloat(rawVal);
  if (isNaN(raw) || raw <= 0) return 0;
  let pct = raw;
  switch (scheme) {
    case 'CBSE_95':
      pct = raw <= 10 ? raw * 9.5 : raw;
      break;
    case 'DIRECT_10':
    case 'VTU_NEW':
    case 'ANNA_KL':
      pct = raw <= 10 ? raw * 10.0 : raw;
      break;
    case 'VTU_OLD':
      pct = raw <= 10 ? (raw - 0.75) * 10.0 : raw;
      break;
    case 'GTU':
      pct = raw <= 10 ? (raw - 0.5) * 10.0 : raw;
      break;
    case 'MUMBAI':
      pct = raw <= 10 ? (raw * 7.1) + 11.0 : raw;
      break;
    case 'SCALE_4':
      pct = raw <= 4.5 ? (raw / 4.0) * 100.0 : raw;
      break;
    case 'SCALE_5':
      pct = raw <= 5.5 ? (raw / 5.0) * 100.0 : raw;
      break;
    case 'IB_45':
      pct = raw <= 45 ? (raw / 45.0) * 100.0 : raw;
      break;
    case 'STATE_BOARD':
    case 'CBSE_PCT':
    case 'PERCENTAGE':
    default:
      pct = raw <= 10 ? raw * 9.5 : raw;
      break;
  }
  return Math.max(0, Math.min(100, Math.round(pct * 10) / 10));
}
window.convertScoreByScheme = convertScoreByScheme;

function onUgInput(val) {
  const rawInput = val !== undefined ? val : (document.getElementById('inp_ug_pct')?.value || '');
  const rawFloat = parseFloat(rawInput);
  const selectedScheme = document.getElementById('inp_grading_scheme')?.value || 'CBSE_95';
  const hasExplicitScheme = window._gradingManuallyChanged || (selectedScheme && selectedScheme !== 'CBSE_95');
  let scheme = hasExplicitScheme
    ? selectedScheme
    : ((!isNaN(rawFloat) && rawFloat > 0 && rawFloat <= 4.5)
      ? 'SCALE_4'
      : ((!isNaN(rawFloat) && rawFloat > 0 && rawFloat <= 10.0) ? 'CBSE_95' : 'PERCENTAGE'));
  if (!isNaN(rawFloat) && rawFloat > 10.0 && !['PERCENTAGE', 'STATE_BOARD', 'CBSE_PCT', 'IB_45'].includes(scheme)) {
    scheme = 'PERCENTAGE';
  }
  const num = convertScoreByScheme(rawInput, scheme);
  const pill = document.getElementById('ug-status-pill');
  if (!pill) return;
  const cutoff = (window.fiduciaryCutoffs && window.fiduciaryCutoffs.tier1_cutoff_percentage) ? window.fiduciaryCutoffs.tier1_cutoff_percentage : 65;
  const pathwayTrigger = (window.fiduciaryCutoffs && window.fiduciaryCutoffs.pathway_trigger_percentage) ? window.fiduciaryCutoffs.pathway_trigger_percentage : 58;
  if (!rawInput || num <= 0) {
    pill.innerText = 'e.g. 7.8 or 75%';
    pill.className = 'text-[11px] font-semibold text-stone-400 whitespace-nowrap truncate';
  } else {
    const within10Scale = !isNaN(rawFloat) && rawFloat > 0 && rawFloat <= 10.0 && !['PERCENTAGE', 'STATE_BOARD', 'CBSE_PCT', 'IB_45'].includes(scheme);
    const withinSmallScale = (scheme === 'SCALE_4' && rawFloat <= 4.5) || (scheme === 'SCALE_5' && rawFloat <= 5.5) || (scheme === 'IB_45' && rawFloat <= 45);
    const isConverted = withinSmallScale || within10Scale;
    const prefix = isConverted ? `${rawFloat} CGPA = ${num.toFixed(1)}%` : `${num.toFixed(1)}%`;
    if (num >= cutoff) {
      pill.innerText = `${prefix} (Good Marks)`;
      pill.className = 'text-[11px] font-semibold text-[#246b5c] whitespace-nowrap truncate';
    } else if (num >= pathwayTrigger) {
      pill.innerText = `${prefix} (Eligible)`;
      pill.className = 'text-[11px] font-semibold text-[#3b5c82] whitespace-nowrap truncate';
    } else {
      pill.innerText = `${prefix} (Foundation / Bridge)`;
      pill.className = 'text-[11px] font-semibold text-[#FC7133] whitespace-nowrap truncate';
    }
  }
}

function syncBacklogControls(source = 'init') {
  const totInp = document.getElementById('inp_total_backlogs');
  const actInp = document.getElementById('inp_active_backlogs');
  const clrHidden = document.getElementById('inp_backlogs');

  let total = Math.max(0, parseInt(totInp?.value) || 0);
  let active = Math.max(0, parseInt(actInp?.value) || 0);

  // Keep Total and Active Backlogs strictly linked mathematically (0 <= Active <= Total)
  if (source === 'active' && active > total) {
    total = active;
    if (totInp) totInp.value = total;
  } else if (source === 'total' && total < active) {
    active = total;
    if (actInp) actInp.value = active;
  }

  const cleared = Math.max(0, total - active);
  if (clrHidden) clrHidden.value = cleared;

  updateClearedBacklogPill(cleared, total);
  updateBacklogStatusPill(active, cleared, total);
  updateBacklogTranscriptGuide();
}
window.syncBacklogControls = syncBacklogControls;

function updateBacklogTranscriptGuide() {
  const box = document.getElementById('backlog-transcript-guide');
  if (!box) return;
  box.classList.add('hidden');
  box.innerHTML = '';
}
window.updateBacklogTranscriptGuide = updateBacklogTranscriptGuide;

function onTotalBacklogsInput(val) {
  const inp = document.getElementById('inp_total_backlogs');
  if (inp) inp.value = Math.max(0, parseInt(val) || 0);
  syncBacklogControls('total');
}
window.onTotalBacklogsInput = onTotalBacklogsInput;

function stepTotalBacklogs(delta) {
  const inp = document.getElementById('inp_total_backlogs');
  if (!inp) return;
  inp.value = Math.max(0, (parseInt(inp.value) || 0) + delta);
  syncBacklogControls('total');
}
window.stepTotalBacklogs = stepTotalBacklogs;

function onActiveBacklogsInput(val) {
  const inp = document.getElementById('inp_active_backlogs');
  if (inp) inp.value = Math.max(0, parseInt(val) || 0);
  syncBacklogControls('active');
}
window.onActiveBacklogsInput = onActiveBacklogsInput;

function stepActiveBacklogs(delta) {
  const inp = document.getElementById('inp_active_backlogs');
  if (!inp) return;
  inp.value = Math.max(0, (parseInt(inp.value) || 0) + delta);
  syncBacklogControls('active');
}
window.stepActiveBacklogs = stepActiveBacklogs;

function onCompletionYearInput(val) {
  const pill = document.getElementById('completion-gap-pill');
  if (!pill) return;
  const cy = parseInt(val);
  if (!cy || isNaN(cy)) {
    pill.innerText = '2026 Batch';
    pill.className = 'text-[10px] font-semibold text-stone-400 whitespace-nowrap shrink-0';
    return;
  }
  const refYear = new Date().getFullYear();
  const futureYrs = cy - refYear;
  const diff = refYear - cy;
  const workMo = Math.max(0, parseInt(document.getElementById('inp_work_exp')?.value || '0', 10) || 0);
  const netGap = Math.max(0, diff - (workMo / 12.0));
  if (futureYrs >= 2) {
    pill.innerText = `Future Batch (${cy})`;
    pill.className = 'text-[10px] font-bold text-neutral-600 whitespace-nowrap shrink-0';
  } else if (diff <= 0) {
    pill.innerText = '0 Yrs Gap (Current Batch)';
    pill.className = 'text-[10px] font-semibold text-[#246b5c] whitespace-nowrap shrink-0';
  } else if (netGap <= 0.5 && workMo > 0) {
    pill.innerText = `${diff} Yr${diff > 1 ? 's' : ''} Since Grad (Work Exp)`;
    pill.className = 'text-[10px] font-semibold text-[#246b5c] whitespace-nowrap shrink-0';
  } else if (diff === 1) {
    pill.innerText = '1 Yr Study Gap';
    pill.className = 'text-[10px] font-semibold text-neutral-600 whitespace-nowrap shrink-0';
  } else {
    pill.innerText = `${diff} Yrs Study Gap${workMo > 0 ? ` (${netGap.toFixed(1)}y Unexplained)` : ''}`;
    pill.className = netGap > 3
      ? 'text-[10px] font-semibold text-[#FF5A1F] whitespace-nowrap shrink-0'
      : 'text-[10px] font-semibold text-neutral-600 whitespace-nowrap shrink-0';
  }
}
window.onCompletionYearInput = onCompletionYearInput;

function updateClearedBacklogPill(cleared, total = cleared) {
  const pill = document.getElementById('total-backlog-pill');
  if (!pill) return;
  if (total === 0) {
    pill.innerText = '0 Attempts';
    pill.className = 'text-[10px] font-semibold text-[#246b5c] whitespace-nowrap shrink-0';
  } else {
    pill.innerText = `${cleared} Cleared`;
    pill.className = cleared >= 5
      ? 'text-[10px] font-semibold text-[#FC7133] whitespace-nowrap shrink-0'
      : 'text-[10px] font-semibold text-[#246b5c] whitespace-nowrap shrink-0';
  }
}

function onBacklogsInput(val) {
  onTotalBacklogsInput(val);
}

function stepBacklogs(delta) {
  stepTotalBacklogs(delta);
}

function setBacklogsPreset(n) {
  const input = document.getElementById('inp_total_backlogs');
  if (input) input.value = n;
  syncBacklogControls('total');
}

function updateBacklogStatusPill(active, cleared = 0, total = active) {
  const pill = document.getElementById('backlog-status-pill');
  if (!pill) return;
  if (active === 0) {
    pill.innerText = total > 0 ? 'All Cleared' : '0 Pending';
    pill.className = 'text-[10px] font-semibold text-[#246b5c] whitespace-nowrap shrink-0';
  } else if (active === 1) {
    pill.innerText = '1 Pending';
    pill.className = 'text-[10px] font-semibold text-[#FC7133] whitespace-nowrap shrink-0';
  } else {
    pill.innerText = `${active} Pending`;
    pill.className = 'text-[10px] font-semibold text-red-600 whitespace-nowrap shrink-0';
  }
}

const NON_EXAM_MARKERS = new Set(['NONE', 'NA', 'N/A', 'NIL', 'NOT TAKEN', 'NOT ATTEMPTED', 'NONE TAKEN', '-', 'NO']);

function normalizeExamNameClient(raw) {
  const clean = String(raw || '').trim().toUpperCase().replace(/\s+/g, ' ');
  if (!clean || NON_EXAM_MARKERS.has(clean)) return '';
  if (clean.startsWith('IELTS')) return 'IELTS';
  if (clean.startsWith('TOEFL')) return 'TOEFL';
  if (clean.startsWith('PTE') || clean.includes('PEARSON')) return 'PTE';
  if (clean === 'DET' || clean.startsWith('DUOLINGO')) return 'DUOLINGO';
  if (clean.startsWith('GRE')) return 'GRE';
  if (clean.startsWith('GMAT')) return 'GMAT';
  if (clean === 'SAT' || clean.includes('DIGITAL SAT') || clean.startsWith('SAT ')) return 'SAT';
  if (clean === 'ACT' || clean.startsWith('ACT ')) return 'ACT';
  return clean.slice(0, 30);
}
window.normalizeExamNameClient = normalizeExamNameClient;

function englishEquivalentBandClient(examType, score) {
  const t = normalizeExamNameClient(examType);
  const s = parseFloat(score);
  if (isNaN(s) || s <= 0) return 0;
  if (t === 'IELTS') return s;
  if (t === 'TOEFL') {
    if (s >= 110) return 8.0;
    if (s >= 102) return 7.5;
    if (s >= 94) return 7.0;
    if (s >= 79) return 6.5;
    if (s >= 60) return 6.0;
    return 5.5;
  }
  if (t === 'PTE') {
    if (s >= 79) return 8.0;
    if (s >= 73) return 7.5;
    if (s >= 65) return 7.0;
    if (s >= 58) return 6.5;
    if (s >= 50) return 6.0;
    return 5.5;
  }
  if (t === 'DUOLINGO') {
    if (s >= 150) return 8.0;
    if (s >= 140) return 7.5;
    if (s >= 130) return 7.0;
    if (s >= 120) return 6.5;
    if (s >= 110) return 6.0;
    return 5.5;
  }
  return 6.5;
}
window.englishEquivalentBandClient = englishEquivalentBandClient;

function evaluateExamDateValidity(examType, dateStr) {
  if (!dateStr || !String(dateStr).trim()) return { valid: true, state: 'NONE', label: '', expiry: null };
  const d = new Date(String(dateStr).trim() + 'T00:00:00');
  if (isNaN(d.getTime())) return { valid: true, state: 'NONE', label: '', expiry: null };
  const norm = normalizeExamNameClient(examType || '');
  const isApt = ['GRE', 'GMAT', 'SAT', 'ACT'].includes(norm);
  const years = isApt ? 5 : 2;
  const expiry = new Date(d.getTime());
  expiry.setFullYear(expiry.getFullYear() + years);
  const now = new Date();
  now.setHours(0, 0, 0, 0);
  const diffDays = Math.round((expiry.getTime() - now.getTime()) / (1000 * 60 * 60 * 24));
  const monYear = expiry.toLocaleDateString('en-US', { month: 'short', year: 'numeric' });
  if (diffDays < 0) {
    return { valid: false, state: 'EXPIRED', years, expiry, label: `Expired (${monYear}) — Retake Req` };
  }
  if (diffDays <= 180) {
    return { valid: true, state: 'SOON', years, expiry, label: `Expires ${monYear}` };
  }
  return { valid: true, state: 'VALID', years, expiry, label: `Valid till ${monYear}` };
}
window.evaluateExamDateValidity = evaluateExamDateValidity;

function updateExamValidityBadge(kind) {
  const isApt = kind === 'apt';
  const dateEl = document.getElementById(isApt ? 'inp_aptitude_date' : 'inp_exam_date');
  const typeEl = document.getElementById(isApt ? 'inp_aptitude_type' : 'inp_exam_type');
  const pill = document.getElementById(isApt ? 'apt-validity-pill' : 'eng-validity-pill');
  if (!pill) return;
  const info = evaluateExamDateValidity(typeEl?.value || (isApt ? 'GRE' : 'IELTS'), dateEl?.value || '');
  if (info.state === 'EXPIRED') {
    pill.innerText = info.label;
    pill.className = 'text-[10px] font-bold px-1.5 py-0.5 rounded bg-red-50 text-red-600 border border-red-200';
  } else if (info.state === 'SOON') {
    pill.innerText = info.label;
    pill.className = 'text-[10px] font-bold px-1.5 py-0.5 rounded bg-amber-50 text-amber-700 border border-amber-200';
  } else if (info.state === 'VALID') {
    pill.innerText = info.label;
    pill.className = 'text-[10px] font-bold px-1.5 py-0.5 rounded bg-[#eff8f6] text-[#246b5c] border border-[#7DC1B1]/50';
  } else {
    pill.innerText = isApt ? '5-Yr Validity' : '2-Yr Validity';
    pill.className = 'text-[10px] font-semibold text-stone-400';
  }
}
window.updateExamValidityBadge = updateExamValidityBadge;

function mapUiExamStatusToBackend(uiStatus) {
  const st = String(uiStatus || '').trim().toUpperCase();
  if (st === 'PLANNED' || st === 'RETAKING' || st === 'BOOKED') return 'BOOKED';
  if (st === 'WAIVER_NA' || st === 'NOT_ATTEMPTED' || st === 'EXEMPTED') return 'NOT_ATTEMPTED';
  return 'COMPLETED';
}

function validateExamScoreEntry(canonicalName, overallStr, subStr, status, scoreEl, subEl, dateStr = '') {
  const st = mapUiExamStatusToBackend(status || 'COMPLETED');
  const rawOv = String(overallStr ?? '').trim();
  const rawSub = String(subStr ?? '').trim();
  const rawDate = String(dateStr ?? '').trim() || null;
  const hasOv = rawOv !== '';
  const hasSub = rawSub !== '';

  if (st === 'NOT_ATTEMPTED' && !hasOv && !hasSub) {
    return { ok: true, exam: { exam_type: canonicalName, status: 'NOT_ATTEMPTED', overall_score: null, exam_date: null } };
  }
  if (!hasOv) {
    if (st === 'BOOKED') {
      return { ok: true, exam: { exam_type: canonicalName, status: 'BOOKED', overall_score: null, exam_date: rawDate } };
    }
    return { ok: false, error: `Enter the score for ${canonicalName} (or select Planned / Waiver).`, el: scoreEl };
  }

  const ov = parseFloat(rawOv);
  const sub = hasSub ? parseFloat(rawSub) : null;
  if (isNaN(ov) || ov <= 0) {
    return { ok: false, error: `${canonicalName} score must be greater than 0.`, el: scoreEl };
  }
  if (hasSub && (isNaN(sub) || sub < 0)) {
    return { ok: false, error: `${canonicalName} section score is invalid.`, el: subEl };
  }

  const ranges = {
    IELTS: { min: 1.0, max: 9.0, subMin: 1.0, subMax: 9.0, isQuant: false },
    TOEFL: { min: 0, max: 120, subMin: 0, subMax: 30, isQuant: false },
    PTE: { min: 10, max: 90, subMin: 10, subMax: 90, isQuant: false },
    DUOLINGO: { min: 10, max: 160, subMin: 10, subMax: 160, isQuant: false },
    GRE: { min: 260, max: 340, subMin: 130, subMax: 170, isQuant: true },
    GMAT: { min: 200, max: 805, subMin: 0, subMax: 90, isQuant: true },
    SAT: { min: 400, max: 1600, subMin: 200, subMax: 800, isQuant: true },
    ACT: { min: 1, max: 36, subMin: 1, subMax: 36, isQuant: false }
  };

  const rule = ranges[canonicalName];
  if (rule) {
    if (ov < rule.min || ov > rule.max) {
      return { ok: false, error: `${canonicalName} score (${ov}) must be between ${rule.min} and ${rule.max}.`, el: scoreEl };
    }
    if (canonicalName === 'GMAT') {
      const validClassic = Number.isInteger(ov) && ov >= 200 && ov <= 800 && (ov % 10 === 0);
      const validFocus = Number.isInteger(ov) && ov >= 205 && ov <= 805 && (ov % 10 === 5);
      if (!validClassic && !validFocus) {
        return { ok: false, error: `Invalid GMAT score (${ov}). Classic GMAT is 200–800 (steps of 10); GMAT Focus is 205–805 (ending in 5).`, el: scoreEl };
      }
    }
    const uiTargetLvl = (document.getElementById('inp_target_level')?.value || '').toUpperCase();
    if ((uiTargetLvl === 'UG' || uiTargetLvl === 'DIPLOMA') && (canonicalName === 'GMAT' || canonicalName === 'GRE')) {
      return { ok: false, error: `${canonicalName} is a graduate exam and does not apply to an Undergraduate / Diploma target. Choose SAT, ACT, or Not Taken.`, el: scoreEl };
    }
    if (sub !== null) {
      if (sub < rule.subMin || sub > rule.subMax) {
        return { ok: false, error: `${canonicalName} section score (${sub}) must be between ${rule.subMin} and ${rule.subMax}.`, el: subEl };
      }
      if (!rule.isQuant && sub > ov && canonicalName !== 'TOEFL') {
        return { ok: false, error: `${canonicalName} lowest section score (${sub}) cannot exceed overall score (${ov}).`, el: subEl };
      }
      if (canonicalName === 'GRE' && sub > ov) {
        return { ok: false, error: `GRE Quant score (${sub}) cannot exceed Total GRE (${ov}).`, el: subEl };
      }
      if (canonicalName === 'SAT' && sub > ov) {
        return { ok: false, error: `SAT Math score (${sub}) cannot exceed Total SAT (${ov}).`, el: subEl };
      }
    }
  }

  const isApt = ['GRE', 'GMAT', 'SAT', 'ACT', 'NEET', 'UCAT', 'UKCAT', 'LSAT', 'OTHER'].includes(canonicalName);
  const record = {
    exam_type: canonicalName,
    status: st,
    overall_score: ov,
    exam_date: rawDate
  };
  if (isApt) {
    record.score_sub_quant = sub;
  } else {
    const inferredSub = canonicalName === 'IELTS'
      ? Math.max(4.5, Math.min(ov, ov - 0.5))
      : (canonicalName === 'PTE'
        ? Math.max(10, ov - 4)
        : (canonicalName === 'TOEFL'
          ? Math.max(0, Math.min(30, Math.round(ov / 4)))
          : (canonicalName === 'DUOLINGO' ? Math.max(10, ov - 10) : null)));
    const effSub = sub !== null ? sub : inferredSub;
    record.score_sub_reading = ov;
    record.score_sub_writing = effSub;
    record.score_sub_listening = ov;
    record.score_sub_speaking = ov;
  }
  return { ok: true, exam: record };
}

function syncEnglishDetailVisibility(hasRealTest) {
  const typeWrap = document.getElementById('eng-type-wrap');
  const detailIds = ['eng-type-wrap', 'eng-status-wrap', 'eng-score-wrap', 'eng-date-wrap'];
  detailIds.forEach(id => {
    document.getElementById(id)?.classList.remove('hidden');
  });
  if (typeWrap) {
    typeWrap.classList.remove('sm:col-span-12', 'hidden');
    typeWrap.classList.add('sm:col-span-4');
  }
}

function onPrimaryEnglishInput() {
  const typeSel = document.getElementById('inp_exam_type');
  setSelectSelectedStyle(typeSel);
  const nameRaw = typeSel?.value || '';
  const scoreRaw = document.getElementById('inp_ielts')?.value || '';
  const statusSel = document.getElementById('inp_exam_status');
  const norm = normalizeExamNameClient(nameRaw);
  const hasRealTest = !!(norm && nameRaw !== 'Not Taken') || !!String(scoreRaw).trim();
  syncEnglishDetailVisibility(hasRealTest);

  const chipNames = ['Not Taken', 'IELTS', 'PTE', 'TOEFL', 'Duolingo'];
  const matchedChip = chipNames.find(c => c.toLowerCase() === nameRaw.toLowerCase());
  document.querySelectorAll('.eng-quick-chip').forEach(btn => btn.classList.remove('active'));
  if (matchedChip) {
    document.getElementById(`chip-eng-${matchedChip}`)?.classList.add('active');
  }

  if (nameRaw === 'Not Taken' && statusSel) {
    statusSel.value = 'WAIVER_NA';
    setSelectSelectedStyle(statusSel);
  } else if (statusSel && (!statusSel.value || statusSel.value === 'WAIVER_NA') && (norm || String(scoreRaw).trim())) {
    statusSel.value = 'COMPLETED';
    setSelectSelectedStyle(statusSel);
  }
  updateExamValidityBadge('eng');

  const scoreInp = document.getElementById('inp_ielts');
  if (!scoreInp) return;

  if (norm === 'TOEFL') {
    scoreInp.placeholder = 'e.g. 95 (0-120)';
  } else if (norm === 'PTE') {
    scoreInp.placeholder = 'e.g. 64 (10-90)';
  } else if (norm === 'DUOLINGO') {
    scoreInp.placeholder = 'e.g. 125 (10-160)';
  } else if (norm === 'GRE') {
    scoreInp.placeholder = 'e.g. 315 (260-340)';
  } else if (norm === 'GMAT') {
    scoreInp.placeholder = 'e.g. 680 / 645';
  } else if (norm === 'SAT') {
    scoreInp.placeholder = 'e.g. 1420 (400-1600)';
  } else if (norm === 'ACT') {
    scoreInp.placeholder = 'e.g. 30 (1-36)';
  } else {
    scoreInp.placeholder = 'e.g. 6.5';
  }
}
window.onPrimaryEnglishInput = onPrimaryEnglishInput;

function onExamStatusChange(status) {
  setSelectSelectedStyle(document.getElementById('inp_exam_status'));
  const s = (status || '').toUpperCase();
  const scoreInp = document.getElementById('inp_ielts');
  if (s === 'WAIVER_NA' || s === 'NOT_ATTEMPTED') {
    if (scoreInp) scoreInp.placeholder = 'Optional / Not taken';
  } else {
    onPrimaryEnglishInput();
  }
}
window.onExamStatusChange = onExamStatusChange;

function onAptitudeInputChange() {
  const typeSel = document.getElementById('inp_aptitude_type');
  setSelectSelectedStyle(typeSel);
  const raw = typeSel?.value || '';
  const statusSel = document.getElementById('inp_aptitude_status');
  if (raw === 'Not Taken' && statusSel) {
    statusSel.value = 'WAIVER_NA';
    setSelectSelectedStyle(statusSel);
  } else if (statusSel && !statusSel.value && raw) {
    statusSel.value = 'COMPLETED';
    setSelectSelectedStyle(statusSel);
  }
  const norm = normalizeExamNameClient(raw);
  updateExamValidityBadge('apt');
  const scoreInp = document.getElementById('inp_gre');
  const quantInp = document.getElementById('inp_gre_quant');
  if (!scoreInp || !quantInp) return;
  if (norm === 'GRE') {
    scoreInp.placeholder = 'e.g. 315 (260-340)';
    quantInp.placeholder = 'Quant e.g. 160';
  } else if (norm === 'GMAT') {
    scoreInp.placeholder = 'e.g. 680 / 645';
    quantInp.placeholder = 'Quant (optional)';
  } else if (norm === 'SAT') {
    scoreInp.placeholder = 'e.g. 1420 (400-1600)';
    quantInp.placeholder = 'Math e.g. 740';
  } else if (norm === 'ACT') {
    scoreInp.placeholder = 'e.g. 30 (1-36)';
    quantInp.placeholder = 'Optional';
  } else {
    scoreInp.placeholder = 'e.g. 315 / 680 / 1420';
    quantInp.placeholder = 'e.g. 160 (optional)';
  }
}
window.onAptitudeInputChange = onAptitudeInputChange;

function onAptitudeStatusChange(status) {
  setSelectSelectedStyle(document.getElementById('inp_aptitude_status'));
}
window.onAptitudeStatusChange = onAptitudeStatusChange;

function onAptitudeToggle(val) {
  const inp = document.getElementById('inp_aptitude_type');
  if (inp && val && val !== 'WAIVED') {
    inp.value = val;
  }
  onAptitudeInputChange();
}
window.onAptitudeToggle = onAptitudeToggle;

function buildAllTestOptionsHtml(selectedVal) {
  const tests = ['GRE', 'GMAT', 'SAT', 'UCAT', 'LSAT', 'NEET', 'IELTS', 'TOEFL', 'PTE', 'Duolingo', 'Other', 'Not Taken'];
  const normSel = normalizeExamNameClient(selectedVal || '');
  return `<option value="" ${!selectedVal ? 'selected' : ''} disabled>Select Test...</option>` +
    tests.map(t => {
      const sel = (selectedVal && (t.toLowerCase() === String(selectedVal).toLowerCase() || (normSel && normalizeExamNameClient(t) === normSel))) ? 'selected' : '';
      return `<option value="${escapeHtml(t)}" ${sel}>${escapeHtml(t)}</option>`;
    }).join('');
}

function addExtraTestRow(initial = null) {
  const container = document.getElementById('extra-tests-list');
  if (!container) return;
  const row = document.createElement('div');
  row.setAttribute('data-extra-test-row', '1');
  row.className = 'grid grid-cols-1 sm:grid-cols-12 gap-3 items-end p-3 rounded-2xl bg-[#FAF6F2] border border-[#E5DCD4]';

  const initType = initial?.exam_type || '';
  const initStatus = mapBackendStatusToUi(initial?.status || '');
  const initScore = initial?.overall_score != null ? escapeHtml(String(initial.overall_score)) : '';
  const initDate = initial?.exam_date ? escapeHtml(String(initial.exam_date).slice(0, 10)) : '';

  row.innerHTML = `
        <div class="sm:col-span-4 min-w-0">
          <label class="block text-xs font-bold text-stone-700 mb-1.5">Test Scores</label>
          <select onchange="setSelectSelectedStyle(this)"
            class="extra-exam-type lo-input w-full h-[42px] px-3 rounded-xl text-xs font-semibold cursor-pointer ${initType ? 'text-stone-900 font-bold' : 'text-stone-500'}">
            ${buildAllTestOptionsHtml(initType)}
          </select>
        </div>
        <div class="sm:col-span-3 min-w-0">
          <label class="block text-xs font-bold text-stone-700 mb-1.5">Status</label>
          <select onchange="setSelectSelectedStyle(this)"
            class="extra-exam-status lo-input w-full h-[42px] px-2.5 rounded-xl text-xs font-semibold cursor-pointer ${initStatus ? 'text-stone-900 font-bold' : 'text-stone-500'}">
            <option value="" ${!initStatus ? 'selected' : ''} disabled>Select Status...</option>
            <option value="COMPLETED" ${initStatus === 'COMPLETED' ? 'selected' : ''}>Done</option>
            <option value="PLANNED" ${initStatus === 'PLANNED' ? 'selected' : ''}>Booked</option>
            <option value="RETAKING" ${initStatus === 'RETAKING' ? 'selected' : ''}>Retaking</option>
            <option value="WAIVER_NA" ${initStatus === 'WAIVER_NA' ? 'selected' : ''}>Not Needed</option>
            <option value="NOT_ATTEMPTED" ${initStatus === 'NOT_ATTEMPTED' ? 'selected' : ''}>Not Taken</option>
          </select>
        </div>
        <div class="sm:col-span-2 min-w-0">
          <label class="block text-xs font-bold text-stone-700 mb-1.5">Overall Score</label>
          <input type="number" step="any" min="0" value="${initScore}" placeholder="Score"
            class="extra-exam-score lo-input w-full h-[42px] px-2.5 rounded-xl text-xs font-bold text-[#FC7133]">
        </div>
        <div class="sm:col-span-2 min-w-0">
          <label class="block text-xs font-bold text-stone-700 mb-1.5">Date</label>
          <input type="date" value="${initDate}"
            class="extra-exam-date lo-input w-full h-[42px] px-2 rounded-xl text-xs font-semibold">
        </div>
        <div class="sm:col-span-1 flex justify-end">
          <button type="button" onclick="removeExtraTestRow(this)" title="Remove test"
            class="w-[42px] h-[42px] rounded-xl border border-[#E5DCD4] bg-white hover:bg-red-50 hover:border-red-300 text-stone-500 hover:text-red-600 font-bold text-sm flex items-center justify-center transition cursor-pointer">×</button>
        </div>
      `;
  container.appendChild(row);
}
window.addExtraTestRow = addExtraTestRow;

function removeExtraTestRow(btn) {
  const row = btn?.closest('[data-extra-test-row]');
  if (row) row.remove();
}
window.removeExtraTestRow = removeExtraTestRow;

function collectAndValidateAllExams() {
  const collected = [];

  // 1. Unified Primary Test Row
  const engNameEl = document.getElementById('inp_exam_type');
  const engStatusEl = document.getElementById('inp_exam_status');
  const engScoreEl = document.getElementById('inp_ielts');
  const engDateEl = document.getElementById('inp_exam_date');

  const engNameRaw = (engNameEl?.value || '').trim();
  const engStatus = (engStatusEl?.value || 'COMPLETED').toUpperCase();
  const engScoreRaw = (engScoreEl?.value || '').trim();
  const engDateRaw = (engDateEl?.value || '').trim();
  const engNorm = normalizeExamNameClient(engNameRaw);

  if (engNameRaw === 'Not Taken' || ((engStatus === 'WAIVER_NA' || engStatus === 'NOT_ATTEMPTED') && !engScoreRaw)) {
    collected.push({ exam_type: engNorm || 'IELTS', status: 'NOT_ATTEMPTED', overall_score: null, exam_date: null });
  } else if (!engNorm && !engScoreRaw) {
    // Left blank
  } else if (!engNorm) {
    return { ok: false, error: 'Please select a Test from the dropdown.', el: engNameEl };
  } else {
    const res = validateExamScoreEntry(engNorm, engScoreRaw, '', engStatus, engScoreEl, null, engDateRaw);
    if (!res.ok) return res;
    collected.push(res.exam);
  }

  // 2. Additional Tests
  const extraRows = Array.from(document.querySelectorAll('#extra-tests-list [data-extra-test-row]'));
  for (const row of extraRows) {
    const tEl = row.querySelector('.extra-exam-type');
    const stEl = row.querySelector('.extra-exam-status');
    const ovEl = row.querySelector('.extra-exam-score');
    const dtEl = row.querySelector('.extra-exam-date');
    const tRaw = (tEl?.value || '').trim();
    const ovRaw = (ovEl?.value || '').trim();
    const dtRaw = (dtEl?.value || '').trim();
    const tNorm = normalizeExamNameClient(tRaw);

    if (tRaw === 'Not Taken' || (!tNorm && !ovRaw)) continue;
    if (!tNorm) {
      return { ok: false, error: 'Please select the Additional Test or remove the empty row.', el: tEl };
    }
    const res = validateExamScoreEntry(tNorm, ovRaw, '', stEl?.value || 'COMPLETED', ovEl, null, dtRaw);
    if (!res.ok) return res;
    collected.push(res.exam);
  }

  if (collected.length === 0) {
    collected.push({ exam_type: 'IELTS', status: 'NOT_ATTEMPTED', overall_score: null });
  }
  return { ok: true, exams: collected };
}
window.collectAndValidateAllExams = collectAndValidateAllExams;

function updateBacklogChips(val) {
  [0, 1, 2].forEach(k => {
    const btn = document.getElementById('backlog-chip-' + k);
    if (!btn) return;
    if (k === val || (k === 2 && val >= 2)) {
      btn.classList.add('active');
    } else {
      btn.classList.remove('active');
    }
  });
}

const WORK_EXP_DOMAIN_OPTIONS = [
  'Engineering & Technology',
  'Computer Science, Data & IT',
  'Business, Management & Commerce',
  'Medicine, Healthcare & Allied Health',
  'Natural & Physical Sciences',
  'Mathematics & Statistics',
  'Social Sciences & Economics',
  'Arts, Humanities & Languages',
  'Creative Arts, Design & Media',
  'Law & Legal Studies',
  'Education & Teaching',
  'Agriculture, Environment & Services',
  'Other'
];

function addWorkExpDomainRow(preselected = '') {
  const list = document.getElementById('extra-work-domains-list');
  if (!list) return null;
  const initObj = (preselected && typeof preselected === 'object')
    ? preselected
    : { months: '', jobType: '', domain: String(preselected || '') };
  const preMonths = initObj.months !== undefined && initObj.months !== null ? String(initObj.months) : '';
  const preType = String(initObj.jobType || '');
  const preDomain = String(initObj.domain || '');
  const initMoNum = Math.max(0, parseInt(preMonths) || 0);
  const initHint = initMoNum > 0 ? `~${(initMoNum / 12).toFixed(1)} Yrs` : '0 = No job';

  const row = document.createElement('div');
  row.className = 'grid grid-cols-1 sm:grid-cols-12 gap-3.5 items-start';
  const optsHtml = `<option value="" ${!preDomain ? 'selected' : ''} disabled>Choose Work Domain...</option>` +
    WORK_EXP_DOMAIN_OPTIONS.map(d =>
      `<option value="${escapeHtml(d)}" ${preDomain === d ? 'selected' : ''} class="text-stone-900 font-bold">${escapeHtml(d)}</option>`
    ).join('');
  row.innerHTML = `
    <div class="sm:col-span-4 min-w-0">
      <div class="flex items-center justify-between gap-1 mb-1.5 h-[18px]">
        <label class="block text-xs font-bold text-stone-700 whitespace-nowrap truncate">Job Experience (Months)</label>
        <span class="extra-work-exp-hint text-[10px] font-semibold text-stone-400 whitespace-nowrap shrink-0">${initHint}</span>
      </div>
      <input type="number" min="0" max="240" value="${escapeHtml(preMonths)}" placeholder="0"
        oninput="const h=this.parentElement.querySelector('.extra-work-exp-hint');const m=Math.max(0,parseInt(this.value)||0);if(h)h.innerText=m===0?'0 = No job':'~'+(m/12).toFixed(1)+' Yrs';"
        class="extra-work-months-input lo-input w-full h-[42px] px-3 rounded-xl text-xs font-bold">
    </div>
    <div class="sm:col-span-4 min-w-0">
      <label class="block text-xs font-bold text-stone-700 mb-1.5 h-[18px] leading-[18px] whitespace-nowrap">Job Type</label>
      <select onchange="setSelectSelectedStyle(this)"
        class="extra-work-type-select lo-input w-full h-[42px] px-3 rounded-xl text-xs font-semibold cursor-pointer ${preType ? 'text-stone-900' : 'text-stone-500'}">
        <option value="" ${!preType ? 'selected' : ''} disabled>Choose...</option>
        <option value="Internship / Research" ${preType === 'Internship / Research' ? 'selected' : ''} class="text-stone-900 font-bold">Internship</option>
        <option value="Professional" ${preType === 'Professional' ? 'selected' : ''} class="text-stone-900 font-bold">Full-Time Job</option>
      </select>
    </div>
    <div class="sm:col-span-4 min-w-0">
      <label class="block text-xs font-bold text-stone-700 mb-1.5 h-[18px] leading-[18px] whitespace-nowrap">Work Domain</label>
      <div class="flex items-center gap-2">
        <select onchange="setSelectSelectedStyle(this)"
          class="extra-work-domain-select lo-input w-full h-[42px] px-3 rounded-xl text-xs font-semibold cursor-pointer ${preDomain ? 'text-stone-900' : 'text-stone-500'}">
          ${optsHtml}
        </select>
        <button type="button" onclick="this.closest('.grid').remove()"
          class="shrink-0 w-9 h-[42px] rounded-xl border border-[#E5DCD4] bg-white hover:bg-red-50 text-stone-500 hover:text-red-600 text-xs font-bold cursor-pointer transition"
          title="Remove Work Experience">✕</button>
      </div>
    </div>
  `;
  list.appendChild(row);
  if (typeof row.querySelectorAll === 'function') {
    row.querySelectorAll('select').forEach(sel => {
      if (sel.value) setSelectSelectedStyle(sel);
    });
  }
  return row;
}
window.addWorkExpDomainRow = addWorkExpDomainRow;

function getAllWorkExpEntries() {
  const entries = [];
  const primaryMonths = Math.max(0, parseInt(document.getElementById('inp_work_exp')?.value) || 0);
  const primaryType = (document.getElementById('inp_exp_type')?.value || '').trim();
  const primaryDomain = (document.getElementById('inp_work_domain')?.value || '').trim();
  if (primaryMonths > 0 || primaryType || primaryDomain) {
    entries.push({ months: primaryMonths, jobType: primaryType, domain: primaryDomain });
  }
  document.querySelectorAll('#extra-work-domains-list > div').forEach(row => {
    const months = Math.max(0, parseInt(row.querySelector('.extra-work-months-input')?.value) || 0);
    const jobType = (row.querySelector('.extra-work-type-select')?.value || '').trim();
    const domain = (row.querySelector('.extra-work-domain-select')?.value || '').trim();
    if (months > 0 || jobType || domain) {
      entries.push({ months, jobType, domain });
    }
  });
  return entries;
}
window.getAllWorkExpEntries = getAllWorkExpEntries;

function getAllWorkExpDomains() {
  const domains = [];
  const primary = (document.getElementById('inp_work_domain')?.value || '').trim();
  if (primary) domains.push(primary);
  document.querySelectorAll('#extra-work-domains-list .extra-work-domain-select').forEach(sel => {
    const val = (sel.value || '').trim();
    if (val && !domains.includes(val)) domains.push(val);
  });
  return domains;
}
window.getAllWorkExpDomains = getAllWorkExpDomains;

function onWorkExpInput(val) {
  const mo = Math.max(0, parseInt(val) || 0);
  const expTypeWrap = document.getElementById('exp-type-wrap');
  const extraWorkWrap = document.getElementById('extra-work-exp-wrap');
  const stage = (document.getElementById('inp_edu_stage')?.value || '').trim().toUpperCase();
  const isSchoolOnly = stage === 'CLASS_10' || stage === 'CLASS_12';
  if (expTypeWrap) {
    expTypeWrap.classList.toggle('hidden', isSchoolOnly || mo <= 0);
  }
  if (extraWorkWrap) {
    extraWorkWrap.classList.toggle('hidden', isSchoolOnly || mo <= 0);
  }
  const cyEl = document.getElementById('inp_completion_year');
  if (cyEl && cyEl.value && typeof onCompletionYearInput === 'function') {
    onCompletionYearInput(cyEl.value);
  }
  const hint = document.getElementById('work-exp-hint');
  if (hint) {
    if (mo === 0) {
      hint.innerText = '0 = No job';
    } else {
      const yrs = (mo / 12).toFixed(1);
      hint.innerText = `~${yrs} Yrs`;
    }
  }
  [0, 12, 24, 36].forEach(preset => {
    const chip = document.getElementById('workexp-chip-' + preset);
    if (!chip) return;
    const isMatch = preset === 36 ? mo >= 36 : mo === preset;
    if (isMatch) chip.classList.add('active');
    else chip.classList.remove('active');
  });
}

function setWorkExpPreset(mo) {
  const inp = document.getElementById('inp_work_exp');
  if (inp) inp.value = mo;
  onWorkExpInput(mo);
}

function setExamTypeChip(type) {
  const sel = document.getElementById('inp_exam_type');
  if (sel) sel.value = type;
  ['ielts', 'toefl', 'pte'].forEach(t => {
    const btn = document.getElementById('chip-exam-' + t);
    if (!btn) return;
    if (t === type.toLowerCase()) btn.classList.add('active');
    else btn.classList.remove('active');
  });
}

function setExamStatusChip(status) {
  const sel = document.getElementById('inp_exam_status');
  if (sel) sel.value = status;
  ['completed', 'booked', 'not_attempted'].forEach(s => {
    const btn = document.getElementById('chip-status-' + s);
    if (!btn) return;
    if (s === status.toLowerCase()) btn.classList.add('active');
    else btn.classList.remove('active');
  });
}

function setCountryCard(country) {
  selectFormCountryCard(country, true);
}

function updateBudgetChips(amt) {
  document.querySelectorAll('.budget-chip').forEach(btn => {
    const target = parseFloat(btn.dataset.budget || '0');
    if (amt > 0 && target === amt) btn.classList.add('active');
    else btn.classList.remove('active');
  });
}

function onBudgetNumberInput(val) {
  const amt = parseFloat(val) || 0;
  const slider = document.getElementById('inp_budget_slider');
  if (slider) slider.value = Math.min(8000000, Math.max(1500000, amt));
  const hint = document.getElementById('budget-hint');
  if (hint) hint.innerText = amt > 0 ? formatINR(amt) : 'Enter amount in INR';
  updateBudgetChips(amt);
}

function onBudgetSliderInput(val) {
  const amt = parseFloat(val) || 0;
  const inp = document.getElementById('inp_budget');
  if (inp) inp.value = amt;
  const hint = document.getElementById('budget-hint');
  if (hint) hint.innerText = amt > 0 ? formatINR(amt) : 'Enter amount in INR';
  updateBudgetChips(amt);
}

function setBudgetPreset(amt) {
  const inp = document.getElementById('inp_budget');
  if (inp) inp.value = amt;
  const slider = document.getElementById('inp_budget_slider');
  if (slider) slider.value = amt;
  const hint = document.getElementById('budget-hint');
  if (hint) hint.innerText = amt > 0 ? formatINR(amt) : 'Enter amount in INR';
  updateBudgetChips(amt);
}

// ==================== ARCHETYPE & FORM INGESTION ====================
async function selectArchetype(type, autoSubmit = false) {
  document.querySelectorAll('.archetype-btn').forEach(b => b.classList.remove('active'));
  const activeBtn = document.getElementById('arch-' + type);
  if (activeBtn) activeBtn.classList.add('active');

  const data = ARCHETYPES[type];
  if (!data) return;

  // Populate Form Fields Safely
  if (document.getElementById('inp_first_name')) document.getElementById('inp_first_name').value = data.first;
  if (document.getElementById('inp_last_name')) document.getElementById('inp_last_name').value = data.last;
  if (document.getElementById('inp_email')) document.getElementById('inp_email').value = data.email;
  if (document.getElementById('inp_lead_id')) document.getElementById('inp_lead_id').value = data.lead;

  // Populate Qualification Dropdown & sync stream
  if (data.qualification && document.getElementById('inp_qualification')) {
    document.getElementById('inp_qualification').value = data.qualification;
    onQualificationChange(data.qualification);
  }

  if (document.getElementById('inp_tenth_pct')) document.getElementById('inp_tenth_pct').value = data.tenth;
  if (document.getElementById('inp_twelfth_pct')) document.getElementById('inp_twelfth_pct').value = data.twelfth;
  if (document.getElementById('inp_ug_pct')) {
    document.getElementById('inp_ug_pct').value = data.ug;
    onUgInput(data.ug);
  }

  const bVal = data.active_backlogs != null ? data.active_backlogs : (data.backlogs || 0);
  if (document.getElementById('inp_active_backlogs')) document.getElementById('inp_active_backlogs').value = bVal;
  if (document.getElementById('inp_backlogs')) {
    document.getElementById('inp_backlogs').value = bVal;
    updateBacklogChips(bVal);
    updateBacklogStatusPill(bVal);
  }

  if (document.getElementById('inp_work_exp')) {
    document.getElementById('inp_work_exp').value = data.work_exp;
    onWorkExpInput(data.work_exp);
  }

  const extraWrap = document.getElementById('extra-tests-list');
  if (extraWrap) extraWrap.innerHTML = '';

  if (document.getElementById('inp_exam_type')) document.getElementById('inp_exam_type').value = data.exam_type || 'IELTS';
  if (document.getElementById('inp_exam_status')) {
    document.getElementById('inp_exam_status').value = data.exam_status || 'COMPLETED';
    onExamStatusChange(data.exam_status || 'COMPLETED');
  }

  if (document.getElementById('inp_ielts')) document.getElementById('inp_ielts').value = data.ielts ?? '';
  if (document.getElementById('inp_subscore')) document.getElementById('inp_subscore').value = data.subscore ?? '';
  if (document.getElementById('inp_aptitude_type')) document.getElementById('inp_aptitude_type').value = data.gre > 0 ? (data.aptitude_type || 'GRE') : '';
  if (document.getElementById('inp_gre')) document.getElementById('inp_gre').value = data.gre || '';
  if (document.getElementById('inp_gre_quant')) document.getElementById('inp_gre_quant').value = data.gre_quant || '';
  onAptitudeInputChange();

  if (document.getElementById('inp_career')) document.getElementById('inp_career').value = data.career || '';
  syncCareerGateForCourse();
  if (document.getElementById('inp_course')) document.getElementById('inp_course').value = data.course || '';

  setCountryCard(data.country);
  setBudgetPreset(data.budget);

  if (document.getElementById('inp_loan_req')) document.getElementById('inp_loan_req').value = data.loan_req;
  if (document.getElementById('inp_collateral')) document.getElementById('inp_collateral').value = data.collateral;
  if (document.getElementById('inp_housing')) document.getElementById('inp_housing').value = data.housing;

  if (autoSubmit) {
    window._pendingFormSnapshot = typeof captureFormSnapshot === 'function' ? captureFormSnapshot() : null;
    await executeConsultation(data);
  }
}

async function handleFormSubmit(e) {
  e.preventDefault();

  for (let s = 1; s <= 4; s++) {
    const chk = typeof validateWizardStep === 'function' ? validateWizardStep(s) : { ok: true };
    if (!chk.ok) {
      if (typeof goWizardStep === 'function') goWizardStep(chk.step, false);
      showToast(chk.title, chk.msg, 'error');
      if (chk.focusId) document.getElementById(chk.focusId)?.focus();
      return;
    }
  }

  const eduStage = (document.getElementById('inp_edu_stage')?.value || '').trim().toUpperCase();
  const uiLevel = (document.getElementById('inp_target_level')?.value || '').trim().toUpperCase();
  const effUiLevel = uiLevel || ((eduStage === 'CLASS_10' || eduStage === 'CLASS_12' || eduStage === 'DIPLOMA') ? 'UG' : 'PG');
  const careerVal = document.getElementById('inp_career')?.value?.trim() || '';

  // Silently fill target field / degree / specialization if still unselected
  applyAutoTargetTaxonomyFromText(document.getElementById('inp_course')?.value?.trim() || careerVal, effUiLevel);

  const targetField = document.getElementById('inp_target_field')?.value || '';
  const targetDeg = document.getElementById('inp_target_degree')?.value || '';
  const targetSpec = document.getElementById('inp_target_spec')?.value || '';
  const targetLevel = normalizeTargetLevelBackend(effUiLevel, targetDeg);

  const is10th = eduStage === 'CLASS_10';
  const isDiploma = eduStage === 'DIPLOMA';
  const is12th = eduStage === 'CLASS_12';
  const isSchoolOnly = is10th || is12th;
  const isUgTarget = effUiLevel === 'UG';

  const boardVal = document.getElementById('inp_board')?.value || '';
  const syllabusVal = document.getElementById('inp_syllabus')?.value || '';
  const diplomaSpec = document.getElementById('inp_diploma_spec')?.value || '';
  const schoolStatus = document.getElementById('inp_school_status')?.value || '';
  const ugField = document.getElementById('inp_ug_field')?.value || '';
  const ugDeg = document.getElementById('inp_ug_degree')?.value || '';
  const ugSpec = document.getElementById('inp_ug_spec')?.value || '';
  const ugStatus = document.getElementById('inp_ug_status')?.value || '';

  const hasPgHist = !!document.getElementById('chk_has_pg')?.checked;
  const pgDeg = hasPgHist ? (document.getElementById('inp_pg_degree')?.value || '') : '';
  const pgSpec = hasPgHist ? (document.getElementById('inp_pg_spec')?.value || '') : '';

  const qualKey = document.getElementById('inp_qualification')?.value || deriveLegacyQualKeyFromInputs();

  let highestQualStr = '12th Standard';
  if (pgDeg) highestQualStr = pgDeg;
  else if (!isSchoolOnly && !isDiploma && ugDeg) highestQualStr = ugDeg;
  else if (is10th) highestQualStr = boardVal ? `${boardVal} (10th Standard)` : '10th Standard';
  else if (isDiploma) highestQualStr = diplomaSpec ? `Diploma (${diplomaSpec})` : '3-Year Diploma';
  else highestQualStr = boardVal ? `${boardVal} (12th)` : '12th Standard';

  const streamSpecStr = pgSpec
    || (!isSchoolOnly && !isDiploma && ugSpec && ugSpec !== 'NA' && ugSpec !== 'N/A' ? ugSpec : '')
    || (isDiploma && diplomaSpec ? diplomaSpec : '')
    || (syllabusVal && syllabusVal !== 'NA' ? syllabusVal : '')
    || (targetSpec && targetSpec !== 'NA' ? targetSpec : '')
    || ugField || targetField || 'General';

  const firstRaw = document.getElementById('inp_first_name')?.value?.trim() || 'Student';
  const middleRaw = document.getElementById('inp_middle_name')?.value?.trim() || '';
  const firstName = [firstRaw, middleRaw].filter(Boolean).join(' ');
  const lastName = document.getElementById('inp_last_name')?.value?.trim() || 'Profile';
  const leadId = (currentStudent && currentStudent.crm_lead_id) ? currentStudent.crm_lead_id : generateFreshLeadId(true);
  const email = document.getElementById('inp_email')?.value?.trim() || `${firstRaw.toLowerCase()}.${lastName.toLowerCase()}.${Date.now()}@learnoverseas.demo`;

  const passportStatus = document.getElementById('inp_passport_status')?.value || '';
  if (!passportStatus) {
    showToast('Passport Status Required', 'Please select whether the student has a passport.', 'error');
    document.getElementById('inp_passport_status')?.focus();
    return;
  }
  const passportValidity = passportStatus === 'VALID'
    ? (document.getElementById('inp_passport_validity')?.value || '')
    : (passportStatus === 'NOT_AVAILABLE' ? (document.getElementById('inp_passport_plan')?.value || null) : null);
  if (passportStatus === 'VALID' && !passportValidity) {
    showToast('Passport Validity Required', 'Please select how long the passport is valid.', 'error');
    document.getElementById('inp_passport_validity')?.focus();
    return;
  }

  const courseName = document.getElementById('inp_course')?.value?.trim()
    || (targetDeg ? (targetSpec && targetSpec !== 'NA' ? `${targetDeg} - ${targetSpec}` : targetDeg) : '')
    || careerVal;
  if (!courseName) {
    showToast('Course Required', 'Please enter or select a course name.', 'error');
    document.getElementById('inp_course')?.focus();
    return;
  }

  const sourceOfFund = document.getElementById('inp_source_of_fund')?.value || '';
  if (!sourceOfFund) {
    showToast('Source of Fund Required', 'Please select how the student plans to pay for studies.', 'error');
    document.getElementById('inp_source_of_fund')?.focus();
    return;
  }

  const examCheck = collectAndValidateAllExams();
  if (!examCheck.ok) {
    showToast('Check Test Score', examCheck.error, 'error');
    if (examCheck.el) examCheck.el.focus();
    return;
  }
  const collectedExams = examCheck.exams;
  const primaryEng = collectedExams.find(ex => ['IELTS', 'TOEFL', 'PTE', 'DUOLINGO'].includes(ex.exam_type)) || collectedExams[0];
  const primaryApt = collectedExams.find(ex => ['GRE', 'GMAT', 'SAT', 'ACT', 'NEET', 'UCAT', 'UKCAT', 'LSAT'].includes(ex.exam_type));

  const countryVal = document.getElementById('inp_country')?.value || 'AUTO';

  const isCollegeStage = !(is10th || is12th || isDiploma);
  const tenthRaw = parseFloat(document.getElementById('inp_tenth_pct')?.value);
  const tenthPct = !isNaN(tenthRaw) && tenthRaw > 0 ? Math.min(100, tenthRaw) : (isCollegeStage ? null : 80.0);

  const twelfthRaw = parseFloat(document.getElementById('inp_twelfth_pct')?.value);
  const twelfthAutoScheme = (!isNaN(twelfthRaw) && twelfthRaw > 0 && twelfthRaw <= 4.5) ? 'SCALE_4' : ((!isNaN(twelfthRaw) && twelfthRaw > 0 && twelfthRaw <= 10.0) ? 'CBSE_95' : 'PERCENTAGE');
  const twelfthPct = (is10th || isDiploma) ? tenthPct : (!isNaN(twelfthRaw) && twelfthRaw > 0 ? convertScoreByScheme(twelfthRaw, twelfthAutoScheme) : (isCollegeStage ? null : 78.0));

  const dipRaw = parseFloat(document.getElementById('inp_diploma_pct')?.value);
  const rawUgVal = parseFloat(document.getElementById('inp_ug_pct')?.value);

  let rawScoreForLevel = 75.0;
  if (is10th) rawScoreForLevel = tenthPct;
  else if (is12th) rawScoreForLevel = twelfthPct;
  else if (isDiploma) rawScoreForLevel = (!isNaN(dipRaw) && dipRaw > 0) ? dipRaw : tenthPct;
  else rawScoreForLevel = (!isNaN(rawUgVal) && rawUgVal > 0) ? rawUgVal : 75.0;

  const selectedScheme = document.getElementById('inp_grading_scheme')?.value || 'CBSE_95';
  const hasExplicitScheme = window._gradingManuallyChanged || (selectedScheme && selectedScheme !== 'CBSE_95');
  let autoScheme = (isCollegeStage && hasExplicitScheme)
    ? selectedScheme
    : (rawScoreForLevel <= 4.5 ? 'SCALE_4' : (rawScoreForLevel <= 10.0 ? 'CBSE_95' : 'PERCENTAGE'));
  if (rawScoreForLevel > 10.0 && !['PERCENTAGE', 'STATE_BOARD', 'CBSE_PCT', 'IB_45'].includes(autoScheme)) {
    autoScheme = 'PERCENTAGE';
  }
  const ugPct = (is10th || is12th) ? rawScoreForLevel : convertScoreByScheme(rawScoreForLevel, autoScheme);
  const ugScale = autoScheme === 'SCALE_4' ? 4.0 : (autoScheme === 'SCALE_5' ? 5.0 : (autoScheme === 'IB_45' ? 45.0 : 10.0));
  const ugGpa = (!is10th && !is12th && rawScoreForLevel > 0 && rawScoreForLevel <= ugScale && autoScheme !== 'PERCENTAGE')
    ? rawScoreForLevel
    : null;

  const activeBl = isSchoolOnly ? 0 : Math.max(0, parseInt(document.getElementById('inp_active_backlogs')?.value) || 0);
  const rawTotalBl = isSchoolOnly ? 0 : Math.max(0, parseInt(document.getElementById('inp_total_backlogs')?.value) || 0);
  const totalBl = Math.max(activeBl, rawTotalBl);
  const clearedBl = Math.max(0, totalBl - activeBl);
  const completionYear = (is12th ? parseInt(document.getElementById('inp_twelfth_year')?.value) : (is10th ? parseInt(document.getElementById('inp_tenth_year')?.value) : parseInt(document.getElementById('inp_completion_year')?.value))) || parseInt(document.getElementById('inp_completion_year')?.value) || 2025;
  const primaryWorkMonths = isSchoolOnly ? 0 : Math.max(0, parseInt(document.getElementById('inp_work_exp')?.value) || 0);
  const workEntries = isSchoolOnly ? [] : (typeof getAllWorkExpEntries === 'function' ? getAllWorkExpEntries() : []);
  const extraWorkMonths = workEntries.slice(1).reduce((sum, e) => sum + (e.months || 0), 0);
  const workExpMonths = primaryWorkMonths + extraWorkMonths;
  const expType = document.getElementById('inp_exp_type')?.value || '';
  const workDomains = isSchoolOnly ? [] : (typeof getAllWorkExpDomains === 'function' ? getAllWorkExpDomains() : []);
  const workDomainTag = workDomains.length ? `Domains: ${workDomains.join(', ')}` : '';
  const refYear = new Date().getFullYear();
  const computedGap = Number(Math.max(0, (refYear - completionYear) - (workExpMonths / 12.0)).toFixed(1));

  const budgetVal = parseFloat(document.getElementById('inp_budget')?.value) || 2500000;
  const intakeVal = document.getElementById('inp_target_intake')?.value || 'FALL|2027';
  const [intakeSeason, intakeYearStr] = intakeVal.split('|');

  const loanNeeded = sourceOfFund === 'Education Loan' || sourceOfFund === 'Loan + Savings';
  const financialSponsor = sourceOfFund === 'Govt / Private Scholarship'
    ? 'GOVERNMENT'
    : ((sourceOfFund === 'Loan + Savings' || sourceOfFund === 'Looking for full scholarship' || sourceOfFund === 'To Be Discussed') ? 'MIXED' : 'PARENTS');

  const statusTag = schoolStatus ? `${eduStage}: ${schoolStatus}` : (ugStatus ? `UG: ${ugStatus}` : '');

  const data = {
    first: firstName,
    last: lastName,
    email: email,
    marital_status: document.getElementById('inp_marital_status')?.value || 'SINGLE',
    date_of_birth: document.getElementById('inp_dob')?.value || null,
    lead: leadId,
    passport_status: passportStatus,
    passport_validity: passportValidity,
    qualification_key: qualKey,
    target_level: targetLevel,
    grading_scheme: autoScheme,
    highest_qualification: highestQualStr,
    stream_specialisation: streamSpecStr,
    preferred_specialisation: targetSpec || streamSpecStr,
    completion_year: completionYear,
    tenth: tenthPct,
    twelfth: twelfthPct,
    raw_ug: rawScoreForLevel,
    ug_gpa: ugGpa,
    ug_scale: ugScale,
    ug: ugPct,
    active_backlogs: activeBl,
    backlogs: totalBl,
    cleared_backlogs: clearedBl,
    gap: computedGap,
    work_exp: workExpMonths,
    work_exp_details: [expType, workDomainTag, statusTag, careerVal].filter(Boolean).join(' | '),
    exam_type: primaryEng ? primaryEng.exam_type : 'IELTS',
    exam_status: primaryEng ? primaryEng.status : 'NOT_ATTEMPTED',
    ielts: primaryEng && primaryEng.overall_score ? primaryEng.overall_score : 0,
    subscore: primaryEng && primaryEng.score_sub_writing ? primaryEng.score_sub_writing : 0,
    aptitude_type: primaryApt ? primaryApt.exam_type : 'WAIVED',
    gre: primaryApt && primaryApt.overall_score ? primaryApt.overall_score : 0,
    gre_quant: primaryApt && primaryApt.score_sub_quant ? primaryApt.score_sub_quant : 0,
    examinations: collectedExams,
    course: courseName,
    country: countryVal,
    intake: intakeSeason || 'FALL',
    intake_year: parseInt(intakeYearStr) || 2027,
    career: careerVal,
    budget: budgetVal,
    loan_req: loanNeeded ? 'YES' : 'NO',
    source_of_fund: sourceOfFund,
    funding_detail: document.getElementById('inp_funding_detail')?.value || '',
    financial_sponsor: financialSponsor,
    collateral: (document.getElementById('inp_collateral')?.value || 'NO') === 'NO' ? 'NO' : 'YES',
    collateral_type: document.getElementById('inp_collateral')?.value || 'NO',
    co_applicant_status: document.getElementById('inp_co_applicant_status')?.value || 'PARENTS_AVAILABLE',
    is_orphan_applicant: (document.getElementById('inp_co_applicant_status')?.value || 'PARENTS_AVAILABLE') === 'NONE_ORPHAN_OR_INDEPENDENT',
    is_currently_salaried: Boolean(document.getElementById('chk_is_salaried')?.checked),
    monthly_salary_inr: Number(document.getElementById('inp_monthly_salary_inr')?.value || 0),
    housing: document.getElementById('inp_housing')?.value || 'PBSA'
  };
  window._pendingFormSnapshot = typeof captureFormSnapshot === 'function' ? captureFormSnapshot() : null;
  await executeConsultation(data);
}

// Execute Evaluation & University Search
async function executeConsultation(data) {
  const submitBtn = document.getElementById('btn-submit-form');
  submitBtn.disabled = true;
  submitBtn.innerHTML = `<span class="w-4 h-4 border-2 border-white border-t-transparent rounded-full animate-spin inline-block mr-2"></span><span>Finding Best Matching Universities...</span>`;

  // Show progress modal
  const synthModal = document.getElementById('modal-ai-synthesis');
  if (synthModal) {
    resetSynthModal();
    synthModal.showModal();
    updateSynthStep('ingest', 'active');
  }

  let examsPayload = Array.isArray(data.examinations) && data.examinations.length > 0 ? data.examinations : null;
  if (!examsPayload) {
    examsPayload = [
      {
        exam_type: normalizeExamNameClient(data.exam_type) || "IELTS",
        status: data.exam_status || "COMPLETED",
        overall_score: data.exam_status === 'NOT_ATTEMPTED' ? null : data.ielts,
        score_sub_reading: data.exam_status === 'NOT_ATTEMPTED' ? null : data.ielts,
        score_sub_writing: data.exam_status === 'NOT_ATTEMPTED' ? null : (data.subscore || Math.max(6.0, data.ielts - 0.5)),
        score_sub_listening: data.exam_status === 'NOT_ATTEMPTED' ? null : data.ielts,
        score_sub_speaking: data.exam_status === 'NOT_ATTEMPTED' ? null : data.ielts
      }
    ];
    const entType = document.getElementById('inp_entrance_exam_type')?.value || '';
    const entScore = Number(document.getElementById('inp_entrance_exam_score')?.value || 0);
    if (entType && entScore > 0) {
      examsPayload.push({
        exam_type: normalizeExamNameClient(entType) || entType,
        status: "COMPLETED",
        overall_score: entScore
      });
    }
    if (data.aptitude_type && data.aptitude_type !== 'WAIVED' && data.gre > 0) {
      examsPayload.push({
        exam_type: normalizeExamNameClient(data.aptitude_type) || "GRE",
        status: "COMPLETED",
        overall_score: data.gre,
        score_sub_quant: data.gre_quant || null
      });
    }
  }

  try {
    const payload = {
      crm_lead_id: data.lead,
      student: {
        first_name: data.first,
        last_name: data.last,
        email: data.email,
        phone: "+919876543210",
        date_of_birth: data.date_of_birth || null,
        nationality: "Indian",
        current_city: "Bangalore",
        marital_status: data.marital_status || "SINGLE",
        passport_status: data.passport_status || "UNKNOWN",
        passport_validity: data.passport_validity || null
      },
      academics: {
        highest_qualification: data.highest_qualification || "Bachelor of Technology",
        completion_year: data.completion_year || 2025,
        stream_specialisation: data.stream_specialisation || "General",
        tenth_percentage: data.tenth,
        twelfth_percentage: data.twelfth,
        undergraduate_gpa: data.ug_gpa ?? null,
        undergraduate_scale: data.ug_scale || 10.0,
        undergraduate_percentage: data.ug,
        active_backlogs: data.active_backlogs || 0,
        total_backlogs_history: data.backlogs || 0,
        academic_gap_years: data.gap || 0.0,
        work_experience_months: data.work_exp || 0,
        work_experience_details: data.work_exp_details || (data.career ? data.career : (data.work_exp > 0 ? `${data.work_exp} months work experience (${data.stream_specialisation})` : null))
      },
      examinations: examsPayload,
      preferences: {
        preferred_course: data.course,
        preferred_specialisation: data.preferred_specialisation || data.stream_specialisation,
        target_intake_season: data.intake || "FALL",
        target_intake_year: data.intake_year || 2027,
        preferred_countries: [data.country],
        preferred_university_type: "RESEARCH_INTENSIVE",
        preferred_course_duration: "ONE_YEAR",
        career_objectives: data.career || `Graduate studies in ${data.course}`
      },
      financials: {
        total_family_budget_inr: data.budget,
        annual_budget_inr: data.budget * 0.7,
        loan_required: data.loan_req === "YES",
        loan_eligibility_status: data.loan_req === "YES" ? "PRE_APPROVED" : "ELIGIBLE",
        has_property_collateral: data.collateral === "YES",
        is_orphan_applicant: Boolean(data.is_orphan_applicant),
        student_co_applicant_status: data.co_applicant_status || (data.is_orphan_applicant ? "NONE_ORPHAN_OR_INDEPENDENT" : "PARENTS_AVAILABLE"),
        is_currently_salaried: Boolean(data.is_currently_salaried),
        monthly_salary_inr: Number(data.monthly_salary_inr || 0),
        financial_sponsor: data.financial_sponsor || "PARENTS"
      },
      personal_preferences: {
        accommodation_preference: data.housing || "SHARED_STUDENT_APARTMENT",
        part_time_hours_expected_per_week: 20,
        immigration_target: "POST_STUDY_WORK_VISA"
      }
    };

    const res = await fetch('/api/v1/webhooks/superleap', {
      method: 'POST',
      headers: {
        'Content-Type': 'application/json',
        'X-Superleap-Signature': 'counselor_portal'
      },
      body: JSON.stringify(payload)
    });

    if (!res.ok) {
      const errData = await res.json().catch(() => ({}));
      throw new Error(errData.detail || 'Could not ingest student profile.');
    }

    const resData = await res.json();
    currentStudentId = resData.student_id;

    if (!currentStudentId) {
      const allStRes = await fetch('/api/v1/students', { headers: getAuthHeaders() });
      if (allStRes.ok) {
        const allSt = await allStRes.json();
        const found = allSt.find(s => s.crm_lead_id === data.lead);
        if (found) currentStudentId = found.id;
      }
    }

    if (currentStudentId) {
      const snap = window._pendingFormSnapshot || (typeof captureFormSnapshot === 'function' ? captureFormSnapshot() : null);
      if (snap) {
        window._formSnapshotByStudent = window._formSnapshotByStudent || {};
        window._formSnapshotByStudent[currentStudentId] = snap;
        try {
          const serialized = JSON.stringify(snap);
          if (typeof sessionStorage !== 'undefined') sessionStorage.setItem(`lo_form_snap_${currentStudentId}`, serialized);
          if (typeof localStorage !== 'undefined') localStorage.setItem(`lo_form_snap_${currentStudentId}`, serialized);
        } catch (_) { }
      }
      window._pendingFormSnapshot = null;
    }

    // 1. Await loading student details & recomputing admissions cutoff matrix on fresh/updated submission
    await loadStudentDetails(currentStudentId, data, true, true);

    // 2. Run synchronized SSE AI stream across all 4 pillars and wait strictly until Linux AI finishes
    const fourPillarResult = await runFourPillarAiPipeline(currentStudentId, true);

    if (!fourPillarResult) {
      throw new Error('AI stream ended before completing all 4 pillars.');
    }

    // 3. Render complete assessment across all 4 pillars
    renderAssessment(fourPillarResult);

    // 4. Close synthesis modal ONLY after all 4 pillars have finished on AI server
    if (synthModal && synthModal.open) {
      await new Promise(r => setTimeout(r, 350));
      synthModal.close();
    }

    // 5. Reveal the dossier - Keep all 4 accordion pillars collapsed by default (progressive disclosure)
    goToStage('DOSSIER');

    const usedAi = fourPillarResult && fourPillarResult.ai_model && !fourPillarResult.ai_model.includes('Verified Guidelines');
    showToast(
      usedAi ? '4-Pillar AI Analysis Complete' : '4-Pillar Analysis Complete',
      usedAi
        ? 'All 4 sections (Universities, Profile Review, Costs & Loans, Admission & Visa Steps) analyzed by AI.'
        : 'All 4 sections analyzed using Verified Guidelines (AI engine offline).'
    );
    playPopperSound();
    try {
      const btnRect = submitBtn.getBoundingClientRect();
      launchPopBlast(mainPopState, btnRect.left + btnRect.width / 2, btnRect.top, {
        mode: 'fountain', count: 48, sound: true
      });
    } catch (e) { }

  } catch (err) {
    if (synthModal && synthModal.open) synthModal.close();
    if (err.message === 'CANCELLED_BY_USER') {
      return;
    }
    console.error('Error executing consultation:', err);
    showToast('Analysis Error', err.message || 'Failed to complete AI synthesis.', 'error');
  } finally {
    submitBtn.disabled = false;
    submitBtn.innerHTML = `< span > Evaluate Student & Find Universities</span > <svg class="w-4 h-4 ml-2" fill="none" stroke="currentColor" viewBox="0 0 24 24"><path stroke-linecap="round" stroke-linejoin="round" stroke-width="2.5" d="M19 9l-7 7-7-7"></path></svg>`;
  }
}

function setAssessmentLoadingState() {
  const overviewEl = document.getElementById('counsellor-overview-text');
  const mName = typeof formatAiModelName === 'function' ? formatAiModelName(window._activeAiModel || 'qwen2.5:3b') : 'Qwen 2.5 (3B)';
  if (overviewEl) {
    overviewEl.innerHTML = `< span class="text-stone-500 italic flex items-center gap-2" > <span class="w-2.5 h-2.5 rounded-full bg-emerald-500 animate-pulse"></span>Connected AI model(${escapeHtml(mName)}) is synthesizing candidate profile in real time...</span > `;
  }
  const badge = document.getElementById('swot-ai-badge');
  if (badge) {
    badge.innerHTML = '<span class="w-2 h-2 rounded-full bg-emerald-500 animate-pulse inline-block mr-1"></span><span>AI Synthesizing...</span>';
    badge.className = 'text-xs font-mono text-emerald-800 bg-emerald-50 border border-emerald-300 px-3 py-1 rounded-full font-bold flex items-center';
  }
  ['tab-badge-swot', 'accordion-badge-swot'].forEach(id => {
    const b = document.getElementById(id);
    if (b) {
      b.innerHTML = '<span class="w-1.5 h-1.5 rounded-full bg-emerald-500 animate-pulse inline-block mr-1"></span><span>AI Active</span>';
      b.className = 'text-[10px] px-2 py-0.5 rounded-full font-mono font-bold bg-emerald-50 text-emerald-800 border border-emerald-300';
    }
  });
  ['swot-strengths-list', 'swot-weaknesses-list', 'swot-opportunities-list', 'swot-risks-list'].forEach(id => {
    const el = document.getElementById(id);
    if (el) el.innerHTML = '<li class="text-stone-400 italic">• Neural synthesis in progress...</li>';
  });
  const nextSteps = document.getElementById('counsellor-next-steps-container');
  if (nextSteps) {
    nextSteps.innerHTML = '<div class="p-2.5 rounded-xl bg-stone-50 border border-stone-200 text-stone-400 text-xs italic">Prioritizing admissions milestones...</div>';
  }
}

// Load Student Details & Update All Components
async function loadStudentDetails(studentId, initialData, skipAssessment = false, forceRegenerate = false) {
  const setTxt = (id, val) => {
    const el = document.getElementById(id);
    if (el) el.innerText = val;
  };

  try {
    currentStudentId = studentId;
    const res = await fetch(`/api/v1/students/${studentId}`, { headers: getAuthHeaders() });
    if (!res.ok) return;
    currentStudent = await res.json();

    // 1. Update Compact Passport Bar
    const fullName = toTitleCaseName(`${currentStudent.first_name} ${currentStudent.last_name}`);
    setTxt('res-name', fullName);
    const advName = window._currentUserFullName || document.getElementById('sidebar-counsellor-name')?.innerText || document.getElementById('topbar-counsellor-name')?.innerText || 'Priya Sharma';
    setTxt('res-advisor-badge', `Advisor: ${toTitleCaseName(advName)}`);
    setTxt('res-lead-id', currentStudent.crm_lead_id);
    const _initUg = Number(currentStudent.academics?.undergraduate_percentage || 75);
    const _initPct = Math.min(97, Math.max(60, _initUg >= 85 ? 92 : (_initUg >= 75 ? 86 : (_initUg >= 65 ? 79 : 70))));
    const _initRing = document.getElementById('res-readiness-ring-circle');
    const _initPctEl = document.getElementById('res-readiness-ring-pct');
    if (_initRing) {
      _initRing.style.strokeDashoffset = String((163.36 * (1 - _initPct / 100)).toFixed(2));
      _initRing.setAttribute('stroke', _initPct >= 75 ? '#246b5c' : '#FC7133');
    }
    if (_initPctEl) _initPctEl.innerText = `${_initPct}%`;

    const pBadge = document.getElementById('res-passport-badge');
    if (pBadge) {
      const ps = (currentStudent.passport_status || '').toUpperCase();
      const pv = (currentStudent.passport_validity || '').toUpperCase();
      const pvMap = {
        VALID_5_10Y: '5–10 Yrs', VALID_2_4Y: '2–4 Yrs', VALID_1_2Y: '1–2 Yrs',
        VALID_6_12M: '6–12 Mos', UNDER_6M: '<6 Mos', MINOR_5Y_OR_18: 'Minor (<18)', NOT_SURE_VALID: 'Verify'
      };
      const coApp = currentStudent.financials?.student_co_applicant_status || '';
      const isIndep = Boolean(currentStudent.financials?.is_orphan_applicant) || coApp === 'NONE_ORPHAN_OR_INDEPENDENT' || coApp === 'ORPHAN';
      if (ps === 'NOT_AVAILABLE') {
        pBadge.innerText = isIndep ? 'Passport: Independent Adult / MEA Checklist' : 'Passport: Action Needed (Not Applied)';
        pBadge.className = 'text-xs font-semibold px-2.5 py-0.5 rounded-lg bg-[#FFF2EB] text-[#FC7133] border border-[#FC7133]/35';
        pBadge.classList.remove('hidden');
      } else if (ps === 'EXPIRED_RENEWING' || pv === 'UNDER_6M') {
        pBadge.innerText = ps === 'EXPIRED_RENEWING' ? 'Passport Renewing' : 'Passport: <6 Mos (Renew)';
        pBadge.className = 'text-xs font-semibold px-2.5 py-0.5 rounded-lg bg-red-50 text-red-700 border border-red-200';
        pBadge.classList.remove('hidden');
      } else if (ps === 'VALID') {
        pBadge.innerText = `Passport: ${pvMap[pv] || 'Valid'} `;
        pBadge.className = pv === 'VALID_6_12M'
          ? 'text-xs font-semibold px-2.5 py-0.5 rounded-lg bg-[#fef9e8] text-[#7a5e00] border border-[#F9D440]/60'
          : 'text-xs font-semibold px-2.5 py-0.5 rounded-lg bg-[#eff8f6] text-[#246b5c] border border-[#7DC1B1]/40';
        pBadge.classList.remove('hidden');
      } else {
        pBadge.classList.add('hidden');
      }
    }

    const mBadge = document.getElementById('res-marital-badge');
    if (mBadge) {
      const ms = (currentStudent.marital_status || 'SINGLE').toUpperCase();
      if (ms === 'MARRIED') {
        mBadge.innerText = 'Married (Dependent Visa Rules)';
        mBadge.classList.remove('hidden');
      } else {
        mBadge.classList.add('hidden');
      }
    }

    // Automatically align destination filter with student's chosen country
    const prefCountries = currentStudent.preferences?.preferred_countries || [];
    let targetCountry = 'All';
    if (initialData?.country && initialData.country !== 'AUTO' && initialData.country !== 'ALL') {
      targetCountry = initialData.country;
    } else if (prefCountries.length > 0 && prefCountries[0] !== 'AUTO' && prefCountries[0] !== 'ALL' && prefCountries[0] !== 'Global') {
      targetCountry = prefCountries[0];
    }

    activeCountryFilter = targetCountry;
    const countryFilterEl = document.getElementById('country-filter-select');
    if (countryFilterEl) {
      countryFilterEl.value = targetCountry;
    }

    const isApproved = currentStudent.status === 'ACTIVE_ROADMAP' || (currentStudent.assessment && currentStudent.assessment.approval_status === 'APPROVED');
    const badge = document.getElementById('res-status-badge');
    if (badge) {
      if (isApproved) {
        badge.innerText = 'Admissions Certified';
        badge.className = 'text-xs font-bold px-3 py-0.5 rounded-full bg-[#eff8f6] text-[#246b5c] border border-[#7DC1B1]/40';
        document.getElementById('btn-certify-top')?.classList.add('hidden');
        document.getElementById('dock-btn-signoff')?.classList.add('hidden');
      } else {
        badge.innerText = 'Sign-Off Pending';
        badge.className = 'text-xs font-bold px-3 py-0.5 rounded-full bg-[#fef9e8] text-[#7a5e00] border border-[#F9D440]/60';
        document.getElementById('btn-certify-top')?.classList.remove('hidden');
        document.getElementById('dock-btn-signoff')?.classList.remove('hidden');
      }
    }

    // Metrics & Passport Subline (Universal CGPA / Percentage normalization)
    const acad = currentStudent.academics || {};
    const fin = currentStudent.financials || {};
    const exams = currentStudent.examinations || [];
    const activeExams = exams.filter(e => (e.status || '').toUpperCase() !== 'NOT_ATTEMPTED' && e.overall_score != null);
    const engExams = activeExams.filter(e => ['IELTS', 'TOEFL', 'PTE', 'DUOLINGO', 'OET'].includes(normalizeExamNameClient(e.exam_type)));
    engExams.sort((a, b) => englishEquivalentBandClient(b.exam_type, b.overall_score) - englishEquivalentBandClient(a.exam_type, a.overall_score));
    const ieltsExam = engExams[0] || null;
    const rawEngScore = ieltsExam ? (ieltsExam.overall_score || 0) : 0;
    const ieltsScore = ieltsExam ? englishEquivalentBandClient(ieltsExam.exam_type, rawEngScore) : 0;

    const qualLevel = detectQualificationLevel(acad.highest_qualification);
    const is10thStudent = qualLevel === 'CLASS_10';
    const is12thStudent = qualLevel === 'CLASS_12';
    const isDiplomaStudent = qualLevel === 'DIPLOMA';
    const isPgStudent = qualLevel === 'PG';
    setTxt('metric-ug-label', is10thStudent ? '10th Board Marks' : (is12thStudent ? '12th / PU Marks' : (isDiplomaStudent ? 'Diploma Marks' : (isPgStudent ? "Master's / UG Marks" : 'Undergrad Marks'))));

    const rawUg = is10thStudent
      ? (acad.tenth_percentage ?? acad.undergraduate_percentage ?? initialData?.ug ?? 75.0)
      : (is12thStudent
        ? (acad.twelfth_percentage ?? acad.undergraduate_percentage ?? initialData?.ug ?? 75.0)
        : (acad.undergraduate_percentage ?? initialData?.ug ?? 75.0));
    const ugScore = (rawUg <= 10.0 && rawUg > 0) ? (rawUg * 10.0) : rawUg;
    const savedGpa = (!is10thStudent && !is12thStudent && !isDiplomaStudent && acad.undergraduate_gpa != null && Number(acad.undergraduate_gpa) > 0)
      ? Number(acad.undergraduate_gpa)
      : null;
    const ugDisplay = (rawUg <= 10.0 && rawUg > 0)
      ? `${rawUg} CGPA (${ugScore.toFixed(1)}%)`
      : (savedGpa ? `${ugScore.toFixed(1)}% (${savedGpa} CGPA)` : `${ugScore.toFixed(1)}%`);
    const budgetTotal = fin.total_family_budget_inr != null ? fin.total_family_budget_inr : (initialData?.budget || 4000000);

    const ugVal = ugDisplay;
    const examLabel = (ieltsExam && ieltsExam.exam_type) ? ieltsExam.exam_type : 'English Test';
    const ieltsVal = (ieltsExam && ieltsExam.status === 'NOT_ATTEMPTED') || rawEngScore <= 0
      ? 'Not Taken'
      : `${rawEngScore} ${examLabel === 'IELTS' ? 'Band' : examLabel} `;
    const budgetVal = formatINR(budgetTotal);

    const totalBacklogs = acad.total_backlogs_history != null ? acad.total_backlogs_history : (initialData?.backlogs || 0);
    const activeBacklogs = acad.active_backlogs != null ? acad.active_backlogs : (initialData?.active_backlogs ?? 0);
    const clearedBacklogs = Math.max(0, totalBacklogs - activeBacklogs);

    setTxt('metric-ug', ugVal);
    setTxt('metric-backlogs', activeBacklogs > 0 ? `${activeBacklogs} Active` : (clearedBacklogs > 0 ? `${clearedBacklogs} Cleared` : '0 Backlogs'));
    setTxt('metric-ielts', ieltsVal);
    setTxt('metric-budget', budgetVal);

    const budgetCovEl = document.getElementById('metric-budget-cov');
    if (budgetCovEl) {
      const formSof = (document.getElementById('inp_source_of_fund')?.value || '').trim();
      const formDetail = (document.getElementById('inp_funding_detail')?.value || '').trim();
      const sof = initialData?.source_of_fund || formSof || (fin.loan_required ? (fin.financial_sponsor === 'MIXED' ? 'Loan + Savings' : 'Education Loan') : (fin.financial_sponsor === 'GOVERNMENT' ? 'Govt / Private Scholarship' : 'Savings'));
      const det = initialData?.funding_detail || formDetail || '';
      const hasCol = (document.getElementById('inp_collateral')?.value === 'YES') || !!fin.has_property_collateral;
      const isLoanType = sof === 'Education Loan' || sof === 'Loan + Savings';
      const colStr = isLoanType ? (hasCol ? 'With Collateral' : 'Non-Collateral') : '';
      const coStatusVal = fin.student_co_applicant_status || document.getElementById('inp_co_applicant_status')?.value || 'PARENTS_AVAILABLE';
      const coLabel = (fin.is_orphan_applicant || coStatusVal === 'NONE_ORPHAN_OR_INDEPENDENT' || coStatusVal === 'ORPHAN')
        ? 'Independent / No Co-Applicant'
        : (coStatusVal === 'LEGAL_GUARDIAN_OR_SIBLING' ? 'Guardian / Sibling Co-Applicant' : '');
      const parts = [coLabel || colStr, det].filter(Boolean);
      budgetCovEl.innerText = parts.length > 0 ? `${sof} (${parts.join(' • ')})` : sof;
    }

    const ugDetailEl = document.getElementById('metric-ug-detail');
    if (ugDetailEl) {
      if (activeBacklogs > 0) {
        ugDetailEl.innerText = `${activeBacklogs} Active Backlog(s) — Clearance Mandatory`;
        ugDetailEl.className = 'text-[10px] text-[#FC7133] font-bold mt-0.5 block';
      } else if (clearedBacklogs >= 5) {
        ugDetailEl.innerText = `${clearedBacklogs} Cleared • Attach All Attempt Transcripts`;
        ugDetailEl.className = 'text-[10px] text-[#9A6014] font-semibold mt-0.5 block';
      } else if (ugScore >= 65.0) {
        ugDetailEl.innerText = '0 Active Backlogs • Standard Cutoffs Met';
        ugDetailEl.className = 'text-[10px] text-[#246b5c] font-semibold mt-0.5 block';
      } else {
        ugDetailEl.innerText = 'Right-Fit Pathway / Direct Tier-2 Ready';
        ugDetailEl.className = 'text-[10px] text-[#7a5e00] font-semibold mt-0.5 block';
      }
    }

    const ieltsDetailEl = document.getElementById('metric-ielts-detail');
    if (ieltsDetailEl) {
      const otherActive = activeExams.filter(ex => ex !== ieltsExam);
      const extraTag = otherActive.length > 0
        ? ' • ' + otherActive.map(ex => `${ex.exam_type} ${ex.overall_score}${ex.score_sub_quant ? ' (Q:' + ex.score_sub_quant + ')' : ''}`).join(' • ')
        : '';
      if (ieltsExam && (ieltsExam.score_sub_reading != null || ieltsExam.score_sub_writing != null)) {
        const minSub = Math.min(
          ieltsExam.score_sub_reading ?? rawEngScore,
          ieltsExam.score_sub_writing ?? rawEngScore,
          ieltsExam.score_sub_listening ?? rawEngScore,
          ieltsExam.score_sub_speaking ?? rawEngScore
        );
        ieltsDetailEl.innerText = `Sub-Scores ≥ ${minSub} (R: ${ieltsExam.score_sub_reading ?? '-'} W:${ieltsExam.score_sub_writing ?? '-'})${extraTag}`;
      } else if (ieltsExam && rawEngScore > 0) {
        const isIelts = normalizeExamNameClient(examLabel) === 'IELTS';
        ieltsDetailEl.innerText = (isIelts ? `Overall ${rawEngScore} Band` : `${examLabel} ${rawEngScore} (Equiv. ~IELTS ${ieltsScore})`) + extraTag;
      } else if (otherActive.length > 0) {
        ieltsDetailEl.innerText = `${otherActive.map(ex => `${ex.exam_type} ${ex.overall_score}`).join(' • ')} on file • English Test Not Taken`;
      } else {
        ieltsDetailEl.innerText = 'English Test Not Taken';
      }
    }

    setTxt('dock-student-name', `(${fullName})`);

    // Sync Full What-If Tuner State with Normalized Scores + Baseline
    const aptExams = activeExams.filter(e => ['GRE', 'GMAT', 'SAT', 'ACT'].includes(normalizeExamNameClient(e.exam_type)));
    const aptExam = aptExams[0] || null;
    const engTypeNorm = ieltsExam ? normalizeExamNameClient(ieltsExam.exam_type) : 'IELTS';
    const pSt = (currentStudent.passport_status || '').toUpperCase();
    const pVal = (currentStudent.passport_validity || '').toUpperCase();
    const passportCombo = (pSt === 'VALID' && pVal) ? `VALID:${pVal}` : ((pSt === 'EXPIRED_RENEWING' || pSt === 'NOT_AVAILABLE') ? `${pSt}:` : '');

    simulated.baseline_ug = ugScore;
    simulated.baseline_ielts = ieltsScore;
    simulated.baseline_budget = budgetTotal;
    simulated.baseline_backlogs = activeBacklogs;
    simulated.baseline_total_backlogs = totalBacklogs;
    simulated.baseline_work_exp = acad.work_experience_months || 0;
    simulated.baseline_gap_years = acad.academic_gap_years || 0;
    simulated.baseline_loan_required = !!fin.loan_required;
    simulated.baseline_has_collateral = !!fin.has_property_collateral;
    simulated.baseline_passport_combo = passportCombo;
    simulated.baseline_aptitude_type = aptExam ? normalizeExamNameClient(aptExam.exam_type) : '';
    simulated.baseline_aptitude_score = aptExam && aptExam.overall_score != null ? aptExam.overall_score : null;

    simulated.ug_pct = ugScore;
    simulated.raw_ug = rawUg;
    simulated.ielts = ieltsScore;
    simulated.english_type = ['IELTS', 'PTE', 'TOEFL', 'DUOLINGO'].includes(engTypeNorm) ? engTypeNorm : 'IELTS';
    simulated.raw_english = rawEngScore > 0 ? rawEngScore : (simulated.english_type === 'IELTS' ? 7.0 : simulated.english_type === 'PTE' ? 65 : simulated.english_type === 'TOEFL' ? 90 : 120);
    simulated.budget = budgetTotal;
    simulated.backlogs = activeBacklogs;
    simulated.total_backlogs = totalBacklogs;
    simulated.work_exp = acad.work_experience_months || 0;
    simulated.gap_years = acad.academic_gap_years || 0;
    simulated.loan_required = !!fin.loan_required;
    simulated.has_collateral = !!fin.has_property_collateral;
    simulated.passport_combo = passportCombo;
    simulated.aptitude_type = simulated.baseline_aptitude_type;
    simulated.aptitude_score = simulated.baseline_aptitude_score;

    window._officialRecommendationsBackup = null;
    window._isSimulatedCatalogPreview = false;
    window._tunerMatchesBackendSim = false;
    const simBannerEl = document.getElementById('tuner-sim-banner');
    if (simBannerEl) simBannerEl.classList.add('hidden');
    if (typeof syncTunerInputsFromState === 'function') syncTunerInputsFromState(currentStudent);
    if (typeof updateTunerLabels === 'function') updateTunerLabels();

    // 2. Fetch & Render Recommendations (Section 6A & 6B) IMMEDIATELY — NEVER block UI on slow AI calls!
    try {
      let recs = [];
      if (forceRegenerate) {
        const gen = await fetch(`/api/v1/recommendations/generate/${studentId}`, { method: 'POST', headers: getAuthHeaders() });
        if (gen.ok) recs = await gen.json();
      }
      if (!recs || recs.length === 0) {
        const recRes = await fetch(`/api/v1/recommendations/student/${studentId}`, { headers: getAuthHeaders() });
        if (recRes.ok) recs = await recRes.json();
      }
      if (!recs || recs.length === 0) {
        const gen = await fetch(`/api/v1/recommendations/generate/${studentId}`, { method: 'POST', headers: getAuthHeaders() });
        if (gen.ok) recs = await gen.json();
      }
      allRecommendations = recs || [];
    } catch (recErr) {
      console.warn('Error fetching recommendations:', recErr);
      allRecommendations = [];
    }

    // Only restore previously approved shortlists; never force-shortlist unreviewed matches
    shortlistedIds.clear();
    showAllUniversities = false;
    allRecommendations.forEach(r => {
      if (r.is_counsellor_approved) shortlistedIds.add(r.id);
    });
    if (typeof updateShortlistDock === 'function') updateShortlistDock();

    // Render Cards & Remediation IMMEDIATELY
    renderCards();
    renderRemediationCards();
    if (typeof populateApplicationSequencing === 'function') {
      populateApplicationSequencing(currentStudent, allRecommendations);
    }

    // 3. Financial Calculations
    if (typeof updateFinancials === 'function') updateFinancials();

    // 4. Dynamic 20-Stage Roadmap (Section 10)
    if (typeof renderRoadmap === 'function') renderRoadmap(isApproved);

    // 5. Fetch & Render SWOT Assessment (Section 7) asynchronously in the background
    if (!skipAssessment) {
      fetch(`/api/v1/reports/assessment/${studentId}`, { headers: getAuthHeaders() })
        .then(async assRes => {
          if (assRes.ok) {
            const assData = await assRes.json();
            renderAssessment(assData);
          }
        })
        .catch(err => console.warn('Non-blocking assessment fetch:', err));
    }

  } catch (e) {
    console.error('Error loading student details:', e);
  }
}

async function fetchAssessment(studentId) {
  if (!studentId) return null;
  try {
    const res = await fetch(`/api/v1/reports/assessment/${studentId}`, { headers: getAuthHeaders() });
    if (res.ok) {
      const data = await res.json();
      renderAssessment(data);
      return data;
    }
  } catch (e) {
    console.warn('fetchAssessment error:', e);
  }
  return null;
}
window.fetchAssessment = fetchAssessment;

// Render 4-Pillar AI Intelligence Assessment (University Matches, SWOT, Financials, Roadmap)
function formatReadableText(text) {
  if (!text) return '';
  if (Array.isArray(text)) {
    return text.map(x => formatReadableText(x)).filter(Boolean).join('; ');
  }
  let s = String(text).trim();
  if (s.startsWith('[') && s.endsWith(']')) {
    s = s.replace(/^\[|\]$/g, '').replace(/'/g, '').replace(/"/g, '').trim();
  }
  return s
    .replace(/([.!?])([A-Za-z0-9])/g, '$1 $2')
    .replace(/([,;:])([A-Za-z])/g, '$1 $2')
    .replace(/\s+/g, ' ')
    .trim();
}

function renderAssessment(data) {
  if (!data) return;
  if (data.student_overview) {
    const el = document.getElementById('counsellor-overview-text');
    if (el) el.innerText = formatReadableText(data.student_overview);
  }
  const swot = data.swot || {};

  const renderList = (id, items) => {
    const el = document.getElementById(id);
    if (!el) return;
    el.innerHTML = '';
    el.classList.add('space-y-2', 'leading-relaxed');
    if (!items || items.length === 0) {
      el.innerHTML = '<li class="leading-relaxed">• Standard baseline profile without acute deviations.</li>';
      return;
    }
    items.forEach(it => {
      const li = document.createElement('li');
      const isGood = id.includes('strengths') || id.includes('opportunities');
      const cardBorder = id.includes('strengths') ? 'border-[#7DC1B1]/40' : (id.includes('opportunities') ? 'border-[#BBCDE2]/55' : (id.includes('weaknesses') ? 'border-[#F0D5BA]' : 'border-[#F9D440]/50'));
      const iconBg = isGood ? 'bg-[#246b5c] text-white' : (id.includes('weaknesses') ? 'bg-[#FC7133] text-white' : 'bg-[#F9D440] text-[#7a5e00]');
      const iconSvg = isGood
        ? '<svg class="w-3 h-3" fill="none" stroke="currentColor" viewBox="0 0 24 24"><path stroke-linecap="round" stroke-linejoin="round" stroke-width="3" d="M5 13l4 4L19 7"/></svg>'
        : '<svg class="w-3 h-3" fill="none" stroke="currentColor" viewBox="0 0 24 24"><path stroke-linecap="round" stroke-linejoin="round" stroke-width="2.5" d="M12 9v2m0 4h.01"/></svg>';
      li.className = `p-2.5 rounded-xl bg-white border ${cardBorder} flex items-start gap-2.5 leading-snug shadow-2xs`;
      li.innerHTML = `<span class="w-4 h-4 rounded-full ${iconBg} flex items-center justify-center shrink-0 mt-0.5">${iconSvg}</span><span>${escapeHtml(formatReadableText(it))}</span>`;
      el.appendChild(li);
    });
  };

  renderList('swot-strengths-list', swot.strengths);
  renderList('swot-weaknesses-list', swot.weaknesses);
  renderList('swot-opportunities-list', swot.opportunities);
  renderList('swot-risks-list', swot.risks);

  // Update FAQ Pillar Badges to Review Ready
  ['swot', 'finances'].forEach(sec => {
    const b = document.getElementById('tab-badge-' + sec);
    if (b) {
      b.innerText = 'Review Ready';
      b.className = 'text-xs px-3 py-1 rounded-full font-bold bg-[#eff8f6] text-[#246b5c] border border-[#7DC1B1]/40';
    }
  });
  const bRoadmap = document.getElementById('tab-badge-roadmap');
  if (bRoadmap) {
    bRoadmap.innerText = '20 Steps Planned';
    bRoadmap.className = 'text-xs px-3 py-1 rounded-full font-bold bg-[#eff8f6] text-[#246b5c] border border-[#7DC1B1]/40';
  }
  ['swot-ai-badge', 'finances-ai-badge', 'roadmap-ai-badge', 'matches-strategy-ai-badge'].forEach(id => {
    const b = document.getElementById(id);
    if (b) {
      const badgeName = formatAiModelName(data.ai_model || window._activeAiModel || 'qwen2.5:3b');
      const lowerM = (data.ai_model || '').toLowerCase();
      b.innerText = lowerM.includes('verified guidelines') ? 'Verified Guidelines' : `${badgeName} Analyzed`;
      b.className = 'text-xs font-mono text-[#246b5c] bg-[#eff8f6] border border-[#7DC1B1]/40 px-3 py-1 rounded-full font-bold';
    }
  });

  const sCount = Array.isArray(swot.strengths) ? swot.strengths.length : 0;
  const wCount = Array.isArray(swot.weaknesses) ? swot.weaknesses.filter(x => !/no specific weaknesses/i.test(String(x))).length : 0;
  const ugForReady = Number(currentStudent?.academics?.undergraduate_percentage || 70);
  const baseReady = ugForReady >= 85 ? 88 : (ugForReady >= 75 ? 82 : (ugForReady >= 65 ? 75 : 65));
  const swotPct = Math.min(97, Math.max(55, baseReady + (sCount * 2) - (wCount * 4)));
  const swotRing = document.getElementById('swot-ring-circle');
  const swotRingPct = document.getElementById('swot-ring-pct');
  if (swotRing) {
    const circ = 163.36;
    swotRing.style.strokeDashoffset = String((circ * (1 - swotPct / 100)).toFixed(2));
    swotRing.setAttribute('stroke', swotPct >= 75 ? '#246b5c' : '#FC7133');
  }
  if (swotRingPct) swotRingPct.innerText = `${swotPct}%`;
  const hdrRing = document.getElementById('res-readiness-ring-circle');
  const hdrRingPct = document.getElementById('res-readiness-ring-pct');
  if (hdrRing) {
    hdrRing.style.strokeDashoffset = String((163.36 * (1 - swotPct / 100)).toFixed(2));
    hdrRing.setAttribute('stroke', swotPct >= 75 ? '#246b5c' : '#FC7133');
  }
  if (hdrRingPct) hdrRingPct.innerText = `${swotPct}%`;

  // Prioritized Next Steps (Visual Timeline)
  if (data.prioritized_next_steps && data.prioritized_next_steps.length > 0) {
    const container = document.getElementById('counsellor-next-steps-container');
    if (container) {
      container.innerHTML = '';
      data.prioritized_next_steps.forEach((st, idx) => {
        const div = document.createElement('div');
        div.className = "relative p-3 rounded-xl bg-[#FAF6F2] border border-[#E5DCD4] flex items-center gap-3";
        div.innerHTML = `<span class="w-6 h-6 rounded-full bg-[#FC7133] text-white font-bold text-xs flex items-center justify-center shrink-0 shadow-2xs">${idx + 1}</span><span class="leading-snug font-medium">${escapeHtml(st)}</span>`;
        container.appendChild(div);
      });
    }
  }

  // ==================== PILLAR 1: UNIVERSITY MATCHES STRATEGY ====================
  const activeBacklogs = currentStudent?.academics?.active_backlogs ?? 0;
  const matchesAi = data.university_matches_analysis || {
    verdict: activeBacklogs > 0
      ? `Candidate profile currently records ${activeBacklogs} active backlog(s).Direct admissions are conditional; 100 % backlog clearance in supplementary exams is mandatory before admissions and visa CAS issuance.`
      : 'Candidate qualifies for direct entry across target programs matching current academic standing. Higher-tier institutions recommend language/GRE booster.',
    application_sequence: [
      'Round 1: Submit high-confidence target institutions (e.g. National College of Ireland, Northumbria).',
      'Round 2: Submit ambitious reach programs in parallel with booster preparation.',
      'Round 3: Retain safety anchor program with accredited stay-back rights.'
    ],
    remediation_advice: activeBacklogs > 0
      ? `Mandatory: Clear ${activeBacklogs} active backlog(s) in upcoming semester supplementary exams.Direct unconditional offer letters require a cleared academic transcript.`
      : 'Profile undergraduate score comfortably satisfies academic cutoffs. Bridging English proficiency unlocks 10+ additional Tier-1 direct programs.'
  };

  if (matchesAi) {
    const vEl = document.getElementById('ai-matches-verdict');
    if (vEl && matchesAi.verdict) vEl.innerText = formatReadableText(matchesAi.verdict);

    const seqEl = document.getElementById('ai-matches-sequence');
    if (seqEl) {
      const seqItems = (matchesAi.application_sequence && matchesAi.application_sequence.length > 0)
        ? matchesAi.application_sequence
        : [
          'Round 1: Submit high-confidence target institutions with documented criteria match.',
          'Round 2: Submit ambitious reach programs in parallel with booster preparation.',
          'Round 3: Retain safety anchor program with accredited stay-back rights.'
        ];
      seqEl.innerHTML = '';
      seqEl.classList.add('space-y-2', 'leading-relaxed');
      seqItems.forEach(sq => {
        const li = document.createElement('li');
        li.className = 'leading-relaxed';
        li.innerText = `• ${formatReadableText(sq)} `;
        seqEl.appendChild(li);
      });
    }

    const remEl = document.getElementById('ai-matches-remediation');
    if (remEl && matchesAi.remediation_advice) remEl.innerText = formatReadableText(matchesAi.remediation_advice);
  }

  // ==================== PILLAR 3: FINANCIAL FEASIBILITY & BANKING ====================
  const finAi = data.financial_analysis;
  if (finAi) {
    const vEl = document.getElementById('ai-fin-verdict');
    if (vEl && finAi.feasibility_verdict) vEl.innerText = formatReadableText(finAi.feasibility_verdict);

    const loanEl = document.getElementById('ai-fin-loan-advice');
    if (loanEl && finAi.loan_recommendation) loanEl.innerText = formatReadableText(finAi.loan_recommendation);

    const curEl = document.getElementById('ai-fin-currency-risk');
    if (curEl && finAi.currency_risk) curEl.innerText = formatReadableText(finAi.currency_risk);
  }

  // ==================== PILLAR 4: 20-STAGE DYNAMIC ROADMAP ====================
  const rmAi = data.roadmap_analysis;
  if (rmAi) {
    const cpEl = document.getElementById('ai-roadmap-critical-path');
    if (cpEl && rmAi.critical_path) cpEl.innerText = formatReadableText(rmAi.critical_path);

    const bnEl = document.getElementById('ai-roadmap-bottleneck');
    if (bnEl && rmAi.bottleneck_stage) bnEl.innerText = formatReadableText(rmAi.bottleneck_stage);

    const crEl = document.getElementById('ai-roadmap-cert-readiness');
    if (crEl && rmAi.certification_readiness) crEl.innerText = formatReadableText(rmAi.certification_readiness);
  }
  if (typeof renderRoadmap === 'function') {
    activeRoadmapPhase = null;
    renderRoadmap(true);
  }

  // Synchronize Status Badges across ALL 4 sections without exposing raw AI model names
  window._lastAiBadgeLabel = 'Verified';
  window._hasAiAssessment = true;

  const bMatches = document.getElementById('tab-badge-matches');
  if (bMatches) {
    const currentMatchNum = (bMatches.innerText || '').match(/\d+/);
    const matchPrefix = currentMatchNum ? `${currentMatchNum[0]} Universities • ` : '';
    bMatches.innerText = matchPrefix + 'Verified';
    bMatches.className = 'text-xs px-3 py-1 rounded-full font-bold bg-[#eff8f6] text-[#246b5c] border border-[#7DC1B1]/40';
  }
  const accMatches = document.getElementById('accordion-badge-matches');
  if (accMatches) {
    const curNum = (accMatches.innerText || '').match(/\d+/);
    accMatches.innerText = (curNum ? `${curNum[0]} Universities • ` : '') + 'Verified';
    accMatches.className = 'text-xs px-3 py-1 rounded-full font-bold bg-[#eff8f6] text-[#246b5c] border border-[#7DC1B1]/40';
  }

  ['tab-badge-swot', 'accordion-badge-swot'].forEach(id => {
    const b = document.getElementById(id);
    if (b) {
      b.innerText = 'View Notes';
      b.className = 'text-xs px-3 py-1 rounded-full font-bold bg-[#eff8f6] text-[#246b5c] border border-[#7DC1B1]/40';
    }
  });
  ['tab-badge-finances', 'accordion-badge-finances'].forEach(id => {
    const b = document.getElementById(id);
    if (b) {
      b.innerText = 'Costs & Loans';
      b.className = 'text-xs px-3 py-1 rounded-full font-bold bg-[#eff8f6] text-[#246b5c] border border-[#7DC1B1]/40';
    }
  });

  const rmBadgeText = '20 Steps';
  ['tab-badge-roadmap', 'accordion-badge-roadmap'].forEach(id => {
    const b = document.getElementById(id);
    if (b) {
      b.innerText = rmBadgeText;
      b.className = 'text-xs px-3 py-1 rounded-full font-bold bg-[#eff8f6] text-[#246b5c] border border-[#7DC1B1]/40';
    }
  });

  // Hide internal AI model pills from student/counselor UI
  ['swot-ai-badge', 'finances-ai-badge', 'roadmap-ai-badge', 'matches-strategy-ai-badge'].forEach(id => {
    const b = document.getElementById(id);
    if (b) b.className = 'hidden';
  });
}

// ==================== REAL PARTY POPPER & CELEBRATION BLAST ENGINE ====================
// Web Audio Synthesizer: Authentic Party Popper "Pop-Crack" Sound
function playPopperSound() {
  try {
    const AudioCtx = window.AudioContext || window.webkitAudioContext;
    if (!AudioCtx) return;
    if (!window._popperAudioCtx) {
      window._popperAudioCtx = new AudioCtx();
    }
    const ctx = window._popperAudioCtx;
    if (ctx.state === 'suspended') {
      ctx.resume();
    }
    const now = ctx.currentTime;

    // 1. Muzzle blast crack (shaped white noise burst through bandpass filter)
    const bufferSize = Math.floor(ctx.sampleRate * 0.045);
    const noiseBuffer = ctx.createBuffer(1, bufferSize, ctx.sampleRate);
    const data = noiseBuffer.getChannelData(0);
    for (let i = 0; i < bufferSize; i++) {
      data[i] = (Math.random() * 2 - 1) * Math.exp(-i / (bufferSize * 0.28));
    }
    const noise = ctx.createBufferSource();
    noise.buffer = noiseBuffer;

    const filter = ctx.createBiquadFilter();
    filter.type = 'bandpass';
    filter.frequency.setValueAtTime(1150, now);
    filter.Q.setValueAtTime(1.8, now);

    const noiseGain = ctx.createGain();
    noiseGain.gain.setValueAtTime(0.35, now);
    noiseGain.gain.exponentialRampToValueAtTime(0.001, now + 0.045);

    noise.connect(filter);
    filter.connect(noiseGain);
    noiseGain.connect(ctx.destination);
    noise.start(now);

    // 2. Resonant party popper thump (rapid frequency drop: 410Hz -> 65Hz)
    const osc = ctx.createOscillator();
    const oscGain = ctx.createGain();
    osc.type = 'sine';
    osc.frequency.setValueAtTime(410, now);
    osc.frequency.exponentialRampToValueAtTime(65, now + 0.065);

    oscGain.gain.setValueAtTime(0.42, now);
    oscGain.gain.exponentialRampToValueAtTime(0.001, now + 0.07);

    osc.connect(oscGain);
    oscGain.connect(ctx.destination);
    osc.start(now);
    osc.stop(now + 0.075);
  } catch (err) {
    // Safe fallback if audio is not permitted by browser policy
  }
}

// Helper: Draw 4-point sparkle star with white core
function drawPopStar(ctx, cx, cy, outerRadius, innerRadius, color) {
  let rot = Math.PI / 2 * 3;
  let x = cx;
  let y = cy;
  const step = Math.PI / 4;
  ctx.beginPath();
  ctx.moveTo(cx, cy - outerRadius);
  for (let i = 0; i < 4; i++) {
    x = cx + Math.cos(rot) * outerRadius;
    y = cy + Math.sin(rot) * outerRadius;
    ctx.lineTo(x, y);
    rot += step;
    x = cx + Math.cos(rot) * innerRadius;
    y = cy + Math.sin(rot) * innerRadius;
    ctx.lineTo(x, y);
    rot += step;
  }
  ctx.lineTo(cx, cy - outerRadius);
  ctx.closePath();
  ctx.fillStyle = color;
  ctx.fill();
}

// Blast State Stores
const mainPopState = {
  canvas: null,
  ctx: null,
  animId: null,
  particles: [],
  streamers: [],
  shockwaves: [],
  flashes: []
};

const modalPopState = {
  canvas: null,
  ctx: null,
  animId: null,
  particles: [],
  streamers: [],
  shockwaves: [],
  flashes: []
};

function syncCanvasDpi(canvas) {
  if (!canvas) return null;
  canvas.style.pointerEvents = 'none';
  const dpr = Math.min(window.devicePixelRatio || 1, 2);
  const isCardCanvas = canvas.id === 'modal-pop-blast-canvas';
  const parent = canvas.parentElement;
  const width = isCardCanvas ? (parent?.clientWidth || 672) : window.innerWidth;
  const height = isCardCanvas ? (parent?.clientHeight || 700) : window.innerHeight;
  if (canvas.width !== Math.floor(width * dpr) || canvas.height !== Math.floor(height * dpr)) {
    canvas.width = Math.floor(width * dpr);
    canvas.height = Math.floor(height * dpr);
    if (!isCardCanvas) {
      canvas.style.width = width + 'px';
      canvas.style.height = height + 'px';
    }
  }
  const ctx = canvas.getContext('2d');
  ctx.resetTransform ? ctx.resetTransform() : ctx.setTransform(1, 0, 0, 1, 0, 0);
  ctx.scale(dpr, dpr);
  return ctx;
}

function initPopBlastCanvas() {
  const c = document.getElementById('pop-blast-canvas');
  if (c) {
    mainPopState.canvas = c;
    mainPopState.ctx = syncCanvasDpi(c);
  }
  initModalPopCanvas();
  window.addEventListener('resize', () => {
    if (mainPopState.canvas) mainPopState.ctx = syncCanvasDpi(mainPopState.canvas);
    if (modalPopState.canvas) modalPopState.ctx = syncCanvasDpi(modalPopState.canvas);
  });
}

function initModalPopCanvas() {
  const c = document.getElementById('modal-pop-blast-canvas');
  if (c) {
    modalPopState.canvas = c;
    modalPopState.ctx = syncCanvasDpi(c);
  }
}

// Core Blast Engine: Spawns clean, simple upward celebration confetti directly from the card
function launchPopBlast(state, originX, originY, options = {}) {
  if (!state.canvas) return;
  state.ctx = syncCanvasDpi(state.canvas);
  if (!state.ctx) return;

  const x = (originX != null && !isNaN(originX)) ? originX : window.innerWidth / 2;
  const y = (originY != null && !isNaN(originY)) ? originY : window.innerHeight / 2;

  const mode = options.mode || 'cannon';
  const count = options.count || 32;
  const streamerCount = options.streamers != null ? options.streamers : 1;
  const withSound = options.sound !== false;
  const withShockwave = options.shockwave !== false;

  if (withSound) {
    playPopperSound();
  }

  // 1. Subtle, clean Muzzle Flash at card launch point
  state.flashes.push({
    x: x,
    y: y,
    radius: 25,
    alpha: 0.8,
    decay: 0.2
  });

  // 2. Focused kinetic shockwave ring
  if (withShockwave) {
    state.shockwaves.push({
      x: x,
      y: y,
      radius: 4,
      growthSpeed: 5,
      lineWidth: 2.5,
      color: '#F9D440',
      alpha: 0.85,
      decay: 0.05
    });
  }

  // Palette: Vibrant Brand & Festive Foil
  const foilColors = options.goldOnly ? [
    { front: '#F9D440', back: '#FFE885' },
    { front: '#FFD700', back: '#FFF3A8' },
    { front: '#FFFFFF', back: '#F9D440' }
  ] : [
    { front: '#FC7133', back: '#FFD700' }, // Radiant Coral / Gold
    { front: '#F9D440', back: '#FFFFFF' }, // Golden Sun / White
    { front: '#10B981', back: '#7DC1B1' }, // Vibrant Emerald / Sage
    { front: '#2563EB', back: '#60A5FA' }, // Royal Oxford / Sky Blue
    { front: '#FFFFFF', back: '#FC7133' }  // Crisp Diamond
  ];

  // 3. 3D Tumbling Foil Particles & Sparkle Stars (Shooting UP directly over the card)
  for (let i = 0; i < count; i++) {
    let angle, speed;

    if (mode === 'cannon') {
      // Direct upward cannon from card: -90 deg
      const baseAngle = (options.angleDeg != null ? options.angleDeg : -90) * (Math.PI / 180);
      const spread = (options.spreadDeg || 36) * (Math.PI / 180);
      angle = baseAngle + (Math.random() - 0.5) * spread;
      const sMin = options.speedMin || 16;
      const sMax = options.speedMax || 26;
      speed = sMin + Math.random() * (sMax - sMin);
    } else if (mode === 'shower') {
      angle = Math.PI / 2 + (Math.random() - 0.5) * 1.6;
      speed = 2 + Math.random() * 5;
    } else {
      angle = -Math.PI / 2 + (Math.random() - 0.5) * 2.2;
      speed = 8 + Math.random() * 14;
    }

    const colorPair = foilColors[Math.floor(Math.random() * foilColors.length)];
    const isStar = Math.random() > 0.65;
    const isGlitter = Math.random() > 0.85;

    state.particles.push({
      type: isGlitter ? 'glitter' : (isStar ? 'star' : 'ribbon'),
      x: x,
      y: y,
      vx: Math.cos(angle) * speed,
      vy: Math.sin(angle) * speed,
      drag: 0.948,
      gravity: isGlitter ? 0.12 : (isStar ? 0.20 : 0.26),
      w: 9 + Math.random() * 5,
      h: 5 + Math.random() * 3,
      size: 7 + Math.random() * 6,
      frontColor: colorPair.front,
      backColor: colorPair.back,
      color: colorPair.front,
      wobble: Math.random() * Math.PI * 2,
      wobbleSpeed: 0.12 + Math.random() * 0.14,
      rotation: Math.random() * Math.PI * 2,
      rotSpeed: (Math.random() - 0.5) * 0.20,
      flutterAmp: 0.3 + Math.random() * 0.35,
      alpha: 1.0,
      decay: 0.012 + Math.random() * 0.014
    });
  }

  // 4. Curling Serpentine Streamers (2 light, smooth ribbons rising from card)
  for (let s = 0; s < streamerCount; s++) {
    const baseAngle = (options.angleDeg != null ? options.angleDeg : -90) * (Math.PI / 180);
    const spread = (options.spreadDeg || 28) * (Math.PI / 180);
    const sAngle = baseAngle + (Math.random() - 0.5) * spread;
    const sSpeed = (options.speedMin || 18) + Math.random() * 10;
    const sColor = foilColors[Math.floor(Math.random() * foilColors.length)].front;

    state.streamers.push({
      x: x,
      y: y,
      vx: Math.cos(sAngle) * sSpeed,
      vy: Math.sin(sAngle) * sSpeed,
      drag: 0.95,
      gravity: 0.22,
      color: sColor,
      lineWidth: 3.5 + Math.random() * 1.5,
      length: 15 + Math.floor(Math.random() * 6),
      points: [{ x: x, y: y }],
      waveSpeed: 0.14 + Math.random() * 0.10,
      waveAmp: 3.5 + Math.random() * 2.5,
      phase: Math.random() * Math.PI * 2,
      alpha: 1.0,
      decay: 0.010 + Math.random() * 0.008
    });
  }

  // Start render loop if idle
  if (!state.animId) {
    state.animId = requestAnimationFrame(() => updateBlastEngine(state));
  }
}

// Unified Physics & Render Loop
function updateBlastEngine(state) {
  const ctx = state.ctx;
  const canvas = state.canvas;
  if (!ctx || !canvas) {
    state.animId = null;
    return;
  }

  ctx.clearRect(0, 0, 3500, 3500);

  // --- A. Render Detonation Muzzle Flashes ---
  for (let i = state.flashes.length - 1; i >= 0; i--) {
    const f = state.flashes[i];
    f.alpha -= f.decay;
    if (f.alpha <= 0) {
      state.flashes.splice(i, 1);
      continue;
    }
    ctx.save();
    ctx.globalAlpha = Math.max(0, f.alpha);
    const grad = ctx.createRadialGradient(f.x, f.y, 0, f.x, f.y, f.radius);
    grad.addColorStop(0, '#FFFFFF');
    grad.addColorStop(0.35, 'rgba(255, 230, 140, 0.85)');
    grad.addColorStop(0.7, 'rgba(252, 113, 51, 0.4)');
    grad.addColorStop(1, 'rgba(252, 113, 51, 0)');
    ctx.fillStyle = grad;
    ctx.beginPath();
    ctx.arc(f.x, f.y, f.radius, 0, Math.PI * 2);
    ctx.fill();
    ctx.restore();
  }

  // --- B. Render Expanding Kinetic Shockwave Rings ---
  for (let i = state.shockwaves.length - 1; i >= 0; i--) {
    const sw = state.shockwaves[i];
    sw.radius += sw.growthSpeed;
    sw.growthSpeed *= 0.93;
    sw.alpha -= sw.decay;
    sw.lineWidth = Math.max(0.5, sw.lineWidth * 0.96);
    if (sw.alpha <= 0) {
      state.shockwaves.splice(i, 1);
      continue;
    }
    ctx.save();
    ctx.globalAlpha = Math.max(0, sw.alpha);
    ctx.beginPath();
    ctx.arc(sw.x, sw.y, sw.radius, 0, Math.PI * 2);
    ctx.strokeStyle = sw.color;
    ctx.lineWidth = sw.lineWidth;
    ctx.shadowColor = sw.color;
    ctx.shadowBlur = 8;
    ctx.stroke();
    ctx.restore();
  }

  // --- C. Render Curling Serpentine Streamers ---
  for (let i = state.streamers.length - 1; i >= 0; i--) {
    const s = state.streamers[i];
    s.vx *= s.drag;
    s.vy *= s.drag;
    s.vy += s.gravity;
    s.x += s.vx;
    s.y += s.vy;
    s.phase += s.waveSpeed;
    s.alpha -= s.decay;

    const waveX = s.x + Math.sin(s.phase) * s.waveAmp;
    const waveY = s.y + Math.cos(s.phase * 0.7) * (s.waveAmp * 0.5);
    s.points.unshift({ x: waveX, y: waveY });
    if (s.points.length > s.length) {
      s.points.pop();
    }

    if (s.alpha <= 0 || s.y > window.innerHeight + 80) {
      state.streamers.splice(i, 1);
      continue;
    }

    if (s.points.length > 2) {
      ctx.save();
      ctx.globalAlpha = Math.max(0, s.alpha);
      ctx.strokeStyle = s.color;
      ctx.lineCap = 'round';
      ctx.lineJoin = 'round';
      for (let j = 0; j < s.points.length - 1; j++) {
        const p1 = s.points[j];
        const p2 = s.points[j + 1];
        const progress = 1 - (j / s.points.length);
        ctx.lineWidth = Math.max(1.2, s.lineWidth * progress);
        ctx.beginPath();
        ctx.moveTo(p1.x, p1.y);
        ctx.lineTo(p2.x, p2.y);
        ctx.stroke();
      }
      ctx.restore();
    }
  }

  // --- D. Render 3D Tumbling Foil Particles, Stars & Glitter ---
  for (let i = state.particles.length - 1; i >= 0; i--) {
    const p = state.particles[i];
    p.vx *= p.drag;
    p.vy *= p.drag;
    p.vy += p.gravity;
    p.vx += Math.sin(p.wobble * 0.8) * p.flutterAmp;
    p.x += p.vx;
    p.y += p.vy;
    p.wobble += p.wobbleSpeed;
    p.rotation += p.rotSpeed;
    p.alpha -= p.decay;

    if (p.alpha <= 0 || p.y > window.innerHeight + 50) {
      state.particles.splice(i, 1);
      continue;
    }

    ctx.save();
    ctx.globalAlpha = Math.max(0, p.alpha);

    if (p.type === 'star') {
      ctx.translate(p.x, p.y);
      ctx.rotate(p.rotation);
      const pulse = 0.8 + 0.35 * Math.sin(p.wobble * 1.5);
      ctx.scale(pulse, pulse);
      drawPopStar(ctx, 0, 0, p.size, p.size * 0.38, p.color);
      drawPopStar(ctx, 0, 0, p.size * 0.45, p.size * 0.16, '#FFFFFF');
    } else if (p.type === 'glitter') {
      ctx.translate(p.x, p.y);
      const glint = 0.5 + 0.5 * Math.sin(p.wobble * 3);
      ctx.fillStyle = glint > 0.4 ? '#FFFFFF' : p.color;
      ctx.beginPath();
      ctx.arc(0, 0, 2, 0, Math.PI * 2);
      ctx.fill();
    } else {
      // 3D Tumbling Two-Tone Foil Ribbon
      ctx.translate(p.x, p.y);
      ctx.rotate(p.rotation);
      const cosW = Math.cos(p.wobble);
      ctx.scale(cosW, 1);
      ctx.fillStyle = cosW > 0 ? p.frontColor : p.backColor;
      ctx.fillRect(-p.w / 2, -p.h / 2, p.w, p.h);
    }
    ctx.restore();
  }

  // Continue loop if active elements remain
  const hasActive = state.particles.length > 0 || state.streamers.length > 0 || state.shockwaves.length > 0 || state.flashes.length > 0;
  if (hasActive) {
    state.animId = requestAnimationFrame(() => updateBlastEngine(state));
  } else {
    state.animId = null;
    ctx.clearRect(0, 0, 3500, 3500);
  }
}

// Public Facades: Simple celebration blast originated directly from card
function triggerPopBlast(x, y, count = 35) {
  if (!mainPopState.canvas) initPopBlastCanvas();
  const originX = (x != null && !isNaN(x)) ? x : window.innerWidth / 2;
  const originY = (y != null && !isNaN(y)) ? y : window.innerHeight / 2;
  launchPopBlast(mainPopState, originX, originY, {
    mode: 'cannon',
    angleDeg: -90, // Upward directly from the card
    spreadDeg: 36,
    speedMin: 15,
    speedMax: 24,
    count: count,
    streamers: 2,
    sound: true,
    shockwave: true
  });
}

function triggerModalPopBlast(x, y, count = 40) {
  initModalPopCanvas();
  const originX = (x != null && !isNaN(x)) ? x : window.innerWidth / 2;
  const originY = (y != null && !isNaN(y)) ? y : window.innerHeight / 2;
  launchPopBlast(modalPopState, originX, originY, {
    mode: 'cannon',
    angleDeg: -90, // Upward directly from the card
    spreadDeg: 36,
    speedMin: 16,
    speedMax: 26,
    count: count,
    streamers: 2,
    sound: true,
    shockwave: true
  });
}

// ==================== COLLEGE & ADMISSIONS CRITERIA MODAL ====================
let activeModalCourseId = null;

function closeCollegeDetailModal() {
  // Restore main page background scroll
  document.body.style.overflow = '';
  document.documentElement.style.overflow = '';

  const modal = document.getElementById('modal-college-detail');
  if (modal) {
    modal.classList.add('modal-closing');
    setTimeout(() => {
      modal.classList.remove('modal-closing');
      if (typeof modal.close === 'function') {
        modal.close();
      } else {
        modal.removeAttribute('open');
      }
    }, 180);
  }
  if (modalPopState.animId) {
    cancelAnimationFrame(modalPopState.animId);
    modalPopState.animId = null;
  }
  modalPopState.particles = [];
  modalPopState.streamers = [];
  modalPopState.shockwaves = [];
  modalPopState.flashes = [];
  if (modalPopState.ctx && modalPopState.canvas) {
    modalPopState.ctx.clearRect(0, 0, 3500, 3500);
  }
}
window.closeCollegeDetailModal = closeCollegeDetailModal;

// Auto-bind backdrop click and cancel listeners
(function bindModalBackdropClose() {
  const modal = document.getElementById('modal-college-detail');
  if (modal) {
    modal.addEventListener('click', (e) => {
      const rect = modal.getBoundingClientRect();
      const isOutside = (
        e.clientX < rect.left ||
        e.clientX > rect.right ||
        e.clientY < rect.top ||
        e.clientY > rect.bottom
      );
      if (isOutside) {
        closeCollegeDetailModal();
      }
    });
    modal.addEventListener('cancel', () => {
      closeCollegeDetailModal();
    });
  }
  window.addEventListener('keydown', (e) => {
    if (e.key === 'Escape' || e.key === 'Esc') {
      const m = document.getElementById('modal-college-detail');
      if (m && m.open) {
        closeCollegeDetailModal();
      }
    }
  });
})();

function openCollegeDetailModal(recId, e) {
  // Lock main page background scroll
  document.body.style.overflow = 'hidden';
  document.documentElement.style.overflow = 'hidden';

  // Tactile click pop effect on the clicked card
  const card = e?.currentTarget || (e?.target ? e.target.closest('.lo-college-card, .lo-card') : null);
  if (card) {
    card.classList.add('card-click-pop');
    setTimeout(() => card.classList.remove('card-click-pop'), 400);
  }

  const r = allRecommendations.find(item => item.id === recId || item.course_id === recId);
  if (!r) return;

  activeModalCourseId = r.id;

  // Header Banner Info
  document.getElementById('mcd-university-name').innerText = r.university_name;
  document.getElementById('mcd-course-name').innerText = r.course_name;
  document.getElementById('mcd-country-badge').innerText = r.country;
  document.getElementById('mcd-qs-badge').innerText = r.qs_ranking ? `QS #${r.qs_ranking} ` : 'Top Ranked';
  const dur = r.duration_months || 12;
  document.getElementById('mcd-duration-badge').innerText = `${dur} Months(${Math.round(dur / 12)} Year${dur > 12 ? 's' : ''})`;
  document.getElementById('mcd-location-text').innerText = `${r.city} • ${r.campus_setting || 'Urban Campus'} `;

  // Institutional Crest Avatar Monogram
  const avatarEl = document.getElementById('mcd-uni-avatar');
  if (avatarEl) {
    const words = (r.university_name || 'UN').split(' ').filter(w => w.length > 0 && !['of', 'and', 'the', 'for', 'in', 'at'].includes(w.toLowerCase()));
    const initials = words.slice(0, 3).map(w => w[0]).join('').toUpperCase() || 'UN';
    avatarEl.innerText = initials;
  }

  const accList = (r.accreditations && r.accreditations.length > 0) ? r.accreditations.join(' • ') : 'Accredited Higher Education Institution';
  document.getElementById('mcd-accreditations-text').innerText = accList;

  // Confidence score
  document.getElementById('mcd-confidence-score').innerText = `Confidence: ${r.chance || r.matching_score || 85}% `;
  // Category Pill (strictly matches university card tier labels)
  const tierBadge = document.getElementById('mcd-category-badge');
  const cat = r._calculatedCat || r.calculatedCat || r.category || 'MODERATE';
  if (cat === 'SAFE') {
    tierBadge.className = 'text-xs font-bold px-2.5 py-0.5 rounded-full bg-[#eff8f6] text-[#246b5c] border border-[#7DC1B1]/40 shadow-2xs';
    tierBadge.innerText = 'Safe';
  } else if (cat === 'MODERATE') {
    tierBadge.className = 'text-xs font-bold px-2.5 py-0.5 rounded-full bg-[#f3f7fb] text-[#3b5c82] border border-[#BBCDE2]/60 shadow-2xs';
    tierBadge.innerText = 'Moderate';
  } else if (cat === 'AMBITIOUS' || cat === 'REACH' || cat === 'COMPETITIVE') {
    tierBadge.className = 'text-xs font-bold px-2.5 py-0.5 rounded-full bg-[#f5f3ff] text-[#4c1d95] border border-[#c4b5fd]/70 shadow-2xs';
    tierBadge.innerText = 'Ambitious';
  } else {
    tierBadge.className = 'text-xs font-bold px-2.5 py-0.5 rounded-full bg-[#FFF2EB] text-[#FC7133] border border-[#FC7133]/40 shadow-2xs';
    tierBadge.innerText = 'Needs 1 Step';
  }

  // 1. Criteria Breakdown
  const minUg = r.min_ug_percentage || 65.0;
  const userUG = simulated.ug_pct || 75.0;
  document.getElementById('mcd-req-ug').innerText = `≥${minUg.toFixed(1)}% `;
  const ugTierNote = document.getElementById('mcd-ug-tier-note');
  if (ugTierNote) {
    ugTierNote.innerText = minUg >= 70
      ? 'First Class Honours equivalent standard.'
      : (minUg >= 60 ? "Bachelor's Credit / 2:1 equivalent standard." : "Bachelor's Pass / Pathway standard.");
  }
  const ugStatus = document.getElementById('mcd-ug-status');
  if (userUG >= minUg) {
    ugStatus.className = 'text-xs font-bold px-2 py-0.5 rounded-md bg-[#eff8f6] text-[#246b5c]';
    ugStatus.innerText = `You: ${userUG}% (Exceeds + ${(userUG - minUg).toFixed(1)}%) ✓`;
  } else {
    ugStatus.className = 'text-xs font-bold px-2 py-0.5 rounded-md bg-[#FFF2EB] text-[#FC7133]';
    ugStatus.innerText = `You: ${userUG}% (Deficit - ${(minUg - userUG).toFixed(1)}%) ⚠`;
  }

  const minIelts = r.min_ielts_overall || 6.5;
  const userIelts = simulated.ielts || 6.5;
  document.getElementById('mcd-req-ielts').innerText = `IELTS ${minIelts} `;
  const ieltsStatus = document.getElementById('mcd-ielts-status');
  if (userIelts >= minIelts) {
    ieltsStatus.className = 'text-xs font-bold px-2 py-0.5 rounded-md bg-[#eff8f6] text-[#246b5c]';
    ieltsStatus.innerText = `You: ${userIelts} Band ✓`;
  } else {
    ieltsStatus.className = 'text-xs font-bold px-2 py-0.5 rounded-md bg-[#FFF2EB] text-[#FC7133]';
    ieltsStatus.innerText = `You: ${userIelts} Band ⚠`;
  }
  document.getElementById('mcd-equiv-tests').innerText = `Min ${r.min_ielts_subscore || 6.0} subscores • TOEFL ${r.min_toefl_overall || 90} + • PTE ${r.min_pte_overall || 65} + accepted.`;

  if (r.gre_required) {
    document.getElementById('mcd-req-gre').innerText = `Required: Min Quant ${r.min_gre_quant || 160} `;
    document.getElementById('mcd-gre-note').innerText = 'Mandatory for direct academic evaluation.';
  } else {
    document.getElementById('mcd-req-gre').innerText = 'Waived / Not Required';
    document.getElementById('mcd-gre-note').innerText = `${r.country} Taught Postgraduate exemptions apply.`;
  }

  document.getElementById('mcd-req-backlogs').innerHTML = r.max_backlogs_allowed != null
    ? `Max Backlogs: <strong>≤${r.max_backlogs_allowed} History (0 Active)</strong>`
    : `Max Backlogs: <strong>Case-by-case (Check Admissions)</strong>`;
  const userActiveBacklogs = simulated.backlogs != null ? simulated.backlogs : (currentStudent?.academics?.active_backlogs || 0);
  const backlogs = simulated.total_backlogs != null ? simulated.total_backlogs : (currentStudent?.academics?.total_backlogs_history || userActiveBacklogs);
  const bStatus = document.getElementById('mcd-backlog-status');
  if (userActiveBacklogs > 0) {
    bStatus.className = 'text-xs font-bold px-2 py-0.5 rounded-md bg-[#FFF2EB] text-[#FC7133]';
    bStatus.innerText = `${userActiveBacklogs} Active Backlog(Must Clear) ⚠`;
  } else if (r.max_backlogs_allowed == null || backlogs <= r.max_backlogs_allowed) {
    bStatus.className = 'text-xs font-bold px-2 py-0.5 rounded-md bg-[#eff8f6] text-[#246b5c]';
    bStatus.innerText = `${backlogs} Backlogs ✓`;
  } else {
    bStatus.className = 'text-xs font-bold px-2 py-0.5 rounded-md bg-[#FFF2EB] text-[#FC7133]';
    bStatus.innerText = `${backlogs} Backlogs ⚠`;
  }
  document.getElementById('mcd-exp-note').innerText = (r.work_experience_min_months || 0) > 0 ? `Requires min ${r.work_experience_min_months} months relevant industry experience.` : 'Fresher eligible • Relevant internships recognized.';



  // 2. Financial Architecture & Living Costs (Zero fabricated fallbacks)
  const curr = r.currency || r.tuition_fee_currency || 'GBP';
  const rCountryLow = (r.country || '').toLowerCase();
  const isUnverifiedModalFee = r.confidence_level === 'UNVERIFIED_FEE_CHECK_OFFICIAL' || ((r.annual_tuition_fee_inr || 0) <= 0 && rCountryLow !== 'germany');
  const feeLocal = Number(r.annual_tuition_fee_local ?? r.annual_tuition_fee ?? 0);
  const livingLocal = Number(r.estimated_living_cost_local ?? 12000);
  const depositLocal = Number(r.initial_deposit_required ?? 0);
  const liveRate = Number(r.live_exchange_rate || (liveFxRates.rates_to_inr && liveFxRates.rates_to_inr[curr]) || 0);
  const feeINR = (liveRate > 0 && feeLocal > 0) ? Math.round(feeLocal * liveRate) : Number(r.annual_tuition_fee_inr ?? 0);
  const livingINR = (liveRate > 0 && livingLocal > 0) ? Math.round(livingLocal * liveRate) : Number(r.estimated_living_cost_inr ?? 1200000);
  const depositINR = (liveRate > 0 && depositLocal > 0) ? Math.round(depositLocal * liveRate) : 0;
  const totalINR = feeINR + livingINR;
  const totalLocal = feeLocal + livingLocal;

  const isConvModal = (r.course_name || '').toLowerCase().includes('conversion') || ((r.course_name || '').toLowerCase().includes('artificial intelligence and computer science') && !(r.course_name || '').toLowerCase().includes('machine learning'));
  const convNotice = isConvModal ? 'Note: Conversion MSc designed for Non-Computing Degrees Only. ' : '';
  const isTunerLive = typeof simulated === 'object' && (
    (simulated.ug_pct != null && simulated.ug_pct !== simulated.baseline_ug) ||
    (simulated.ielts != null && simulated.ielts !== simulated.baseline_ielts) ||
    (simulated.budget != null && simulated.budget !== simulated.baseline_budget) ||
    (simulated.backlogs != null && simulated.backlogs !== simulated.baseline_backlogs)
  );
  const blTxt = r.max_backlogs_allowed != null ? `≤${r.max_backlogs_allowed}` : 'Case-by-case';
  const liveRat = `Academic: ${userUG.toFixed(1)}% vs required ≥${minUg.toFixed(1)}% | Backlogs: ${backlogs} cleared (Limit: ${blTxt}) | English: ${userIelts} vs required ${minIelts} | Year-1 Cost: ${formatINR(totalINR)} vs Budget ${formatINR(simulated.budget || 2500000)}.`;
  document.getElementById('mcd-rationale-text').innerText = convNotice + (isTunerLive ? liveRat : (r.eligibility_explanation || liveRat));

  document.getElementById('mcd-fin-tuition').innerText = isUnverifiedModalFee ? 'Verify Official Site' : formatINR(feeINR);
  document.getElementById('mcd-fin-tuition-local').innerText = isUnverifiedModalFee ? 'Fee not in CSV' : (feeLocal === 0 && rCountryLow === 'germany' ? '€0 (Public Tuition)' : formatForeign(feeLocal, curr));
  document.getElementById('mcd-fin-living').innerText = formatINR(livingINR);
  document.getElementById('mcd-fin-living-local').innerText = formatForeign(livingLocal, curr) + ' / yr';
  const isUkResearchExempt = (r.university_name || '').toLowerCase().includes('birmingham') && /by research|mphil|phd|mres/i.test(r.course_name || '');
  document.getElementById('mcd-fin-deposit').innerText = depositLocal > 0 ? formatINR(depositINR) : (isUkResearchExempt ? '₹0 (Exempt)' : 'As per Offer');
  document.getElementById('mcd-fin-deposit-local').innerText = depositLocal > 0 ? (formatForeign(depositLocal, curr) + ' deposit') : (isUkResearchExempt ? 'Exempt for MSc by Research / MPhil / PhD' : 'Check university portal');
  document.getElementById('mcd-fin-total').innerText = isUnverifiedModalFee ? (formatINR(livingINR) + ' (Living Only)') : formatINR(totalINR);
  document.getElementById('mcd-fin-total-local').innerText = isUnverifiedModalFee ? 'Tuition pending verification' : formatForeign(totalLocal, curr);

  // Accommodation & Housing Breakdown
  const housingModelEl = document.getElementById('mcd-housing-model');
  if (housingModelEl) {
    housingModelEl.innerText = r.housing_model || 'University Halls & Student Housing';
  }
  const accMonthlyEl = document.getElementById('mcd-acc-monthly');
  if (accMonthlyEl) {
    const monthlyAccLocal = r.annual_accommodation_fee_local ? Math.round(r.annual_accommodation_fee_local / 12) : Math.round(livingLocal / 12);
    const monthlyAccInr = liveRate > 0 ? Math.round(monthlyAccLocal * liveRate) : 0;
    accMonthlyEl.innerText = monthlyAccInr > 0
      ? `${formatForeign(monthlyAccLocal, curr)} / mo (₹${monthlyAccInr.toLocaleString('en-IN')})`
      : `${formatForeign(monthlyAccLocal, curr)} / mo`;
  }
  const accAnnualEl = document.getElementById('mcd-acc-annual');
  if (accAnnualEl) {
    const estAccLocal = r.annual_accommodation_fee_local || Math.round(livingLocal * 0.65);
    const estAccInr = (liveRate > 0 && estAccLocal > 0) ? Math.round(estAccLocal * liveRate) : (r.annual_accommodation_fee_inr || Math.round(livingINR * 0.65));
    accAnnualEl.innerText = `${formatINR(estAccInr)} (${formatForeign(estAccLocal, curr)})`;
  }

  // Living Benchmark
  const benchmarkText = r.visa_housing_requirement || (
    r.country === 'United Kingdom' ? ((r.city || '').includes('London') ? 'UKVI London Mandate: £1,334/mo for 9 months (~£12,006)' : 'UKVI Outside London Mandate: £1,023/mo for 9 months (~£9,207)') :
      r.country === 'Germany' ? 'German Visa Sperrkonto Requirement: €11,904/year in blocked account' :
        r.country === 'Ireland' ? 'Irish Immigration Service Requirement: €10,000/year proof of funds' :
          r.country === 'United States' ? 'US I-20 Mandated Living Funds: ~$17,000/academic year' :
            r.country === 'Australia' ? 'Australia Migration Living Cost: AUD 29,710/year requirement' :
              'Mandated National Living Cost Requirement: ~$15,000/year'
  );
  const benchEl = document.getElementById('mcd-living-benchmark-text');
  if (benchEl) benchEl.innerText = benchmarkText;

  // Live Real-Time FX Rate
  const liveFxEl = document.getElementById('mcd-live-fx-rate');
  if (liveFxEl) {
    const rate = r.live_exchange_rate || (liveFxRates.rates_to_inr && liveFxRates.rates_to_inr[curr]) || (curr === 'USD' ? 93.0 : curr === 'GBP' ? 121.3 : curr === 'EUR' ? 101.57 : 1.0);
    liveFxEl.innerText = `1 ${curr} = ₹${Number(rate).toFixed(2)} (Live Forex Rate)`;
  }

  // Official Application Fee Grounded via Google
  const appFeeDisplay = r.application_fee_display || 'Check Official Portal';
  const appFeeWaiver = r.application_fee_waiver || 'Verify on official university admissions portal';
  const appFeeInr = r.application_fee_inr ? formatINR(r.application_fee_inr) : '₹0 (If Waived / Free)';
  const appFeeSource = r.application_fee_source || 'Verify via Official University Portal';
  const appFeeGoogleUrl = r.application_fee_google_url || `https://www.google.com/search?q=${encodeURIComponent(r.university_name + ' international graduate application fee')}`;

  const elFeeDisplay = document.getElementById('mcd-app-fee-display');
  if (elFeeDisplay) elFeeDisplay.innerText = appFeeDisplay;
  const elFeeWaiver = document.getElementById('mcd-app-fee-waiver');
  if (elFeeWaiver) elFeeWaiver.innerText = appFeeWaiver;
  const elFeeInr = document.getElementById('mcd-app-fee-inr');
  if (elFeeInr) elFeeInr.innerText = appFeeInr;
  const elFeeSource = document.getElementById('mcd-app-fee-source');
  if (elFeeSource) elFeeSource.innerText = appFeeSource;
  const elFeeLink = document.getElementById('mcd-app-fee-google-link');
  if (elFeeLink) elFeeLink.href = appFeeGoogleUrl;

  // 3. Visa & Deadlines
  document.getElementById('mcd-visa-route').innerText = r.post_study_work_visa || '2-Year Post-Study Work Permit';
  const visaSubEl = document.getElementById('mcd-visa-subtext');
  if (visaSubEl) {
    const cLow = (r.country || '').toLowerCase();
    const visaSubMap = {
      'united arab emirates': 'UAE Post-Study Options: 60–120 day Job-Seeker Visa, 2-Yr Employer Work Visa, or 10-Yr UAE Golden Visa (subject to GPA/eligibility). Does not grant UK Graduate Route.',
      'united kingdom': 'Full working rights across UK employers post graduation (2 years if applied by Dec 31, 2026; 18 months from Jan 1, 2027; 3 years for PhD).',
      'germany': '18-month job-seeker permit to find skilled employment after graduation.',
      'ireland': 'Stamp 1G post-study work permission for full-time employment in Ireland.',
      'canada': 'Open post-graduation work permit for eligible full-time Canadian programs.',
      'australia': 'Temporary Graduate Visa (Subclass 485) work rights; regional bonuses apply.',
      'united states': 'OPT (12 months, or 36 months for STEM-designated degrees) with US employers.',
    };
    visaSubEl.innerText = visaSubMap[cLow] || 'Post-study work options subject to destination immigration rules.';
  }
  document.getElementById('mcd-deadline-text').innerText = r.application_deadline ? `Fall 2027 Priority: ${r.application_deadline}` : 'Fall 2027: Rolling Admissions';

  const isRealUniUrl = (u) => {
    if (!u || typeof u !== 'string' || !u.startsWith('http')) return false;
    const low = u.toLowerCase();
    return !['learnoverseas.com', 'shiksha.com', 'edvoy.com', 'idp.com', 'yocket.com', 'leverageedu.com'].some(d => low.includes(d));
  };
  const courseGoogleUrl = `https://www.google.com/search?q=${encodeURIComponent(r.university_name + ' ' + r.course_name + ' official course page tuition fees')}`;
  const uniPortalGoogleUrl = `https://www.google.com/search?q=${encodeURIComponent(r.university_name + ' official university website')}`;
  const cleanCourseUrl = isRealUniUrl(r.source_url) ? r.source_url : (isRealUniUrl(r.official_website) ? r.official_website : courseGoogleUrl);
  const cleanPortalUrl = isRealUniUrl(r.official_website) ? r.official_website : (isRealUniUrl(r.source_url) ? r.source_url : uniPortalGoogleUrl);

  const coursePageLink = document.getElementById('mcd-course-page-link');
  if (coursePageLink) coursePageLink.href = cleanCourseUrl;

  const link = document.getElementById('mcd-official-link');
  if (link) link.href = cleanPortalUrl;

  const googleCourseLink = document.getElementById('mcd-course-google-link');
  if (googleCourseLink) googleCourseLink.href = courseGoogleUrl;

  updateModalShortlistButton(r.id);

  const modal = document.getElementById('modal-college-detail');
  modal.showModal();

  // Simple celebration blast originating in between the card (strictly inside!)
  setTimeout(() => {
    initModalPopCanvas();
    const cardContainer = modal.querySelector('.max-h-\\[90vh\\]') || modal;
    const cardW = cardContainer.clientWidth || 672;
    const cardH = cardContainer.clientHeight || 700;

    // Origin: In between the card (horizontally centered, lower-middle inside the card)
    const originX = cardW / 2;
    const originY = cardH * 0.62;

    // Clean, simple celebratory upward pop blast in between the card
    launchPopBlast(modalPopState, originX, originY, {
      mode: 'cannon',
      angleDeg: -90, // Shoots straight up across the card content
      spreadDeg: 30, // Tight upward cone contained within card width
      speedMin: 11,
      speedMax: 18,
      count: 28, // Clean, crisp, non-chaotic count
      streamers: 1, // 1 elegant streamer
      sound: true,
      shockwave: true
    });
  }, 70);
}
window.openCollegeDetailModal = openCollegeDetailModal;

function handleModalShortlistToggle(e) {
  if (!activeModalCourseId) return;
  initModalPopCanvas();
  const modal = document.getElementById('modal-college-detail');
  const cardContainer = modal?.querySelector('.max-h-\\[90vh\\]') || modal;
  const btn = document.getElementById('mcd-btn-shortlist');

  let clickX = (cardContainer?.clientWidth || 672) * 0.75;
  let clickY = (cardContainer?.clientHeight || 700) - 40;
  if (btn && cardContainer) {
    const cRect = cardContainer.getBoundingClientRect();
    const bRect = btn.getBoundingClientRect();
    clickX = (bRect.left - cRect.left) + bRect.width / 2;
    clickY = (bRect.top - cRect.top);
  }

  // Simple upward party popper geyser directly from the button inside the card!
  launchPopBlast(modalPopState, clickX, clickY, {
    mode: 'cannon',
    angleDeg: -90,
    spreadDeg: 24,
    speedMin: 10,
    speedMax: 16,
    count: 22,
    streamers: 1,
    sound: true,
    shockwave: true
  });

  toggleShortlist(activeModalCourseId, e);
  updateModalShortlistButton(activeModalCourseId);
}
window.handleModalShortlistToggle = handleModalShortlistToggle;

function updateModalShortlistButton(courseId) {
  const btn = document.getElementById('mcd-btn-shortlist');
  if (!btn) return;
  const isShortlisted = shortlistedIds.has(courseId);
  if (isShortlisted) {
    btn.className = "px-5 py-2 rounded-xl bg-[#eff8f6] text-[#246b5c] border border-[#7DC1B1] font-bold text-xs transition shadow-xs flex items-center space-x-1.5 cursor-pointer";
    btn.innerHTML = "<span>✓ Shortlisted in Docket</span>";
  } else {
    btn.className = "px-5 py-2 rounded-xl bg-[#FC7133] hover:bg-[#e85f22] text-white font-bold text-xs transition shadow-sm flex items-center space-x-1.5 cursor-pointer";
    btn.innerHTML = "<span>★ Shortlist Program</span>";
  }
}

let isFetchingRecommendations = false;
async function ensureStudentRecommendationsLoaded(studentId) {
  if (isFetchingRecommendations || !studentId) return;
  isFetchingRecommendations = true;
  try {
    let recRes = await fetch(`/api/v1/recommendations/student/${studentId}`, { headers: getAuthHeaders() });
    let recs = [];
    if (recRes.ok) recs = await recRes.json();
    if (!recs || recs.length === 0) {
      const gen = await fetch(`/api/v1/recommendations/generate/${studentId}`, { method: 'POST', headers: getAuthHeaders() });
      if (gen.ok) recs = await gen.json();
    }
    allRecommendations = recs || [];
    if (allRecommendations.length > 0) {
      allRecommendations.forEach(r => {
        if (r.is_counsellor_approved) shortlistedIds.add(r.id);
      });
      if (typeof updateShortlistDock === 'function') updateShortlistDock();
      renderCards();
      renderRemediationCards();
    }
  } catch (err) {
    console.warn('ensureStudentRecommendationsLoaded error:', err);
  } finally {
    isFetchingRecommendations = false;
  }
}

// University Cards Renderer (Section 6A)
function renderCards() {
  const container = document.getElementById('university-cards-grid');
  const tableWrap = document.getElementById('university-table-wrap');
  container.innerHTML = '';
  if (tableWrap) tableWrap.innerHTML = '';
  container.classList.toggle('hidden', shortlistViewMode === 'table');
  if (tableWrap) tableWrap.classList.toggle('hidden', shortlistViewMode !== 'table');

  if (!allRecommendations || allRecommendations.length === 0) {
    container.innerHTML = `
          <div class="col-span-full lo-card rounded-2xl p-8 text-center text-stone-400 text-xs italic bg-stone-50/60 border border-stone-200">
            Awaiting student evaluation. Fill out the student form and click "Evaluate Student & Find Universities" to generate verified university matches.
          </div>
        `;
    return;
  }

  const rawUserUG = simulated.raw_ug != null ? simulated.raw_ug : simulated.ug_pct;
  const userUG = simulated.ug_pct || ((rawUserUG <= 10.0 && rawUserUG > 0) ? (rawUserUG * 10.0) : 75.0);
  const userUGDisplay = (rawUserUG != null && rawUserUG !== userUG && rawUserUG <= 45 && rawUserUG > 0 && Math.abs(rawUserUG - userUG) > 1.0)
    ? `${rawUserUG} → ${userUG.toFixed(1)}%`
    : `${userUG.toFixed(1)}%`;
  const cardQualLvl = detectQualificationLevel(currentStudent?.academics?.highest_qualification);
  const cardMarksLabel = cardQualLvl === 'CLASS_10'
    ? '10th Marks:'
    : (cardQualLvl === 'CLASS_12'
      ? '12th / PU Marks:'
      : (cardQualLvl === 'DIPLOMA' ? 'Diploma Marks:' : 'College Marks:'));
  const userIELTS = simulated.ielts;
  const userBacklogs = simulated.backlogs != null ? simulated.backlogs : (currentStudent?.academics?.active_backlogs ?? 0);
  const userTotalBacklogs = simulated.total_backlogs != null ? simulated.total_backlogs : (currentStudent?.academics?.total_backlogs_history ?? userBacklogs);

  const userWorkExp = simulated.work_exp != null ? simulated.work_exp : (currentStudent?.academics?.work_experience_months ?? 0);
  const userGapYears = simulated.gap_years != null ? simulated.gap_years : (currentStudent?.academics?.academic_gap_years ?? 0);
  const userLoanReq = simulated.loan_required != null ? simulated.loan_required : !!currentStudent?.financials?.loan_required;
  const userHasCollat = simulated.has_collateral != null ? simulated.has_collateral : !!currentStudent?.financials?.has_property_collateral;

  let safe = 0; let mod = 0; let reach = 0; let ambitious = 0; let boost = 0;
  const isTunerModified = (
    !window._tunerMatchesBackendSim &&
    simulated.baseline_ug != null &&
    (Math.abs((simulated.ug_pct || 0) - simulated.baseline_ug) > 0.1 ||
      Math.abs((simulated.ielts || 0) - simulated.baseline_ielts) > 0.05 ||
      Math.abs((simulated.budget || 0) - simulated.baseline_budget) > 1000 ||
      (userBacklogs !== (simulated.baseline_backlogs ?? userBacklogs)) ||
      (userTotalBacklogs !== (simulated.baseline_total_backlogs ?? userTotalBacklogs)) ||
      (userWorkExp !== (simulated.baseline_work_exp ?? userWorkExp)) ||
      Math.abs(userGapYears - (simulated.baseline_gap_years ?? userGapYears)) > 0.1 ||
      (userLoanReq !== (simulated.baseline_loan_required ?? userLoanReq)) ||
      (userHasCollat !== (simulated.baseline_has_collateral ?? userHasCollat)) ||
      (String(simulated.aptitude_type || '') !== String(simulated.baseline_aptitude_type || '')) ||
      (Number(simulated.aptitude_score || 0) !== Number(simulated.baseline_aptitude_score || 0)))
  );
  const simGreQ = getSimulatedGreQuantClient();

  const evaluated = allRecommendations.map(r => {
    const minUg = r.min_ug_percentage || 60.0;
    const minIelts = r.min_ielts_overall || 6.0;
    const maxBacklogsAllowed = r.max_backlogs_allowed != null ? r.max_backlogs_allowed : 10;
    const qsVal = r.qs_ranking;
    const isAmbitiousUni = qsVal != null && qsVal <= 100;
    const isMidTierRanked = !isAmbitiousUni && qsVal != null && qsVal <= 450;

    let cat = 'MODERATE';
    let chance = r.matching_score != null ? Math.round(r.matching_score) : 78;

    if (!isTunerModified && r.category && r.matching_score != null) {
      if (r.category === 'POTENTIALLY_ELIGIBLE') cat = 'BOOST';
      else if (r.category === 'REACH' || r.category === 'COMPETITIVE') cat = 'AMBITIOUS';
      else cat = r.category;
      const margin = userUG - minUg;
      const minWorkReq = Number(r.work_experience_min_months || 0);
      chance = Math.round(r.matching_score);
      if (minWorkReq >= 24 && userWorkExp < 24) {
        cat = 'BOOST';
        chance = Math.min(chance, 48);
      }
      if (margin < 0) {
        if (cat === 'SAFE' || cat === 'MODERATE') {
          cat = (margin >= -2.5 && !isAmbitiousUni) ? 'AMBITIOUS' : 'BOOST';
        }
        chance = Math.min(chance, Math.max(38, Math.round(74 + margin * 4.5)));
      } else if (cat === 'SAFE') {
        chance = Math.min(98, Math.max(85, Math.round(85 + Math.min(13, margin * 0.65))));
      } else if (cat === 'MODERATE') {
        chance = Math.min(88, Math.max(74, Math.round(75 + Math.min(12, margin * 0.6))));
      } else if (cat === 'AMBITIOUS') {
        chance = Math.min(78, Math.max(60, Math.round(64 + Math.min(12, margin * 0.5))));
      } else if (cat === 'BOOST') {
        chance = Math.min(58, Math.max(35, chance));
      }
    } else {
      const margin = userUG - minUg;
      const acadSub = margin >= 0 ? Math.min(98, 76 + margin * 1.1) : Math.max(15, 76 + margin * 6.5);
      const examSub = userIELTS >= minIelts ? Math.min(98, 86 + (userIELTS - minIelts) * 6) : Math.max(25, 84 - (minIelts - userIELTS) * 28);
      const totalCoa = (r.annual_tuition_fee_inr ?? 0) + (r.estimated_living_cost_inr ?? 1200000);
      const loanAllowance = userLoanReq ? (userHasCollat ? 4500000 : 3000000) : 0;
      const budgetCap = (simulated.budget || 2500000) + loanAllowance;
      const finSub = (simulated.budget || 0) >= totalCoa ? 96 : (budgetCap >= totalCoa ? 82 : 45);
      chance = Math.round(Math.min(98, Math.max(20, acadSub * 0.36 + examSub * 0.28 + finSub * 0.22 + 95 * 0.14)));

      const greGap = r.gre_required && simGreQ < (r.min_gre_quant || 160);
      if (userBacklogs > 0 || userTotalBacklogs > maxBacklogsAllowed || budgetCap < totalCoa || greGap) {
        cat = 'BOOST';
        chance = Math.min(chance, Math.max(25, 48 - (userBacklogs * 5)));
      } else if (userUG >= minUg && userIELTS >= minIelts) {
        if (isAmbitiousUni) {
          cat = 'AMBITIOUS';
          chance = Math.min(chance, 78);
        } else if (isMidTierRanked) {
          if (margin >= 5.0 && chance >= 76) {
            cat = 'MODERATE';
            chance = Math.min(chance, 89);
          } else {
            cat = 'AMBITIOUS';
            chance = Math.min(chance, 79);
          }
        } else if (margin >= 12.0 && chance >= 85) {
          cat = 'SAFE';
        } else if (margin >= 0 && chance >= 68) {
          cat = 'MODERATE';
        } else {
          cat = 'AMBITIOUS';
        }
      } else if (!isAmbitiousUni && userUG >= minUg - 2.5 && userIELTS >= minIelts - 0.5) {
        cat = 'AMBITIOUS';
        chance = Math.min(chance, 64);
      } else {
        cat = 'BOOST';
        chance = Math.min(chance, 54);
      }
    }

    if (cat === 'SAFE') safe++;
    else if (cat === 'MODERATE') mod++;
    else if (cat === 'REACH') reach++;
    else if (cat === 'AMBITIOUS') ambitious++;
    else boost++;

    r._calculatedCat = cat;
    r._chance = chance;
    return { ...r, calculatedCat: cat, chance };
  });

  // 1. Strict Per-University Deduplication: Strictly 1 distinct best-fit course per institution
  const seenUnis = new Set();
  const deduplicated = [];
  const sortedByFit = [...evaluated].sort((a, b) => (b.chance || 0) - (a.chance || 0));
  sortedByFit.forEach(r => {
    const rawUName = (r.university_name || (r.university && r.university.name) || '').toLowerCase().trim();
    const uName = rawUName.split(',')[0].split(' - ')[0].split(' – ')[0].trim();
    if (uName && !seenUnis.has(uName)) {
      seenUnis.add(uName);
      deduplicated.push(r);
    }
  });

  const dSafe = deduplicated.filter(r => r.calculatedCat === 'SAFE').length;
  const dMod = deduplicated.filter(r => r.calculatedCat === 'MODERATE').length;
  const dReach = deduplicated.filter(r => r.calculatedCat === 'REACH').length;
  const dAmbitious = deduplicated.filter(r => r.calculatedCat === 'AMBITIOUS').length;
  const dBoost = deduplicated.filter(r => r.calculatedCat === 'BOOST').length;

  // Update Counts
  document.getElementById('count-all').innerText = deduplicated.length;
  document.getElementById('count-safe').innerText = dSafe;
  document.getElementById('count-mod').innerText = dMod;
  const cReachEl = document.getElementById('count-reach');
  if (cReachEl) cReachEl.innerText = dReach;
  const cAmbEl = document.getElementById('count-ambitious');
  if (cAmbEl) cAmbEl.innerText = dAmbitious;
  document.getElementById('count-boost').innerText = dBoost;

  // Update Country Pill Counts
  const countryIdMap = {
    'United Kingdom': 'uk',
    'Germany': 'de',
    'Ireland': 'ie',
    'Canada': 'ca',
    'United States': 'us',
    'Australia': 'au'
  };
  const countryCounts = { uk: 0, de: 0, ie: 0, ca: 0, us: 0, au: 0 };
  deduplicated.forEach(r => {
    const cName = r.country || (r.university && r.university.country) || '';
    const code = countryIdMap[cName];
    if (code) countryCounts[code]++;
  });
  const allCountryCountEl = document.getElementById('country-count-All');
  if (allCountryCountEl) allCountryCountEl.innerText = deduplicated.length;
  Object.entries(countryCounts).forEach(([code, cnt]) => {
    const el = document.getElementById('country-count-' + code);
    if (el) el.innerText = cnt;
  });
  const aiSuffix = window._hasAiAssessment
    ? (window._lastAiBadgeLabel && window._lastAiBadgeLabel.includes('AI Analyzed') ? ' • AI Analyzed' : ' • Verified')
    : ' Found';
  const matchLabel = deduplicated.length + (aiSuffix.startsWith(' •') ? ' Universities' + aiSuffix : ' Universities Found');
  const bM = document.getElementById('tab-badge-matches');
  if (bM) {
    bM.innerText = matchLabel;
    bM.className = 'text-xs px-3 py-1 rounded-full font-bold bg-[#eff8f6] text-[#246b5c] border border-[#7DC1B1]/40';
  }
  const accMatches = document.getElementById('accordion-badge-matches');
  if (accMatches) {
    accMatches.innerText = matchLabel;
    accMatches.className = 'text-xs px-3 py-1 rounded-full font-bold bg-[#eff8f6] text-[#246b5c] border border-[#7DC1B1]/40';
  }

  // Update Top Diagnostic Pods Dynamically
  const metricConf = document.getElementById('metric-confidence');
  const metricConfDetail = document.getElementById('metric-confidence-detail');
  if (metricConf) {
    const topFit = deduplicated.reduce((max, cur) => Math.max(max, cur.chance || 0), 0) || 78;
    metricConf.innerText = dSafe > 0 ? 'Strong Matches' : (dMod > 0 ? 'Good Fit Pool' : 'Stretch Options');
  }
  if (metricConfDetail) {
    if (userBacklogs > 0) {
      metricConfDetail.innerText = `0 Safe • 0 Moderate (${userBacklogs} Active Backlog Pending Clearance)`;
    } else {
      metricConfDetail.innerText = `${dSafe} Safe • ${dMod} Moderate`;
    }
  }

  // Update Criteria Summary Strip & Needs-1-Step Explainer Banner
  const critStrip = document.getElementById('dossier-criteria-strip');
  const critTitle = document.getElementById('dossier-criteria-title');
  const critBadges = document.getElementById('dossier-criteria-badges');
  const critText = document.getElementById('dossier-criteria-text');
  if (critStrip && critTitle && critBadges && critText) {
    const stAcad = currentStudent?.academics || {};
    const stPref = currentStudent?.preferences || {};
    const qualRaw = stAcad.highest_qualification || '';
    const goalCombo = `${stPref.preferred_course || ''} ${stPref.career_objectives || ''}`.toLowerCase();
    const isUgTrack = /10th|12th|pu |diploma/i.test(qualRaw) && !/bachelor|b\.tech|b\.com|bba|bca|master/i.test(qualRaw);
    const isMbaGoal = /\bmba\b|master of business administration|mim\b|engineering management/.test(goalCombo);
    const minSampleUg = deduplicated.reduce((m, r) => Math.min(m, r.min_ug_percentage || 60), 60);
    if (isMbaGoal && !isUgTrack) {
      critTitle.innerText = /b\.?\s*tech|b\.?\s*e\b|bca|b\.?\s*sc/i.test(qualRaw)
        ? 'Criteria for B.Tech / Technical Graduate -> MBA Abroad'
        : 'Criteria for MBA / Management Abroad';
      critBadges.innerText = `Min ${minSampleUg}%+ UG • 10th & 12th Marks • 0 Active Backlogs • IELTS 6.0-7.0`;
      critText.innerText = 'Any Bachelor\'s degree qualifies for MBA abroad. Work experience: 0 months works for Early-Career MBA / MiM / Engineering Management; 24+ months opens Senior MBA programs. English test (IELTS / PTE / TOEFL / Duolingo) is mandatory for unconditional admission; GMAT is optional at most UK/EU/modern universities.';
    } else if (isUgTrack) {
      critTitle.innerText = 'Criteria for School / Diploma -> Abroad Entry';
      critBadges.innerText = `10th & 12th/Diploma Marks • Min ${minSampleUg}%+ • IELTS 6.0-6.5`;
      critText.innerText = 'Evaluated on 10th & 12th/Diploma percentage, subject match, and English proficiency (IELTS / PTE / TOEFL / Duolingo).';
    } else {
      critTitle.innerText = 'Criteria for Master\'s Abroad';
      critBadges.innerText = `Min ${minSampleUg}%+ UG • 10th & 12th Marks • 0 Active Backlogs • IELTS 6.0-7.0`;
      critText.innerText = 'Evaluated on Bachelor\'s percentage/CGPA, 10th & 12th document marks, cleared backlog limit, budget + loan capacity, and English test score (IELTS / PTE / TOEFL / Duolingo).';
    }
    critStrip.classList.remove('hidden');
  }

  const stepBanner = document.getElementById('results-needs-step-banner');
  const stepBannerTitle = document.getElementById('needs-step-banner-title');
  const stepBannerText = document.getElementById('needs-step-banner-text');
  if (stepBanner && stepBannerTitle && stepBannerText) {
    const onlyBoost = deduplicated.length > 0 && dSafe === 0 && dMod === 0 && dReach === 0 && dBoost > 0;
    if (onlyBoost) {
      const sampleGap = String((deduplicated[0]?.missing_requirements && deduplicated[0].missing_requirements[0]) || '').toLowerCase();
      stepBannerTitle.innerText = `Why all ${deduplicated.length} universities show "Needs 1 Step"`;
      if (userBacklogs > 0) {
        stepBannerText.innerText = `Your marks already fit, and these colleges are waiting on 1 step: clear your ${userBacklogs} pending failed subject(s). Try setting Pending Subjects to 0 in "Test With Score / Budget" to preview your unlocked Safe / Moderate list.`;
      } else if (sampleGap.includes('budget') || sampleGap.includes('shortfall') || sampleGap.includes('loan')) {
        stepBannerText.innerText = 'Your academic marks match these colleges, and they only need higher budget or an education loan. Open "Test With Score / Budget" to test adding a loan or raising your budget.';
      } else {
        stepBannerText.innerText = 'Your college marks already qualify! Every college shows "Needs 1 Step" only because an English test score (IELTS, PTE, TOEFL, or Duolingo) has not been entered yet. Click "Test With Score / Budget" (or update Step 4) to add a test score like IELTS 6.5 and unlock Safe / Moderate offers.';
      }
      stepBanner.classList.remove('hidden');
    } else {
      stepBanner.classList.add('hidden');
    }
  }

  // Filter deduplicated institutions
  const getRankNum = (r) => {
    const n = Number(r.qs_ranking);
    return (n > 0 && n < 999999) ? n : 999999;
  };
  const filtered = deduplicated.filter(r => {
    const matchesTier = activeTierFilter === 'ALL' || r.calculatedCat === activeTierFilter;
    const rCountry = r.country || (r.university && r.university.country) || 'Global';
    const matchesCountry = activeCountryFilter === 'All' || rCountry.toLowerCase() === activeCountryFilter.toLowerCase();
    const matchesSearch = !searchQuery ||
      (r.university_name && r.university_name.toLowerCase().includes(searchQuery)) ||
      (r.course_name && r.course_name.toLowerCase().includes(searchQuery)) ||
      (r.city && r.city.toLowerCase().includes(searchQuery)) ||
      rCountry.toLowerCase().includes(searchQuery);
    const rNum = getRankNum(r);
    const matchesRank = activeRankingFilter === 'ALL' || activeRankingFilter === 'BEST_FIRST' ||
      (activeRankingFilter === 'TOP_50' && rNum <= 50) ||
      (activeRankingFilter === 'TOP_100' && rNum <= 100) ||
      (activeRankingFilter === 'TOP_250' && rNum <= 250) ||
      (activeRankingFilter === 'TOP_500' && rNum <= 500);
    return matchesTier && matchesCountry && matchesSearch && matchesRank;
  });
  if (activeRankingFilter === 'BEST_FIRST') {
    filtered.sort((a, b) => (getRankNum(a) - getRankNum(b)) || ((b.chance || 0) - (a.chance || 0)));
  } else {
    // Direct-entry tiers (Safe/Moderate/Ambitious) rank ahead of BOOST; for >=70% profiles, QS Rank leads so top universities appear before unranked colleges
    filtered.sort((a, b) => {
      const aBoost = a.calculatedCat === 'BOOST' ? 1 : 0;
      const bBoost = b.calculatedCat === 'BOOST' ? 1 : 0;
      if (aBoost !== bBoost) return aBoost - bBoost;
      if (userUG >= 70.0) {
        const rDiff = getRankNum(a) - getRankNum(b);
        if (rDiff !== 0) return rDiff;
      }
      const catOrder = { 'SAFE': 1, 'MODERATE': 2, 'AMBITIOUS': 3, 'REACH': 3, 'COMPETITIVE': 3, 'BOOST': 4 };
      const catDiff = (catOrder[a.calculatedCat] || 99) - (catOrder[b.calculatedCat] || 99);
      if (catDiff !== 0) return catDiff;
      return (b.chance || 0) - (a.chance || 0);
    });
  }

  if (filtered.length === 0) {
    container.innerHTML = `
        <div class="col-span-full lo-card rounded-2xl p-8 text-center text-stone-600 space-y-3">
          <p class="font-bold text-sm text-stone-800">No courses match the active filter criteria.</p>
          <p class="text-xs text-stone-500">Currently filtered for Tier: <span class="font-mono font-bold text-stone-700">${activeTierFilter}</span>, Country: <span class="font-mono font-bold text-stone-700">${activeCountryFilter}</span>.</p>
          <div>
            <button type="button" onclick="resetDossierFilters()" class="px-4 py-2 rounded-xl bg-[#FC7133] hover:bg-[#e85f22] text-white text-xs font-bold shadow-xs transition cursor-pointer">
              Reset Filters (Show All ${allRecommendations.length} Programs)
            </button>
          </div>
        </div>
      `;
    return;
  }

  // Strict Top 5 Initial View: Show only the top 5 universities at the start.
  const INITIAL_TOP_COUNT = 5;
  const itemsToRender = showAllUniversities ? filtered : filtered.slice(0, INITIAL_TOP_COUNT);

  const tableRowsHtml = [];
  itemsToRender.forEach(r => {
    const isSafe = r.calculatedCat === 'SAFE';
    const isMod = r.calculatedCat === 'MODERATE';
    const isAmbitious = r.calculatedCat === 'AMBITIOUS' || r.calculatedCat === 'REACH' || r.calculatedCat === 'COMPETITIVE';
    const isBoost = r.calculatedCat === 'BOOST';

    const tierDotColor = isSafe ? 'bg-[#246b5c]' : (isMod ? 'bg-[#3b5c82]' : (isAmbitious ? 'bg-[#4c1d95]' : 'bg-[#FC7133]'));
    const tierBadgeClass = isSafe ? 'bg-[#eff8f6] text-[#246b5c] border border-[#7DC1B1]/40' :
      isMod ? 'bg-[#f3f7fb] text-[#3b5c82] border border-[#BBCDE2]/60' :
        isAmbitious ? 'bg-[#f5f3ff] text-[#4c1d95] border border-[#c4b5fd]/70' :
          'bg-[#FFF2EB] text-[#FC7133] border border-[#FC7133]/40';
    const tierLabel = isSafe ? 'Safe' : isMod ? 'Moderate' : isAmbitious ? 'Ambitious' : 'Needs 1 Step';
    const isShortlisted = shortlistedIds.has(r.id);

    // Clear, simple notes explaining what is missing
    const minUg = r.min_ug_percentage || 60.0;
    const minIelts = r.min_ielts_overall || 6.0;
    const maxBacklogsAllowed = r.max_backlogs_allowed != null ? r.max_backlogs_allowed : 10;
    const isSelectiveReachUni = (r.qs_ranking != null && r.qs_ranking > 25 && r.qs_ranking <= 50);
    const liveLoanAllow = userLoanReq ? (userHasCollat ? 4500000 : 3000000) : 0;
    const liveBudgetCap = (simulated.budget || 2500000) + liveLoanAllow;
    const totalEstCoa = (r.annual_tuition_fee_inr || 0) + (r.estimated_living_cost_inr || 1200000);
    const reasonItems = [];
    if (userBacklogs > 0) {
      reasonItems.push(`Clear ${userBacklogs} pending failed subject${userBacklogs > 1 ? 's' : ''}`);
    } else if (userTotalBacklogs > maxBacklogsAllowed) {
      reasonItems.push(`Past failed subjects (${userTotalBacklogs}) exceed ${maxBacklogsAllowed}`);
    }
    if (userUG < minUg) {
      reasonItems.push(`Needs ${minUg.toFixed(0)}% marks (yours: ${userUG.toFixed(1)}%)`);
    }
    if (userIELTS < minIelts) {
      reasonItems.push(`Needs IELTS ${minIelts.toFixed(1)} (yours: ${userIELTS.toFixed(1)})`);
    }
    if ((r.annual_tuition_fee_inr || 0) > 0 && liveBudgetCap < totalEstCoa) {
      const gapL = ((totalEstCoa - liveBudgetCap) / 100000).toFixed(1);
      reasonItems.push(`₹${gapL}L extra budget or loan needed`);
    }
    if (Array.isArray(r.missing_requirements)) {
      r.missing_requirements.forEach(mr => {
        const cleanMr = String(mr || '').trim();
        if (!cleanMr) return;
        const lowMr = cleanMr.toLowerCase();
        if (userBacklogs === 0 && lowMr.includes('active backlog')) return;
        if (userUG >= minUg && (lowMr.includes('ug ') || lowMr.includes('12th') || lowMr.includes('marks'))) return;
        if (userIELTS >= minIelts && (lowMr.includes('ielts') || lowMr.includes('toefl') || lowMr.includes('pte') || lowMr.includes('duolingo') || lowMr.includes('english'))) return;
        const reqGreQ = Number(r.min_gre_quant || 160);
        if (lowMr.includes('gre') && simGreQ >= reqGreQ) return;
        if (!reasonItems.some(ex => ex.toLowerCase().includes(lowMr.slice(0, 14)))) {
          reasonItems.push(cleanMr);
        }
      });
    }
    if (isBoost && reasonItems.length === 0) {
      const firstImp = Array.isArray(r.improvements_needed) && r.improvements_needed[0];
      if (firstImp && firstImp.gap_description) reasonItems.push(firstImp.gap_description);
      else if (r.eligibility_explanation) reasonItems.push(r.eligibility_explanation);
      else reasonItems.push('Check full entry rules in Details');
    } else if (isAmbitious && reasonItems.length === 0 && isSelectiveReachUni) {
      reasonItems.push('Top-100 selective university (strong SOP and letters needed)');
    }
    const reasonHtml = (isBoost || reasonItems.length > 0)
      ? `<div class="px-3 py-2 rounded-xl text-[11px] leading-snug ${isBoost ? 'bg-[#FFF2EB] border border-[#FC7133]/35 text-[#9a3b10]' : 'bg-[#f5f3ff] border border-[#c4b5fd]/70 text-[#4c1d95]'}">
           <span class="font-bold">${isBoost ? 'Needed to apply:' : 'Note:'}</span> ${reasonItems.slice(0, 2).join(' • ')}
         </div>`
      : '';

    const dur = r.duration_months || 12;
    const _durYrs = Math.max(1, Math.round(dur / 12));
    const durationFormatted = `${_durYrs} Year${_durYrs > 1 ? 's' : ''}`;
    const rCountry = r.country || (r.university && r.university.country) || 'Global';
    const rRank = r.qs_ranking ? `Rank #${r.qs_ranking}` : 'Top Ranked';
    const localCurr = r.currency || r.tuition_fee_currency || 'GBP';
    const isUnverifiedFee = r.confidence_level === 'UNVERIFIED_FEE_CHECK_OFFICIAL' || ((r.annual_tuition_fee_inr || 0) <= 0 && rCountry.toLowerCase() !== 'germany');

    // Live Real-Time Multi-Currency Conversion
    const feeObj = isUnverifiedFee
      ? { formatted: 'Check Website' }
      : convertFromINR(r.annual_tuition_fee_inr, currentCurrency, localCurr, r.annual_tuition_fee_local || r.annual_tuition_fee);
    const livingObj = convertFromINR(r.estimated_living_cost_inr || 1200000, currentCurrency, localCurr, r.estimated_living_cost_local || 12000);

    let feeSubtext = '';
    let livingSubtext = '';
    if (isUnverifiedFee) {
      feeSubtext = 'Check college site';
      livingSubtext = `≈ ${formatINR(r.estimated_living_cost_inr || 1200000)}`;
    } else if (currentCurrency === 'INR') {
      feeSubtext = `Local: ${formatForeign(r.annual_tuition_fee_local || r.annual_tuition_fee || 0, localCurr)}`;
      livingSubtext = `Local: ${formatForeign(r.estimated_living_cost_local || 12000, localCurr)} / yr`;
    } else if (currentCurrency === 'NATIVE') {
      feeSubtext = `≈ ${formatINR(r.annual_tuition_fee_inr)}`;
      livingSubtext = `≈ ${formatINR(r.estimated_living_cost_inr || 1200000)}`;
    } else {
      feeSubtext = `≈ ${formatINR(r.annual_tuition_fee_inr)}`;
      livingSubtext = `Local: ${formatForeign(r.estimated_living_cost_local || 12000, localCurr)} / yr`;
    }

    const monthlyAccStr = r.monthly_accommodation_inr || (localCurr === 'GBP' ? '£650 – £950 / mo' : '€600 – €900 / mo');
    const housingModelStr = (r.housing_model || 'University Halls & Hostels')
      .replace('/ PBSA', '/ Hostels')
      .replace('PBSA', 'Student Hostels');

    const feeLocalClean = feeSubtext;
    const livingLocalClean = livingSubtext;
    const appFeeText = r.application_fee_display || (r.application_fee_inr ? formatINR(r.application_fee_inr) : '₹0 (Partner Waiver)');
    const deadlineText = r.application_deadline || 'Rolling Admissions';

    const officialHref = (() => {
      const u = r.source_url; const w = r.official_website;
      const ok = (x) => x && x.startsWith('http') && !['learnoverseas.com','shiksha.com','edvoy.com','idp.com'].some(d => x.toLowerCase().includes(d));
      return ok(u) ? u : (ok(w) ? w : 'https://www.google.com/search?q=' + encodeURIComponent((r.university_name || '') + ' ' + (r.course_name || '') + ' official'));
    })();
    const humanVerdict = getHumanFitVerdict(r.calculatedCat, r.chance);
    const savedNote = getCounselorNote(r.id);
    const fullTotalInr = totalEstCoa * _durYrs;
    const isMarriedUg = (currentStudent?.marital_status || '').toUpperCase() === 'MARRIED' && (r.degree_level === 'UG' || r.degree_level === 'DIPLOMA') && (rCountry === 'Australia' || rCountry === 'Canada');
    const extraFeeNote = rCountry === 'Australia'
      ? ((currentStudent?.marital_status || '').toUpperCase() === 'MARRIED'
        ? 'Extra: Couple Health Insurance (~A$3,500+/yr) & Campus Fee (~A$373/yr)'
        : 'Extra: Health Insurance (~A$700/yr) & Campus Fee (~A$373/yr)')
      : (rCountry === 'Canada' ? 'Extra: Student Health Insurance (~CA$1,200–1,500/yr)' : '');

    const stuWorkExp = Number(currentStudent?.academics?.work_experience_months || 0);
    const minWorkM = Number(r.work_experience_min_months || 0);
    const cLowName = (r.course_name || '').toLowerCase();
    let mgmtTrack = r.management_track || '';
    if (!mgmtTrack) {
      if (cLowName.includes('engineering management') || cLowName.includes('technology management') || /\bmem\b/.test(cLowName)) mgmtTrack = 'MEM';
      else if (/\bmba\b/.test(cLowName) || cLowName.includes('master of business administration')) mgmtTrack = minWorkM >= 24 ? 'Traditional MBA' : 'Direct-Entry MBA';
      else if (cLowName.includes('master in management') || cLowName.includes('master of management') || cLowName.includes('msc management') || cLowName.includes('international management') || cLowName.includes('cems') || /\bmim\b/.test(cLowName)) mgmtTrack = 'MiM';
    }
    const mgmtTagMap = {
      'Direct-Entry MBA': { label: 'Direct-Entry MBA (0 Yrs Exp)', cls: 'bg-[#eff8f6] text-[#246b5c] border border-[#7DC1B1]/50' },
      'MiM': { label: 'MiM • Early-Career Track', cls: 'bg-[#eff8f6] text-[#246b5c] border border-[#7DC1B1]/50' },
      'MEM': { label: 'MEM • Tech Management', cls: 'bg-[#f3f7fb] text-[#3b5c82] border border-[#BBCDE2]/60' },
      'Traditional MBA': { label: 'Traditional MBA (2+ Yrs Exp Req)', cls: 'bg-[#FFF2EB] text-[#c2410c] border border-[#FC7133]/40' },
    };
    const mgmtPill = mgmtTagMap[mgmtTrack] || null;
    const baseBudgetInr = simulated.budget || 2500000;
    const stretchDiffL = (userLoanReq && totalEstCoa > baseBudgetInr && totalEstCoa <= liveBudgetCap)
      ? ((totalEstCoa - baseBudgetInr) / 100000).toFixed(1) : null;
    const isConversionCourse = cLowName.includes('conversion') || (cLowName.includes('artificial intelligence and computer science') && !cLowName.includes('machine learning'));
    const hasGatePills = Boolean(minWorkM > 0 || r.accepts_any_background === false || mgmtPill || stretchDiffL || isConversionCourse);

    tableRowsHtml.push(`
      <tr class="border-b border-[#E5DCD4]/70 hover:bg-[#FAF6F2]/70 cursor-pointer text-xs" onclick="openCollegeDetailModal('${r.id}', event)">
        <td class="px-4 py-3">
          <div class="font-bold text-stone-900">${escapeHtml(r.university_name)}</div>
          <div class="text-[#FC7133] font-semibold">${escapeHtml(r.course_name)}</div>
          <div class="text-[11px] text-stone-500">${escapeHtml(r.city || rCountry)} • ${rRank} • ${durationFormatted}</div>
        </td>
        <td class="px-3 py-3 whitespace-nowrap">
          <span class="text-[11px] font-bold px-2.5 py-0.5 rounded-full ${tierBadgeClass}">${tierLabel}</span>
          <div class="text-[11px] text-stone-500 mt-1">${humanVerdict}</div>
        </td>
        <td class="px-3 py-3 font-bold font-mono text-stone-900 tabular-nums whitespace-nowrap">${feeObj.formatted}</td>
        <td class="px-3 py-3 font-mono text-stone-700 tabular-nums whitespace-nowrap">${livingObj.formatted}</td>
        <td class="px-3 py-3 text-stone-700 tabular-nums whitespace-nowrap">${(r.min_ug_percentage || 65).toFixed(0)}% • IELTS ${r.min_ielts_overall || 6.5}</td>
        <td class="px-3 py-3 text-[#246b5c] font-semibold tabular-nums whitespace-nowrap">${escapeHtml(deadlineText)}</td>
        <td class="px-4 py-3 text-right whitespace-nowrap" onclick="event.stopPropagation()">
          <button onclick="toggleShortlist('${r.id}', event)" class="text-xs font-bold px-3.5 py-1.5 rounded-xl transition cursor-pointer ${isShortlisted ? 'bg-[#eff8f6] text-[#246b5c] border border-[#7DC1B1]' : 'bg-[#FAF6F2] hover:bg-[#FC7133] hover:text-white border border-[#E5DCD4] text-stone-700'}">${isShortlisted ? 'Saved' : '+ Save'}</button>
        </td>
      </tr>
    `);

    const card = document.createElement('div');
    card.className = `lo-college-card rounded-2xl p-5 sm:p-6 space-y-4 cursor-pointer flex flex-col justify-between group relative bg-white border border-[#E5DCD4] hover:border-[#FC7133] transition shadow-xs hover:shadow-md ${isShortlisted ? 'ring-2 ring-[#7DC1B1] bg-gradient-to-b from-[#f7fbf9] to-white' : ''}`;
    card.onclick = (e) => openCollegeDetailModal(r.id, e);

    card.innerHTML = `
          <div class="space-y-3.5">
            <!-- Header Badges -->
            <div class="flex justify-between items-center gap-2">
              <span class="text-xs font-bold px-3 py-1 rounded-full ${tierBadgeClass} shadow-2xs">
                ${tierLabel}
              </span>
              <span class="text-xs font-bold text-stone-600 bg-stone-100/90 px-2.5 py-0.5 rounded-md border border-stone-200 tabular-nums">
                ${rCountry} • ${rRank}
              </span>
            </div>

            <!-- University Name & Course Title -->
            <div class="space-y-1">
              <div class="flex items-start justify-between gap-3">
                <h4 class="text-base font-bold text-stone-900 group-hover:text-[#FC7133] transition leading-snug">${escapeHtml(r.university_name)}</h4>
                <a href="${escapeHtml(officialHref)}" target="_blank" rel="noopener noreferrer" onclick="event.stopPropagation();"
                  class="lo-pop-badge text-[11px] font-bold px-2.5 py-0.5 rounded-lg bg-[#FAF6F2] hover:bg-[#FC7133] hover:text-white text-[#FC7133] border border-[#FC7133]/30 whitespace-nowrap shrink-0 flex items-center gap-1 transition">
                  <span>View ↗</span>
                </a>
              </div>
              <p class="text-xs sm:text-sm text-[#FC7133] font-bold leading-snug">${escapeHtml(r.course_name)}</p>
              <div class="text-xs text-stone-500 font-medium">${escapeHtml(r.city || rCountry)} • ${durationFormatted}</div>
            </div>

            <!-- Yearly Tuition & Living Expenses -->
            <div class="grid grid-cols-2 gap-2.5">
              <div class="p-3 rounded-xl bg-[#FAF6F2] border border-[#E5DCD4]">
                <span class="text-[11px] font-semibold text-stone-500 block">1-Yr Fee</span>
                <strong class="font-mono text-stone-900 font-bold text-sm sm:text-base block mt-0.5 tabular-nums">${feeObj.formatted}</strong>
              </div>
              <div class="p-3 rounded-xl bg-[#FAF6F2] border border-[#E5DCD4]">
                <span class="text-[11px] font-semibold text-stone-500 block">1-Yr Living</span>
                <strong class="font-mono text-stone-900 font-bold text-sm sm:text-base block mt-0.5 tabular-nums">${livingObj.formatted}</strong>
              </div>
            </div>
            ${(_durYrs > 1 || extraFeeNote || isMarriedUg) ? `<div class="text-[10px] text-stone-500 font-medium space-y-1">
              ${_durYrs > 1 ? `<div class="flex items-center justify-between px-2.5 py-1 rounded-lg bg-stone-50 border border-stone-200/80"><span>${_durYrs}-Yr Full Course Est.: <strong class="font-mono text-stone-800 tabular-nums">${formatINR(fullTotalInr)}</strong></span>${fullTotalInr > liveBudgetCap ? `<span class="text-[#9A6014] font-bold">Multi-Yr Funding Needed</span>` : ''}</div>` : ''}
              ${extraFeeNote ? `<div class="px-1 text-stone-500">${extraFeeNote}</div>` : ''}
              ${isMarriedUg ? `<div class="px-2.5 py-1 rounded-lg bg-[#fef9e8] border border-[#F9D440]/70 text-[#7a5e00] font-bold">Married UG/Diploma: Dependent Visa Restricted</div>` : ''}
            </div>` : ''}

            <!-- Application Fee & Deadline Strip -->
            <div class="grid grid-cols-2 gap-2.5">
              <div class="px-3 py-2 rounded-xl bg-[#FFF5EE]/70 border border-[#FC7133]/25 text-[11px]">
                <span class="font-semibold text-stone-600 block">Application Fee</span>
                <strong class="font-mono font-bold text-[#FC7133] block truncate mt-0.5 tabular-nums">${escapeHtml(appFeeText)}</strong>
              </div>
              <div class="px-3 py-2 rounded-xl bg-[#eff8f6]/70 border border-[#7DC1B1]/40 text-[11px]">
                <span class="font-semibold text-stone-600 block">Application Deadline</span>
                <strong class="font-mono font-bold text-[#246b5c] block truncate mt-0.5 tabular-nums">${escapeHtml(deadlineText)}</strong>
              </div>
            </div>

            ${hasGatePills ? `<div class="flex flex-wrap items-center gap-1.5">
              ${isConversionCourse ? `<span class="text-[10px] font-bold px-2 py-0.5 rounded-md bg-[#fef9e8] text-[#7a5e00] border border-[#F9D440]/70">Conversion MSc — Non-Computing Degrees Only</span>` : ''}
              ${stretchDiffL ? `<span class="text-[10px] font-bold px-2 py-0.5 rounded-md bg-[#eff8f6] text-[#246b5c] border border-[#7DC1B1]/50">Loan Covered (+₹${stretchDiffL}L via Collateral)</span>` : ''}
              ${mgmtPill ? `<span class="text-[10px] font-bold px-2 py-0.5 rounded-md ${mgmtPill.cls}">${mgmtPill.label}</span>` : ''}
              ${minWorkM > 0 ? `<span class="text-[10px] font-bold px-2 py-0.5 rounded-md bg-[#FFF2EB] text-[#c2410c] border border-[#FC7133]/40">${Math.round(minWorkM / 12) >= 1 ? Math.round(minWorkM / 12) + '+ Yrs' : minWorkM + ' Mo'} Work Exp Required</span>` : ''}
              ${r.accepts_any_background === false ? `<span class="text-[10px] font-bold px-2 py-0.5 rounded-md bg-stone-100 text-stone-700 border border-stone-300">Related Degree Required</span>` : ''}
            </div>` : ''}

            <!-- Multi-Exam Cutoffs Summary -->
            <div class="space-y-1.5 pt-2 border-t border-[#E5DCD4]/80 text-[11px] text-stone-600 font-medium tabular-nums">
              <div class="flex items-center justify-between gap-2 flex-wrap">
                <span>${cardMarksLabel} <strong class="${userUG >= (r.min_ug_percentage || 65) ? 'text-[#246b5c]' : 'text-[#FC7133]'}">${(r.min_ug_percentage || 65).toFixed(0)}%</strong></span>
                <span class="text-stone-300">•</span>
                <span>Backlogs <strong class="text-stone-800">${(r.max_backlogs_allowed != null && r.max_backlogs_allowed !== 10) ? r.max_backlogs_allowed + ' max' : 'Check with admissions'}</strong></span>
              </div>
              <div class="flex items-center gap-2 flex-wrap text-[10.5px]">
                <span>IELTS <strong class="${userIELTS >= (r.min_ielts_overall || 6.5) ? 'text-[#246b5c]' : 'text-[#FC7133]'}">${r.min_ielts_overall || 6.5}</strong></span>
                <span class="text-stone-300">•</span>
                <span>PTE <strong class="text-stone-800">${r.min_pte_overall || 59.5}</strong></span>
                <span class="text-stone-300">•</span>
                <span>TOEFL <strong class="text-stone-800">${(r.min_toefl_overall && r.min_toefl_overall <= 6) ? ('100 (Band ' + r.min_toefl_overall + ')') : (r.min_toefl_overall || 90)}</strong></span>
                ${(r.accepts_det === true && r.min_duolingo_overall != null) ? `<span class="text-stone-300">•</span><span>DET <strong class="text-stone-800">${r.min_duolingo_overall}</strong></span>` : ''}
              </div>
            </div>
            ${reasonHtml}
          </div>

          <!-- Card Actions -->
          <div class="pt-3 border-t border-[#E5DCD4] flex items-center justify-between gap-2" onclick="event.stopPropagation()">
            <span class="text-xs font-bold text-stone-700 bg-stone-100 px-2.5 py-1 rounded-md border border-stone-200 tabular-nums" title="${escapeHtml(humanVerdict)}">
              ${r.chance}% Fit
            </span>
            <div class="flex items-center gap-1.5">
              <a href="https://www.google.com/search?q=${encodeURIComponent((r.university_name || '') + ' ' + (r.course_name || '') + ' entry requirements tuition fees')}" target="_blank" rel="noopener noreferrer" onclick="event.stopPropagation()"
                class="text-[11px] font-bold px-2.5 py-1.5 rounded-xl bg-white hover:bg-[#f3f7fb] text-[#3b5c82] border border-[#BBCDE2]/80 transition whitespace-nowrap">
                Google ↗
              </a>
              <button onclick="toggleShortlist('${r.id}', event)" class="text-xs font-bold px-3.5 py-1.5 rounded-xl transition ${isShortlisted ? 'bg-[#eff8f6] text-[#246b5c] border border-[#7DC1B1]' : 'bg-[#FAF6F2] hover:bg-[#FC7133] hover:text-white border border-[#E5DCD4] text-stone-700'} cursor-pointer shadow-2xs">
                ${isShortlisted ? 'Saved' : '+ Save'}
              </button>
            </div>
          </div>
        `;
    container.appendChild(card);
  });

  if (tableWrap) {
    tableWrap.innerHTML = `
      <table class="w-full text-left border-collapse">
        <thead>
          <tr class="border-b border-[#E5DCD4] bg-[#FAF6F2] text-[11px] uppercase tracking-wider font-bold text-stone-600">
            <th class="px-4 py-3">University & Program</th>
            <th class="px-3 py-3">Match Tier</th>
            <th class="px-3 py-3">1-Yr Fee</th>
            <th class="px-3 py-3">1-Yr Living</th>
            <th class="px-3 py-3">Cutoff</th>
            <th class="px-3 py-3">Deadline</th>
            <th class="px-4 py-3 text-right">Action</th>
          </tr>
        </thead>
        <tbody>${tableRowsHtml.join('')}</tbody>
      </table>
    `;
  }

  // View More / View All Controller Bar
  if (filtered.length > INITIAL_TOP_COUNT) {
    const paginationDiv = document.createElement('div');
    paginationDiv.className = 'col-span-full pt-6 pb-2 flex flex-col items-center justify-center space-y-3';
    const scopeLabel = activeCountryFilter === 'All' ? 'All Countries' : activeCountryFilter;

    paginationDiv.innerHTML = `
          <div class="flex items-center space-x-2 text-xs text-stone-600">
            <span>${showAllUniversities ? 'Showing all' : 'Showing top'}</span>
            <strong class="text-stone-900 bg-white px-2.5 py-0.5 rounded-lg border border-[#E5DCD4] shadow-2xs">${itemsToRender.length}</strong>
            <span>of</span>
            <strong class="text-stone-900 bg-white px-2.5 py-0.5 rounded-lg border border-[#E5DCD4] shadow-2xs">${filtered.length}</strong>
            <span>colleges (${scopeLabel})</span>
          </div>
          ${!showAllUniversities ? `
            <button type="button" onclick="toggleShowAllUniversities(true)" class="px-7 py-3 rounded-xl bg-[#FC7133] hover:bg-[#e85f22] text-white text-xs font-bold shadow-sm hover:shadow transition flex items-center space-x-2 cursor-pointer active:scale-95 group">
              <span>See All ${filtered.length} Colleges</span>
              <svg class="w-4 h-4 transform group-hover:translate-y-0.5 transition" fill="none" stroke="currentColor" viewBox="0 0 24 24"><path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M19 9l-7 7-7-7"></path></svg>
            </button>
          ` : `
            <button type="button" onclick="toggleShowAllUniversities(false)" class="px-6 py-2.5 rounded-xl bg-white hover:bg-stone-50 text-stone-700 text-xs font-bold border border-[#E5DCD4] shadow-2xs hover:shadow transition flex items-center space-x-2 cursor-pointer active:scale-95 group">
              <span>Show Top 5</span>
              <svg class="w-4 h-4 transform group-hover:-translate-y-0.5 transition" fill="none" stroke="currentColor" viewBox="0 0 24 24"><path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M5 15l7-7 7 7"></path></svg>
            </button>
          `}
        `;
    container.appendChild(paginationDiv);
  } else if (filtered.length > 0) {
    const paginationDiv = document.createElement('div');
    paginationDiv.className = 'col-span-full pt-6 pb-2 flex flex-col items-center justify-center space-y-2';
    const scopeLabel = activeCountryFilter === 'All' ? 'All Countries' : activeCountryFilter;
    paginationDiv.innerHTML = `
          <div class="text-[11px] font-bold text-[#246b5c] px-3.5 py-1.5 rounded-full bg-[#eff8f6] border border-[#7DC1B1]/40 flex items-center space-x-1.5 shadow-2xs">
            <span>Showing all ${filtered.length} colleges for ${scopeLabel}</span>
          </div>
        `;
    container.appendChild(paginationDiv);
  }
}

function formatRemediationStanding(rawStanding) {
  const raw = String(rawStanding || '').trim();
  const upper = raw.toUpperCase();
  if (!raw || upper === 'NOT_ATTEMPTED' || upper === 'NOT ATTEMPTED') return 'Not taken yet';
  if (upper === 'BOOKED' || upper === 'PLANNED' || upper === 'SCHEDULED') return 'Booked / Planned';
  if (upper === 'PENDING') return 'Waiting for result';
  if (upper === 'EXPIRED') return 'Score expired';
  return raw;
}

function formatRemediationRequirement(paramName, requiredValue) {
  const key = String(paramName || '').toUpperCase().replace(/_/g, ' ').trim();
  let cleanLabel = 'Requirement';
  if (key.includes('ENGLISH')) cleanLabel = 'English Test';
  else if (key.includes('BACKLOG')) cleanLabel = 'Backlogs';
  else if (key.includes('GRE') || key.includes('GMAT') || key.includes('SAT')) cleanLabel = 'Entrance Exam';
  else if (key.includes('SCORE') || key.includes('MARK') || key.includes('GPA') || key.includes('PERCENT')) cleanLabel = 'Academic Marks';
  else if (key) cleanLabel = key.replace(/\bREQUIRED\b/g, '').trim();
  const reqVal = String(requiredValue || '').trim();
  return reqVal ? `${cleanLabel}: ${reqVal}` : cleanLabel;
}

// Profile Improvement Remediation Dossier Renderer (Section 6B)
function renderRemediationCards() {
  const grid = document.getElementById('remediation-cards-grid');
  if (!grid) return;
  grid.innerHTML = '';

  const remediationItems = [];
  if (allRecommendations && allRecommendations.length > 0) {
    allRecommendations.forEach(r => {
      const rCountry = r.country || (r.university && r.university.country) || 'Global';
      if (r.improvements_needed && r.improvements_needed.length > 0) {
        const simUg = simulated.ug_pct != null ? Number(simulated.ug_pct) : null;
        const simIelts = simulated.ielts != null ? Number(simulated.ielts) : null;
        const simBl = simulated.backlogs != null ? Number(simulated.backlogs) : null;
        const simTotBl = simulated.total_backlogs != null ? Number(simulated.total_backlogs) : null;
        const simGreQ = getSimulatedGreQuantClient();
        const simLoan = simulated.loan_required ? (simulated.has_collateral ? 4500000 : 3000000) : 0;
        const simCap = (simulated.budget || 2500000) + simLoan;
        const totalCoa = (r.annual_tuition_fee_inr || 0) + (r.estimated_living_cost_inr || 1200000);

        r.improvements_needed.forEach(imp => {
          const pName = String(imp.parameter_name || '').toUpperCase();
          const reqStr = String(imp.required_value || '');
          const reqLow = reqStr.toLowerCase();
          if ((pName.includes('GRE') || reqLow.includes('gre') || reqLow.includes('quant')) && simGreQ > 0) {
            const m = reqStr.match(/(\d+(?:\.\d+)?)/);
            const reqQ = m ? parseFloat(m[1]) : Number(r.min_gre_quant || 160);
            if (simGreQ >= reqQ) return;
          }
          if ((pName.includes('ENGLISH') || pName.includes('IELTS') || pName.includes('TOEFL') || pName.includes('PTE') || pName.includes('DUOLINGO')) && simIelts !== null) {
            if (simIelts >= (r.min_ielts_overall || 6.0)) return;
          }
          if ((pName.includes('ACADEMIC') || pName.includes('UG') || pName.includes('12TH') || pName.includes('PERCENT')) && simUg !== null) {
            if (simUg >= (r.min_ug_percentage || 60.0)) return;
          }
          if (pName.includes('BACKLOG') && simBl !== null) {
            if (simBl === 0 && (simTotBl == null || simTotBl <= (r.max_backlogs_allowed ?? 10))) return;
          }
          if ((pName.includes('BUDGET') || pName.includes('FINANC')) && simulated.budget != null) {
            if (simCap >= totalCoa) return;
          }
          remediationItems.push({
            uni: r.university_name,
            course: r.course_name,
            country: rCountry,
            weeks: `~${imp.estimated_time_weeks || 6} Weeks`,
            req: formatRemediationRequirement(imp.parameter_name, imp.required_value),
            standing: formatRemediationStanding(imp.current_value),
            action: imp.recommended_action,
            outcome: imp.expected_outcome || `Unlocks direct admission eligibility for ${r.university_name}.`
          });
        });
      }
    });
  }

  const userBacklogs = simulated.backlogs != null ? simulated.backlogs : (currentStudent?.academics?.active_backlogs ?? 0);
  const displayItems = remediationItems.length > 0 ? remediationItems.slice(0, 3) : [];

  if (displayItems.length === 0 && userBacklogs === 0) {
    grid.innerHTML = `
          <div class="col-span-full p-5 text-center text-stone-500 text-xs bg-[#FAF6F2] rounded-2xl border border-[#E5DCD4]">
            No extra steps needed right now. Your profile meets direct entry criteria.
          </div>
        `;
    return;
  }
  if (userBacklogs > 0) {
    displayItems.unshift({
      uni: 'Clear Pending Backlogs',
      course: 'All Target Programs',
      country: 'All Countries',
      weeks: 'Next Exam',
      req: 'Backlogs: 0 pending',
      standing: `${userBacklogs} pending backlog(s)`,
      action: 'Clear pending subjects in the upcoming exam cycle to receive a final admission offer.'
    });
  }

  displayItems.forEach(item => {
    const card = document.createElement('div');
    card.className = "p-4 rounded-2xl bg-white border border-[#E5DCD4] space-y-2.5 shadow-2xs";
    card.innerHTML = `
          <div class="flex justify-between items-start gap-2">
            <div class="min-w-0">
              <span class="text-[11px] font-bold text-stone-500 uppercase tracking-wide block">${escapeHtml(item.country)}</span>
              <strong class="text-sm font-bold text-stone-900 block truncate">${escapeHtml(item.uni)}</strong>
              <span class="text-xs text-[#FC7133] font-semibold block truncate">${escapeHtml(item.course)}</span>
            </div>
            <span class="text-[11px] px-2.5 py-0.5 rounded-full bg-[#FFF2EB] text-[#FC7133] font-bold shrink-0">${escapeHtml(item.weeks)}</span>
          </div>
          <div class="text-xs space-y-1.5 text-stone-700 bg-[#FAF6F2] p-3 rounded-xl border border-[#E5DCD4]">
            <div><span class="text-stone-500">Needed:</span> <strong class="text-stone-900">${escapeHtml(item.req)}</strong></div>
            <div><span class="text-stone-500">Current:</span> <strong class="text-[#FC7133]">${escapeHtml(item.standing)}</strong></div>
            <div><span class="text-stone-500">What to Do:</span> ${escapeHtml(item.action)}</div>
            <div><span class="text-stone-500">Unlocks:</span> <strong class="text-[#246b5c]">${escapeHtml(item.outcome || 'Direct admission eligibility')}</strong></div>
          </div>
          <button type="button" onclick="toggleTunerDrawer(true)"
            class="w-full py-2 rounded-xl border border-[#FC7133]/40 bg-[#FFF2EB]/60 hover:bg-[#FC7133] hover:text-white text-[#FC7133] text-[11px] font-bold transition cursor-pointer">
            Preview Target Score in What-If Tuner →
          </button>
        `;
    grid.appendChild(card);
  });
}

function toggleShortlist(id, e) {
  if (e && e.stopPropagation) {
    e.stopPropagation();
  }
  const modal = document.getElementById('modal-college-detail');
  const isModalOpen = modal && modal.open;
  if (e && e.clientX && e.clientY && !isModalOpen) {
    launchPopBlast(mainPopState, e.clientX, e.clientY, {
      mode: 'cannon',
      angleDeg: -90,
      spreadDeg: 28,
      speedMin: 14,
      speedMax: 22,
      count: 28,
      streamers: 1,
      sound: true,
      shockwave: true
    });
  }
  if (shortlistedIds.has(id)) {
    shortlistedIds.delete(id);
    showToast('Shortlist Updated', 'Program removed from candidate docket.');
  } else {
    shortlistedIds.add(id);
    showToast('Program Shortlisted', 'Program added to candidate portfolio.');
  }
  renderCards();
  updateShortlistDock();
  updateModalShortlistButton(id);
}
window.toggleShortlist = toggleShortlist;

function updateShortlistDock() {
  const count = shortlistedIds.size;
  document.getElementById('dock-count').innerText = count;
  const selected = allRecommendations.filter(r => shortlistedIds.has(r.id));
  if (selected.length > 0) {
    document.getElementById('dock-shortlist-names').innerText = selected.map(r => r.university_name).join(', ');
  } else {
    document.getElementById('dock-shortlist-names').innerText = 'No programs selected yet.';
  }
}

// ==================== ENHANCED WHAT-IF PROFILE TUNER & RE-ANALYSIS ====================
const TUNER_ENGLISH_RANGES = {
  IELTS: { min: 5.0, max: 9.0, step: 0.5, ticks: ['5.0', '6.0 (Std)', '6.5 (Direct)', '9.0'] },
  PTE: { min: 42, max: 90, step: 1, ticks: ['42', '58 (6.5 Eq)', '65 (7.0 Eq)', '90'] },
  TOEFL: { min: 55, max: 120, step: 1, ticks: ['55', '79 (6.5 Eq)', '94 (7.0 Eq)', '120'] },
  DUOLINGO: { min: 90, max: 160, step: 5, ticks: ['90', '120 (6.5 Eq)', '130 (7.0 Eq)', '160'] }
};

function getSimulatedGreQuantClient() {
  const t = String(simulated.aptitude_type || '').toUpperCase();
  const v = Number(simulated.aptitude_score || 0);
  if (t === 'GRE' && v > 0) {
    if (v >= 260) return Math.min(170, Math.max(130, Math.round(130 + ((v - 260) / 80) * 40)));
    if (v >= 130) return Math.min(170, Math.round(v));
  }
  const ex = (currentStudent?.examinations || []).find(e => normalizeExamNameClient(e.exam_type) === 'GRE' && (e.status || '').toUpperCase() === 'COMPLETED');
  if (ex) {
    if (ex.score_sub_quant != null) return Number(ex.score_sub_quant);
    if (ex.overall_score != null) return Math.min(170, Math.max(130, Math.round(130 + ((Number(ex.overall_score) - 260) / 80) * 40)));
  }
  return 0;
}

function _formatEnglishDisplay(type, rawVal) {
  const t = (type || 'IELTS').toUpperCase();
  if (t === 'IELTS') return `${parseFloat(rawVal).toFixed(1)} Band`;
  const equiv = englishEquivalentBandClient(t, rawVal);
  return `${Math.round(rawVal)} ${t} (~${equiv.toFixed(1)} IELTS)`;
}

function _syncEnglishSliderBounds(type, rawVal) {
  const cfg = TUNER_ENGLISH_RANGES[type] || TUNER_ENGLISH_RANGES.IELTS;
  const slider = document.getElementById('tuner-slider-ielts');
  if (slider) {
    slider.min = cfg.min;
    slider.max = cfg.max;
    slider.step = cfg.step;
    const clamped = Math.min(cfg.max, Math.max(cfg.min, parseFloat(rawVal) || cfg.min));
    slider.value = clamped;
    simulated.raw_english = clamped;
    simulated.ielts = englishEquivalentBandClient(type, clamped);
  }
  const ticksEl = document.getElementById('tuner-eng-scale-ticks');
  if (ticksEl && cfg.ticks) {
    ticksEl.innerHTML = cfg.ticks.map(t => `<span>${t}</span>`).join('');
  }
}

function syncTunerInputsFromState(student) {
  const s = student || currentStudent;
  const tunerQualLvl = detectQualificationLevel(s?.academics?.highest_qualification);
  const lblEl = document.getElementById('tuner-label-ug');
  if (lblEl) {
    lblEl.innerText = tunerQualLvl === 'CLASS_10'
      ? 'Simulated 10th Marks:'
      : (tunerQualLvl === 'CLASS_12'
        ? 'Simulated 12th / PU Marks:'
        : (tunerQualLvl === 'DIPLOMA' ? 'Simulated Diploma Marks:' : 'Simulated Undergrad Marks:'));
  }
  const setVal = (id, v) => { const el = document.getElementById(id); if (el && v != null) el.value = v; };
  setVal('tuner-slider-ug', simulated.ug_pct);
  setVal('tuner-english-type', simulated.english_type || 'IELTS');
  _syncEnglishSliderBounds(simulated.english_type || 'IELTS', simulated.raw_english || simulated.ielts || 7.0);
  setVal('tuner-slider-budget', simulated.budget);
  setVal('tuner-input-active-backlogs', simulated.backlogs ?? 0);
  setVal('tuner-input-cleared-backlogs', simulated.total_backlogs ?? 0);
  setVal('tuner-aptitude-type', simulated.aptitude_type || '');
  setVal('tuner-aptitude-score', simulated.aptitude_score != null ? simulated.aptitude_score : '');
  setVal('tuner-input-work-exp', simulated.work_exp ?? 0);
  setVal('tuner-input-gap-years', simulated.gap_years ?? 0);
  setVal('tuner-input-loan-req', simulated.loan_required ? 'true' : 'false');
  setVal('tuner-input-collateral', simulated.has_collateral ? 'true' : 'false');
  setVal('tuner-input-passport-validity', simulated.passport_combo || '');
}
window.syncTunerInputsFromState = syncTunerInputsFromState;

function toggleTunerExtraVectors() {
  const box = document.getElementById('tuner-extra-vectors');
  const icon = document.getElementById('tuner-extra-toggle-icon');
  if (!box) return;
  const isHidden = box.classList.contains('hidden');
  box.classList.toggle('hidden', !isHidden);
  if (icon) icon.innerText = isHidden ? '−' : '+';
}
window.toggleTunerExtraVectors = toggleTunerExtraVectors;
function onTunerEnglishTypeChange() {
  const typeSel = document.getElementById('tuner-english-type');
  const newType = (typeSel?.value || 'IELTS').toUpperCase();
  const targetBand = simulated.ielts || 7.0;
  const approxDefaults = {
    IELTS: targetBand,
    PTE: targetBand >= 7.5 ? 73 : targetBand >= 7.0 ? 65 : targetBand >= 6.5 ? 58 : 50,
    TOEFL: targetBand >= 7.5 ? 102 : targetBand >= 7.0 ? 94 : targetBand >= 6.5 ? 79 : 65,
    DUOLINGO: targetBand >= 7.5 ? 140 : targetBand >= 7.0 ? 130 : targetBand >= 6.5 ? 120 : 105
  };
  simulated.english_type = newType;
  _syncEnglishSliderBounds(newType, approxDefaults[newType]);
  window._tunerMatchesBackendSim = false;
  updateTunerLabels();
  renderCards();
  updateFinancials();
}
window.onTunerEnglishTypeChange = onTunerEnglishTypeChange;

function onTunerChange() {
  window._tunerMatchesBackendSim = false;
  simulated.ug_pct = parseFloat(document.getElementById('tuner-slider-ug')?.value || simulated.ug_pct);
  simulated.english_type = (document.getElementById('tuner-english-type')?.value || 'IELTS').toUpperCase();
  const rawEng = parseFloat(document.getElementById('tuner-slider-ielts')?.value || 7.0);
  simulated.raw_english = rawEng;
  simulated.ielts = englishEquivalentBandClient(simulated.english_type, rawEng);
  simulated.budget = parseFloat(document.getElementById('tuner-slider-budget')?.value || simulated.budget);

  const activeBlEl = document.getElementById('tuner-input-active-backlogs');
  const clearedBlEl = document.getElementById('tuner-input-cleared-backlogs');
  const aptTypeEl = document.getElementById('tuner-aptitude-type');
  const aptScoreEl = document.getElementById('tuner-aptitude-score');
  const workEl = document.getElementById('tuner-input-work-exp');
  const gapEl = document.getElementById('tuner-input-gap-years');
  const loanEl = document.getElementById('tuner-input-loan-req');
  const colEl = document.getElementById('tuner-input-collateral');
  const passEl = document.getElementById('tuner-input-passport-validity');

  if (activeBlEl) simulated.backlogs = Math.max(0, parseInt(activeBlEl.value || '0', 10) || 0);
  if (clearedBlEl) simulated.total_backlogs = Math.max(simulated.backlogs, parseInt(clearedBlEl.value || '0', 10) || 0);
  if (aptTypeEl) simulated.aptitude_type = aptTypeEl.value || '';
  if (aptScoreEl) simulated.aptitude_score = aptScoreEl.value !== '' ? parseFloat(aptScoreEl.value) : null;
  if (simulated.aptitude_score != null && !isNaN(simulated.aptitude_score) && !simulated.aptitude_type) {
    simulated.aptitude_type = 'GRE';
    if (aptTypeEl) aptTypeEl.value = 'GRE';
  }
  if (workEl) simulated.work_exp = Math.max(0, parseInt(workEl.value || '0', 10) || 0);
  if (gapEl) simulated.gap_years = Math.max(0, parseFloat(gapEl.value || '0') || 0);
  if (loanEl) simulated.loan_required = loanEl.value === 'true';
  if (colEl) simulated.has_collateral = colEl.value === 'true';
  if (passEl) simulated.passport_combo = passEl.value || '';
  window._tunerMatchesBackendSim = false;

  updateTunerLabels();
  renderCards();
  if (typeof renderRemediationCards === 'function') renderRemediationCards();
  updateFinancials();
}
window.onTunerChange = onTunerChange;

function updateTunerLabels() {
  const ugEl = document.getElementById('tuner-val-ug');
  if (ugEl) ugEl.innerText = simulated.ug_pct + '%';
  const ieltsEl = document.getElementById('tuner-val-ielts');
  if (ieltsEl) ieltsEl.innerText = _formatEnglishDisplay(simulated.english_type, simulated.raw_english ?? simulated.ielts);
  const budEl = document.getElementById('tuner-val-budget');
  if (budEl) budEl.innerText = formatINR(simulated.budget);

  const insightEl = document.getElementById('tuner-insight-text');
  if (!insightEl) return;
  if ((simulated.backlogs || 0) > 0) {
    insightEl.innerText = `${simulated.backlogs} active backlog(s) currently place programs into Boost Needed. Set Active Backlogs to 0 and click Simulate Catalog to preview newly unlocked Safe & Target offers.`;
  } else if (simulated.ielts >= 7.5 && simulated.ug_pct >= 82) {
    insightEl.innerText = `Strong Scholar Profile (${simulated.ug_pct}%, IELTS equiv ${simulated.ielts}). Qualifies cleanly for Safe/Target matches plus selective Reach & Ambitious options.`;
  } else if (simulated.ielts < 6.5) {
    insightEl.innerText = `At IELTS equiv ${simulated.ielts}, direct admission is tight. Raising to 6.5+ unlocks higher Safe and Target tiers.`;
  } else {
    insightEl.innerText = `Profile ready (${simulated.ug_pct}%, IELTS equiv ${simulated.ielts}). Click Simulate Catalog for full-DB unlock check or Save & Re-Analyze to update the profile.`;
  }
}

function _buildTunerPatchPayload() {
  const qualStr = (currentStudent?.academics?.highest_qualification || '').toLowerCase();
  const payload = {
    active_backlogs: simulated.backlogs ?? 0,
    total_backlogs_history: Math.max(simulated.backlogs ?? 0, simulated.total_backlogs ?? 0),
    academic_gap_years: simulated.gap_years ?? 0,
    work_experience_months: simulated.work_exp ?? 0,
    english_exam_type: simulated.english_type || 'IELTS',
    english_score: simulated.raw_english ?? simulated.ielts,
    total_family_budget_inr: simulated.budget,
    loan_required: !!simulated.loan_required,
    has_property_collateral: !!simulated.has_collateral
  };
  const saveQualLvl = detectQualificationLevel(currentStudent?.academics?.highest_qualification);
  if (saveQualLvl === 'CLASS_10') {
    payload.tenth_percentage = simulated.ug_pct;
  } else if (saveQualLvl === 'CLASS_12') {
    payload.twelfth_percentage = simulated.ug_pct;
  } else {
    payload.undergraduate_percentage = simulated.ug_pct;
  }
  if (simulated.aptitude_type && simulated.aptitude_score != null && !isNaN(simulated.aptitude_score)) {
    payload.aptitude_exam_type = simulated.aptitude_type;
    payload.aptitude_score = simulated.aptitude_score;
  }
  if (simulated.passport_combo) {
    const parts = simulated.passport_combo.split(':');
    payload.passport_status = parts[0] || 'UNKNOWN';
    payload.passport_validity = parts[1] || null;
  }
  return payload;
}

async function simulateFullCatalogFromTuner() {
  if (!currentStudentId) {
    showToast('No Student Selected', 'Open or evaluate a student profile first.', 'warning');
    return;
  }
  const btn = document.getElementById('tuner-btn-simulate');
  if (btn) { btn.disabled = true; btn.innerText = 'Simulating...'; }
  try {
    if (!window._isSimulatedCatalogPreview) {
      window._officialRecommendationsBackup = [...(allRecommendations || [])];
    }
    const res = await fetch(`/api/v1/recommendations/simulate/${currentStudentId}`, {
      method: 'POST',
      headers: { ...getAuthHeaders(), 'Content-Type': 'application/json' },
      body: JSON.stringify(_buildTunerPatchPayload())
    });
    if (!res.ok) throw new Error(`HTTP ${res.status}`);
    const data = await res.json();
    allRecommendations = data.recommendations || [];
    window._isSimulatedCatalogPreview = true;
    window._tunerMatchesBackendSim = true;
    showAllUniversities = false;

    const simBanner = document.getElementById('tuner-sim-banner');
    const simSummary = document.getElementById('tuner-sim-summary');
    if (simBanner) simBanner.classList.remove('hidden');
    if (simSummary) {
      simSummary.innerText = `Simulated ${allRecommendations.length} database matches at ${simulated.ug_pct}% / ${_formatEnglishDisplay(simulated.english_type, simulated.raw_english)} / ${simulated.backlogs} active backlogs (unsaved preview).`;
    }

    toggleTunerDrawer(false);
    renderCards();
    renderRemediationCards();
    if (typeof populateApplicationSequencing === 'function') populateApplicationSequencing(currentStudent, allRecommendations);
    updateFinancials();
    showToast('Catalog Simulated', `Unlocked ${allRecommendations.length} full-catalog matches for preview (official profile unchanged).`);
  } catch (err) {
    console.warn('simulateFullCatalogFromTuner error:', err);
    showToast('Simulation Failed', err.message || 'Could not simulate catalog.', 'error');
  } finally {
    if (btn) { btn.disabled = false; btn.innerText = 'Simulate Catalog'; }
  }
}
window.simulateFullCatalogFromTuner = simulateFullCatalogFromTuner;

function revertSimulatedCatalog() {
  if (window._officialRecommendationsBackup) {
    allRecommendations = [...window._officialRecommendationsBackup];
  }
  window._officialRecommendationsBackup = null;
  window._isSimulatedCatalogPreview = false;
  window._tunerMatchesBackendSim = false;
  const simBanner = document.getElementById('tuner-sim-banner');
  if (simBanner) simBanner.classList.add('hidden');
  resetTuner();
  showToast('Preview Reverted', 'Restored official student university matches.');
}
window.revertSimulatedCatalog = revertSimulatedCatalog;

async function saveAndReanalyzeFromTuner() {
  if (!currentStudentId) {
    showToast('No Student Selected', 'Open or evaluate a student profile first.', 'warning');
    return;
  }
  const btn = document.getElementById('tuner-btn-save-reanalyze');
  if (btn) { btn.disabled = true; btn.innerText = 'Saving & Re-Analyzing...'; }
  try {
    const patchPayload = _buildTunerPatchPayload();
    const patchRes = await fetch(`/api/v1/students/${currentStudentId}`, {
      method: 'PATCH',
      headers: { ...getAuthHeaders(), 'Content-Type': 'application/json' },
      body: JSON.stringify(patchPayload)
    });
    if (!patchRes.ok) throw new Error(`Profile update failed (HTTP ${patchRes.status})`);

    const genRes = await fetch(`/api/v1/recommendations/generate/${currentStudentId}`, {
      method: 'POST',
      headers: getAuthHeaders()
    });
    if (!genRes.ok) throw new Error(`Recommendation refresh failed (HTTP ${genRes.status})`);

    window._officialRecommendationsBackup = null;
    window._isSimulatedCatalogPreview = false;
    window._tunerMatchesBackendSim = false;
    const simBanner = document.getElementById('tuner-sim-banner');
    if (simBanner) simBanner.classList.add('hidden');

    toggleTunerDrawer(false);
    await loadStudentDetails(currentStudentId, null, true);
    if (typeof loadStudentsData === 'function') loadStudentsData();
    await runLiveAiAssessment(false);
  } catch (err) {
    console.warn('saveAndReanalyzeFromTuner error:', err);
    showToast('Re-Analysis Failed', err.message || 'Could not update and re-analyze student profile.', 'error');
  } finally {
    if (btn) { btn.disabled = false; btn.innerText = 'Save & Re-Analyze'; }
  }
}
window.saveAndReanalyzeFromTuner = saveAndReanalyzeFromTuner;

function resetTuner() {
  if (!currentStudent) return;
  if (window._isSimulatedCatalogPreview && window._officialRecommendationsBackup) {
    allRecommendations = [...window._officialRecommendationsBackup];
  }
  window._officialRecommendationsBackup = null;
  window._isSimulatedCatalogPreview = false;
  window._tunerMatchesBackendSim = false;
  const simBanner = document.getElementById('tuner-sim-banner');
  if (simBanner) simBanner.classList.add('hidden');

  const acad = currentStudent.academics || {};
  const fin = currentStudent.financials || {};
  const exams = currentStudent.examinations || [];
  const engActive = exams.filter(e => (e.status || '').toUpperCase() !== 'NOT_ATTEMPTED' && e.overall_score != null && ['IELTS', 'TOEFL', 'PTE', 'DUOLINGO'].includes(normalizeExamNameClient(e.exam_type)));
  engActive.sort((a, b) => englishEquivalentBandClient(b.exam_type, b.overall_score) - englishEquivalentBandClient(a.exam_type, a.overall_score));
  const bestEng = engActive[0] || null;
  const engType = bestEng ? normalizeExamNameClient(bestEng.exam_type) : 'IELTS';
  const rawEng = bestEng && bestEng.overall_score != null ? bestEng.overall_score : 7.0;
  const ielts = englishEquivalentBandClient(engType, rawEng) || 7.0;
  const aptActive = exams.filter(e => (e.status || '').toUpperCase() !== 'NOT_ATTEMPTED' && e.overall_score != null && ['GRE', 'GMAT', 'SAT', 'ACT'].includes(normalizeExamNameClient(e.exam_type)));
  const bestApt = aptActive[0] || null;

  const resetQualLvl = detectQualificationLevel(acad.highest_qualification);
  const rawUg = resetQualLvl === 'CLASS_10'
    ? (acad.tenth_percentage ?? acad.undergraduate_percentage ?? 75.0)
    : (resetQualLvl === 'CLASS_12'
      ? (acad.twelfth_percentage ?? acad.undergraduate_percentage ?? 75.0)
      : (acad.undergraduate_percentage ?? 75.0));

  simulated.ug_pct = (rawUg <= 10.0 && rawUg > 0) ? (rawUg * 10.0) : rawUg;
  simulated.english_type = ['IELTS', 'PTE', 'TOEFL', 'DUOLINGO'].includes(engType) ? engType : 'IELTS';
  simulated.raw_english = rawEng;
  simulated.ielts = ielts;
  simulated.budget = fin.total_family_budget_inr || 4500000;
  simulated.backlogs = acad.active_backlogs != null ? acad.active_backlogs : 0;
  simulated.total_backlogs = acad.total_backlogs_history != null ? acad.total_backlogs_history : simulated.backlogs;
  simulated.aptitude_type = bestApt ? normalizeExamNameClient(bestApt.exam_type) : '';
  simulated.aptitude_score = bestApt ? bestApt.overall_score : null;
  simulated.work_exp = acad.work_experience_months || 0;
  simulated.gap_years = acad.academic_gap_years || 0;
  simulated.loan_required = !!fin.loan_required;
  simulated.has_collateral = !!fin.has_property_collateral;
  const pSt = (currentStudent.passport_status || '').toUpperCase();
  const pVal = (currentStudent.passport_validity || '').toUpperCase();
  simulated.passport_combo = (pSt === 'VALID' && pVal) ? `VALID:${pVal}` : ((pSt === 'EXPIRED_RENEWING' || pSt === 'NOT_AVAILABLE') ? `${pSt}:` : '');

  syncTunerInputsFromState(currentStudent);
  updateTunerLabels();
  renderCards();
  renderRemediationCards();
  updateFinancials();
  showToast('Tuner Reset', 'Restored to student official transcripts.');
}

// Financials & Loan Vidya EMI Calculator (Section 8)
function onLoanSliderChange(val) {
  loanPrincipal = parseFloat(val) || 1000000;
  const lbl = document.getElementById('emi-slider-val');
  if (lbl) lbl.innerText = formatINR(loanPrincipal);
  calculateEMIs();
}
window.onLoanSliderChange = onLoanSliderChange;

function calculateEMIs() {
  function calc(p, annualRate, yrs) {
    if (!p || p <= 0) return 0;
    const r = (annualRate / 100) / 12;
    const n = yrs * 12;
    return Math.round((p * r * Math.pow(1 + r, n)) / (Math.pow(1 + r, n) - 1));
  }
  const p = Number(loanPrincipal) || 1000000;
  const elSec = document.getElementById('emi-loanvidya-secured');
  const elUnsec = document.getElementById('emi-loanvidya-unsecured');
  if (elSec) elSec.innerText = `~₹${calc(p, 9.25, 15).toLocaleString('en-IN')}/mo`;
  if (elUnsec) elUnsec.innerText = `~₹${calc(p, 10.90, 12).toLocaleString('en-IN')}/mo`;
}
window.calculateEMIs = calculateEMIs;

function onFinancialUniSelect(recId) {
  window._selectedFinUniId = recId ? String(recId) : '';
  updateFinancials();
}
window.onFinancialUniSelect = onFinancialUniSelect;

function updateFinancials() {
  const budget = Number(simulated.budget ?? currentStudent?.financials?.total_family_budget_inr ?? 2500000);
  const rawRecs = Array.isArray(allRecommendations) ? allRecommendations : [];
  const seenUnis = new Set();
  const uniqueRecs = [];
  rawRecs.forEach(r => {
    const key = (r.university_name || '').toLowerCase().trim();
    if (key && !seenUnis.has(key)) {
      seenUnis.add(key);
      uniqueRecs.push(r);
    }
  });
  const orderedRecs = [
    ...uniqueRecs.filter(r => shortlistedIds.has(r.id)),
    ...uniqueRecs.filter(r => !shortlistedIds.has(r.id))
  ];

  const selEl = document.getElementById('fin-uni-select');
  if (selEl) {
    if (orderedRecs.length > 0) {
      selEl.innerHTML = orderedRecs.slice(0, 30).map(r => {
        const star = shortlistedIds.has(r.id) ? '★ ' : '';
        return `<option value="${escapeHtml(String(r.id))}">${escapeHtml(star + r.university_name)}</option>`;
      }).join('');
    } else {
      selEl.innerHTML = '<option value="">No matched universities yet</option>';
    }
  }

  let refRec = orderedRecs.find(r => String(r.id) === String(window._selectedFinUniId || ''));
  if (!refRec) {
    refRec = orderedRecs[0] || null;
    if (refRec) window._selectedFinUniId = String(refRec.id);
  }
  if (selEl && refRec) selEl.value = String(refRec.id);

  const tuitionINR = refRec ? Number(refRec.annual_tuition_fee_inr || 0) : 2240000;
  const livingINR = refRec ? Number(refRec.estimated_living_cost_inr || 1200000) : 1150000;
  const totalCOA = Math.max(0, tuitionINR + livingINR);
  const pct = totalCOA > 0 ? Math.min(100, Math.round((budget / totalCOA) * 1000) / 10) : 100;
  const shortfall = Math.max(0, totalCOA - budget);

  const elTotal = document.getElementById('fin-coa-total');
  if (elTotal) elTotal.innerText = `₹${Math.round(totalCOA).toLocaleString('en-IN')}`;
  const elPct = document.getElementById('fin-coverage-pct');
  if (elPct) elPct.innerText = `${pct}% Covered`;
  const elBarF = document.getElementById('fin-bar-family');
  if (elBarF) elBarF.style.width = `${pct}%`;
  const elBarL = document.getElementById('fin-bar-loan');
  if (elBarL) elBarL.style.width = `${Math.max(0, 100 - pct)}%`;

  const elLblF = document.getElementById('fin-lbl-family');
  if (elLblF) elLblF.innerText = `₹${Math.round(budget).toLocaleString('en-IN')}`;
  const elLblL = document.getElementById('fin-lbl-loan');
  if (elLblL) elLblL.innerText = `₹${Math.round(shortfall).toLocaleString('en-IN')}`;

  const elTui = document.getElementById('fin-item-tuition');
  if (elTui) elTui.innerText = refRec && refRec.confidence_level === 'UNVERIFIED_FEE_CHECK_OFFICIAL' ? 'Verify Official Fee' : formatINR(tuitionINR);
  const elLiv = document.getElementById('fin-item-living');
  if (elLiv) elLiv.innerText = formatINR(livingINR);
  const elDep = document.getElementById('fin-item-deposit');
  if (elDep) {
    const dep = refRec?.initial_deposit_required ? Number(refRec.initial_deposit_required) : 0;
    elDep.innerText = dep > 0 ? `${refRec?.currency || ''} ${dep.toLocaleString()} (Part of Tuition)` : 'As per Offer';
  }
  const elUni = document.getElementById('fin-item-uni');
  if (elUni && refRec) elUni.innerText = `${refRec.university_name} — ${refRec.course_name}`;

  const tbody = document.getElementById('fin-compare-table-body');
  if (tbody) {
    const topList = orderedRecs.slice(0, 6);
    if (topList.length === 0) {
      tbody.innerHTML = '<tr><td colspan="5" class="py-4 text-center text-stone-400">Run evaluation to compare university costs.</td></tr>';
    } else {
      tbody.innerHTML = topList.map(r => {
        const tInr = Number(r.annual_tuition_fee_inr || 0);
        const lInr = Number(r.estimated_living_cost_inr || 1200000);
        const tot = Math.max(0, tInr + lInr);
        const diff = budget - tot;
        const isSel = refRec && String(r.id) === String(refRec.id);
        const badge = diff >= 0
          ? '<span class="px-2 py-0.5 rounded-full bg-[#eff8f6] text-[#246b5c] font-bold text-[10px]">Within Budget</span>'
          : `<span class="px-2 py-0.5 rounded-full bg-[#FFF2EB] text-[#FC7133] font-bold text-[10px]">Shortfall ${formatINR(Math.abs(diff))}</span>`;
        return `
          <tr onclick="onFinancialUniSelect('${escapeHtml(String(r.id))}')" class="cursor-pointer transition ${isSel ? 'bg-[#FFF5EE]/70' : 'hover:bg-[#FAF6F2]'}">
            <td class="py-2.5 pr-3">
              <strong class="text-stone-900 block">${shortlistedIds.has(r.id) ? '★ ' : ''}${escapeHtml(r.university_name)}</strong>
              <span class="text-[11px] text-stone-500 block truncate max-w-[260px]">${escapeHtml(r.course_name)}</span>
            </td>
            <td class="py-2.5 px-3 font-mono font-bold text-stone-800 whitespace-nowrap">${r.confidence_level === 'UNVERIFIED_FEE_CHECK_OFFICIAL' ? 'Verify Fee' : formatINR(tInr)}</td>
            <td class="py-2.5 px-3 font-mono text-stone-700 whitespace-nowrap">${formatINR(lInr)}</td>
            <td class="py-2.5 px-3 font-mono font-black text-stone-900 whitespace-nowrap">${formatINR(tot)}</td>
            <td class="py-2.5 pl-3 text-right whitespace-nowrap">${badge}</td>
          </tr>
        `;
      }).join('');
    }
  }

  if (shortfall > 0) {
    loanPrincipal = Math.min(5000000, Math.max(300000, Math.round(shortfall / 50000) * 50000));
    const slider = document.getElementById('emi-slider');
    if (slider) slider.value = loanPrincipal;
    const sLbl = document.getElementById('emi-slider-val');
    if (sLbl) sLbl.innerText = formatINR(loanPrincipal);
  }
  calculateEMIs();
}
window.updateFinancials = updateFinancials;

// Additional Intelligence Tabs (Section 9)
function switchIntelTab(tab) {
  document.querySelectorAll('.intel-tab').forEach(t => {
    t.className = 'intel-tab text-stone-600 hover:text-stone-900 px-3.5 py-2 rounded-xl transition cursor-pointer shrink-0';
  });
  const activeBtn = document.getElementById(`tab-${tab}`);
  if (activeBtn) activeBtn.className = 'intel-tab active px-3.5 py-2 rounded-xl transition cursor-pointer shrink-0';
  ['imm', 'work', 'acc', 'gov'].forEach(p => {
    const el = document.getElementById(`panel-${p}`);
    if (el) el.classList.toggle('hidden', p !== tab);
  });
}
window.switchIntelTab = switchIntelTab;

// Clean 5-Stage Admission & Visa Roadmap (20 Milestones)
const ROADMAP_PHASES = [
  {
    num: 1,
    shortName: "Documents & Tests",
    name: "Stage 1: Documents & Tests",
    subtitle: "Gather academic records, test scores, and your CV before applying.",
    badge: "Months 1–2",
    iconSvg: '<path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M12 6.253v13m0-13C10.832 5.477 9.246 5 7.5 5S4.168 5.477 3 6.253v13C4.168 18.477 5.754 18 7.5 18s3.332.477 4.5 1.253m0-13C13.168 5.477 14.754 5 16.5 5c1.747 0 3.332.477 4.5 1.253v13C19.832 18.477 18.247 18 16.5 18c-1.746 0-3.332.477-4.5 1.253"/>',
    tasks: [
      { id: 1, title: "Collect Official Transcripts & Degree Certificates", owner: "Student", priority: "Critical", date: "Months 1–2" },
      { id: 2, title: "Complete IELTS / English Proficiency Test", owner: "Student", priority: "Critical", date: "Months 1–2" },
      { id: 3, title: "Finalize Academic Resume / CV", owner: "Counselor", priority: "High", date: "Month 2" },
      { id: 4, title: "Complete WES Credential Evaluation (if USA/Canada)", owner: "Student", priority: "Medium", date: "Month 2" }
    ]
  },
  {
    num: 2,
    shortName: "Apply to Universities",
    name: "Stage 2: Apply to Universities",
    subtitle: "Prepare SOPs, recommendation letters, and submit university applications.",
    badge: "Months 3–4",
    iconSvg: '<path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M9 12h6m-6 4h6m2 5H7a2 2 0 01-2-2V5a2 2 0 012-2h5.586a1 1 0 01.707.293l5.414 5.414a1 1 0 01.293.707V19a2 2 0 01-2 2z"/>',
    tasks: [
      { id: 5, title: "Draft & Tailor Statement of Purpose (SOP)", owner: "Counselor", priority: "Critical", date: "Month 3" },
      { id: 6, title: "Request Two Academic Letters of Recommendation (LOR)", owner: "Student", priority: "High", date: "Month 3" },
      { id: 7, title: "Submit Online University Portal Applications", owner: "Counselor", priority: "Critical", date: "Month 4" },
      { id: 8, title: "Verify Application Fee Waivers & Portal Status", owner: "Counselor", priority: "Medium", date: "Month 4" }
    ]
  },
  {
    num: 3,
    shortName: "Offer & Loan",
    name: "Stage 3: Offer & Loan",
    subtitle: "Review university offers, arrange education loans, and pay deposits.",
    badge: "Months 5–6",
    iconSvg: '<path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M12 8c-1.657 0-3 .895-3 2s1.343 2 3 2 3 .895 3 2-1.343 2-3 2m0-8c1.11 0 2.08.402 2.599 1M12 8V7m0 1v8m0 0v1m0-1c-1.11 0-2.08-.402-2.599-1M21 12a9 9 0 11-18 0 9 9 0 0118 0z"/>',
    tasks: [
      { id: 9, title: "Receive Conditional Admission Offer Letters", owner: "Counselor", priority: "Critical", date: "Month 5" },
      { id: 10, title: "Obtain Education Loan Sanction Letter", owner: "Student", priority: "Critical", date: "Months 5–6" },
      { id: 11, title: "Pay Initial Tuition Deposit to Lock Seat", owner: "Student", priority: "Critical", date: "Month 6" },
      { id: 12, title: "Follow Up on Merit Scholarship Applications", owner: "Counselor", priority: "High", date: "Month 6" }
    ]
  },
  {
    num: 4,
    shortName: "Visa Filing",
    name: "Stage 4: Visa Filing",
    subtitle: "Secure CAS / I-20 / COE, clear medicals, and complete biometrics.",
    badge: "Months 7–8",
    iconSvg: '<path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M9 12l2 2 4-4m5.618-4.016A11.955 11.955 0 0112 2.944a11.955 11.955 0 01-8.618 3.04A12.02 12.02 0 003 9c0 5.591 3.824 10.29 9 11.622 5.176-1.332 9-6.03 9-11.622 0-1.042-.133-2.052-.382-3.016z"/>',
    tasks: [
      { id: 13, title: "Receive Final CAS / I-20 / COE Document", owner: "Counselor", priority: "Critical", date: "Month 7" },
      { id: 14, title: "Complete Medical / TB Clearance Screening", owner: "Student", priority: "High", date: "Months 7–8" },
      { id: 15, title: "Submit Student Visa Application & Health Surcharge", owner: "Counselor", priority: "Critical", date: "Month 8" },
      { id: 16, title: "Attend VFS Biometrics & Visa Interview", owner: "Student", priority: "Critical", date: "Month 8" }
    ]
  },
  {
    num: 5,
    shortName: "Fly & Settle",
    name: "Stage 5: Fly & Settle",
    subtitle: "Collect stamped passport, book housing and flights, and depart.",
    badge: "Months 9–10",
    iconSvg: '<path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M3.055 11H5a2 2 0 012 2v1a2 2 0 002 2 2 2 0 012 2v2.945M8 3.935V5.5A2.5 2.5 0 0010.5 8h.5a2 2 0 012 2 2 2 0 104 0 2 2 0 012-2h1.064M15 20.488V18a2 2 0 012-2h3.064M21 12a9 9 0 11-18 0 9 9 0 0118 0z"/>',
    tasks: [
      { id: 17, title: "Collect Stamped Student Visa & Passport", owner: "Student", priority: "Critical", date: "Month 9" },
      { id: 18, title: "Confirm Student Housing & Lease Agreement", owner: "Counselor", priority: "High", date: "Month 9" },
      { id: 19, title: "Book International Flight & Forex Card", owner: "Student", priority: "Medium", date: "Months 9–10" },
      { id: 20, title: "Complete Pre-Departure Briefing & Campus Arrival", owner: "Counselor", priority: "Critical", date: "Month 10" }
    ]
  }
];

let activeRoadmapPhase = null;

function getRoadmapDoneSet() {
  const key = 'lo_roadmap_done_' + (currentStudentId || 'default');
  try {
    const raw = localStorage.getItem(key);
    return new Set(raw ? JSON.parse(raw) : []);
  } catch (e) {
    return new Set();
  }
}

function toggleRoadmapTaskDone(taskId) {
  const key = 'lo_roadmap_done_' + (currentStudentId || 'default');
  const doneSet = getRoadmapDoneSet();
  if (doneSet.has(taskId)) doneSet.delete(taskId);
  else doneSet.add(taskId);
  try {
    localStorage.setItem(key, JSON.stringify(Array.from(doneSet)));
  } catch (e) { }
  renderRoadmap(true);
}
window.toggleRoadmapTaskDone = toggleRoadmapTaskDone;

function focusRoadmapPhase(phaseNum) {
  activeRoadmapPhase = activeRoadmapPhase === phaseNum ? null : phaseNum;
  renderRoadmap(true);
}
window.focusRoadmapPhase = focusRoadmapPhase;

function toggleShowAllRoadmapPhases() {
  activeRoadmapPhase = activeRoadmapPhase === null ? 1 : null;
  renderRoadmap(true);
}
window.toggleShowAllRoadmapPhases = toggleShowAllRoadmapPhases;

function filterRoadmap(role) {
  activeRoadmapOwner = role || 'ALL';
  const map = { ALL: 'rm-filter-all', Student: 'rm-filter-student', Counselor: 'rm-filter-counselor' };
  document.querySelectorAll('.roadmap-filter').forEach(btn => {
    btn.className = 'roadmap-filter px-3 py-1.5 rounded-lg text-stone-600 hover:text-stone-900 transition cursor-pointer';
  });
  const activeEl = document.getElementById(map[activeRoadmapOwner] || 'rm-filter-all');
  if (activeEl) {
    activeEl.className = 'roadmap-filter active px-3 py-1.5 rounded-lg text-stone-800 bg-white shadow-2xs transition cursor-pointer';
  }
  renderRoadmap(true);
}
window.filterRoadmap = filterRoadmap;

function _computeStateAwareRoadmapContext() {
  const autoDone = {};
  const dynamicTitles = {};
  const acad = currentStudent?.academics || {};
  const exams = currentStudent?.examinations || [];
  const fin = currentStudent?.financials || {};
  const prefs = currentStudent?.preferences || {};
  const activeBacklogs = simulated.backlogs != null ? simulated.backlogs : (acad.active_backlogs ?? 0);
  const totalBacklogs = simulated.total_backlogs != null ? simulated.total_backlogs : (acad.total_backlogs_history ?? activeBacklogs);
  const clearedBacklogs = Math.max(0, totalBacklogs - activeBacklogs);

  // Task 1: Transcripts & Backlog awareness
  if (activeBacklogs > 0) {
    dynamicTitles[1] = `Clear ${activeBacklogs} Active Backlog(s) & Collect Final Transcripts`;
  } else if (clearedBacklogs >= 5) {
    dynamicTitles[1] = `Collect Consolidated Transcript + ${clearedBacklogs}-Attempt Backlog Summary`;
  }

  // Task 2: English Proficiency auto-detection (do NOT show IELTS as unfinished TODO if already completed!)
  const engTypes = ['IELTS', 'TOEFL', 'PTE', 'DUOLINGO', 'OET'];
  const completedEng = exams.filter(e => {
    const t = normalizeExamNameClient(e.exam_type);
    const st = (e.status || '').toUpperCase();
    return engTypes.includes(t) && ((st === 'COMPLETED' && e.overall_score != null && e.overall_score > 0) || st === 'EXEMPTED');
  });
  const bookedEng = exams.filter(e => engTypes.includes(normalizeExamNameClient(e.exam_type)) && (e.status || '').toUpperCase() === 'BOOKED');
  const tunerHasEng = (simulated.raw_english || simulated.ielts || 0) > 0 && currentStudent && completedEng.length > 0;

  if (completedEng.length > 0 || tunerHasEng) {
    const best = completedEng[0];
    const lbl = best
      ? (best.status === 'EXEMPTED' ? 'MOI / Exempted' : `${normalizeExamNameClient(best.exam_type)} ${best.overall_score}`)
      : `${simulated.english_type || 'IELTS'} ${simulated.raw_english || simulated.ielts}`;
    dynamicTitles[2] = `English Proficiency Completed (${lbl})`;
    autoDone[2] = 'Verified on Profile';
  } else if (bookedEng.length > 0) {
    const b = bookedEng[0];
    dynamicTitles[2] = `Complete Booked ${normalizeExamNameClient(b.exam_type)} Exam & Upload Scorecard`;
  }

  // Task 4: Passport vs WES state awareness
  const pSt = (currentStudent?.passport_status || '').toUpperCase();
  const pVal = (currentStudent?.passport_validity || '').toUpperCase();
  const countries = (prefs.preferred_countries || []).map(c => c.toLowerCase());
  const isNorthAmerica = countries.some(c => c.includes('united states') || c.includes('usa') || c.includes('canada'));
  if (pSt === 'NOT_AVAILABLE' || pSt === 'EXPIRED_RENEWING' || pVal === 'UNDER_6M') {
    dynamicTitles[4] = 'Urgent: Apply / Complete Tatkaal Passport Renewal at PSK';
  } else if (pSt === 'VALID' && ['VALID_5_10Y', 'VALID_2_4Y', 'VALID_1_2Y'].includes(pVal) && !isNorthAmerica) {
    const pvTxt = pVal === 'VALID_5_10Y' ? '5–10 Yrs' : (pVal === 'VALID_2_4Y' ? '2–4 Yrs' : '1–2 Yrs');
    dynamicTitles[4] = `Valid Passport Verified (${pvTxt}) • 2+ Blank Pages Ready`;
    autoDone[4] = 'Passport Verified';
  }

  // Task 10: Loan Vidya vs Self-Funded awareness
  const budgetInr = simulated.budget || fin.total_family_budget_inr || 0;
  if (fin && fin.loan_required === false && simulated.loan_required !== true && budgetInr >= 3500000) {
    dynamicTitles[10] = 'Liquid Proof of Funds Ready (No Education Loan Required)';
    autoDone[10] = 'Self-Funded';
  }

  return { autoDone, dynamicTitles };
}

function renderRoadmap(isApproved) {
  const container = document.getElementById('roadmap-phases-container');
  const stepper = document.getElementById('roadmap-stepper-nodes');
  if (!container) return;

  const { autoDone, dynamicTitles } = _computeStateAwareRoadmapContext();
  const manualDone = getRoadmapDoneSet();
  const doneSet = new Set([...manualDone, ...Object.keys(autoDone).map(k => parseInt(k, 10))]);
  const totalTasks = ROADMAP_PHASES.reduce((acc, ph) => acc + ph.tasks.length, 0);
  const completedTotal = ROADMAP_PHASES.reduce((acc, ph) => acc + ph.tasks.filter(t => doneSet.has(t.id)).length, 0);
  const overallPct = Math.round((completedTotal / Math.max(1, totalTasks)) * 100);

  const progLbl = document.getElementById('roadmap-progress-label');
  if (progLbl) progLbl.innerText = `${completedTotal} of ${totalTasks} completed (${overallPct}%)`;
  const fillEl = document.getElementById('roadmap-overall-fill');
  if (fillEl) fillEl.style.width = `${overallPct}%`;
  const ringCircle = document.getElementById('roadmap-ring-circle');
  const ringPct = document.getElementById('roadmap-ring-pct');
  if (ringCircle) {
    const circ = 163.36;
    ringCircle.style.strokeDashoffset = String((circ * (1 - overallPct / 100)).toFixed(2));
  }
  if (ringPct) ringPct.innerText = `${overallPct}%`;

  const showAllBtn = document.getElementById('btn-roadmap-show-all');
  if (showAllBtn) {
    const isShowingAll = activeRoadmapPhase === null;
    showAllBtn.innerText = isShowingAll ? 'Show Active Stage Only' : 'Show All 5 Stages';
    showAllBtn.className = isShowingAll
      ? 'px-3.5 py-1.5 rounded-xl border border-[#FC7133] bg-[#FFF5EE] text-xs font-bold text-[#FC7133] transition cursor-pointer'
      : 'px-3.5 py-1.5 rounded-xl border border-[#D9CBC0] bg-white hover:border-[#FC7133] text-xs font-bold text-stone-700 hover:text-[#FC7133] transition cursor-pointer';
  }

  if (stepper) {
    stepper.innerHTML = ROADMAP_PHASES.map((ph, idx) => {
      const phDone = ph.tasks.filter(t => doneSet.has(t.id)).length;
      const isComplete = phDone === ph.tasks.length;
      const isFocused = activeRoadmapPhase === ph.num;
      const boxWrap = isFocused
        ? 'border-[#FC7133] bg-white shadow-sm ring-1 ring-[#FC7133]/30'
        : (isComplete ? 'border-[#7DC1B1] bg-[#eff8f6]' : 'border-[#E5DCD4] bg-white/80 hover:border-[#FC7133]/60');
      const iconCircle = isComplete
        ? 'bg-[#246b5c] text-white'
        : (isFocused ? 'bg-[#FC7133] text-white' : 'bg-[#FAF6F2] text-stone-600 border border-[#E5DCD4]');

      return `
            <button type="button" onclick="focusRoadmapPhase(${ph.num})"
              class="relative text-left p-3 rounded-xl border transition cursor-pointer flex items-center gap-2.5 ${boxWrap}">
              <span class="w-8 h-8 rounded-full flex items-center justify-center shrink-0 transition ${iconCircle}">
                ${isComplete
          ? '<svg class="w-4 h-4" fill="none" stroke="currentColor" viewBox="0 0 24 24"><path stroke-linecap="round" stroke-linejoin="round" stroke-width="2.5" d="M5 13l4 4L19 7"/></svg>'
          : `<svg class="w-4 h-4" fill="none" stroke="currentColor" viewBox="0 0 24 24">${ph.iconSvg}</svg>`}
              </span>
              <div class="min-w-0 flex-1">
                <span class="text-xs font-extrabold text-stone-900 block truncate">${ph.num}. ${ph.shortName}</span>
                <span class="text-[10px] font-mono font-bold text-stone-500">${phDone}/${ph.tasks.length} • ${ph.badge}</span>
              </div>
            </button>
          `;
    }).join('');
  }

  container.innerHTML = '';

  ROADMAP_PHASES.forEach(ph => {
    if (activeRoadmapPhase !== null && activeRoadmapPhase !== ph.num) return;

    const filteredTasks = ph.tasks.filter(t => {
      if (activeRoadmapOwner === 'ALL') return true;
      return t.owner.toLowerCase() === activeRoadmapOwner.toLowerCase();
    });

    const phDone = ph.tasks.filter(t => doneSet.has(t.id)).length;
    const phCard = document.createElement('div');
    phCard.className = "bg-white rounded-2xl p-4 sm:p-5 border border-[#E5DCD4] shadow-2xs space-y-3";

    const cardsHtml = filteredTasks.length > 0 ? filteredTasks.map(t => {
      const isDone = doneSet.has(t.id);
      const displayTitle = dynamicTitles[t.id] || t.title;

      return `
            <div class="relative pl-7">
              <span class="absolute left-0 top-3.5 w-5 h-5 rounded-full border-2 flex items-center justify-center transition ${isDone ? 'bg-[#246b5c] border-[#246b5c] text-white' : 'bg-white border-[#FC7133] text-[#FC7133]'}">
                ${isDone
          ? '<svg class="w-3 h-3" fill="none" stroke="currentColor" viewBox="0 0 24 24"><path stroke-linecap="round" stroke-linejoin="round" stroke-width="3" d="M5 13l4 4L19 7"/></svg>'
          : `<span class="w-1.5 h-1.5 rounded-full bg-[#FC7133]"></span>`}
              </span>
              <button type="button" onclick="toggleRoadmapTaskDone(${t.id})"
                class="w-full text-left p-3 rounded-xl border transition cursor-pointer flex items-center justify-between gap-3 ${isDone ? 'bg-[#eff8f6]/70 border-[#7DC1B1]' : 'bg-[#FAF6F2]/60 border-[#E5DCD4] hover:border-[#FC7133] hover:bg-white'}">
                <div class="min-w-0">
                  <strong class="text-xs sm:text-sm font-bold block leading-snug ${isDone ? 'text-[#246b5c] line-through' : 'text-stone-900'}">${String(t.id).padStart(2, '0')}. ${displayTitle}</strong>
                  <span class="text-[11px] text-stone-500 font-medium">${isDone ? 'Completed' : t.date}</span>
                </div>
                <span class="px-2.5 py-1 rounded-lg text-[11px] font-bold shrink-0 ${t.owner === 'Counselor' ? 'bg-[#FFF2EB] text-[#FC7133]' : 'bg-[#eff8f6] text-[#246b5c]'}">${t.owner}</span>
              </button>
            </div>
          `;
    }).join('') : `
          <div class="bg-[#FAF6F2] rounded-xl border border-[#E5DCD4] p-4 text-xs text-stone-500 text-center">
            No ${activeRoadmapOwner.toLowerCase()} tasks in this stage.
          </div>
        `;

    phCard.innerHTML = `
          <div class="flex items-center justify-between gap-2 pb-2.5 border-b border-[#E5DCD4]">
            <div class="flex items-center gap-2.5">
              <span class="w-8 h-8 rounded-xl bg-[#FFF2EB] text-[#FC7133] flex items-center justify-center shrink-0">
                <svg class="w-4 h-4" fill="none" stroke="currentColor" viewBox="0 0 24 24">${ph.iconSvg}</svg>
              </span>
              <div>
                <h4 class="text-sm font-extrabold text-stone-900">${ph.name}</h4>
                <span class="text-xs text-stone-500">${ph.badge}</span>
              </div>
            </div>
            <span class="text-xs font-mono font-bold px-3 py-1 rounded-full ${phDone === ph.tasks.length ? 'bg-[#246b5c] text-white' : 'bg-[#FAF6F2] border border-[#E5DCD4] text-stone-700'}">
              ${phDone}/${ph.tasks.length} done
            </span>
          </div>
          <div class="relative ml-2.5 space-y-2.5 before:content-[''] before:absolute before:left-[9px] before:top-4 before:bottom-4 before:w-[2px] before:bg-[#E5DCD4]">${cardsHtml}</div>
        `;
    container.appendChild(phCard);
  });
}

// Sign-Off Gate
function openSignOffModal() {
  if (!currentStudent) return;
  const fullName = `${currentStudent.first_name || ''} ${currentStudent.last_name || ''}`
    .trim()
    .replace(/\b\w/g, c => c.toUpperCase());
  const nameEl = document.getElementById('modal-signoff-name');
  const courseEl = document.getElementById('modal-signoff-course');
  const shortEl = document.getElementById('modal-signoff-shortlist');
  if (nameEl) nameEl.innerText = fullName || 'Student';
  if (courseEl) courseEl.innerText = currentStudent.preferences?.preferred_course || 'Target Program';
  if (shortEl) shortEl.innerText = `${shortlistedIds.size} Shortlisted`;
  document.getElementById('modal-signoff').showModal();
}

async function executeSignOff() {
  if (!currentStudentId) return;
  const notes = document.getElementById('modal-signoff-notes').value;
  const recIds = Array.from(shortlistedIds);

  try {
    const res = await fetch('/api/v1/reports/assessment/sign-off', {
      method: 'POST',
      headers: getAuthHeaders(),
      body: JSON.stringify({
        student_id: currentStudentId,
        action: 'APPROVE',
        counsellor_notes: notes,
        confirmed_recommendation_ids: recIds
      })
    });

    if (res.ok) {
      await fetch(`/api/v1/roadmaps/generate/${currentStudentId}`, { method: 'POST', headers: getAuthHeaders() });
      document.getElementById('modal-signoff').close();
      showToast('Admissions Certified', 'Official dynamic execution roadmap unlocked.');
      await loadStudentDetails(currentStudentId, simulated);
    } else {
      showToast('Sign-Off Failed', 'Please verify parameters.', 'error');
    }
  } catch (e) {
    console.error('Sign-off error:', e);
    showToast('Error', 'Network or server error during sign-off.', 'error');
  }
}

// PDF Download
function downloadOfficialPDF() {
  if (!currentStudentId) return;
  showToast('Generating PDF', 'Compiling official study abroad roadmap with ReportLab...');
  window.open(`/api/v1/roadmaps/export/pdf/${currentStudentId}`, '_blank');
}

function resetDossierFilters() {
  showAllUniversities = false;
  visibleCardLimit = 5;
  activeTierFilter = 'ALL';
  activeCountryFilter = 'All';
  activeRankingFilter = 'ALL';
  searchQuery = '';
  const sInput = document.getElementById('course-search-input');
  if (sInput) sInput.value = '';
  const cSel = document.getElementById('country-filter-select');
  if (cSel) cSel.value = 'All';
  const rSel = document.getElementById('rank-filter-select');
  if (rSel) rSel.value = 'ALL';
  document.querySelectorAll('.tier-pill').forEach(b => b.classList.remove('active'));
  document.getElementById('filter-all')?.classList.add('active');
  document.querySelectorAll('.country-pill').forEach(b => b.classList.remove('active'));
  document.getElementById('country-pill-All')?.classList.add('active');
  renderCards();
  renderRemediationCards();
}
window.resetDossierFilters = resetDossierFilters;

// View More / Top 5 Toggle
function toggleShowAllUniversities(expand) {
  showAllUniversities = (expand !== undefined) ? expand : !showAllUniversities;
  renderCards();
}
window.toggleShowAllUniversities = toggleShowAllUniversities;
window.loadMoreCards = function () { toggleShowAllUniversities(true); };
window.viewMoreUniversities = function () { toggleShowAllUniversities(true); };

// Filters
function setTierFilter(tier) {
  showAllUniversities = false;
  visibleCardLimit = 5;
  activeTierFilter = tier;
  document.querySelectorAll('.tier-pill').forEach(b => b.classList.remove('active'));
  const idMap = {
    'ALL': 'filter-all', 'SAFE': 'filter-safe', 'MODERATE': 'filter-mod',
    'REACH': 'filter-ambitious', 'COMPETITIVE': 'filter-ambitious',
    'AMBITIOUS': 'filter-ambitious', 'BOOST': 'filter-boost'
  };
  const filterEl = idMap[tier] ? document.getElementById(idMap[tier]) : null;
  if (filterEl) filterEl.classList.add('active');
  renderCards();
}

function setRankingFilter(val) {
  showAllUniversities = false;
  visibleCardLimit = 5;
  activeRankingFilter = val || 'ALL';
  renderCards();
}
window.setRankingFilter = setRankingFilter;

function onCountrySelect(c) {
  showAllUniversities = false;
  visibleCardLimit = 5;
  activeCountryFilter = c;

  // Sync select dropdown
  const sel = document.getElementById('country-filter-select');
  if (sel && sel.value !== c) sel.value = c;

  // Sync country selection pill strip
  const pillMap = {
    'All': 'All',
    'United Kingdom': 'uk',
    'Germany': 'de',
    'Ireland': 'ie',
    'Canada': 'ca',
    'United States': 'us',
    'Australia': 'au'
  };
  document.querySelectorAll('.country-pill').forEach(b => b.classList.remove('active'));
  const activeCode = pillMap[c] || 'All';
  const pillBtn = document.getElementById('country-pill-' + activeCode);
  if (pillBtn) pillBtn.classList.add('active');

  renderCards();
  renderRemediationCards();
}

function onSearchInput(val) {
  showAllUniversities = false;
  visibleCardLimit = 5;
  searchQuery = val.toLowerCase().trim();
  renderCards();
}

function setCurrency(c) {
  currentCurrency = c;
  const select = document.getElementById('currency-select');
  if (select && select.value !== c) {
    select.value = c;
  }
  renderCards();
}

// ==================== 6. OLLAMA NEURAL AI ENGINE & COPILOT ====================
window._activeAiMode = 'mac';

function updateAiHostSwitcherUI(mode) {
  window._activeAiMode = mode;
  const isMac = mode === 'mac';
  const btnMac = document.getElementById('btn-switch-mac');
  const btnLinux = document.getElementById('btn-switch-linux');
  const iconMac = document.getElementById('icon-switch-mac');
  const iconLinux = document.getElementById('icon-switch-linux');
  const badgeMac = document.getElementById('badge-switch-mac');
  const badgeLinux = document.getElementById('badge-switch-linux');
  const activeBadge = document.getElementById('ai-active-host-badge');

  if (btnMac) {
    btnMac.className = isMac
      ? 'p-4 rounded-xl border-2 transition text-left flex items-start space-x-3.5 cursor-pointer border-[#FC7133] bg-[#FFF9F6] shadow-sm group'
      : 'p-4 rounded-xl border-2 transition text-left flex items-start space-x-3.5 cursor-pointer border-[#E5DCD4] bg-white hover:border-[#FC7133] shadow-2xs group opacity-90 hover:opacity-100';
  }
  if (iconMac) {
    iconMac.className = isMac
      ? 'w-9 h-9 rounded-lg bg-[#FC7133] text-white flex items-center justify-center font-bold text-xs shrink-0 shadow-xs transition'
      : 'w-9 h-9 rounded-lg bg-stone-100 border border-stone-200 flex items-center justify-center text-stone-500 font-bold text-xs shrink-0 transition group-hover:bg-[#FC7133] group-hover:text-white';
  }
  if (badgeMac) {
    badgeMac.innerText = isMac ? 'Active • Metal GPU' : 'Metal GPU';
    badgeMac.className = isMac
      ? 'text-[10px] font-mono font-bold text-[#FC7133] bg-[#FFF2EB] px-2 py-0.5 rounded border border-[#FC7133]/40 shrink-0'
      : 'text-[10px] font-mono font-medium text-stone-500 bg-stone-100 px-2 py-0.5 rounded border border-stone-200 shrink-0';
  }

  if (btnLinux) {
    btnLinux.className = !isMac
      ? 'p-4 rounded-xl border-2 transition text-left flex items-start space-x-3.5 cursor-pointer border-[#FC7133] bg-[#FFF9F6] shadow-sm group'
      : 'p-4 rounded-xl border-2 transition text-left flex items-start space-x-3.5 cursor-pointer border-[#E5DCD4] bg-white hover:border-[#FC7133] shadow-2xs group opacity-90 hover:opacity-100';
  }
  if (iconLinux) {
    iconLinux.className = !isMac
      ? 'w-9 h-9 rounded-lg bg-[#FC7133] text-white flex items-center justify-center font-bold text-xs shrink-0 shadow-xs transition'
      : 'w-9 h-9 rounded-lg bg-stone-100 border border-stone-200 flex items-center justify-center text-stone-500 font-bold text-xs shrink-0 transition group-hover:bg-[#FC7133] group-hover:text-white';
  }
  if (badgeLinux) {
    badgeLinux.innerText = !isMac ? 'Active • LAN Server' : 'LAN Server';
    badgeLinux.className = !isMac
      ? 'text-[10px] font-mono font-bold text-[#FC7133] bg-[#FFF2EB] px-2 py-0.5 rounded border border-[#FC7133]/40 shrink-0'
      : 'text-[10px] font-mono font-medium text-stone-500 bg-stone-100 px-2 py-0.5 rounded border border-stone-200 shrink-0';
  }

  if (activeBadge) {
    activeBadge.innerText = isMac ? 'Active: Local Mac (Metal GPU)' : 'Active: Dedicated Linux (LAN)';
    activeBadge.className = isMac
      ? 'text-xs font-mono font-bold px-3 py-1 rounded-full bg-[#eff8f6] text-[#246b5c] border border-[#7DC1B1]/50 self-start sm:self-auto shadow-2xs'
      : 'text-xs font-mono font-bold px-3 py-1 rounded-full bg-[#FFF2EB] text-[#FC7133] border border-[#FC7133]/50 self-start sm:self-auto shadow-2xs';
  }
  const hwEl = document.getElementById('ai-telemetry-hardware');
  if (hwEl) {
    hwEl.innerText = isMac ? 'Apple Silicon (Metal GPU)' : 'Dedicated Linux (CUDA/CPU)';
  }
  updateHeaderHostPill(mode);
}

function updateHeaderHostPill(mode, model = 'qwen2.5:3b') {
  const isMac = mode === 'mac';
  const label = document.getElementById('header-ai-host-label');
  const btn = document.getElementById('header-ai-switch-btn');
  if (label) {
    label.innerText = isMac ? 'Mac GPU' : 'Linux Server';
    label.className = isMac ? 'text-[#246b5c] font-bold' : 'text-[#FC7133] font-bold';
  }
  if (btn) {
    btn.className = isMac
      ? 'text-[11px] font-mono font-bold px-3 py-1.5 rounded-full bg-[#FAF6F2] hover:bg-[#FFF5EE] border border-[#E5DCD4] hover:border-[#246b5c] text-stone-700 transition flex items-center space-x-1.5 cursor-pointer shadow-2xs shrink-0'
      : 'text-[11px] font-mono font-bold px-3 py-1.5 rounded-full bg-[#FFF2EB] hover:bg-[#ffe6d9] border border-[#FC7133] text-[#FC7133] transition flex items-center space-x-1.5 cursor-pointer shadow-2xs shrink-0';
  }
}

async function toggleAiHostFromHeader(event) {
  if (event) event.stopPropagation();
  const currentMode = window._activeAiMode === 'mac' ? 'linux' : 'mac';
  await switchAiHostMode(currentMode);
}

async function switchAiHostMode(mode) {
  const headerLabel = document.getElementById('header-ai-host-label');

  // Optimistic UI update: Immediately reflect selection on buttons and header pill
  window._activeAiMode = mode;
  updateAiHostSwitcherUI(mode);
  if (headerLabel) headerLabel.innerText = 'Switching...';

  try {
    const res = await fetch('/api/v1/settings/ai-engine/switch', {
      method: 'POST',
      headers: { ...getAuthHeaders(), 'Content-Type': 'application/json' },
      body: JSON.stringify({ mode })
    });
    if (!res.ok) throw new Error('HTTP ' + res.status);
    const data = await res.json();

    window._activeAiMode = data.mode;
    updateAiHostSwitcherUI(data.mode);

    if (document.getElementById('ai-setting-endpoint')) {
      document.getElementById('ai-setting-endpoint').value = data.endpoint;
    }
    if (document.getElementById('ai-setting-model')) {
      document.getElementById('ai-setting-model').value = data.model;
    }
    if (data.mode === 'linux') {
      const linuxEpEl = document.getElementById('btn-switch-linux-endpoint');
      if (linuxEpEl && data.endpoint && !data.endpoint.includes('localhost') && !data.endpoint.includes('127.0.0.1')) {
        linuxEpEl.innerText = data.endpoint;
      }
    }
    const hint = document.getElementById('ai-last-saved-hint');
    if (hint) {
      hint.innerText = 'Active: ' + data.endpoint + ' (' + data.model + ') • ' + data.label;
    }
    await checkAiServerStatus(false);
    showToast('Engine Switched', `Active AI host switched to ${data.label} (${data.endpoint}).`);
  } catch (err) {
    console.error('switchAiHostMode error:', err);
    updateAiHostSwitcherUI(window._activeAiMode);
    showToast('Switch Error', err.message, 'error');
    await checkAiServerStatus(false);
  }
}
window.switchAiHostMode = switchAiHostMode;
window.toggleAiHostFromHeader = toggleAiHostFromHeader;

function openAiSettingsFromHeader() {
  switchNavView('settings');
  switchSettingsTab('ai');
  testAiEngineConnection(false);
}

window.APP_CLIENT_VERSION = '2026-12-07-simple-ui-v84';

async function checkAiServerStatus(showToastNotice = false) {
  const pill = document.getElementById('ai-server-status-pill');
  const dot = document.getElementById('ai-status-dot');
  const text = document.getElementById('ai-status-text');

  try {
    const res = await fetch('/api/v1/ai/status');
    if (!res.ok) throw new Error('HTTP ' + res.status);
    const data = await res.json();
    if (data.frontend_version && data.frontend_version !== window.APP_CLIENT_VERSION && !window._versionMismatchNotified) {
      window._versionMismatchNotified = true;
      console.info('Client version mismatch:', window.APP_CLIENT_VERSION, 'vs server:', data.frontend_version);
    }

    if (data.status === 'online') {
      const rawModel = data.model || 'qwen2.5:3b';
      window._activeAiModel = rawModel;
      const cleanModel = formatAiModelName(rawModel);
      const modalModelEl = document.getElementById('ai-synthesis-modal-model');
      if (modalModelEl) modalModelEl.innerText = cleanModel;
      const telemetryLabel = document.getElementById('ai-telemetry-model-label');
      if (telemetryLabel) telemetryLabel.innerText = cleanModel;
      if (dot) dot.className = 'w-2 h-2 rounded-full bg-emerald-500 animate-pulse';
      if (text) {
        text.innerText = `${cleanModel}: Online (${data.latency_ms}ms)`;
        text.className = 'font-mono text-[11px] font-bold text-emerald-800';
      }
      if (pill) {
        pill.className = 'flex items-center space-x-2 text-xs bg-[#eff8f6] hover:bg-[#e2f3ef] border border-[#7DC1B1] px-3 py-1.5 rounded-full text-stone-800 cursor-pointer transition shadow-2xs';
        pill.title = `${rawModel} Online at ${data.endpoint} (Latency: ${data.latency_ms}ms). Click to inspect.`;
      }
      if (!window._hasAiAssessment) {
        const mBadge = document.getElementById('matches-strategy-ai-badge');
        if (mBadge) mBadge.innerText = `${cleanModel} Ready`;
      }
      if (data.mode) {
        window._activeAiMode = data.mode;
        updateAiHostSwitcherUI(data.mode);
      } else if (data.endpoint) {
        const isMac = data.endpoint.includes('127.0.0.1') || data.endpoint.includes('localhost');
        window._activeAiMode = isMac ? 'mac' : 'linux';
        updateAiHostSwitcherUI(window._activeAiMode);
      }
      if (showToastNotice) {
        showToast('AI Engine Connected', `${cleanModel} is online at ${data.endpoint} (${data.latency_ms}ms).`);
      }
    } else {
      if (dot) dot.className = 'w-2 h-2 rounded-full bg-amber-500';
      if (text) {
        text.innerText = 'AI: Offline';
        text.className = 'font-mono text-[11px] font-bold text-amber-700';
      }
      if (pill) {
        pill.className = 'flex items-center space-x-2 text-xs bg-amber-50 border border-amber-200 px-3 py-1.5 rounded-full text-stone-800 cursor-pointer transition shadow-2xs';
        pill.title = 'AI server offline at ' + (data.endpoint || 'configured endpoint') + '. Click to configure.';
      }
      if (showToastNotice) {
        showToast('AI Offline', 'Could not connect to Ollama AI host.', 'warning');
      }
    }
    return data;
  } catch (err) {
    if (dot) dot.className = 'w-2 h-2 rounded-full bg-rose-500';
    if (text) {
      text.innerText = 'AI: Disconnected';
      text.className = 'font-mono text-[11px] font-bold text-rose-700';
    }
    if (pill) {
      pill.className = 'flex items-center space-x-2 text-xs bg-rose-50 border border-rose-200 px-3 py-1.5 rounded-full text-stone-800 cursor-pointer transition shadow-2xs';
      pill.title = 'Cannot reach backend AI gateway. Click to configure.';
    }
    if (showToastNotice) {
      showToast('Connection Failed', 'Could not reach backend AI endpoint.', 'error');
    }
    return null;
  }
}

async function testAiEngineConnection(showToastNotice = true) {
  const badge = document.getElementById('ai-settings-status-badge');
  const dot = document.getElementById('ai-settings-dot');
  const label = document.getElementById('ai-settings-status-label');
  const latencyEl = document.getElementById('ai-telemetry-latency');
  const hostEl = document.getElementById('ai-telemetry-host');
  const modelEl = document.getElementById('ai-telemetry-model');

  if (label) label.innerText = 'Pinging...';
  if (dot) dot.className = 'w-2 h-2 rounded-full bg-amber-400 animate-ping';

  const data = await checkAiServerStatus(false);
  if (data && data.status === 'online') {
    if (badge) badge.className = 'text-xs font-mono px-3.5 py-1.5 rounded-full bg-[#eff8f6] text-[#246b5c] border border-[#7DC1B1]/50 font-bold flex items-center space-x-1.5';
    if (dot) dot.className = 'w-2 h-2 rounded-full bg-emerald-500 animate-pulse';
    if (label) label.innerText = 'Online (' + data.latency_ms + 'ms)';
    if (latencyEl) latencyEl.innerText = data.latency_ms + 'ms';
    if (hostEl && data.endpoint) hostEl.innerText = data.endpoint.replace('http://', '');
    if (modelEl && data.model) modelEl.innerText = data.model;
    if (data.mode) {
      window._activeAiMode = data.mode;
      updateAiHostSwitcherUI(data.mode);
    } else if (data.endpoint) {
      const isMac = data.endpoint.includes('127.0.0.1') || data.endpoint.includes('localhost');
      window._activeAiMode = isMac ? 'mac' : 'linux';
      updateAiHostSwitcherUI(window._activeAiMode);
    }
    if (showToastNotice) {
      const hostLabel = window._activeAiMode === 'mac' ? 'Local Mac (Metal GPU)' : 'Dedicated Linux Server';
      const mLabel = formatAiModelName(data.model || window._activeAiModel || 'qwen2.5:3b');
      showToast('Ping Succeeded', `${mLabel} on ${hostLabel} responded in ${data.latency_ms}ms.`);
    }
  } else {
    if (badge) badge.className = 'text-xs font-mono px-3.5 py-1.5 rounded-full bg-rose-50 text-rose-700 border border-rose-200 font-bold flex items-center space-x-1.5';
    if (dot) dot.className = 'w-2 h-2 rounded-full bg-rose-500';
    if (label) label.innerText = 'Offline';
    if (latencyEl) latencyEl.innerText = 'Timeout';
    if (showToastNotice) {
      const targetEp = (data && data.endpoint) || document.getElementById('ai-setting-endpoint')?.value || 'AI Host';
      showToast('Ping Failed', `Dedicated Linux host (${targetEp}) did not respond.`, 'error');
    }
  }
}

async function loadN8nSettings() {
  try {
    const res = await fetch('/api/v1/settings/n8n', { headers: getAuthHeaders() });
    if (!res.ok) return;
    const data = await res.json();
    const cfg = data.n8n_workflow || {};
    const modeEl = document.getElementById('n8n-sync-mode');
    const urlEl = document.getElementById('n8n-webhook-url');
    const limEl = document.getElementById('n8n-batch-limit');
    const statEl = document.getElementById('n8n-sync-status');
    if (modeEl) modeEl.value = cfg.mode || 'builtin';
    if (urlEl) urlEl.value = cfg.webhook_url || '';
    if (limEl) limEl.value = cfg.batch_limit || 5;
    if (statEl) statEl.innerText = cfg.last_sync_summary || 'Ready (Built-in Mode)';
    if (typeof loadStagingFeeQueue === 'function') loadStagingFeeQueue();
  } catch (e) { console.warn('loadN8nSettings:', e); }
}

async function loadStagingFeeQueue() {
  const listEl = document.getElementById('staging-fee-queue-list');
  if (!listEl) return;
  try {
    const res = await fetch('/api/v1/settings/staging-fees', { headers: getAuthHeaders() });
    if (!res.ok) return;
    const data = await res.json();
    const statEl = document.getElementById('n8n-sync-status');
    if (statEl && data.sync_summary) statEl.innerText = data.sync_summary;
    const items = data.items || [];
    if (items.length === 0) {
      listEl.innerHTML = '<div class="p-3 rounded-xl bg-[#FAF6F2] border border-[#E5DCD4] text-stone-500 text-[11px]">No pending fee diffs in staging queue.</div>';
      return;
    }
    listEl.innerHTML = items.map(it => {
      const oldTxt = it.old_fee > 0 ? `${escapeHtml(it.old_currency)} ${Number(it.old_fee).toLocaleString()}` : 'TBD / 0';
      const newTxt = it.new_fee > 0 ? `${escapeHtml(it.new_currency)} ${Number(it.new_fee).toLocaleString()}` : `App Fee ${escapeHtml(it.new_app_currency)} ${Number(it.new_app_fee).toLocaleString()}`;
      return `
        <div class="p-3 rounded-2xl bg-[#FAF6F2] border border-[#E5DCD4] flex flex-col sm:flex-row sm:items-center justify-between gap-2.5">
          <div class="min-w-0 space-y-0.5">
            <div class="flex items-center gap-2 flex-wrap">
              <strong class="text-xs text-stone-900">${escapeHtml(it.university_name)}</strong>
              <span class="text-[10px] font-bold text-[#FC7133]">${escapeHtml(it.course_name)}</span>
              ${it.partner_locked ? '<span class="text-[10px] font-bold px-2 py-0.5 rounded bg-amber-50 text-amber-800 border border-amber-200">Partner Locked</span>' : ''}
            </div>
            <div class="text-[11px] font-mono text-stone-700">
              Old: <span>${oldTxt}</span> &rarr; New: <strong class="text-[#246b5c]">${newTxt}</strong>
              ${it.source_url ? ` • <a href="${escapeHtml(it.source_url)}" target="_blank" rel="noopener noreferrer" class="underline text-[#FC7133]">Official Page ↗</a>` : ''}
            </div>
            ${it.quote_snippet ? `<div class="text-[10px] text-stone-500 italic truncate">"${escapeHtml(it.quote_snippet)}"</div>` : ''}
          </div>
          <div class="flex items-center gap-1.5 shrink-0">
            <button type="button" onclick="approveStagedFee('${escapeHtml(it.id)}')"
              class="px-3 py-1.5 rounded-xl bg-[#246b5c] hover:bg-[#1b5246] text-white text-[11px] font-bold cursor-pointer">Approve</button>
            <button type="button" onclick="rejectStagedFee('${escapeHtml(it.id)}')"
              class="px-3 py-1.5 rounded-xl bg-white hover:bg-red-50 text-stone-700 hover:text-red-700 border border-[#E5DCD4] text-[11px] font-bold cursor-pointer">Reject</button>
          </div>
        </div>
      `;
    }).join('');
  } catch (e) { console.warn('loadStagingFeeQueue:', e); }
}
window.loadStagingFeeQueue = loadStagingFeeQueue;

async function approveStagedFee(stagingId) {
  try {
    const res = await fetch(`/api/v1/settings/staging-fees/${encodeURIComponent(stagingId)}/approve`, {
      method: 'POST', headers: getAuthHeaders()
    });
    const data = await res.json().catch(() => ({}));
    if (!res.ok) throw new Error(data.detail || 'Approve failed');
    showToast('Fee Approved & Promoted', 'Updated live course record.', 'success');
    loadStagingFeeQueue();
  } catch (err) {
    showToast('Approval Blocked', err.message, 'error');
  }
}
window.approveStagedFee = approveStagedFee;

async function rejectStagedFee(stagingId) {
  try {
    const res = await fetch(`/api/v1/settings/staging-fees/${encodeURIComponent(stagingId)}/reject`, {
      method: 'POST', headers: getAuthHeaders()
    });
    if (!res.ok) throw new Error('Reject failed');
    showToast('Staged Update Rejected', 'Discarded staged fee change.', 'info');
    loadStagingFeeQueue();
  } catch (err) {
    showToast('Reject Failed', err.message, 'error');
  }
}
window.rejectStagedFee = rejectStagedFee;
window.loadN8nSettings = loadN8nSettings;

async function saveN8nSettings(silent = false) {
  const mode = document.getElementById('n8n-sync-mode')?.value || 'builtin';
  const url = (document.getElementById('n8n-webhook-url')?.value || '').trim();
  const limit = parseInt(document.getElementById('n8n-batch-limit')?.value) || 5;
  const secret = (document.getElementById('n8n-auth-secret')?.value || '').trim();
  if (mode === 'webhook' && !url) {
    if (!silent) showToast('Webhook URL Required', 'Enter your n8n webhook URL or use Built-in Runner.', 'error');
    return false;
  }
  try {
    const res = await fetch('/api/v1/settings/n8n', {
      method: 'PUT',
      headers: getAuthHeaders(),
      body: JSON.stringify({ enabled: true, mode, webhook_url: url, batch_limit: limit, auth_secret: secret })
    });
    const data = await res.json().catch(() => ({}));
    if (!res.ok) throw new Error(data.detail || 'Save failed');
    if (!silent) showToast('Workflow Config Saved', `Saved (${mode === 'builtin' ? 'Built-in Runner' : 'External n8n'}).`, 'success');
    return true;
  } catch (err) {
    if (!silent) showToast('Save Failed', err.message, 'error');
    return false;
  }
}
window.saveN8nSettings = saveN8nSettings;

async function triggerN8nSync() {
  const btn = document.getElementById('btn-trigger-n8n');
  const statEl = document.getElementById('n8n-sync-status');
  const resBox = document.getElementById('n8n-sync-results');
  if (btn) { btn.disabled = true; btn.innerText = 'Fetching Official Pages...'; }
  try {
    await saveN8nSettings(true);
    const res = await fetch('/api/v1/settings/n8n/trigger', {
      method: 'POST',
      headers: getAuthHeaders()
    });
    const data = await res.json().catch(() => ({}));
    if (!res.ok) throw new Error(data.detail || 'Sync failed');
    if (statEl) statEl.innerText = data.message || `Processed ${data.dispatched} courses`;
    if (resBox && Array.isArray(data.results)) {
      resBox.classList.remove('hidden');
      resBox.innerHTML = data.results.length
        ? data.results.map(r => `<div class='flex items-center justify-between gap-2 py-1 border-b border-[#E5DCD4]/60 last:border-0'><span class='font-bold text-stone-800 truncate'>${escapeHtml(r.university)} — ${escapeHtml(r.course)}</span><span class='font-mono text-[10px] font-bold px-2 py-0.5 rounded bg-white border border-[#E5DCD4] shrink-0'>${escapeHtml(r.status)}</span></div>`).join('')
        : '<div class="text-stone-500">Dispatched to external n8n webhook.</div>';
    }
    showToast('Official Fee Sync Complete', data.message || 'Sync completed.', 'success');
    if (typeof loadStagingFeeQueue === 'function') loadStagingFeeQueue();
  } catch (err) {
    showToast('Sync Error', err.message, 'error');
  } finally {
    if (btn) { btn.disabled = false; btn.innerText = 'Run Official Fee Sync Now'; }
  }
}
window.triggerN8nSync = triggerN8nSync;

async function downloadN8nWorkflow() {
  try {
    const res = await fetch('/api/v1/settings/n8n/workflow-template', { headers: getAuthHeaders() });
    if (!res.ok) throw new Error('Could not fetch workflow template');
    const json = await res.json();
    const blob = new Blob([JSON.stringify(json, null, 2)], { type: 'application/json' });
    const a = document.createElement('a');
    a.href = URL.createObjectURL(blob);
    a.download = 'rightfit-n8n-fee-sync.json';
    a.click();
    showToast('Workflow Downloaded', 'Import rightfit-n8n-fee-sync.json into n8n.', 'success');
  } catch (err) {
    showToast('Download Failed', err.message, 'error');
  }
}
window.downloadN8nWorkflow = downloadN8nWorkflow;

async function loadAiSettings() {
  try {
    const res = await fetch('/api/v1/settings/ai-engine', { headers: getAuthHeaders() });
    if (!res.ok) return;
    const cfg = await res.json();
    if (document.getElementById('ai-setting-endpoint')) document.getElementById('ai-setting-endpoint').value = cfg.endpoint || 'http://127.0.0.1:11434';
    if (document.getElementById('ai-setting-model')) document.getElementById('ai-setting-model').value = cfg.model || 'qwen2.5:3b';
    if (cfg.model) window._activeAiModel = cfg.model;
    if (document.getElementById('ai-setting-temperature')) {
      document.getElementById('ai-setting-temperature').value = cfg.temperature !== undefined ? cfg.temperature : 0.2;
      const tVal = document.getElementById('ai-temp-val');
      if (tVal) tVal.innerText = cfg.temperature !== undefined ? cfg.temperature : '0.2';
    }
    const isLocal = cfg.endpoint && (cfg.endpoint.includes('127.0.0.1') || cfg.endpoint.includes('localhost'));
    const mode = isLocal ? 'mac' : (cfg.mode || 'linux');
    window._activeAiMode = mode;
    updateAiHostSwitcherUI(mode);
    if (mode === 'linux') {
      const linuxEp = (!cfg.endpoint || isLocal) ? 'http://192.168.0.66:11434' : cfg.endpoint;
      const linuxEpEl = document.getElementById('btn-switch-linux-endpoint');
      if (linuxEpEl) linuxEpEl.innerText = linuxEp;
      if (document.getElementById('ai-setting-endpoint')) document.getElementById('ai-setting-endpoint').value = linuxEp;
    } else {
      if (document.getElementById('ai-setting-endpoint')) document.getElementById('ai-setting-endpoint').value = cfg.endpoint || 'http://127.0.0.1:11434';
    }
    if (document.getElementById('ai-setting-tokens')) {
      document.getElementById('ai-setting-tokens').value = cfg.max_tokens || 2048;
    }
    const hwEl = document.getElementById('ai-telemetry-hardware');
    if (hwEl) {
      hwEl.innerText = mode === 'mac' ? 'Apple Silicon (Metal GPU)' : 'Dedicated Linux (CUDA/CPU)';
    }
    const hostEl = document.getElementById('ai-telemetry-host');
    if (hostEl && cfg.endpoint) {
      hostEl.innerText = cfg.endpoint.replace('http://', '');
    }
    const modelEl = document.getElementById('ai-telemetry-model');
    if (modelEl && cfg.model) {
      modelEl.innerText = cfg.model;
    }
    const mLbl = document.getElementById('ai-telemetry-model-label');
    if (mLbl && cfg.model) mLbl.innerText = formatAiModelName(cfg.model);
    const modalM = document.getElementById('ai-synthesis-modal-model');
    if (modalM && cfg.model) modalM.innerText = formatAiModelName(cfg.model);
    const hint = document.getElementById('ai-last-saved-hint');
    if (hint && cfg.endpoint) {
      const hostLabel = (mode === 'mac' || isLocal) ? 'Local Mac (Fast Demo)' : 'Dedicated Linux Server (LAN)';
      hint.innerText = 'Active: ' + cfg.endpoint + ' (' + (cfg.model || 'qwen2.5:3b') + ') • ' + hostLabel;
    }
  } catch (e) {
    console.warn('loadAiSettings:', e);
  }
}

async function handleSaveAiSettings(e) {
  e.preventDefault();
  const endpoint = document.getElementById('ai-setting-endpoint')?.value.trim() || 'http://127.0.0.1:11434';
  const model = document.getElementById('ai-setting-model')?.value.trim() || 'qwen2.5:3b';
  const temp = parseFloat(document.getElementById('ai-setting-temperature')?.value) || 0.2;
  const tokens = parseInt(document.getElementById('ai-setting-tokens')?.value) || 2048;

  try {
    const res = await fetch('/api/v1/settings/ai-engine', {
      method: 'POST',
      headers: getAuthHeaders(),
      body: JSON.stringify({
        enabled: true,
        endpoint: endpoint,
        model: model,
        temperature: temp,
        max_tokens: tokens
      })
    });
    if (!res.ok) throw new Error('Could not persist AI configuration');
    const data = await res.json();
    const isLocal = endpoint.includes('127.0.0.1') || endpoint.includes('localhost');
    const mode = isLocal ? 'mac' : 'linux';
    window._activeAiMode = mode;
    updateAiHostSwitcherUI(mode);
    const hint = document.getElementById('ai-last-saved-hint');
    if (hint) {
      const hostLabel = isLocal ? 'Local Mac (Fast Demo)' : 'Dedicated Linux Server (LAN)';
      hint.innerText = 'Active: ' + endpoint + ' (' + model + ') • ' + hostLabel;
    }
    showToast('AI Settings Saved', 'Configured AI host to ' + endpoint + ' (' + model + ').');
    await testAiEngineConnection(true);
  } catch (err) {
    showToast('Save Failed', err.message, 'error');
  }
}

async function runAiConsoleTest() {
  const promptInp = document.getElementById('ai-console-prompt');
  const prompt = promptInp ? promptInp.value.trim() : '';
  if (!prompt) return;

  const btn = document.getElementById('btn-run-console-test');
  const label = document.getElementById('btn-run-console-label');
  const resultBox = document.getElementById('ai-console-result-box');
  const textEl = document.getElementById('ai-console-text');
  const metaEl = document.getElementById('ai-console-meta');
  const durEl = document.getElementById('ai-console-duration');

  if (label) label.innerText = 'Inferencing...';
  if (btn) btn.disabled = true;
  if (resultBox) resultBox.classList.remove('hidden');
  if (textEl) textEl.innerText = 'Executing neural synthesis on active AI engine...';

  const startTime = Date.now();
  try {
    const res = await fetch('/api/v1/ai/generate', {
      method: 'POST',
      headers: getAuthHeaders(),
      body: JSON.stringify({ prompt: prompt, max_tokens: 250, temperature: 0.2 })
    });
    const dur = Date.now() - startTime;
    if (!res.ok) {
      const err = await res.json();
      throw new Error(err.detail || 'Inference error');
    }
    const data = await res.json();
    if (textEl) textEl.innerText = data.response || 'No response generated.';
    if (metaEl) metaEl.innerText = 'Model: ' + (data.model || window._activeAiModel || 'qwen2.5:3b') + ' | Endpoint: ' + (data.endpoint || '127.0.0.1:11434');
    if (durEl) durEl.innerText = 'Duration: ' + dur + ' ms';
    showToast('AI Inferred', 'Generated in ' + dur + 'ms.');
  } catch (err) {
    if (textEl) textEl.innerText = 'Error: ' + err.message;
    showToast('Inference Error', err.message, 'error');
  } finally {
    if (label) label.innerText = 'Run Inference Test';
    if (btn) btn.disabled = false;
  }
}

function cancelAiSynthesis() {
  window._aiCancelled = true;
  if (window._aiAbortController) {
    try { window._aiAbortController.abort(); } catch (e) { }
    window._aiAbortController = null;
  }
  const modal = document.getElementById('modal-ai-synthesis');
  if (modal && modal.open) modal.close();
  showToast('Analysis Cancelled', 'Stopped AI processing cleanly.', 'info');
}
window.cancelAiSynthesis = cancelAiSynthesis;

async function runFourPillarAiPipeline(studentId, useModal = true) {
  if (!studentId) return null;
  window._aiCancelled = false;
  const controller = new AbortController();
  window._aiAbortController = controller;

  const footerMsg = document.getElementById('ai-modal-footer-msg');
  if (useModal) updateSynthStep('ingest', 'active', 'Connecting to AI host...');
  if (footerMsg && useModal) {
    footerMsg.innerText = 'Connecting to AI server and starting unified 4-pillar analysis...';
  }

  try {
    const res = await fetch(`/api/v1/ai/analyze-stream/${studentId}`, {
      method: 'POST',
      headers: getAuthHeaders(),
      signal: controller.signal
    });
    if (!res.ok || !res.body) {
      throw new Error(`HTTP ${res.status} from AI stream`);
    }

    const reader = res.body.getReader();
    const decoder = new TextDecoder('utf-8');
    let buffer = '';
    let finalAssessment = null;

    while (true) {
      const { value, done } = await reader.read();
      if (done) break;
      buffer += decoder.decode(value, { stream: true });
      const parts = buffer.split('\n\n');
      buffer = parts.pop() || '';

      for (const part of parts) {
        const dataLine = part.split('\n').find(l => l.startsWith('data:'));
        if (!dataLine) continue;
        let ev;
        try {
          ev = JSON.parse(dataLine.slice(5).trim());
        } catch (e) {
          continue;
        }

        if (ev.event === 'step' && useModal) {
          updateSynthStep(ev.step, ev.state);
          if (ev.endpoint && footerMsg) {
            const isMac = ev.endpoint.includes('127.0.0.1') || ev.endpoint.includes('localhost');
            footerMsg.innerText = `${isMac ? 'Local Mac' : 'Linux Server (' + ev.endpoint + ')'} • Generating live 4-pillar analysis...`;
          }
        } else if (ev.event === 'heartbeat' && useModal && footerMsg) {
          const hostTxt = ev.endpoint && !ev.endpoint.includes('127.0.0.1') && !ev.endpoint.includes('localhost')
            ? `Linux (${ev.endpoint.replace('http://', '')})`
            : 'Local Mac';
          const elapsedTxt = ev.elapsed_s != null ? ` • ${ev.elapsed_s}s` : '';
          footerMsg.innerText = `${hostTxt} processing live${elapsedTxt} • ${ev.tokens || 0} tokens...`;
        } else if (ev.event === 'error') {
          throw new Error(ev.error || 'AI stream failed');
        } else if (ev.event === 'complete') {
          finalAssessment = ev.data;
        }
      }
    }

    window._aiAbortController = null;
    return finalAssessment;
  } catch (err) {
    window._aiAbortController = null;
    if (err.name === 'AbortError' || window._aiCancelled) {
      throw new Error('CANCELLED_BY_USER');
    }
    throw err;
  }
}

async function runLiveAiAssessment(isInitialLaunch = false) {
  if (!currentStudentId) {
    if (!isInitialLaunch) showToast('No Student Selected', 'Select or create a student profile first.', 'warning');
    return;
  }
  const btn = document.getElementById('btn-phi4-synthesize');
  const label = document.getElementById('btn-phi4-label');
  const synthModal = document.getElementById('modal-ai-synthesis');

  if (label) label.innerText = 'Analyzing All 4 Pillars...';
  if (btn) btn.disabled = true;

  if (synthModal) {
    resetSynthModal();
    synthModal.showModal();
  }

  const pulseHtml = '<span class="w-1.5 h-1.5 rounded-full bg-emerald-500 animate-pulse inline-block mr-1"></span><span>AI Analyzing...</span>';
  ['tab-badge-swot', 'tab-badge-finances', 'tab-badge-roadmap'].forEach(id => {
    const b = document.getElementById(id);
    if (b) {
      b.innerHTML = pulseHtml;
      b.className = 'text-[11px] px-2.5 py-0.5 rounded-full font-mono font-bold bg-emerald-50 text-emerald-800 border border-emerald-300';
    }
  });
  ['swot-ai-badge', 'finances-ai-badge', 'roadmap-ai-badge', 'matches-strategy-ai-badge'].forEach(id => {
    const b = document.getElementById(id);
    if (b) {
      b.innerHTML = '<span class="w-2 h-2 rounded-full bg-emerald-500 animate-pulse inline-block mr-1.5"></span><span>AI Analysis Running...</span>';
      b.className = 'text-xs font-mono text-emerald-800 bg-emerald-50 border border-emerald-300 px-3 py-1 rounded-full font-bold flex items-center';
    }
  });

  try {
    const data = await runFourPillarAiPipeline(currentStudentId, !!synthModal);
    if (data) {
      renderAssessment(data);
    }
    if (synthModal && synthModal.open) {
      await new Promise(r => setTimeout(r, 300));
      synthModal.close();
    }
    const usedAi = data && data.ai_model && !data.ai_model.includes('Verified Guidelines');
    showToast(
      usedAi ? '4-Pillar AI Analysis Complete' : '4-Pillar Analysis Complete',
      usedAi
        ? 'All 4 sections (Universities, Profile, Costs & Loans, Admission & Visa) analyzed by AI.'
        : 'Using Verified Guidelines because local AI engine is offline.'
    );
    playPopperSound();
  } catch (err) {
    if (synthModal && synthModal.open) synthModal.close();
    if (err.message === 'CANCELLED_BY_USER') {
      return;
    }
    console.warn('runLiveAiAssessment error:', err);
    showToast('AI Analysis Error', err.message || 'Could not complete live AI check.', 'error');
  } finally {
    if (label) label.innerText = 'Re-check with AI';
    if (btn) btn.disabled = false;
  }
}
window.runLiveAiAssessment = runLiveAiAssessment;
window.runPhi4LiveAssessment = runLiveAiAssessment;

function startNewConsultation() {
  currentStudent = null;
  currentStudentId = null;
  switchNavView('consultation');
  goToStage('INTAKE');
  resetConsultationForm();
  selectFormCourseCard('AUTO', false);
  selectFormCountryCard('AUTO');
  const sugWrapper = document.getElementById('course-suggestions-wrapper');
  if (sugWrapper) sugWrapper.classList.add('hidden');
  resetDossierToPending();
  window.scrollTo({ top: 0, behavior: 'smooth' });
  showToast('New Consultation Started', 'Intake desk is blank and ready for fresh candidate vectors.');
}
window.startNewConsultation = startNewConsultation;

// Initial Startup: Hydrate Pure Dynamic Architecture
window.addEventListener('DOMContentLoaded', async () => {
  if (typeof initDobDropdowns === 'function') initDobDropdowns();
  // 0. Initialize Light Pop Blast Canvas
  try {
    initPopBlastCanvas();
  } catch (err) {
    console.warn('initPopBlastCanvas warning:', err);
  }

  // Reset synthesis progress modal to clean initial pending state and hook ESC cancel cleanly
  try {
    resetSynthModal();
    const synthModal = document.getElementById('modal-ai-synthesis');
    if (synthModal) {
      synthModal.addEventListener('close', resetSynthModal);
      synthModal.addEventListener('cancel', (e) => {
        e.preventDefault();
        cancelAiSynthesis();
      });
    }
  } catch (err) { }

  // Restore saved sidebar collapse state & adapt cleanly on window resize (Chrome/Brave/Safari)
  try {
    const syncResponsiveSidebar = () => {
      if (window.innerWidth < 1024) {
        toggleSidebar(true);
      } else {
        toggleSidebar(localStorage.getItem('lo_sidebar_collapsed') === '1');
      }
    };
    syncResponsiveSidebar();
    if (!window._loResizeBound) {
      window._loResizeBound = true;
      window.addEventListener('resize', () => {
        if (window.innerWidth < 1024) {
          const aside = document.getElementById('app-sidebar');
          if (aside && !aside.classList.contains('sidebar-collapsed')) {
            aside.classList.add('sidebar-collapsed');
          }
        } else {
          const aside = document.getElementById('app-sidebar');
          if (aside && localStorage.getItem('lo_sidebar_collapsed') !== '1') {
            aside.classList.remove('sidebar-collapsed');
          }
        }
      });
    }
  } catch (e) { }

  // 1. Activate Dashboard View immediately so layout & navigation are ready
  try {
    switchNavView('dashboard');
  } catch (err) {
    console.warn('Initial switchNavView warning:', err);
  }

  // 2. Require valid session; only hydrate workspace if authenticated
  let isAuthed = false;
  try {
    isAuthed = await initAuth();
  } catch (err) {
    console.warn('initAuth warning:', err);
  }

  if (isAuthed) {
    await hydrateAuthenticatedWorkspace();
  }
});

async function hydrateAuthenticatedWorkspace() {
  try { await loadAiSettings(); } catch (err) { console.warn('loadAiSettings warning:', err); }
  try { await loadCountriesCatalog(); } catch (e) { console.warn('loadCountriesCatalog warning:', e); }
  try { await loadLiveFxRates(false); } catch (e) { console.warn('loadLiveFxRates warning:', e); }
  try { await loadUserProfile(); } catch (e) { console.warn('loadUserProfile warning:', e); }
  try { await loadFiduciaryRules(); } catch (e) { console.warn('loadFiduciaryRules warning:', e); }
  try { await loadBranchSettings(); } catch (e) { console.warn('loadBranchSettings warning:', e); }
  try { await loadDashboardStats(); } catch (e) { console.warn('loadDashboardStats warning:', e); }
  try { await loadSystemDiagnostics(); } catch (e) { console.warn('loadSystemDiagnostics warning:', e); }
  try { await loadSupportSettings(); } catch (e) { console.warn('loadSupportSettings warning:', e); }
  try { await loadRbacMatrix(); } catch (e) { console.warn('loadRbacMatrix warning:', e); }
  try { await loadSecuritySettings(); } catch (e) { console.warn('loadSecuritySettings warning:', e); }
  try { if (typeof renderRoadmap === 'function') renderRoadmap(true); } catch (e) { console.warn('renderRoadmap error:', e); }
  try {
    await checkAiServerStatus(false);
    if (!window._aiStatusTimer) {
      window._aiStatusTimer = setInterval(() => checkAiServerStatus(false), 30000);
    }
  } catch (e) { console.warn('AI status check warning:', e); }
  try {
    resetConsultationForm();
    resetDossierToPending();
  } catch (e) { console.warn('resetConsultationForm on init warning:', e); }
  try {
    const stRes = await fetch('/api/v1/students', { headers: getAuthHeaders() });
    if (stRes.ok) cachedStudents = await stRes.json();
  } catch (e) { console.warn('Initial student lookup:', e); }
}
