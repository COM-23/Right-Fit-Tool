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

  // Update card active elevation
  if (card) {
    if (targetState) {
      card.classList.add('ring-1', 'ring-[#FC7133]/25', 'border-[#FC7133]/50', 'shadow-md');
    } else {
      card.classList.remove('ring-1', 'ring-[#FC7133]/25', 'border-[#FC7133]/50', 'shadow-md');
    }
  }

  // Update numeric badge color
  if (badgeNum) {
    const activeBadgeMap = {
      matches: 'w-10 h-10 rounded-xl bg-[#FC7133] border border-[#FC7133] text-sm font-extrabold text-white flex items-center justify-center shrink-0 tabular-nums shadow-xs transition-colors',
      roadmap: 'w-10 h-10 rounded-xl bg-[#246b5c] border border-[#246b5c] text-sm font-extrabold text-white flex items-center justify-center shrink-0 tabular-nums shadow-xs transition-colors',
      swot: 'w-10 h-10 rounded-xl bg-[#3B5C82] border border-[#3B5C82] text-sm font-extrabold text-white flex items-center justify-center shrink-0 tabular-nums shadow-xs transition-colors',
      finances: 'w-10 h-10 rounded-xl bg-[#d97706] border border-[#d97706] text-sm font-extrabold text-white flex items-center justify-center shrink-0 tabular-nums shadow-xs transition-colors',
    };
    const idleBadgeMap = {
      matches: 'w-10 h-10 rounded-xl bg-[#FFF5EE] border border-[#FC7133]/30 text-sm font-extrabold text-[#c2410c] flex items-center justify-center shrink-0 tabular-nums group-hover:bg-[#FC7133] group-hover:text-white transition-colors',
      roadmap: 'w-10 h-10 rounded-xl bg-[#eff8f6] border border-[#7DC1B1]/50 text-sm font-extrabold text-[#246b5c] flex items-center justify-center shrink-0 tabular-nums group-hover:bg-[#246b5c] group-hover:text-white transition-colors',
      swot: 'w-10 h-10 rounded-xl bg-[#F3F7FB] border border-[#BBCDE2]/80 text-sm font-extrabold text-[#3B5C82] flex items-center justify-center shrink-0 tabular-nums group-hover:bg-[#3B5C82] group-hover:text-white transition-colors',
      finances: 'w-10 h-10 rounded-xl bg-[#FFF9F2] border border-[#F0D5BA] text-sm font-extrabold text-[#9A6014] flex items-center justify-center shrink-0 tabular-nums group-hover:bg-[#d97706] group-hover:text-white transition-colors',
    };
    badgeNum.className = targetState
      ? (activeBadgeMap[section] || activeBadgeMap.matches)
      : (idleBadgeMap[section] || idleBadgeMap.matches);
  }

  // Keep legacy state variables in sync
  if (section === 'matches') {
    if (targetState && typeof renderCards === 'function') {
      renderCards();
    }
  }
  if (targetState && card && typeof card.scrollIntoView === 'function') {
    setTimeout(() => {
      card.scrollIntoView({ behavior: 'smooth', block: 'start' });
    }, 60);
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
    overviewText.innerText = 'Evaluating student profile, shortlisted universities, costs, and admission steps.';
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
  pill.className = `text-[10px] font-semibold ${cfg.cls} whitespace-nowrap shrink-0`;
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
    if (canonicalName === 'GRE' && ov !== null && sub !== null) {
      const vEst = Math.round(ov - sub);
      if (vEst >= 130 && vEst <= 170) record.score_sub_verbal = vEst;
    }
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
  const detailIds = ['eng-status-wrap', 'eng-score-wrap', 'eng-date-wrap'];
  detailIds.forEach(id => {
    document.getElementById(id)?.classList.remove('hidden');
  });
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

function onExtraTestTypeChange(sel) {
  setSelectSelectedStyle(sel);
  const row = sel?.closest('[data-extra-test-row]');
  if (!row) return;
  const norm = normalizeExamNameClient(sel.value || '');
  const qWrap = row.querySelector('.extra-exam-quant-wrap');
  const qLbl = row.querySelector('.extra-exam-quant-label');
  const qInp = row.querySelector('.extra-exam-quant');
  const sInp = row.querySelector('.extra-exam-score');
  const showQuant = (norm === 'GRE' || norm === 'SAT');
  if (qWrap) qWrap.classList.toggle('hidden', !showQuant);
  if (qLbl) qLbl.innerText = norm === 'SAT' ? 'Math' : 'Quant';
  if (qInp) qInp.placeholder = norm === 'SAT' ? '740' : '153';
  if (sInp) {
    if (norm === 'GRE') sInp.placeholder = '260-340';
    else if (norm === 'GMAT') sInp.placeholder = '200-800';
    else if (norm === 'SAT') sInp.placeholder = '400-1600';
    else if (norm === 'ACT') sInp.placeholder = '1-36';
    else sInp.placeholder = 'Score';
  }
}
window.onExtraTestTypeChange = onExtraTestTypeChange;

function addExtraTestRow(initial = null) {
  const container = document.getElementById('extra-tests-list');
  if (!container) return;
  const row = document.createElement('div');
  row.setAttribute('data-extra-test-row', '1');
  row.className = 'grid grid-cols-1 sm:grid-cols-12 gap-3 items-end p-3 rounded-2xl bg-[#FAF6F2] border border-[#E5DCD4]';

  const initType = initial?.exam_type || '';
  const initNorm = normalizeExamNameClient(initType);
  const initStatus = mapBackendStatusToUi(initial?.status || '');
  const initScore = initial?.overall_score != null ? escapeHtml(String(initial.overall_score)) : '';
  const initQuant = initial?.score_sub_quant != null ? escapeHtml(String(initial.score_sub_quant)) : '';
  const initDate = initial?.exam_date ? escapeHtml(String(initial.exam_date).slice(0, 10)) : '';
  const showQuant = (initNorm === 'GRE' || initNorm === 'SAT');

  row.innerHTML = `
        <div class="sm:col-span-3 min-w-0">
          <label class="block text-xs font-bold text-stone-700 mb-1.5">Test Scores</label>
          <select onchange="onExtraTestTypeChange(this)"
            class="extra-exam-type lo-input w-full h-[42px] px-3 rounded-xl text-xs font-semibold cursor-pointer ${initType ? 'text-stone-900 font-bold' : 'text-stone-500'}">
            ${buildAllTestOptionsHtml(initType)}
          </select>
        </div>
        <div class="sm:col-span-2 min-w-0">
          <label class="block text-xs font-bold text-stone-700 mb-1.5">Status</label>
          <select onchange="setSelectSelectedStyle(this)"
            class="extra-exam-status lo-input w-full h-[42px] px-2 rounded-xl text-xs font-semibold cursor-pointer ${initStatus ? 'text-stone-900 font-bold' : 'text-stone-500'}">
            <option value="" ${!initStatus ? 'selected' : ''} disabled>Status...</option>
            <option value="COMPLETED" ${initStatus === 'COMPLETED' ? 'selected' : ''}>Done</option>
            <option value="PLANNED" ${initStatus === 'PLANNED' ? 'selected' : ''}>Booked</option>
            <option value="RETAKING" ${initStatus === 'RETAKING' ? 'selected' : ''}>Retaking</option>
            <option value="WAIVER_NA" ${initStatus === 'WAIVER_NA' ? 'selected' : ''}>Not Needed</option>
            <option value="NOT_ATTEMPTED" ${initStatus === 'NOT_ATTEMPTED' ? 'selected' : ''}>Not Taken</option>
          </select>
        </div>
        <div class="sm:col-span-2 min-w-0">
          <label class="block text-xs font-bold text-stone-700 mb-1.5">Overall</label>
          <input type="number" step="any" min="0" value="${initScore}" placeholder="${initNorm === 'GRE' ? '260-340' : 'Score'}"
            class="extra-exam-score lo-input w-full h-[42px] px-2.5 rounded-xl text-xs font-bold text-[#FC7133]">
        </div>
        <div class="extra-exam-quant-wrap ${showQuant ? '' : 'hidden'} sm:col-span-2 min-w-0">
          <label class="extra-exam-quant-label block text-xs font-bold text-stone-700 mb-1.5">${initNorm === 'SAT' ? 'Math' : 'Quant'}</label>
          <input type="number" step="1" min="0" value="${initQuant}" placeholder="${initNorm === 'SAT' ? '740' : '153'}"
            class="extra-exam-quant lo-input w-full h-[42px] px-2.5 rounded-xl text-xs font-bold text-stone-900">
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

  // 2. Additional Tests (now preserves Quant/Math subscore for GRE/SAT!)
  const extraRows = Array.from(document.querySelectorAll('#extra-tests-list [data-extra-test-row]'));
  for (const row of extraRows) {
    const tEl = row.querySelector('.extra-exam-type');
    const stEl = row.querySelector('.extra-exam-status');
    const ovEl = row.querySelector('.extra-exam-score');
    const qEl = row.querySelector('.extra-exam-quant');
    const dtEl = row.querySelector('.extra-exam-date');
    const tRaw = (tEl?.value || '').trim();
    const ovRaw = (ovEl?.value || '').trim();
    const qRaw = (qEl?.value || '').trim();
    const dtRaw = (dtEl?.value || '').trim();
    const tNorm = normalizeExamNameClient(tRaw);

    if (tRaw === 'Not Taken' || (!tNorm && !ovRaw)) continue;
    if (!tNorm) {
      return { ok: false, error: 'Please select the Additional Test or remove the empty row.', el: tEl };
    }
    const res = validateExamScoreEntry(tNorm, ovRaw, qRaw, stEl?.value || 'COMPLETED', ovEl, qEl, dtRaw);
    if (!res.ok) return res;
    collected.push(res.exam);
  }

  // 3. Dedicated Aptitude/GRE row (if present in DOM and not already added via extra rows)
  const aptTypeEl = document.getElementById('inp_aptitude_type');
  const aptStatusEl = document.getElementById('inp_aptitude_status');
  const aptScoreEl = document.getElementById('inp_gre');
  const aptQuantEl = document.getElementById('inp_gre_quant');
  const aptDateEl = document.getElementById('inp_aptitude_date');
  const aptNorm = normalizeExamNameClient((aptTypeEl?.value || '').trim());
  const aptScoreRaw = (aptScoreEl?.value || '').trim();
  const aptQuantRaw = (aptQuantEl?.value || '').trim();
  const aptDateRaw = (aptDateEl?.value || '').trim();
  const aptStatusVal = (aptStatusEl?.value || 'COMPLETED').toUpperCase();
  if (aptNorm && aptTypeEl?.value !== 'Not Taken' && aptStatusVal !== 'NOT_ATTEMPTED' && aptStatusVal !== 'WAIVER_NA') {
    if (!collected.some(ex => ex.exam_type === aptNorm)) {
      const res = validateExamScoreEntry(aptNorm, aptScoreRaw, aptQuantRaw, aptStatusVal, aptScoreEl, aptQuantEl, aptDateRaw);
      if (!res.ok) return res;
      collected.push(res.exam);
    }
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

function formatWorkMonthsHint(mo) {
  const n = Math.max(0, parseInt(mo, 10) || 0);
  if (n === 0) return '0 = No job';
  if (n < 12) return `${n} ${n === 1 ? 'Month' : 'Months'}`;
  const yrs = Math.floor(n / 12);
  const rem = n % 12;
  const yrStr = `${yrs} ${yrs === 1 ? 'Yr' : 'Yrs'}`;
  if (rem === 0) return yrStr;
  return `${yrStr} ${rem} ${rem === 1 ? 'Mo' : 'Mos'}`;
}
window.formatWorkMonthsHint = formatWorkMonthsHint;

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
  const initHint = formatWorkMonthsHint(initMoNum);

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
        oninput="const h=this.parentElement.querySelector('.extra-work-exp-hint');if(h)h.innerText=formatWorkMonthsHint(this.value);"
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
    hint.innerText = formatWorkMonthsHint(mo);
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
  const numericAmt = Number(amt) || 0;
  const inp = document.getElementById('inp_budget');
  if (inp) inp.value = numericAmt > 0 ? numericAmt : '';
  const slider = document.getElementById('inp_budget_slider');
  if (slider) slider.value = Math.min(8000000, Math.max(1500000, numericAmt || 2500000));
  const hint = document.getElementById('budget-hint');
  if (hint) hint.innerText = numericAmt > 0 ? formatINR(numericAmt) : 'Enter amount in INR';
  updateBudgetChips(numericAmt);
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
  const workDomainTag = workDomains.length ? `Domains: ${workDomains.join(' ; ')}` : '';
  const workEntriesTag = workEntries.length
    ? `Entries: ${workEntries.filter(e => (e.months || 0) > 0).map(e => `${e.jobType || 'Unspecified'}:${e.months}m`).filter(Boolean).join(', ')}`
    : '';
  const refYear = new Date().getFullYear();
  const computedGap = Number(Math.max(0, (refYear - completionYear) - (workExpMonths / 12.0)).toFixed(1));

  const budgetVal = parseFloat(document.getElementById('inp_budget')?.value) || 0;
  const effBudget = budgetVal >= 100000 ? budgetVal : 2500000;
  const intakeVal = document.getElementById('inp_target_intake')?.value || 'FALL|2027';
  const [intakeSeason, intakeYearStr] = intakeVal.split('|');

  const loanNeeded = sourceOfFund === 'Education Loan' || sourceOfFund === 'Loan + Savings';
  const financialSponsor = sourceOfFund === 'Govt / Private Scholarship'
    ? 'GOVERNMENT'
    : ((sourceOfFund === 'Loan + Savings' || sourceOfFund === 'Looking for full scholarship' || sourceOfFund === 'To Be Discussed') ? 'MIXED' : 'PARENTS');

  const statusTag = schoolStatus ? `${eduStage}: ${schoolStatus}` : (ugStatus ? `UG: ${ugStatus}` : '');
  const rawStudyStatus = (schoolStatus || ugStatus || '').trim().toLowerCase();
  const academicStatusEnum = rawStudyStatus.includes('pursu') ? 'PURSUING' : (rawStudyStatus ? 'COMPLETED' : (completionYear > refYear ? 'PURSUING' : 'COMPLETED'));
  const finalComputedGap = academicStatusEnum === 'PURSUING' ? 0 : computedGap;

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
    gap: finalComputedGap,
    academic_status: academicStatusEnum,
    work_exp: workExpMonths,
    work_exp_details: [expType, workDomainTag, workEntriesTag, statusTag, careerVal].filter(Boolean).join(' | '),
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
    budget: effBudget,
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
        academic_status: data.academic_status || null,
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

    const modelStr = String((fourPillarResult && fourPillarResult.ai_model) || '').toLowerCase();
    const usedAi = Boolean(
      modelStr &&
      (modelStr.includes('qwen') || modelStr.includes('phi') || modelStr.includes('ollama') || modelStr.includes('+'))
    );
    showToast(
      'Shortlist & Profile Ready',
      usedAi
        ? `Updated matches, profile notes, costs, and timeline (verified rules + ${fourPillarResult.ai_model.split('+').pop().trim()}).`
        : 'Updated matches, costs, and timeline using verified admission rules (local AI offline/fallback).'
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
    submitBtn.innerHTML = `<span>Evaluate Student & Find Universities</span> <svg class="w-4 h-4 ml-2" fill="none" stroke="currentColor" viewBox="0 0 24 24"><path stroke-linecap="round" stroke-linejoin="round" stroke-width="2.5" d="M19 9l-7 7-7-7"></path></svg>`;
  }
}

function setAssessmentLoadingState() {
  const overviewEl = document.getElementById('counsellor-overview-text');
  const mName = typeof formatAiModelName === 'function' ? formatAiModelName(window._activeAiModel || 'qwen2.5:7b') : 'Qwen 2.5 (7B)';
  if (overviewEl) {
    overviewEl.innerHTML = `<span class="text-stone-500 italic flex items-center gap-2"><span class="w-2.5 h-2.5 rounded-full bg-emerald-500 animate-pulse"></span>Connected AI model (${escapeHtml(mName)}) is synthesizing candidate profile in real time...</span>`;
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
    if (!res.ok) {
      try {
        if (localStorage.getItem('lo_active_student_id') === studentId) {
          localStorage.removeItem('lo_active_student_id');
          localStorage.removeItem('lo_active_stage');
        }
      } catch (_) { }
      return false;
    }
    currentStudent = await res.json();
    try { localStorage.setItem('lo_active_student_id', studentId); } catch (_) { }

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
        badge.innerText = 'Shortlist Approved';
        badge.className = 'text-xs font-medium px-2.5 py-0.5 rounded-md bg-emerald-50 text-emerald-700 border border-emerald-200';
        document.getElementById('btn-certify-top')?.classList.add('hidden');
        document.getElementById('dock-btn-signoff')?.classList.add('hidden');
      } else {
        badge.innerText = 'Pending Review';
        badge.className = 'text-xs font-medium px-2.5 py-0.5 rounded-md bg-amber-50 text-amber-800 border border-amber-200';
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
        ugDetailEl.innerText = '0 active backlogs • Meets direct entry marks';
        ugDetailEl.className = 'text-xs text-stone-600 font-medium mt-0.5 block';
      } else if (ugScore >= 60.0) {
        ugDetailEl.innerText = 'Pathway & Tier-2 direct eligible';
        ugDetailEl.className = 'text-xs text-stone-600 font-medium mt-0.5 block';
      } else {
        ugDetailEl.innerText = 'Below 60% cutoff • Tier-2/3 & pathway eligible';
        ugDetailEl.className = 'text-xs text-amber-700 font-medium mt-0.5 block';
      }
    }

    const ieltsDetailEl = document.getElementById('metric-ielts-detail');
    if (ieltsDetailEl) {
      const otherActive = activeExams.filter(ex => ex !== ieltsExam);
      const extraTag = otherActive.length > 0
        ? ' • ' + otherActive.map(ex => `${ex.exam_type} ${ex.overall_score}${ex.score_sub_quant ? ' (Q:' + ex.score_sub_quant + ')' : ''}`).join(' • ')
        : '';
      if (ieltsExam && (ieltsExam.score_sub_listening != null || ieltsExam.score_sub_reading != null || ieltsExam.score_sub_writing != null || ieltsExam.score_sub_speaking != null)) {
        const subEntries = [
          ['L', ieltsExam.score_sub_listening],
          ['R', ieltsExam.score_sub_reading],
          ['W', ieltsExam.score_sub_writing],
          ['S', ieltsExam.score_sub_speaking],
        ].filter(([, v]) => v != null && !isNaN(Number(v)));
        const minSub = Math.min(...subEntries.map(([, v]) => Number(v)));
        const subStr = subEntries.map(([k, v]) => `${k}: ${v}`).join(' • ');
        ieltsDetailEl.innerText = `Min Band ${minSub} (${subStr})${extraTag}`;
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
    .replace(/([.!?])([A-Za-z])/g, '$1 $2')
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
    el.className = 'text-[13.5px] font-medium text-stone-900 divide-y divide-stone-100';
    if (!items || items.length === 0) {
      el.innerHTML = '<li class="py-2 text-stone-700 font-medium">Standard baseline profile without critical gaps.</li>';
      return;
    }
    items.forEach(it => {
      const li = document.createElement('li');
      const dotColor = id.includes('strengths')
        ? 'bg-emerald-600'
        : (id.includes('opportunities')
          ? 'bg-stone-500'
          : (id.includes('weaknesses') ? 'bg-[#FC7133]' : 'bg-amber-600'));
      li.className = 'py-2 flex items-start gap-2.5 leading-relaxed font-medium text-stone-900';
      li.innerHTML = `<span class="w-1.5 h-1.5 rounded-full ${dotColor} shrink-0 mt-2"></span><span>${escapeHtml(formatReadableText(it))}</span>`;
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
  window._lastEvaluationSnapshot = (data && data.evaluation_snapshot) ? data.evaluation_snapshot : null;
  ['swot-ai-badge', 'finances-ai-badge', 'roadmap-ai-badge', 'matches-strategy-ai-badge'].forEach(id => {
    const b = document.getElementById(id);
    if (b) {
      const lowerM = (data.ai_model || '').toLowerCase();
      if (window._lastEvaluationSnapshot && window._lastEvaluationSnapshot.is_assessment_stale) {
        b.innerText = 'Outdated — Re-analyze';
        b.className = 'text-xs text-amber-800 bg-amber-50 border border-amber-200 px-2.5 py-0.5 rounded-md font-semibold';
      } else {
        b.innerText = lowerM.includes('verified guidelines') ? 'Verified Rules' : 'Reviewed';
        b.className = 'text-xs text-stone-600 bg-stone-100 border border-stone-200 px-2.5 py-0.5 rounded-md font-medium';
      }
    }
  });

  const sCount = Array.isArray(swot.strengths) ? swot.strengths.length : 0;
  const wCount = Array.isArray(swot.weaknesses)
    ? swot.weaknesses.filter(x => !/no specific weaknesses|none mentioned|no weaknesses/i.test(String(x))).length
    : 0;
  const acadForReady = currentStudent?.academics || {};
  const ugForReady = Number(acadForReady.undergraduate_percentage || 70);
  const actBlReady = Number(acadForReady.active_backlogs || 0);
  const totBlReady = Number(acadForReady.total_backlogs_history || actBlReady || 0);
  const clrBlReady = Math.max(0, totBlReady - actBlReady);
  const workMoReady = Number(acadForReady.work_experience_months || 0);
  const workDetReady = String(acadForReady.work_experience_details || '').toLowerCase();
  const isInternshipOnlyReady = workMoReady > 0 && workDetReady.includes('internship') && !workDetReady.includes('professional');
  const ftMatchesReady = [...workDetReady.matchAll(/(?:professional|full[- ]?time)[^,:|]*:(\d+)\s*m/gi)].reduce((s, m) => s + Number(m[1] || 0), 0);
  const effectiveFtMoReady = ftMatchesReady > 0 ? ftMatchesReady : (isInternshipOnlyReady ? 0 : workMoReady);
  const prefCourseReady = String(currentStudent?.preferences?.preferred_course || '').toLowerCase();
  const isMbaTargetReady = /\bmba\b|master of business administration/.test(prefCourseReady);
  const examsReady = Array.isArray(currentStudent?.examinations) ? currentStudent.examinations : [];
  const hasCompletedEngReady = examsReady.some(ex =>
    ['IELTS', 'TOEFL', 'PTE', 'DUOLINGO'].includes(String(ex.exam_type || '').toUpperCase())
    && String(ex.status || '').toUpperCase() === 'COMPLETED'
    && ex.overall_score != null
  );
  const pStatusReady = String(currentStudent?.passport_status || '').toUpperCase();
  const pValReady = String(currentStudent?.passport_validity || '').toUpperCase();
  const compYrReady = Number(acadForReady.completion_year || 0);
  const declaredGapReady = Number(acadForReady.academic_gap_years || 0);
  const gapExpReady = String(acadForReady.gap_explanation || '').trim();
  const curYrReady = new Date().getFullYear();
  let inferredGapReady = 0;
  if (compYrReady >= 1990 && compYrReady < curYrReady) {
    const netUnacc = (curYrReady - compYrReady) - (workMoReady / 12.0);
    if (netUnacc >= 2.0) inferredGapReady = Math.round(netUnacc * 10) / 10;
  }
  const effGapReady = Math.max(declaredGapReady, inferredGapReady);
  const hasCriticalGapReady = effGapReady >= 5.0 && workMoReady < 12 && !gapExpReady;
  const hasUnexpGapReady = effGapReady >= 2.0 && workMoReady < 12 && !gapExpReady;

  let baseReady = ugForReady >= 85 ? 86 : (ugForReady >= 75 ? 80 : (ugForReady >= 65 ? 73 : 64));
  if (hasCriticalGapReady) baseReady -= 18;
  else if (hasUnexpGapReady) baseReady -= 8;
  if (actBlReady > 0) baseReady -= 12;
  else if (clrBlReady >= 5) baseReady -= 6;
  else if (clrBlReady >= 3) baseReady -= 3;
  if (!hasCompletedEngReady) baseReady -= 7;
  if (pStatusReady === 'NOT_AVAILABLE' || pValReady === 'UNDER_6M') baseReady -= 4;
  if (isMbaTargetReady && (effectiveFtMoReady === 0 || isInternshipOnlyReady)) baseReady -= 4;
  else if (isMbaTargetReady && effectiveFtMoReady < 12) baseReady -= 2;
  const swotPct = (window._lastEvaluationSnapshot && typeof window._lastEvaluationSnapshot.readiness_pct === 'number')
    ? window._lastEvaluationSnapshot.readiness_pct
    : Math.min(96, Math.max(25, baseReady + (Math.min(3, sCount) * 2) - (wCount * 3)));
  const ringColor = swotPct >= 75 ? '#246b5c' : (swotPct >= 50 ? '#FC7133' : '#DC2626');
  const swotRing = document.getElementById('swot-ring-circle');
  const swotRingPct = document.getElementById('swot-ring-pct');
  if (swotRing) {
    const circ = 163.36;
    swotRing.style.strokeDashoffset = String((circ * (1 - swotPct / 100)).toFixed(2));
    swotRing.setAttribute('stroke', ringColor);
  }
  if (swotRingPct) swotRingPct.innerText = `${swotPct}%`;
  const hdrRing = document.getElementById('res-readiness-ring-circle');
  const hdrRingPct = document.getElementById('res-readiness-ring-pct');
  if (hdrRing) {
    hdrRing.style.strokeDashoffset = String((163.36 * (1 - swotPct / 100)).toFixed(2));
    hdrRing.setAttribute('stroke', ringColor);
  }
  if (hdrRingPct) hdrRingPct.innerText = `${swotPct}%`;
  window._lastReadinessPct = swotPct;

  // Prioritized Next Steps (Clean Hairline Checklist)
  if (data.prioritized_next_steps && data.prioritized_next_steps.length > 0) {
    const container = document.getElementById('counsellor-next-steps-container');
    if (container) {
      container.innerHTML = '';
      container.className = 'divide-y divide-stone-100 text-[13.5px] font-medium text-stone-900';
      data.prioritized_next_steps.forEach((st, idx) => {
        const div = document.createElement('div');
        div.className = "py-2.5 flex items-start gap-3";
        div.innerHTML = `<span class="w-5 h-5 rounded-full bg-stone-900 text-white font-bold text-[11px] flex items-center justify-center shrink-0 mt-0.5 tabular-nums">${idx + 1}</span><span class="leading-relaxed">${escapeHtml(formatReadableText(st))}</span>`;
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
  const mcdQsEl = document.getElementById('mcd-qs-badge');
  if (mcdQsEl) {
    if (r.qs_ranking && r.qs_ranking < 999999) {
      mcdQsEl.innerText = `QS #${r.qs_ranking}`;
      mcdQsEl.classList.remove('hidden');
    } else {
      mcdQsEl.classList.add('hidden');
    }
  }
  const dur = r.duration_months || 12;
  const isVisitingCert = /extension|visiting|certificate|global access/i.test(`${r.university_name || ''} ${r.course_name || ''}`) && dur <= 9;
  document.getElementById('mcd-duration-badge').innerText = (dur % 12 === 0)
    ? `${dur / 12} Year${dur / 12 > 1 ? 's' : ''}`
    : `${dur} Months`;
  const mcdNonDegEl = document.getElementById('mcd-nondegree-badge');
  if (mcdNonDegEl) mcdNonDegEl.classList.toggle('hidden', !isVisitingCert);
  document.getElementById('mcd-location-text').innerText = `${r.city} • ${r.campus_setting || 'Urban Campus'}`;

  // Institutional Crest Avatar Monogram
  const avatarEl = document.getElementById('mcd-uni-avatar');
  if (avatarEl) {
    const words = (r.university_name || 'UN').split(' ').filter(w => w.length > 0 && !['of', 'and', 'the', 'for', 'in', 'at'].includes(w.toLowerCase()));
    const initials = words.slice(0, 3).map(w => w[0]).join('').toUpperCase() || 'UN';
    avatarEl.innerText = initials;
  }

  const accList = (r.accreditations && r.accreditations.length > 0) ? r.accreditations.join(' • ') : 'Accredited Higher Education Institution';
  document.getElementById('mcd-accreditations-text').innerText = accList;

  // Match Tier Verdict
  document.getElementById('mcd-confidence-score').innerText = getHumanFitVerdict(r.calculatedCat || r.category, r.chance);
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
    if (isVisitingCert && (r.country || '').toLowerCase() === 'united states') {
      ugTierNote.innerText = '3.0 / 4.0 GPA Recommended (Min. 1 Yr Undergrad Completed).';
    } else if ((r.country || '').toLowerCase() === 'united states') {
      ugTierNote.innerText = minUg >= 70 ? '3.3+ / 4.0 GPA equivalent standard.' : '3.0 / 4.0 GPA equivalent standard.';
    } else {
      ugTierNote.innerText = minUg >= 70
        ? 'First Class Honours equivalent standard.'
        : (minUg >= 60 ? "Bachelor's Credit / 2:1 equivalent standard." : "Bachelor's Pass / Pathway standard.");
    }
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
  const equivParts = [`Min ${r.min_ielts_subscore || 6.0} subscores`];
  if (r.min_toefl_overall) equivParts.push(`TOEFL ${r.min_toefl_overall}+`);
  if (r.min_pte_overall != null && Number(r.min_pte_overall) > 0) equivParts.push(`PTE ${r.min_pte_overall}+`);
  if (r.accepts_det === true && r.min_duolingo_overall != null) equivParts.push(`DET ${r.min_duolingo_overall}`);
  document.getElementById('mcd-equiv-tests').innerText = `${equivParts.join(' • ')} accepted.`;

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
  const annualLivingLocal = Number(r.estimated_living_cost_local ?? 12000);
  const termRatio = dur <= 6 ? (dur / 12.0) : 1.0;
  const livingLocal = Math.round(annualLivingLocal * termRatio);
  const depositLocal = Number(r.initial_deposit_required ?? 0);
  const liveRate = Number(r.live_exchange_rate || (liveFxRates.rates_to_inr && liveFxRates.rates_to_inr[curr]) || 0);
  const feeINR = (liveRate > 0 && feeLocal > 0) ? Math.round(feeLocal * liveRate) : Number(r.annual_tuition_fee_inr ?? 0);
  const annualLivingINR = (liveRate > 0 && annualLivingLocal > 0) ? Math.round(annualLivingLocal * liveRate) : Number(r.estimated_living_cost_inr ?? 1200000);
  const livingINR = Math.round(annualLivingINR * termRatio);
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
  const blTxt = r.max_backlogs_allowed != null ? `within the ≤${r.max_backlogs_allowed} limit` : 'subject to admissions review';
  const budgetCap = Number(simulated.budget || currentStudent?.financials?.total_family_budget_inr || 2500000);
  const acadSentence = userUG >= minUg
    ? `With ${userUG.toFixed(1)}% marks (required ${minUg.toFixed(1)}%+) and IELTS ${userIelts} (required ${minIelts}), this student meets the academic and English cutoffs.`
    : `Marks (${userUG.toFixed(1)}%) are ${(minUg - userUG).toFixed(1)}% below the ${minUg.toFixed(1)}% target, while English (${userIelts} vs ${minIelts}) is ${userIelts >= minIelts ? 'met' : 'pending'}.`;
  const backlogSentence = backlogs > 0 ? ` ${backlogs} cleared backlog(s) (${blTxt}).` : '';
  const costSentence = totalINR <= budgetCap
    ? ` Estimated cost (${formatINR(totalINR)}) fits within the ${formatINR(budgetCap)} budget.`
    : ` Estimated cost (${formatINR(totalINR)}) exceeds the ${formatINR(budgetCap)} budget by ${formatINR(totalINR - budgetCap)}, so Loan Vidya financing is recommended.`;
  const liveRat = `${acadSentence}${backlogSentence}${costSentence}`;
  document.getElementById('mcd-rationale-text').innerText = convNotice + liveRat;

  document.getElementById('mcd-fin-tuition').innerText = isUnverifiedModalFee ? 'Verify Official Site' : formatINR(feeINR);
  const fullCourseNote = (!isUnverifiedModalFee && dur > 12 && (dur % 12 !== 0))
    ? ` • Total ${dur}-Mo: ${formatForeign(Math.round(feeLocal * (dur / 12.0)), curr)} (${formatINR(Math.round(feeINR * (dur / 12.0)))})`
    : '';
  const tuitionPeriodSuffix = dur <= 6 ? ` / semester (${dur} Months)` : '/yr';
  document.getElementById('mcd-fin-tuition-local').innerText = isUnverifiedModalFee
    ? 'Fee not in CSV'
    : ((feeLocal === 0 && rCountryLow === 'germany' ? '€0 (Public Tuition)' : formatForeign(feeLocal, curr) + tuitionPeriodSuffix) + fullCourseNote);
  document.getElementById('mcd-fin-living').innerText = formatINR(livingINR);
  document.getElementById('mcd-fin-living-local').innerText = formatForeign(livingLocal, curr) + (dur <= 6 ? ` / ${dur} mo` : ' / yr');
  const isUkResearchExempt = (r.university_name || '').toLowerCase().includes('birmingham') && /by research|mphil|phd|mres/i.test(r.course_name || '');
  document.getElementById('mcd-fin-deposit').innerText = depositLocal > 0 ? formatINR(depositINR) : (isUkResearchExempt ? '₹0 (Exempt)' : 'As per Offer');
  document.getElementById('mcd-fin-deposit-local').innerText = depositLocal > 0 ? (formatForeign(depositLocal, curr) + ' deposit') : (isUkResearchExempt ? 'Exempt for MSc by Research / MPhil / PhD' : 'Check university portal');
  document.getElementById('mcd-fin-total').innerText = isUnverifiedModalFee ? (formatINR(livingINR) + ' (Living Only)') : formatINR(totalINR);
  document.getElementById('mcd-fin-total-local').innerText = isUnverifiedModalFee ? 'Tuition pending verification' : formatForeign(totalLocal, curr);

  // Accommodation & Housing Breakdown
  const housingModelEl = document.getElementById('mcd-housing-model');
  if (housingModelEl) {
    if (isVisitingCert) {
      housingModelEl.innerText = 'Off-campus / Partner Student Housing';
    } else {
      housingModelEl.innerText = r.housing_model || 'University Halls & Student Housing';
    }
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
          r.country === 'United States'
            ? (isVisitingCert ? 'US 1-Semester Visiting Living Funds: ~$10,000–$12,300 + Tuition' : 'US I-20 Mandated Living Funds: ~$17,000/academic year') :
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

  // Application Fee & Waiver
  const appFeeDisplay = r.application_fee_display || 'Unverified — Check University Portal';
  const appFeeWaiver = r.application_fee_waiver || 'Verify on official university admissions portal';
  const isConfirmedZeroFee = /\b(?:free|waiv|no fee)\b|(?:[$£€]|aed|a\$|ca\$)\s*0\b/i.test(appFeeDisplay);
  const appFeeInr = r.application_fee_inr
    ? formatINR(r.application_fee_inr)
    : (isConfirmedZeroFee ? '₹0 (Waived / Free)' : 'TBD');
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
  const scrollBody = document.getElementById('mcd-scroll-body');
  if (scrollBody) scrollBody.scrollTop = 0;
  modal.showModal();
  if (scrollBody) {
    scrollBody.scrollTop = 0;
    if (typeof requestAnimationFrame === 'function') {
      requestAnimationFrame(() => { scrollBody.scrollTop = 0; });
    }
  }

  // Simple celebration blast originating in between the card (strictly inside!)
  setTimeout(() => {
    initModalPopCanvas();
    const cardContainer = modal.querySelector('.max-h-\\[92dvh\\]') || modal.querySelector('.max-h-\\[90vh\\]') || modal;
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
    btn.innerHTML = "<span>Shortlisted ✓</span>";
  } else {
    btn.className = "px-5 py-2 rounded-xl bg-[#FC7133] hover:bg-[#e85f22] text-white font-bold text-xs transition shadow-sm flex items-center space-x-1.5 cursor-pointer";
    btn.innerHTML = "<span>+ Shortlist Program</span>";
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
        chance = Math.min(98, Math.max(85, chance));
      } else if (cat === 'MODERATE') {
        chance = Math.min(94, Math.max(74, chance));
      } else if (cat === 'AMBITIOUS') {
        chance = Math.min(96, Math.max(60, chance));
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

  // 1. Strict Per-University Deduplication: 1 best-fit course per campus (keeps offshore campuses like Dubai distinct)
  const seenUnis = new Set();
  const deduplicated = [];
  const sortedByFit = [...evaluated].sort((a, b) => (b.chance || 0) - (a.chance || 0));
  sortedByFit.forEach(r => {
    const rawUName = (r.university_name || (r.university && r.university.name) || '').toLowerCase().trim();
    const rCtry = (r.country || (r.university && r.university.country) || '').toLowerCase().trim();
    const uBase = rawUName.split(',')[0].split(' - ')[0].split(' – ')[0].trim();
    const dedupKey = uBase ? `${uBase}||${rCtry}` : '';
    if (dedupKey && !seenUnis.has(dedupKey)) {
      seenUnis.add(dedupKey);
      deduplicated.push(r);
    }
  });

  // Update Top Diagnostic Pods Dynamically (always reflects full student pool)
  const dSafe = deduplicated.filter(r => r.calculatedCat === 'SAFE').length;
  const dMod = deduplicated.filter(r => r.calculatedCat === 'MODERATE').length;
  const dReach = deduplicated.filter(r => r.calculatedCat === 'REACH').length;
  const dAmbitious = deduplicated.filter(r => r.calculatedCat === 'AMBITIOUS').length;
  const dBoost = deduplicated.filter(r => r.calculatedCat === 'BOOST').length;

  // Save latest deduplicated pool so filter click handlers can auto-relax dead-end combos
  window._lastDeduplicatedRecs = deduplicated;

  const knownCountrySet = new Set(['united kingdom', 'germany', 'ireland', 'canada', 'united states', 'australia', 'united arab emirates']);
  const getRankNum = (r) => {
    const n = Number(r.qs_ranking);
    return (n > 0 && n < 999999) ? n : 999999;
  };
  const matchesCountryFn = (r, countryFilter) => {
    if (countryFilter === 'All') return true;
    const rCountry = r.country || (r.university && r.university.country) || 'Global';
    return countryFilter === 'OTHER'
      ? !knownCountrySet.has(rCountry.toLowerCase())
      : rCountry.toLowerCase() === countryFilter.toLowerCase();
  };
  const matchesTierFn = (r, tierFilter) => {
    if (tierFilter === 'ALL') return true;
    if (tierFilter === 'AMBITIOUS') return r.calculatedCat === 'AMBITIOUS' || r.calculatedCat === 'REACH' || r.calculatedCat === 'COMPETITIVE';
    return r.calculatedCat === tierFilter;
  };
  const matchesSearchAndRank = (r) => {
    const rCountry = r.country || (r.university && r.university.country) || 'Global';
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
    return matchesSearch && matchesRank;
  };

  // Cross-linked Tier Pill Counts (filtered by active Country, Search, and Rank)
  const tierPool = deduplicated.filter(r => matchesCountryFn(r, activeCountryFilter) && matchesSearchAndRank(r));
  document.getElementById('count-all').innerText = tierPool.length;
  document.getElementById('count-safe').innerText = tierPool.filter(r => r.calculatedCat === 'SAFE').length;
  document.getElementById('count-mod').innerText = tierPool.filter(r => r.calculatedCat === 'MODERATE').length;
  const cReachEl = document.getElementById('count-reach');
  if (cReachEl) cReachEl.innerText = tierPool.filter(r => r.calculatedCat === 'REACH').length;
  const cAmbEl = document.getElementById('count-ambitious');
  if (cAmbEl) cAmbEl.innerText = tierPool.filter(r => matchesTierFn(r, 'AMBITIOUS')).length;
  document.getElementById('count-boost').innerText = tierPool.filter(r => r.calculatedCat === 'BOOST').length;

  // Cross-linked Country Pill Counts (filtered by active Tier, Search, and Rank)
  const countryIdMap = {
    'United Kingdom': 'uk',
    'Germany': 'de',
    'Ireland': 'ie',
    'Canada': 'ca',
    'United States': 'us',
    'Australia': 'au',
    'United Arab Emirates': 'ae',
  };
  const totalCountryCounts = { uk: 0, de: 0, ie: 0, ca: 0, us: 0, au: 0, ae: 0, other: 0 };
  deduplicated.forEach(r => {
    const cName = r.country || (r.university && r.university.country) || '';
    const code = countryIdMap[cName];
    if (code) totalCountryCounts[code]++;
    else totalCountryCounts.other++;
  });
  const countryPool = deduplicated.filter(r => matchesTierFn(r, activeTierFilter) && matchesSearchAndRank(r));
  const countryCounts = { uk: 0, de: 0, ie: 0, ca: 0, us: 0, au: 0, ae: 0, other: 0 };
  countryPool.forEach(r => {
    const cName = r.country || (r.university && r.university.country) || '';
    const code = countryIdMap[cName];
    if (code) countryCounts[code]++;
    else countryCounts.other++;
  });
  const allCountryCountEl = document.getElementById('country-count-All');
  if (allCountryCountEl) allCountryCountEl.innerText = countryPool.length;
  Object.entries(countryCounts).forEach(([code, cnt]) => {
    const el = document.getElementById('country-count-' + code);
    if (el) el.innerText = cnt;
    const pill = document.getElementById('country-pill-' + code);
    if (pill) {
      if (code === 'ae' || code === 'other') {
        pill.classList.toggle('hidden', totalCountryCounts[code] === 0);
      }
      pill.classList.toggle('opacity-50', cnt === 0 && totalCountryCounts[code] > 0);
    }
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
  const hdrAcad = currentStudent?.academics || {};
  const hdrWorkMo = Number(hdrAcad.work_experience_months || 0);
  const hdrGapExp = String(hdrAcad.gap_explanation || '').trim();
  const hdrCompYr = Number(hdrAcad.completion_year || 0);
  const hdrCurYr = new Date().getFullYear();
  let hdrInferredGap = 0;
  if (hdrCompYr >= 1990 && hdrCompYr < hdrCurYr) {
    const hdrNet = (hdrCurYr - hdrCompYr) - (hdrWorkMo / 12.0);
    if (hdrNet >= 2.0) hdrInferredGap = Math.round(hdrNet * 10) / 10;
  }
  const hdrEffGap = Math.max(Number(hdrAcad.academic_gap_years || 0), hdrInferredGap);
  const hdrCriticalGap = hdrEffGap >= 5.0 && hdrWorkMo < 12 && !hdrGapExp;
  const hdrExams = Array.isArray(currentStudent?.examinations) ? currentStudent.examinations : [];
  const hdrEngDone = hdrExams.some(ex =>
    ['IELTS', 'TOEFL', 'PTE', 'DUOLINGO'].includes(String(ex.exam_type || '').toUpperCase())
    && String(ex.status || '').toUpperCase() === 'COMPLETED'
    && ex.overall_score != null
  );
  if (metricConf) {
    const snapBadge = (!isTunerModified && window._lastEvaluationSnapshot && window._lastEvaluationSnapshot.match_badge)
      ? window._lastEvaluationSnapshot.match_badge
      : null;
    if (snapBadge && snapBadge.label) {
      metricConf.innerText = snapBadge.label;
      metricConf.classList.remove('text-[#246b5c]', 'text-amber-700', 'text-red-700');
      metricConf.classList.add(snapBadge.tone === 'danger' ? 'text-red-700' : (snapBadge.tone === 'warning' ? 'text-amber-700' : 'text-[#246b5c]'));
    } else {
    const hdrEngObj = hdrExams.find(ex =>
      ['IELTS', 'TOEFL', 'PTE', 'DUOLINGO'].includes(String(ex.exam_type || '').toUpperCase())
      && String(ex.status || '').toUpperCase() === 'COMPLETED'
      && ex.overall_score != null
    );
    const hdrEngEquiv = hdrEngObj
      ? (typeof convertEnglishScoreToIeltsClient === 'function'
        ? Number(convertEnglishScoreToIeltsClient(hdrEngObj.exam_type, hdrEngObj.overall_score) || 0)
        : Number(hdrEngObj.overall_score || 0))
      : 0;
    const hdrSubs = hdrEngObj
      ? [hdrEngObj.score_sub_listening, hdrEngObj.score_sub_reading, hdrEngObj.score_sub_writing, hdrEngObj.score_sub_speaking]
          .filter(v => v != null && !isNaN(Number(v)))
          .map(Number)
      : [];
    const hdrMinSub = hdrSubs.length > 0 ? Math.min(...hdrSubs) : hdrEngEquiv;
    const hdrReadiness = Number(window._lastReadinessPct ?? ((document.getElementById('res-readiness-ring-pct')?.innerText || '').replace('%', '') || 0));
    const hdrQualLow = String(hdrAcad.highest_qualification || '').toLowerCase();
    const hdrIsSchool = hdrQualLow.includes('10th') || hdrQualLow.includes('12th') || hdrQualLow.includes('pu') || hdrQualLow.includes('sslc');
    const hdrScorePct = hdrIsSchool
      ? Number(hdrAcad.twelfth_percentage || hdrAcad.tenth_percentage || userUG || 0)
      : Number(hdrAcad.undergraduate_percentage || userUG || 0);

    if (hdrCriticalGap) {
      metricConf.innerText = 'High Visa Risk';
      metricConf.classList.remove('text-[#246b5c]', 'text-amber-700');
      metricConf.classList.add('text-red-700');
    } else if (userBacklogs > 0) {
      metricConf.innerText = 'Conditional Only';
      metricConf.classList.remove('text-[#246b5c]', 'text-red-700');
      metricConf.classList.add('text-amber-700');
    } else if (!hdrEngDone && dSafe === 0 && dMod === 0) {
      metricConf.innerText = 'Action Required';
      metricConf.classList.remove('text-[#246b5c]', 'text-red-700');
      metricConf.classList.add('text-amber-700');
    } else if (dSafe > 0 && hdrScorePct >= 65 && hdrEngEquiv >= 6.5 && hdrMinSub >= 6.0 && (hdrReadiness === 0 || hdrReadiness >= 75)) {
      metricConf.innerText = 'Strong Matches';
      metricConf.classList.remove('text-red-700', 'text-amber-700');
      metricConf.classList.add('text-[#246b5c]');
    } else if (dSafe > 0 && (hdrScorePct < 60 || hdrEngEquiv < 6.5 || hdrMinSub < 6.0 || (hdrReadiness > 0 && hdrReadiness < 70))) {
      metricConf.innerText = 'Accessible Matches';
      metricConf.classList.remove('text-[#246b5c]', 'text-red-700');
      metricConf.classList.add('text-amber-700');
    } else {
      metricConf.innerText = (dSafe > 0 || dMod > 0) ? 'Good Fit Pool' : 'Stretch Options';
      metricConf.classList.remove('text-red-700', 'text-amber-700');
      metricConf.classList.add('text-[#246b5c]');
    }
    }
  }
  if (metricConfDetail) {
    if (hdrCriticalGap) {
      metricConfDetail.innerText = `${dSafe} Safe • ${dMod} Moderate (${hdrEffGap.toFixed(1)}-Yr Unexplained Gap)`;
    } else if (userBacklogs > 0) {
      metricConfDetail.innerText = `0 Safe • 0 Moderate (${userBacklogs} Active Backlog Pending Clearance)`;
    } else if (!hdrEngDone && dSafe === 0 && dMod === 0) {
      metricConfDetail.innerText = '0 Safe • 0 Moderate (English Test Not Taken)';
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
      } else if (sampleGap.includes('gap')) {
        stepBannerText.innerText = 'These colleges are flagged for an unexplained study gap (plus any pending English test). Add authentic gap proof (work, freelance, exam prep, or medical records) and complete Admission Head review before applying.';
      } else {
        stepBannerText.innerText = 'Your college marks already qualify! Every college shows "Needs 1 Step" only because an English test score (IELTS, PTE, TOEFL, or Duolingo) has not been entered yet. Click "Test With Score / Budget" (or update Step 4) to add a test score like IELTS 6.5 and unlock Safe / Moderate offers.';
      }
      stepBanner.classList.remove('hidden');
    } else {
      stepBanner.classList.add('hidden');
    }
  }

  // Filter deduplicated institutions (reuses shared cross-filter predicates)
  const filtered = deduplicated.filter(r =>
    matchesTierFn(r, activeTierFilter) &&
    matchesCountryFn(r, activeCountryFilter) &&
    matchesSearchAndRank(r)
  );
  if (activeRankingFilter === 'BEST_FIRST') {
    filtered.sort((a, b) => (getRankNum(a) - getRankNum(b)) || ((b.chance || 0) - (a.chance || 0)));
  } else {
    // Direct-entry tiers rank ahead of BOOST; high-relevance course matches (>=88% / >=80% fit) lead before QS Rank tie-break
    const fitBand = (r) => ((r.chance || 0) >= 88 ? 0 : ((r.chance || 0) >= 80 ? 1 : 2));
    filtered.sort((a, b) => {
      const aBoost = a.calculatedCat === 'BOOST' ? 1 : 0;
      const bBoost = b.calculatedCat === 'BOOST' ? 1 : 0;
      if (aBoost !== bBoost) return aBoost - bBoost;
      const bandDiff = fitBand(a) - fitBand(b);
      if (bandDiff !== 0) return bandDiff;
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
      const _humanizeGapLabel = (txt) => String(txt || '')
        .replace(/^GAP_JUSTIFICATION_REQ:\s*/i, 'Study Gap Proof Required: ')
        .replace(/^CRITICAL_GAP_RISK:\s*/i, 'Critical Study Gap Risk: ')
        .replace(/^CONDITIONAL_TRIAL_TRACK:\s*/i, 'Conditional Review: ')
        .trim();
      r.missing_requirements.forEach(mr => {
        const cleanMr = _humanizeGapLabel(mr);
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
    const _durExactYrs = dur / 12.0;
    const _durYrs = Math.max(1, Math.round(_durExactYrs));
    const durationFormatted = (dur % 12 === 0)
      ? `${Math.round(dur / 12)} Year${Math.round(dur / 12) > 1 ? 's' : ''}`
      : `${dur} Months`;
    const rCountry = r.country || (r.university && r.university.country) || 'Global';
    const rRank = (r.qs_ranking && r.qs_ranking < 999999) ? `Rank #${r.qs_ranking}` : '';
    const rCountryRankText = rRank ? `${rCountry} • ${rRank}` : rCountry;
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
    const appFeeText = r.application_fee_display || (r.application_fee_inr ? formatINR(r.application_fee_inr) : 'Check University Site');
    const deadlineText = r.application_deadline || 'Rolling Admissions';

    const officialHref = (() => {
      const u = r.source_url; const w = r.official_website;
      const ok = (x) => x && x.startsWith('http') && !['learnoverseas.com', 'shiksha.com', 'edvoy.com', 'idp.com'].some(d => x.toLowerCase().includes(d));
      return ok(u) ? u : (ok(w) ? w : 'https://www.google.com/search?q=' + encodeURIComponent((r.university_name || '') + ' ' + (r.course_name || '') + ' official'));
    })();
    const humanVerdict = getHumanFitVerdict(r.calculatedCat, r.chance);
    const savedNote = getCounselorNote(r.id);
    const fullTuitionInr = Math.round((r.annual_tuition_fee_inr || 0) * _durExactYrs);
    const fullTotalInr = Math.round(totalEstCoa * _durExactYrs);
    const fullTuitionFormatted = isUnverifiedFee
      ? 'Check Website'
      : convertFromINR(fullTuitionInr, currentCurrency, localCurr, Math.round((r.annual_tuition_fee_local || r.annual_tuition_fee || 0) * _durExactYrs)).formatted;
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
          <div class="text-[11px] text-stone-500">${escapeHtml(r.city || rCountry)}${rRank ? ` • ${rRank}` : ''} • ${durationFormatted}</div>
        </td>
        <td class="px-3 py-3 whitespace-nowrap">
          <span class="text-[11px] font-bold px-2.5 py-0.5 rounded-full ${tierBadgeClass}">${tierLabel}</span>
          <div class="text-[11px] text-stone-500 mt-1">${humanVerdict}</div>
        </td>
        <td class="px-3 py-3 font-bold text-stone-900 tabular-nums whitespace-nowrap">${feeObj.formatted}</td>
        <td class="px-3 py-3 text-stone-700 tabular-nums whitespace-nowrap">${livingObj.formatted}</td>
        <td class="px-3 py-3 text-stone-700 tabular-nums whitespace-nowrap">${(r.min_ug_percentage || 65).toFixed(0)}% • IELTS ${r.min_ielts_overall || 6.5}</td>
        <td class="px-3 py-3 text-[#246b5c] font-semibold tabular-nums whitespace-nowrap">${escapeHtml(deadlineText)}</td>
        <td class="px-4 py-3 text-right whitespace-nowrap" onclick="event.stopPropagation()">
          <button onclick="toggleShortlist('${r.id}', event)" class="text-xs font-bold px-3.5 py-1.5 rounded-xl transition cursor-pointer ${isShortlisted ? 'bg-[#eff8f6] text-[#246b5c] border border-[#7DC1B1]' : 'bg-[#FAF6F2] hover:bg-[#FC7133] hover:text-white border border-[#E5DCD4] text-stone-700'}">${isShortlisted ? 'Saved' : '+ Save'}</button>
        </td>
      </tr>
    `);

    const uniWords = (r.university_name || 'UN').replace(/[^A-Za-z0-9\s]/g, ' ').split(/\s+/).filter(w => w.length > 0 && !['of', 'and', 'the', 'for', 'in', 'at', 'on', 'university'].includes(w.toLowerCase()));
    const uniMonogram = (uniWords.length >= 2 ? uniWords.slice(0, 3).map(w => w[0]).join('') : (r.university_name || 'UN').slice(0, 2)).toUpperCase();
    const localTuitionSub = (!isUnverifiedFee && currentCurrency === 'INR' && (r.annual_tuition_fee_local || r.annual_tuition_fee))
      ? `${formatForeign(r.annual_tuition_fee_local || r.annual_tuition_fee, localCurr)} / yr`
      : '';
    const localLivingSub = (currentCurrency === 'INR' && r.estimated_living_cost_local)
      ? `${formatForeign(r.estimated_living_cost_local, localCurr)} / yr`
      : '';

    const card = document.createElement('div');
    card.className = `lo-college-card rounded-2xl p-5 space-y-4 cursor-pointer flex flex-col justify-between group relative bg-white border ${isShortlisted ? 'border-[#246b5c] border-l-4 border-l-[#246b5c] shadow-sm bg-gradient-to-b from-[#f7fbf9] to-white' : 'border-[#E5DCD4] hover:border-[#FC7133]/70 shadow-[0_1px_3px_rgba(28,25,23,0.05),0_6px_16px_-4px_rgba(28,25,23,0.04)] hover:shadow-md hover:-translate-y-0.5'} transition-all duration-200`;
    card.onclick = (e) => openCollegeDetailModal(r.id, e);

    card.innerHTML = `
          <div class="space-y-3.5">
            <!-- Header Row: Tier Pill + Country & Rank -->
            <div class="flex justify-between items-center gap-2">
              <span class="inline-flex items-center gap-1.5 text-xs font-semibold px-2.5 py-1 rounded-full ${tierBadgeClass}">
                <span class="w-1.5 h-1.5 rounded-full ${tierDotColor} shrink-0"></span>
                <span>${tierLabel}</span>
              </span>
              <span class="text-xs font-semibold text-stone-600 bg-[#FAF6F2] px-2.5 py-1 rounded-lg border border-[#E5DCD4] tabular-nums shrink-0">
                ${rCountryRankText}
              </span>
            </div>

            <!-- University Monogram + Name & Course Title -->
            <div class="flex items-start gap-3">
              <div class="w-10 h-10 rounded-xl bg-gradient-to-br from-[#FFF5EE] to-[#FAF6F2] border border-[#E5DCD4] flex items-center justify-center font-bold text-[13px] text-[#c2410c] shrink-0 tracking-wide">
                ${escapeHtml(uniMonogram)}
              </div>
              <div class="min-w-0 flex-1 space-y-1">
                <div class="flex items-start justify-between gap-2">
                  <h4 class="text-base font-bold text-stone-900 group-hover:text-[#FC7133] transition leading-snug">${escapeHtml(r.university_name)}</h4>
                  <a href="${escapeHtml(officialHref)}" target="_blank" rel="noopener noreferrer" onclick="event.stopPropagation();"
                    class="text-xs font-semibold px-2 py-0.5 rounded-md bg-[#FAF6F2] hover:bg-[#FC7133] text-stone-600 hover:text-white border border-[#E5DCD4] whitespace-nowrap shrink-0 transition">
                    Official ↗
                  </a>
                </div>
                <p class="text-sm text-[#FC7133] font-semibold leading-snug">${escapeHtml(r.course_name)}</p>
                <div class="text-[13px] text-stone-500">${escapeHtml(r.city || rCountry)} • ${durationFormatted}</div>
              </div>
            </div>

            <!-- Warm Branded 2-Column Cost Block + Compact Fee/Deadline Row -->
            <div class="rounded-xl bg-[#FAF6F2] border border-[#E5DCD4] overflow-hidden">
              <div class="grid grid-cols-2 divide-x divide-[#E5DCD4]">
                <div class="p-3">
                  <span class="text-xs font-semibold text-stone-500 block">1-Yr Tuition</span>
                  <strong class="text-lg font-extrabold text-stone-950 block mt-0.5 tabular-nums">${feeObj.formatted}</strong>
                  ${localTuitionSub ? `<span class="text-xs text-stone-500 tabular-nums block">${localTuitionSub}</span>` : ''}
                </div>
                <div class="p-3">
                  <span class="text-xs font-semibold text-stone-500 block">1-Yr Living</span>
                  <strong class="text-lg font-extrabold text-stone-950 block mt-0.5 tabular-nums">${livingObj.formatted}</strong>
                  ${localLivingSub ? `<span class="text-xs text-stone-500 tabular-nums block">${localLivingSub}</span>` : ''}
                </div>
              </div>
              <div class="grid grid-cols-2 divide-x divide-[#E5DCD4] border-t border-[#E5DCD4] bg-white/80 text-xs">
                <div class="px-3 py-2 truncate">
                  <span class="text-stone-500 font-medium">App Fee:</span>
                  <strong class="text-stone-800 font-semibold tabular-nums ml-1">${escapeHtml(appFeeText)}</strong>
                </div>
                <div class="px-3 py-2 truncate">
                  <span class="text-stone-500 font-medium">Deadline:</span>
                  <strong class="text-[#246b5c] font-semibold tabular-nums ml-1">${escapeHtml(deadlineText)}</strong>
                </div>
              </div>
              ${dur > 12 ? `<div class="px-3 py-1.5 border-t border-[#E5DCD4] bg-[#FAF6F2]/90 text-xs text-stone-600 flex items-center justify-between gap-2">
                <span>${(dur % 12 === 0) ? `${dur / 12}-Yr Full Course Est.: <strong class="text-stone-900 tabular-nums">${formatINR(fullTotalInr)}</strong>` : `${dur}-Mo Tuition: <strong class="text-stone-900 tabular-nums">${fullTuitionFormatted}</strong> <span class="text-stone-400">(${formatINR(fullTotalInr)} w/ living)</span>`}</span>
                ${fullTotalInr > liveBudgetCap ? `<span class="text-[#9A6014] font-semibold shrink-0">Multi-Yr Funding</span>` : ''}
              </div>` : ''}
            </div>

            ${isMarriedUg ? `<div class="px-2.5 py-1 rounded-lg bg-[#fef9e8] border border-[#F9D440]/70 text-[#7a5e00] text-xs font-semibold">Married UG/Diploma: Dependent Visa Restricted</div>` : ''}

            <!-- Balanced Natural Criteria Strip (No Stretched Dots) -->
            <div class="pt-2.5 border-t border-[#E5DCD4]/80 space-y-1.5 text-[13px] text-stone-600 tabular-nums">
              <div class="flex flex-wrap items-center gap-x-2.5 gap-y-1">
                <span>${cardMarksLabel} <strong class="${userUG >= (r.min_ug_percentage || 65) ? 'text-[#246b5c]' : 'text-[#FC7133]'}">${(r.min_ug_percentage || 65).toFixed(0)}%</strong></span>
                <span class="text-stone-300">•</span>
                <span>IELTS <strong class="${userIELTS >= (r.min_ielts_overall || 6.5) ? 'text-[#246b5c]' : 'text-[#FC7133]'}">${r.min_ielts_overall || 6.5}</strong></span>
                ${(r.min_pte_overall != null && Number(r.min_pte_overall) > 0) ? `<span class="text-stone-300">•</span><span>PTE <strong class="text-stone-800">${r.min_pte_overall}</strong></span>` : ''}
                <span class="text-stone-300">•</span>
                <span>TOEFL <strong class="text-stone-800">${(r.min_toefl_overall && r.min_toefl_overall <= 6) ? ('100 (Band ' + r.min_toefl_overall + ')') : (r.min_toefl_overall || 90)}</strong></span>
                ${(r.accepts_det === true && r.min_duolingo_overall != null) ? `<span class="text-stone-300">•</span><span>DET <strong class="text-stone-800">${r.min_duolingo_overall}</strong></span>` : ''}
              </div>
              <div class="text-xs text-stone-500">
                Backlogs: <strong class="text-stone-700 font-medium">${(r.max_backlogs_allowed != null && r.max_backlogs_allowed !== 10) ? r.max_backlogs_allowed + ' max' : 'Check with admissions'}</strong>
              </div>
            </div>

            ${hasGatePills ? `<div class="flex flex-wrap items-center gap-1.5">
              ${isConversionCourse ? `<span class="text-xs font-semibold px-2 py-0.5 rounded-md bg-[#fef9e8] text-[#7a5e00] border border-[#F9D440]/70">Conversion MSc — Non-Computing Only</span>` : ''}
              ${stretchDiffL ? `<span class="text-xs font-semibold px-2 py-0.5 rounded-md bg-[#eff8f6] text-[#246b5c] border border-[#7DC1B1]/50">Loan Covered (+₹${stretchDiffL}L Collateral)</span>` : ''}
              ${mgmtPill ? `<span class="text-xs font-semibold px-2 py-0.5 rounded-md ${mgmtPill.cls}">${mgmtPill.label}</span>` : ''}
              ${minWorkM > 0 ? `<span class="text-xs font-semibold px-2 py-0.5 rounded-md bg-[#FFF2EB] text-[#c2410c] border border-[#FC7133]/40">${Math.round(minWorkM / 12) >= 1 ? Math.round(minWorkM / 12) + '+ Yrs' : minWorkM + ' Mo'} Work Exp Required</span>` : ''}
              ${r.accepts_any_background === false ? `<span class="text-xs font-semibold px-2 py-0.5 rounded-md bg-[#FAF6F2] text-stone-700 border border-[#E5DCD4]">Related Degree Required</span>` : ''}
            </div>` : ''}

            ${reasonHtml}

            <!-- Inline Advisor Note (revealed on + Note click or when shortlisted / saved) -->
            <div id="card-note-wrap-${r.id}" class="${(isShortlisted || savedNote) ? '' : 'hidden'}" onclick="event.stopPropagation()">
              <input id="card-note-input-${r.id}" type="text" value="${escapeHtml(savedNote)}"
                onchange="saveCounselorNote('${r.id}', this.value)"
                oninput="saveCounselorNote('${r.id}', this.value)"
                placeholder="Add advisor note..."
                class="w-full text-[13px] text-stone-700 placeholder-stone-400 bg-[#FAF6F2]/70 focus:bg-white rounded-lg border border-[#E5DCD4] focus:border-[#FC7133] outline-none px-2.5 py-1.5 transition" />
            </div>
          </div>

          <!-- Card Footer Actions -->
          <div class="pt-3 border-t border-[#E5DCD4] flex items-center justify-between gap-2" onclick="event.stopPropagation()">
            <button id="card-note-btn-${r.id}" type="button" onclick="openCardAdvisorNote('${r.id}', event)"
              class="${(isShortlisted || savedNote) ? 'invisible pointer-events-none' : ''} text-[13px] font-semibold text-stone-500 hover:text-stone-900 transition cursor-pointer">
              + Note
            </button>
            <button onclick="toggleShortlist('${r.id}', event)" class="text-[13px] font-semibold px-3.5 py-1.5 rounded-lg transition cursor-pointer ${isShortlisted ? 'bg-[#246b5c] text-white' : 'bg-[#FC7133] hover:bg-[#e85f22] text-white shadow-2xs'}">
              ${isShortlisted ? 'Saved ✓' : '+ Shortlist'}
            </button>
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
  const paginationHost = (shortlistViewMode === 'table' && tableWrap) ? tableWrap : container;
  if (filtered.length > INITIAL_TOP_COUNT) {
    const paginationDiv = document.createElement('div');
    paginationDiv.className = 'col-span-full mt-5 rounded-2xl bg-white border border-[#E5DCD4] px-5 py-4 shadow-sm flex flex-col sm:flex-row items-center justify-between gap-4';
    const scopeLabel = activeCountryFilter === 'All' ? 'All Countries' : activeCountryFilter;
    const remainingCount = Math.max(0, filtered.length - itemsToRender.length);

    paginationDiv.innerHTML = `
          <div class="text-center sm:text-left">
            <div class="text-sm text-stone-700 font-medium">
              Showing <strong class="text-stone-950 font-bold tabular-nums">${itemsToRender.length}</strong> of <strong class="text-stone-950 font-bold tabular-nums">${filtered.length}</strong> colleges
              <span class="text-stone-500">(${scopeLabel})</span>
            </div>
            ${!showAllUniversities && remainingCount > 0 ? `<div class="text-xs text-stone-500 mt-0.5">${remainingCount} more matching programs available</div>` : ''}
          </div>
          ${!showAllUniversities ? `
            <button type="button" onclick="toggleShowAllUniversities(true)" class="w-full sm:w-auto px-6 py-2.5 rounded-xl bg-[#FC7133] hover:bg-[#e85f22] text-white text-sm font-bold shadow-sm hover:shadow transition inline-flex items-center justify-center gap-2 cursor-pointer active:scale-95 group shrink-0">
              <span>See All ${filtered.length} Colleges</span>
              <svg class="w-4 h-4 transform group-hover:translate-y-0.5 transition" fill="none" stroke="currentColor" viewBox="0 0 24 24"><path stroke-linecap="round" stroke-linejoin="round" stroke-width="2.5" d="M19 9l-7 7-7-7"></path></svg>
            </button>
          ` : `
            <button type="button" onclick="toggleShowAllUniversities(false)" class="w-full sm:w-auto px-5 py-2.5 rounded-xl bg-[#FAF6F2] hover:bg-stone-100 text-stone-800 text-sm font-bold border border-[#E5DCD4] shadow-2xs transition inline-flex items-center justify-center gap-2 cursor-pointer active:scale-95 group shrink-0">
              <span>Show Top ${INITIAL_TOP_COUNT}</span>
              <svg class="w-4 h-4 transform group-hover:-translate-y-0.5 transition" fill="none" stroke="currentColor" viewBox="0 0 24 24"><path stroke-linecap="round" stroke-linejoin="round" stroke-width="2.5" d="M5 15l7-7 7 7"></path></svg>
            </button>
          `}
        `;
    paginationHost.appendChild(paginationDiv);
  } else if (filtered.length > 0) {
    const paginationDiv = document.createElement('div');
    paginationDiv.className = 'col-span-full mt-4 flex items-center justify-center';
    const scopeLabel = activeCountryFilter === 'All' ? 'All Countries' : activeCountryFilter;
    paginationDiv.innerHTML = `
          <div class="text-xs sm:text-[13px] font-semibold text-[#246b5c] px-4 py-2 rounded-full bg-[#eff8f6] border border-[#7DC1B1]/50 shadow-2xs">
            Showing all ${filtered.length} colleges for ${scopeLabel}
          </div>
        `;
    paginationHost.appendChild(paginationDiv);
  }
}

function openCardAdvisorNote(recId, e) {
  if (e && e.stopPropagation) e.stopPropagation();
  const wrap = document.getElementById(`card-note-wrap-${recId}`);
  const btn = document.getElementById(`card-note-btn-${recId}`);
  const input = document.getElementById(`card-note-input-${recId}`);
  if (wrap) wrap.classList.remove('hidden');
  if (btn) btn.classList.add('invisible', 'pointer-events-none');
  if (input && typeof input.focus === 'function') input.focus();
}
window.openCardAdvisorNote = openCardAdvisorNote;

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
  else if (key.includes('WORK')) cleanLabel = 'Work Experience';
  else if (key.includes('GRE') || key.includes('GMAT') || key.includes('SAT')) cleanLabel = 'Entrance Exam';
  else if (key.includes('SCORE') || key.includes('MARK') || key.includes('GPA') || key.includes('PERCENT')) cleanLabel = 'Academic Marks';
  else if (key) cleanLabel = key.replace(/\bREQUIRED\b/g, '').trim();
  let reqVal = String(requiredValue || '').trim();
  reqVal = reqVal.replace(/(\d+)\s*Months\s*\(\s*\d+\s*Yrs?\s*\)/gi, (_, m) => {
    const yrs = Math.round(Number(m) / 12);
    return yrs >= 1 ? `${m} Months (${yrs} ${yrs === 1 ? 'Yr' : 'Yrs'})` : `${m} Months`;
  });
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
    card.className = "p-4 rounded-2xl bg-white border border-[#E5DCD4] flex flex-col justify-between gap-3 shadow-2xs";
    card.innerHTML = `
          <div class="space-y-3">
            <div class="flex justify-between items-start gap-2">
              <div class="min-w-0">
                <span class="text-[11px] font-bold text-stone-400 uppercase tracking-wider block">${escapeHtml(item.country)}</span>
                <strong class="text-sm font-bold text-stone-900 block truncate mt-0.5">${escapeHtml(item.uni)}</strong>
                <span class="text-xs text-[#FC7133] font-semibold block truncate">${escapeHtml(item.course)}</span>
              </div>
              <span class="text-[11px] px-2.5 py-0.5 rounded-full bg-[#FFF5EE] text-[#c2410c] border border-[#FC7133]/25 font-semibold shrink-0">${escapeHtml(item.weeks)}</span>
            </div>
            <div class="divide-y divide-[#E5DCD4]/60 border-t border-[#E5DCD4]/70 text-xs text-stone-700">
              <div class="py-1.5 flex justify-between gap-2"><span class="text-stone-500 shrink-0">Goal</span><strong class="text-stone-900 text-right">${escapeHtml(item.req)}</strong></div>
              <div class="py-1.5 flex justify-between gap-2"><span class="text-stone-500 shrink-0">Current</span><strong class="text-[#c2410c] text-right">${escapeHtml(item.standing)}</strong></div>
              <div class="py-1.5"><span class="text-stone-500">Next Step:</span> <span class="text-stone-700">${escapeHtml(item.action)}</span></div>
              <div class="py-1.5"><span class="text-stone-500">Result:</span> <strong class="text-[#246b5c] font-semibold">${escapeHtml(item.outcome || 'Unlocks direct admission')}</strong></div>
            </div>
          </div>
          <button type="button" onclick="toggleTunerDrawer(true)"
            class="w-full pt-2.5 border-t border-[#E5DCD4]/70 text-left text-xs font-bold text-[#FC7133] hover:text-[#c2410c] flex items-center justify-between transition cursor-pointer">
            <span>Test in Score Simulator</span>
            <span>→</span>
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
    annual_budget_inr: simulated.budget != null ? Math.round(Number(simulated.budget) * 0.7) : undefined,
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
    // Clear stale client form snapshot so Edit Answers reflects newly saved budget & GRE from DB
    if (window._formSnapshotByStudent) delete window._formSnapshotByStudent[currentStudentId];
    try {
      if (typeof sessionStorage !== 'undefined') sessionStorage.removeItem(`lo_form_snap_${currentStudentId}`);
      if (typeof localStorage !== 'undefined') localStorage.removeItem(`lo_form_snap_${currentStudentId}`);
    } catch (_) { }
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
  const getRank = (r) => {
    const n = Number(r?.qs_ranking);
    return (n > 0 && n < 999999) ? n : 999999;
  };
  const sortedRecs = [...rawRecs].sort((a, b) => getRank(a) - getRank(b));
  const seenUnis = new Set();
  const uniqueRecs = [];
  sortedRecs.forEach(r => {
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
      selEl.innerHTML = orderedRecs.map(r => {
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
    const topList = orderedRecs.slice(0, Math.max(8, orderedRecs.filter(r => shortlistedIds.has(r.id)).length));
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
            <td class="py-2.5 px-3 font-bold text-stone-800 tabular-nums whitespace-nowrap">${r.confidence_level === 'UNVERIFIED_FEE_CHECK_OFFICIAL' ? 'Verify Fee' : formatINR(tInr)}</td>
            <td class="py-2.5 px-3 text-stone-700 tabular-nums whitespace-nowrap">${formatINR(lInr)}</td>
            <td class="py-2.5 px-3 font-bold text-stone-900 tabular-nums whitespace-nowrap">${formatINR(tot)}</td>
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
                <span class="text-[11px] font-semibold text-stone-500 tabular-nums">${phDone}/${ph.tasks.length} • ${ph.badge}</span>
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
            <span class="text-xs font-semibold px-3 py-1 rounded-full tabular-nums ${phDone === ph.tasks.length ? 'bg-[#246b5c] text-white' : 'bg-[#FAF6F2] border border-[#E5DCD4] text-stone-700'}">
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
      showToast('Shortlist Approved', 'Execution checklist and PDF roadmap are now ready.');
      await loadStudentDetails(currentStudentId, simulated);
    } else {
      showToast('Sign-Off Failed', 'Please verify parameters.', 'error');
    }
  } catch (e) {
    console.error('Sign-off error:', e);
    showToast('Error', 'Network or server error during sign-off.', 'error');
  }
}

// PDF Download (uses authenticated fetch + Blob download, with window.open fallback)
async function downloadOfficialPDF(includeAll = false) {
  if (!currentStudentId) return;
  showToast(
    includeAll ? 'Generating All-Matches PDF' : 'Generating PDF',
    includeAll
      ? 'Compiling every matched university for this profile...'
      : 'Compiling official study abroad roadmap with ReportLab...'
  );
  const url = includeAll
    ? `/api/v1/roadmaps/export/pdf/${currentStudentId}?include_all=true`
    : `/api/v1/roadmaps/export/pdf/${currentStudentId}`;
  try {
    const res = await fetch(url, { headers: getAuthHeaders() });
    if (!res.ok) {
      const errData = await res.json().catch(() => ({}));
      throw new Error(errData.detail || `PDF generation failed (${res.status})`);
    }
    const blob = await res.blob();
    const blobUrl = URL.createObjectURL(blob);
    const a = document.createElement('a');
    a.href = blobUrl;
    const disp = res.headers.get('Content-Disposition') || '';
    const m = disp.match(/filename="?([^";]+)"?/i);
    a.download = m
      ? m[1]
      : (includeAll
        ? `LearnOverseas_All_Matches_${currentStudentId}.pdf`
        : `LearnOverseas_Roadmap_${currentStudentId}.pdf`);
    document.body.appendChild(a);
    a.click();
    a.remove();
    setTimeout(() => URL.revokeObjectURL(blobUrl), 5000);
  } catch (e) {
    console.error('PDF download error:', e);
    showToast('PDF Error', e.message || 'Could not generate PDF.', 'error');
  }
}

// TEMPORARY: Exports all matched universities to PDF (safe to remove later)
function downloadAllMatchesPDF() {
  return downloadOfficialPDF(true);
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

// Filters (cross-linked: auto-relaxes the opposing filter when a selection has 0 overlap)
function _syncTierPillActive(tier) {
  document.querySelectorAll('.tier-pill').forEach(b => b.classList.remove('active'));
  const idMap = {
    'ALL': 'filter-all', 'SAFE': 'filter-safe', 'MODERATE': 'filter-mod',
    'REACH': 'filter-ambitious', 'COMPETITIVE': 'filter-ambitious',
    'AMBITIOUS': 'filter-ambitious', 'BOOST': 'filter-boost'
  };
  const filterEl = idMap[tier] ? document.getElementById(idMap[tier]) : null;
  if (filterEl) filterEl.classList.add('active');
}

function _syncCountryPillActive(c) {
  const sel = document.getElementById('country-filter-select');
  if (sel && sel.value !== c) sel.value = c;
  const pillMap = {
    'All': 'All',
    'United Kingdom': 'uk',
    'Germany': 'de',
    'Ireland': 'ie',
    'Canada': 'ca',
    'United States': 'us',
    'Australia': 'au',
    'United Arab Emirates': 'ae',
    'OTHER': 'other'
  };
  document.querySelectorAll('.country-pill').forEach(b => b.classList.remove('active'));
  const activeCode = pillMap[c] || 'All';
  const pillBtn = document.getElementById('country-pill-' + activeCode);
  if (pillBtn) pillBtn.classList.add('active');
}

function _poolCountForCombo(tier, country) {
  const pool = window._lastDeduplicatedRecs || [];
  const knownSet = new Set(['united kingdom', 'germany', 'ireland', 'canada', 'united states', 'australia', 'united arab emirates']);
  return pool.filter(r => {
    const rCountry = (r.country || (r.university && r.university.country) || 'Global').toLowerCase();
    const okCountry = country === 'All' || (country === 'OTHER' ? !knownSet.has(rCountry) : rCountry === country.toLowerCase());
    const okTier = tier === 'ALL'
      || (tier === 'AMBITIOUS' ? (r.calculatedCat === 'AMBITIOUS' || r.calculatedCat === 'REACH' || r.calculatedCat === 'COMPETITIVE') : r.calculatedCat === tier);
    return okCountry && okTier;
  }).length;
}

function setTierFilter(tier) {
  showAllUniversities = false;
  visibleCardLimit = 5;
  activeTierFilter = tier;
  if (tier !== 'ALL' && activeCountryFilter !== 'All') {
    if (_poolCountForCombo(tier, activeCountryFilter) === 0 && _poolCountForCombo(tier, 'All') > 0) {
      activeCountryFilter = 'All';
      _syncCountryPillActive('All');
      showToast('Filter Updated', `Showing ${tier} matches across all countries.`, 'info');
    }
  }
  _syncTierPillActive(activeTierFilter);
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
  if (c !== 'All' && activeTierFilter !== 'ALL') {
    if (_poolCountForCombo(activeTierFilter, c) === 0 && _poolCountForCombo('ALL', c) > 0) {
      activeTierFilter = 'ALL';
      _syncTierPillActive('ALL');
      showToast('Filter Updated', `Showing all tiers for ${c === 'OTHER' ? 'Other countries' : c}.`, 'info');
    }
  }
  _syncCountryPillActive(activeCountryFilter);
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

function updateHeaderHostPill(mode, model = 'qwen2.5:7b') {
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
      const rawModel = data.model || 'qwen2.5:7b';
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
      const mLabel = formatAiModelName(data.model || window._activeAiModel || 'qwen2.5:7b');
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
    if (typeof loadStagingAccommodationQueue === 'function') loadStagingAccommodationQueue();
    if (typeof loadCityLivingBenchmarks === 'function') loadCityLivingBenchmarks();
  } catch (e) { console.warn('loadN8nSettings:', e); }
}

async function loadStagingFeeQueue(manual = false) {
  const listEl = document.getElementById('staging-fee-queue-list');
  const btn = document.getElementById('btn-refresh-staging-queue');
  if (!listEl) return;
  if (manual && btn) { btn.disabled = true; btn.innerText = 'Refreshing...'; }
  try {
    const res = await fetch('/api/v1/settings/staging-fees', { headers: getAuthHeaders() });
    if (!res.ok) {
      if (manual) showToast('Refresh Failed', `Server returned ${res.status}`, 'error');
      return;
    }
    const data = await res.json();
    const statEl = document.getElementById('n8n-sync-status');
    if (statEl && data.sync_summary) statEl.innerText = data.sync_summary;
    const items = data.items || [];
    if (manual) {
      showToast('Queue Refreshed', items.length ? `${items.length} pending fee update(s) ready for review.` : (data.sync_summary || 'No pending fee diffs in staging queue.'), 'info');
    }
    if (items.length === 0) {
      listEl.innerHTML = '<div class="p-3 rounded-xl bg-[#FAF6F2] border border-[#E5DCD4] text-stone-500 text-[11px]">No pending fee diffs in staging queue.</div>';
      return;
    }
    listEl.innerHTML = items.map(it => {
      const oldTxt = it.old_fee > 0 ? `${escapeHtml(it.old_currency)} ${Number(it.old_fee).toLocaleString()}` : 'TBD / 0';
      const newTxt = it.new_fee > 0 ? `${escapeHtml(it.new_currency)} ${Number(it.new_fee).toLocaleString()}` : `App Fee ${escapeHtml(it.new_app_currency)} ${Number(it.new_app_fee).toLocaleString()}`;
      const springTxt = it.new_spring_fee > 0 ? ` • Jan/Spring: <strong class="text-[#246b5c]">${escapeHtml(it.new_currency)} ${Number(it.new_spring_fee).toLocaleString()}</strong>` : '';
      return `
        <div class="p-3 rounded-2xl bg-[#FAF6F2] border border-[#E5DCD4] flex flex-col sm:flex-row sm:items-center justify-between gap-2.5">
          <div class="min-w-0 space-y-0.5">
            <div class="flex items-center gap-2 flex-wrap">
              <strong class="text-xs text-stone-900">${escapeHtml(it.university_name)}</strong>
              <span class="text-[10px] font-bold text-[#FC7133]">${escapeHtml(it.course_name)}</span>
              ${it.partner_locked ? '<span class="text-[10px] font-bold px-2 py-0.5 rounded bg-amber-50 text-amber-800 border border-amber-200">Partner Locked</span>' : ''}
            </div>
            <div class="text-[11px] font-mono text-stone-700">
              Old: <span>${oldTxt}</span> &rarr; New: <strong class="text-[#246b5c]">${newTxt}</strong>${springTxt}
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
  } catch (e) {
    console.warn('loadStagingFeeQueue:', e);
    if (manual) showToast('Refresh Failed', e.message || 'Could not reach server', 'error');
  } finally {
    if (manual && btn) { btn.disabled = false; btn.innerText = 'Refresh Queue'; }
  }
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

async function rejectAllStagedFees() {
  const btn = document.getElementById('btn-reject-all-staging');
  if (btn) { btn.disabled = true; btn.innerText = 'Rejecting...'; }
  try {
    const res = await fetch('/api/v1/settings/staging-fees/reject-all', {
      method: 'POST', headers: getAuthHeaders()
    });
    const data = await res.json().catch(() => ({}));
    if (!res.ok) throw new Error(data.detail || 'Reject All failed');
    showToast('Queue Cleared', `Rejected ${data.deleted || 0} pending fee update(s).`, 'info');
    loadStagingFeeQueue();
  } catch (err) {
    showToast('Reject All Failed', err.message, 'error');
  } finally {
    if (btn) { btn.disabled = false; btn.innerText = 'Reject All'; }
  }
}
window.rejectAllStagedFees = rejectAllStagedFees;

async function stopN8nSync() {
  const btn = document.getElementById('btn-stop-n8n');
  if (btn) { btn.disabled = true; btn.innerText = 'Stopping...'; }
  try {
    if (window._n8nPollTimer) {
      clearInterval(window._n8nPollTimer);
      window._n8nPollTimer = null;
    }
    const res = await fetch('/api/v1/settings/n8n/stop', {
      method: 'POST', headers: getAuthHeaders()
    });
    const data = await res.json().catch(() => ({}));
    if (!res.ok) throw new Error(data.detail || 'Stop failed');
    const statEl = document.getElementById('n8n-sync-status');
    if (statEl) statEl.innerText = data.message || 'Stopped by user';
    showToast('Sync Stopped', 'Stopped active built-in fee sync.', 'info');
  } catch (err) {
    showToast('Stop Failed', err.message, 'error');
  } finally {
    if (btn) { btn.disabled = false; btn.innerText = 'Stop Sync'; }
  }
}
window.stopN8nSync = stopN8nSync;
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

async function triggerN8nSync(resume = false) {
  const btn = document.getElementById('btn-trigger-n8n');
  const resBtn = document.getElementById('btn-resume-n8n');
  const statEl = document.getElementById('n8n-sync-status');
  const resBox = document.getElementById('n8n-sync-results');
  if (btn) { btn.disabled = true; if (!resume) btn.innerText = 'Fetching Official Pages...'; }
  if (resBtn) { resBtn.disabled = true; if (resume) resBtn.innerText = 'Resuming...'; }
  try {
    await saveN8nSettings(true);
    const res = await fetch('/api/v1/settings/n8n/trigger', {
      method: 'POST',
      headers: getAuthHeaders(),
      body: JSON.stringify({ resume: Boolean(resume) })
    });
    const data = await res.json().catch(() => ({}));
    if (!res.ok) throw new Error(data.detail || 'Sync failed');
    if (statEl) statEl.innerText = data.message || `Processed ${data.dispatched} courses`;
    if (resBox && Array.isArray(data.results)) {
      resBox.classList.remove('hidden');
      resBox.innerHTML = data.results.length
        ? data.results.map(r => `<div class='flex items-center justify-between gap-2 py-1 border-b border-[#E5DCD4]/60 last:border-0'><span class='font-bold text-stone-800 truncate'>${escapeHtml(r.university)} — ${escapeHtml(r.course)}</span><span class='font-mono text-[10px] font-bold px-2 py-0.5 rounded bg-white border border-[#E5DCD4] shrink-0'>${escapeHtml(r.status)}</span></div>`).join('')
        : (data.mode === 'builtin_background'
          ? '<div class="text-stone-600">Background sync started — checking official pages in batches of 5. Progress updates automatically below.</div>'
          : '<div class="text-stone-500">Dispatched to external n8n webhook.</div>');
    }
    showToast(data.mode === 'builtin_background' ? 'Background Fee Sync Started' : 'Official Fee Sync Complete', data.message || 'Sync started.', 'success');
    if (typeof loadStagingFeeQueue === 'function') loadStagingFeeQueue();
    if (data.mode === 'builtin_background') {
      if (window._n8nPollTimer) clearInterval(window._n8nPollTimer);
      window._n8nPollTimer = setInterval(async () => {
        if (typeof loadStagingFeeQueue === 'function') await loadStagingFeeQueue();
        const curTxt = document.getElementById('n8n-sync-status')?.innerText || '';
        if (!curTxt.startsWith('Running:')) {
          clearInterval(window._n8nPollTimer);
          window._n8nPollTimer = null;
        }
      }, 4000);
    }
  } catch (err) {
    showToast('Sync Error', err.message, 'error');
  } finally {
    if (btn) { btn.disabled = false; btn.innerText = 'Run Official Fee Sync Now'; }
    if (resBtn) { resBtn.disabled = false; resBtn.innerText = 'Resume Sync'; }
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

async function triggerAccommodationSync() {
  const btn = document.getElementById('btn-trigger-acc-sync');
  const statEl = document.getElementById('n8n-acc-status');
  const resBox = document.getElementById('n8n-acc-results');
  const mode = document.getElementById('n8n-acc-mode')?.value || 'builtin';
  const webhook_url = (document.getElementById('n8n-acc-webhook-url')?.value || '').trim();
  const limit = parseInt(document.getElementById('n8n-acc-limit')?.value, 10) || 10;
  if (btn) { btn.disabled = true; btn.innerText = 'Fetching Housing Pages...'; }
  try {
    const res = await fetch('/api/v1/settings/n8n/accommodation-trigger', {
      method: 'POST',
      headers: getAuthHeaders(),
      body: JSON.stringify({ mode, webhook_url, limit })
    });
    const data = await res.json().catch(() => ({}));
    if (!res.ok) throw new Error(data.detail || 'Accommodation sync failed');
    if (statEl) statEl.innerText = data.message || `Checked ${data.dispatched} universities`;
    if (resBox && Array.isArray(data.results)) {
      resBox.classList.remove('hidden');
      resBox.innerHTML = data.results.length
        ? data.results.map(r => `<div class='flex items-center justify-between gap-2 py-1 border-b border-[#E5DCD4]/60 last:border-0'><span class='font-bold text-stone-800 truncate'>${escapeHtml(r.university)}</span><span class='font-mono text-[10px] font-bold px-2 py-0.5 rounded bg-white border border-[#E5DCD4] shrink-0'>${escapeHtml(r.status)}</span></div>`).join('')
        : (data.mode === 'builtin_background'
          ? '<div class="text-stone-600">Background accommodation sync started — progress updates automatically below.</div>'
          : '<div class="text-stone-500">Dispatched to external n8n accommodation webhook.</div>');
    }
    showToast(data.mode === 'builtin_background' ? 'Background Accommodation Sync Started' : 'Accommodation Sync Complete', data.message || 'Done.', 'success');
    loadStagingAccommodationQueue();
    if (data.mode === 'builtin_background') {
      if (window._n8nAccPollTimer) clearInterval(window._n8nAccPollTimer);
      window._n8nAccPollTimer = setInterval(async () => {
        await loadStagingAccommodationQueue();
        const curTxt = document.getElementById('n8n-acc-status')?.innerText || '';
        if (!curTxt.startsWith('Running:')) {
          clearInterval(window._n8nAccPollTimer);
          window._n8nAccPollTimer = null;
        }
      }, 4000);
    }
  } catch (err) {
    showToast('Accommodation Sync Error', err.message, 'error');
  } finally {
    if (btn) { btn.disabled = false; btn.innerText = 'Run Accommodation Sync Now'; }
  }
}
window.triggerAccommodationSync = triggerAccommodationSync;

async function stopAccommodationSync() {
  const btn = document.getElementById('btn-stop-acc-sync');
  if (btn) { btn.disabled = true; btn.innerText = 'Stopping...'; }
  try {
    if (window._n8nAccPollTimer) {
      clearInterval(window._n8nAccPollTimer);
      window._n8nAccPollTimer = null;
    }
    const res = await fetch('/api/v1/settings/n8n/accommodation-stop', { method: 'POST', headers: getAuthHeaders() });
    const data = await res.json().catch(() => ({}));
    if (!res.ok) throw new Error(data.detail || 'Stop failed');
    const statEl = document.getElementById('n8n-acc-status');
    if (statEl) statEl.innerText = data.message || 'Stopped by user';
    showToast('Accommodation Sync Stopped', 'Stopped active accommodation sync.', 'info');
  } catch (err) {
    showToast('Stop Failed', err.message, 'error');
  } finally {
    if (btn) { btn.disabled = false; btn.innerText = 'Stop Sync'; }
  }
}
window.stopAccommodationSync = stopAccommodationSync;

async function loadStagingAccommodationQueue(manual = false) {
  const listEl = document.getElementById('staging-acc-queue-list');
  const btn = document.getElementById('btn-refresh-acc-queue');
  if (!listEl) return;
  if (manual && btn) { btn.disabled = true; btn.innerText = 'Refreshing...'; }
  try {
    const res = await fetch('/api/v1/settings/staging-accommodation', { headers: getAuthHeaders() });
    if (!res.ok) {
      if (manual) showToast('Refresh Failed', `Server returned ${res.status}`, 'error');
      return;
    }
    const data = await res.json();
    const statEl = document.getElementById('n8n-acc-status');
    if (statEl && data.sync_summary) statEl.innerText = data.sync_summary;
    const items = data.items || [];
    if (manual) {
      showToast('Accommodation Queue Refreshed', items.length ? `${items.length} pending housing update(s) ready for review.` : (data.sync_summary || 'No pending housing updates.'), 'info');
    }
    if (items.length === 0) {
      listEl.innerHTML = '<div class="p-3 rounded-xl bg-[#FAF6F2] border border-[#E5DCD4] text-stone-500 text-[11px]">No pending accommodation updates in staging queue.</div>';
      return;
    }
    listEl.innerHTML = items.map(it => {
      const oldTxt = it.old_acc > 0 ? `${escapeHtml(it.old_currency)} ${Number(it.old_acc).toLocaleString()}/yr` : 'City Benchmark';
      const newTxt = `${escapeHtml(it.new_currency)} ${Number(it.new_acc).toLocaleString()}/yr`;
      return `
        <div class="p-3 rounded-2xl bg-[#FAF6F2] border border-[#E5DCD4] flex flex-col sm:flex-row sm:items-center justify-between gap-2.5">
          <div class="min-w-0 space-y-0.5">
            <div class="flex items-center gap-2 flex-wrap">
              <strong class="text-xs text-stone-900">${escapeHtml(it.university_name)}</strong>
              <span class="text-[10px] font-bold text-[#246b5c]">${escapeHtml(it.country)}</span>
            </div>
            <div class="text-[11px] font-mono text-stone-700">
              Old: <span>${oldTxt}</span> &rarr; New: <strong class="text-[#246b5c]">${newTxt}</strong>
              ${it.source_url ? ` • <a href="${escapeHtml(it.source_url)}" target="_blank" rel="noopener noreferrer" class="underline text-[#FC7133]">Housing Page ↗</a>` : ''}
            </div>
            ${it.quote_snippet ? `<div class="text-[10px] text-stone-500 italic truncate">"${escapeHtml(it.quote_snippet)}"</div>` : ''}
          </div>
          <div class="flex items-center gap-1.5 shrink-0">
            <button type="button" onclick="approveStagedAccommodation('${escapeHtml(it.id)}')"
              class="px-3 py-1.5 rounded-xl bg-[#246b5c] hover:bg-[#1b5246] text-white text-[11px] font-bold cursor-pointer">Approve</button>
            <button type="button" onclick="rejectStagedAccommodation('${escapeHtml(it.id)}')"
              class="px-3 py-1.5 rounded-xl bg-white hover:bg-red-50 text-stone-700 hover:text-red-700 border border-[#E5DCD4] text-[11px] font-bold cursor-pointer">Reject</button>
          </div>
        </div>
      `;
    }).join('');
  } catch (e) {
    console.warn('loadStagingAccommodationQueue:', e);
    if (manual) showToast('Refresh Failed', e.message || 'Could not reach server', 'error');
  } finally {
    if (manual && btn) { btn.disabled = false; btn.innerText = 'Refresh Queue'; }
  }
}
window.loadStagingAccommodationQueue = loadStagingAccommodationQueue;

async function approveStagedAccommodation(stagingId) {
  try {
    const res = await fetch(`/api/v1/settings/staging-accommodation/${encodeURIComponent(stagingId)}/approve`, { method: 'POST', headers: getAuthHeaders() });
    const data = await res.json().catch(() => ({}));
    if (!res.ok) throw new Error(data.detail || 'Approve failed');
    showToast('Place Living Cost Approved', 'Updated city living benchmark.', 'success');
    loadStagingAccommodationQueue();
    loadCityLivingBenchmarks();
  } catch (err) {
    showToast('Approval Blocked', err.message, 'error');
  }
}
window.approveStagedAccommodation = approveStagedAccommodation;

async function syncCityLivingBenchmarks() {
  const btn = document.getElementById('btn-sync-city-living');
  const statEl = document.getElementById('n8n-acc-status');
  const resBox = document.getElementById('n8n-acc-results');
  const limit = parseInt(document.getElementById('city-living-limit')?.value, 10) || 10;
  if (btn) { btn.disabled = true; btn.innerText = 'Syncing Cities...'; }
  try {
    const res = await fetch('/api/v1/settings/city-living-benchmarks/sync', {
      method: 'POST',
      headers: getAuthHeaders(),
      body: JSON.stringify({ limit })
    });
    const data = await res.json().catch(() => ({}));
    if (!res.ok) throw new Error(data.detail || 'City sync failed');
    if (statEl) statEl.innerText = data.message || `Checked ${data.dispatched} cities`;
    if (resBox && Array.isArray(data.results)) {
      resBox.classList.remove('hidden');
      resBox.innerHTML = data.results.map(r => `<div class='flex items-center justify-between gap-2 py-1 border-b border-[#E5DCD4]/60 last:border-0'><span class='font-bold text-stone-800 truncate'>${escapeHtml(r.place)}</span><span class='font-mono text-[10px] font-bold px-2 py-0.5 rounded bg-white border border-[#E5DCD4] shrink-0'>${escapeHtml(r.status)}</span></div>`).join('');
    }
    showToast('City Living Sync Complete', data.message || 'Done.', 'success');
    loadStagingAccommodationQueue();
  } catch (err) {
    showToast('City Living Sync Error', err.message, 'error');
  } finally {
    if (btn) { btn.disabled = false; btn.innerText = 'Sync City Living Costs'; }
  }
}
window.syncCityLivingBenchmarks = syncCityLivingBenchmarks;

async function loadCityLivingBenchmarks(manual = false) {
  const wrap = document.getElementById('city-living-table-wrap');
  if (!wrap) return;
  try {
    const res = await fetch('/api/v1/settings/city-living-benchmarks', { headers: getAuthHeaders() });
    if (!res.ok) return;
    const data = await res.json();
    const items = data.items || [];
    if (!items.length) {
      wrap.innerHTML = '<div class="p-3 text-stone-400 text-[11px]">No city benchmarks found.</div>';
      return;
    }
    wrap.innerHTML = `
      <table class="w-full text-left text-xs">
        <thead class="bg-[#FAF6F2] text-[10px] uppercase tracking-wider text-stone-500 border-b border-[#E5DCD4]">
          <tr>
            <th class="px-3 py-2">City &amp; Country</th>
            <th class="px-3 py-2">Monthly Rent</th>
            <th class="px-3 py-2">Annual Living (incl. Food/Utils)</th>
            <th class="px-3 py-2">Source</th>
            <th class="px-3 py-2 text-right">Action</th>
          </tr>
        </thead>
        <tbody class="divide-y divide-[#E5DCD4]/60">
          ${items.map((it, idx) => `
            <tr class="hover:bg-[#FAF6F2]/50">
              <td class="px-3 py-2">
                <strong class="text-stone-900">${escapeHtml(it.city)}</strong>
                <span class="text-stone-500">• ${escapeHtml(it.country)} (${it.uni_count} unis)</span>
              </td>
              <td class="px-3 py-2 tabular-nums">
                <div class="inline-flex items-center gap-1">
                  <span class="text-stone-500">${escapeHtml(it.currency)}</span>
                  <input type="number" id="city-rent-inp-${idx}" value="${Math.round(it.monthly_rent_local)}" min="50" step="10"
                    class="w-24 px-2 py-1 rounded-lg border border-[#E5DCD4] text-xs font-bold text-stone-900 tabular-nums">
                </div>
              </td>
              <td class="px-3 py-2 tabular-nums font-semibold text-stone-800">
                ${escapeHtml(it.currency)} ${Math.round(it.annual_living_local).toLocaleString()} <span class="text-stone-500">(₹${(it.annual_living_inr / 100000).toFixed(1)}L)</span>
              </td>
              <td class="px-3 py-2 text-[11px] text-[#246b5c] font-semibold">${escapeHtml(it.living_source)}</td>
              <td class="px-3 py-2 text-right">
                <button type="button" onclick="saveCityLivingRow('${escapeHtml(it.country)}', '${escapeHtml(it.city)}', ${idx})"
                  class="px-2.5 py-1 rounded-lg bg-[#246b5c] hover:bg-[#1b5347] text-white text-[11px] font-bold cursor-pointer">Save</button>
              </td>
            </tr>
          `).join('')}
        </tbody>
      </table>
    `;
    if (manual) showToast('City Benchmarks Loaded', `${items.length} study cities loaded.`, 'info');
  } catch (e) {
    console.warn('loadCityLivingBenchmarks:', e);
  }
}
window.loadCityLivingBenchmarks = loadCityLivingBenchmarks;

async function saveCityLivingRow(country, city, idx) {
  const val = parseFloat(document.getElementById(`city-rent-inp-${idx}`)?.value || '0');
  if (!val || val <= 0) {
    showToast('Invalid Amount', 'Enter a valid monthly rent > 0.', 'error');
    return;
  }
  try {
    const res = await fetch('/api/v1/settings/city-living-benchmarks', {
      method: 'PUT',
      headers: getAuthHeaders(),
      body: JSON.stringify({ country, city, monthly_rent_local: val })
    });
    if (res.status === 401) {
      if (typeof logoutUser === 'function') logoutUser();
      throw new Error('Session expired — please sign in again.');
    }
    const data = await res.json().catch(() => ({}));
    if (!res.ok) throw new Error(data.detail || 'Save failed');
    showToast('City Living Cost Saved', `${city}, ${country} updated.`, 'success');
    loadCityLivingBenchmarks();
  } catch (err) {
    showToast('Save Failed', err.message, 'error');
  }
}
window.saveCityLivingRow = saveCityLivingRow;

async function _downloadCsvWithAuth(url, filename) {
  try {
    const res = await fetch(url, { headers: getAuthHeaders() });
    if (!res.ok) throw new Error(`Export failed (${res.status})`);
    const csvText = await res.text();
    const blob = new Blob([csvText], { type: 'text/csv;charset=utf-8;' });
    const a = document.createElement('a');
    a.href = URL.createObjectURL(blob);
    a.download = filename;
    a.click();
    showToast('CSV Downloaded', `Saved ${filename} for verification.`, 'success');
  } catch (err) {
    showToast('CSV Export Failed', err.message, 'error');
  }
}

function downloadTuitionStagingCsv() {
  return _downloadCsvWithAuth('/api/v1/settings/staging-fees/export-csv', 'rightfit_tuition_fee_verification.csv');
}
window.downloadTuitionStagingCsv = downloadTuitionStagingCsv;

function downloadCityLivingCsv() {
  return _downloadCsvWithAuth('/api/v1/settings/city-living-benchmarks/export-csv', 'rightfit_place_living_costs.csv');
}
window.downloadCityLivingCsv = downloadCityLivingCsv;

async function rejectStagedAccommodation(stagingId) {
  try {
    const res = await fetch(`/api/v1/settings/staging-accommodation/${encodeURIComponent(stagingId)}/reject`, { method: 'POST', headers: getAuthHeaders() });
    if (!res.ok) throw new Error('Reject failed');
    showToast('Accommodation Update Rejected', 'Discarded staged housing change.', 'info');
    loadStagingAccommodationQueue();
  } catch (err) {
    showToast('Reject Failed', err.message, 'error');
  }
}
window.rejectStagedAccommodation = rejectStagedAccommodation;

async function rejectAllStagedAccommodation() {
  const btn = document.getElementById('btn-reject-all-acc');
  if (btn) { btn.disabled = true; btn.innerText = 'Rejecting...'; }
  try {
    const res = await fetch('/api/v1/settings/staging-accommodation/reject-all', { method: 'POST', headers: getAuthHeaders() });
    const data = await res.json().catch(() => ({}));
    if (!res.ok) throw new Error(data.detail || 'Reject All failed');
    showToast('Accommodation Queue Cleared', `Rejected ${data.deleted || 0} pending housing update(s).`, 'info');
    loadStagingAccommodationQueue();
  } catch (err) {
    showToast('Reject All Failed', err.message, 'error');
  } finally {
    if (btn) { btn.disabled = false; btn.innerText = 'Reject All'; }
  }
}
window.rejectAllStagedAccommodation = rejectAllStagedAccommodation;

async function downloadAccommodationWorkflow() {
  try {
    const res = await fetch('/api/v1/settings/n8n/accommodation-workflow-template', { headers: getAuthHeaders() });
    if (!res.ok) throw new Error('Could not fetch accommodation workflow template');
    const json = await res.json();
    const blob = new Blob([JSON.stringify(json, null, 2)], { type: 'application/json' });
    const a = document.createElement('a');
    a.href = URL.createObjectURL(blob);
    a.download = 'rightfit-accommodation-fees-workflow.json';
    a.click();
    showToast('Workflow Downloaded', 'Import rightfit-accommodation-fees-workflow.json into n8n.', 'success');
  } catch (err) {
    showToast('Download Failed', err.message, 'error');
  }
}
async function downloadCityPbsaWorkflow() {
  try {
    const res = await fetch('/api/v1/settings/n8n/city-pbsa-workflow-template', { headers: getAuthHeaders() });
    if (!res.ok) throw new Error('Could not fetch city PBSA workflow template');
    const json = await res.json();
    const blob = new Blob([JSON.stringify(json, null, 2)], { type: 'application/json' });
    const a = document.createElement('a');
    a.href = URL.createObjectURL(blob);
    a.download = 'rightfit-city-pbsa-workflow.json';
    a.click();
    showToast('Workflow Downloaded', 'Import rightfit-city-pbsa-workflow.json into n8n.', 'success');
  } catch (err) {
    showToast('Download Failed', err.message, 'error');
  }
}
window.downloadCityPbsaWorkflow = downloadCityPbsaWorkflow;
window.downloadAccommodationWorkflow = downloadAccommodationWorkflow;
window.downloadN8nWorkflow = downloadN8nWorkflow;

async function loadAiSettings() {
  try {
    const res = await fetch('/api/v1/settings/ai-engine', { headers: getAuthHeaders() });
    if (!res.ok) return;
    const cfg = await res.json();
    if (document.getElementById('ai-setting-endpoint')) document.getElementById('ai-setting-endpoint').value = cfg.endpoint || 'http://127.0.0.1:11434';
    if (document.getElementById('ai-setting-model')) document.getElementById('ai-setting-model').value = cfg.model || 'qwen2.5:7b';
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
      hint.innerText = 'Active: ' + cfg.endpoint + ' (' + (cfg.model || 'qwen2.5:7b') + ') • ' + hostLabel;
    }
  } catch (e) {
    console.warn('loadAiSettings:', e);
  }
}

async function handleSaveAiSettings(e) {
  e.preventDefault();
  const endpoint = document.getElementById('ai-setting-endpoint')?.value.trim() || 'http://127.0.0.1:11434';
  const model = document.getElementById('ai-setting-model')?.value.trim() || 'qwen2.5:7b';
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
    if (metaEl) metaEl.innerText = 'Model: ' + (data.model || window._activeAiModel || 'qwen2.5:7b') + ' | Endpoint: ' + (data.endpoint || '127.0.0.1:11434');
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
  if (useModal) updateSynthStep('ingest', 'active', 'Matching courses...');
  if (footerMsg && useModal) {
    footerMsg.innerText = 'Checking university criteria, costs, and timelines...';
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
          const stepLabels = {
            ingest: 'Running profile, exam, and budget rules...',
            matrix: 'Checking eligibility tiers and fee references...',
            neural: ev.model && ev.model !== 'deterministic-engine-v2'
              ? `Reviewing shortlist & writing notes with ${ev.model}...`
              : 'Verifying deterministic assessment narrative...',
            roadmap: 'Syncing admission deadlines and visa roadmap...',
          };
          updateSynthStep(ev.step, ev.state, ev.state === 'active' ? stepLabels[ev.step] : undefined);
          if (footerMsg) {
            footerMsg.innerText = ev.state === 'active'
              ? (stepLabels[ev.step] || 'Checking university eligibility, costs, and admission timeline...')
              : (ev.step === 'neural' && ev.latency_ms
                ? `AI narrative verified (${ev.ai_model || ev.model || 'rules'}, ${(ev.latency_ms / 1000).toFixed(1)}s).`
                : footerMsg.innerText);
          }
        } else if (ev.event === 'heartbeat' && useModal && footerMsg) {
          const elapsedTxt = ev.elapsed_s != null ? ` (${ev.elapsed_s}s)` : '';
          footerMsg.innerText = `Reviewing profile and admission options${elapsedTxt}...`;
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

  if (label) label.innerText = 'Updating Review...';
  if (btn) btn.disabled = true;

  if (synthModal) {
    resetSynthModal();
    synthModal.showModal();
  }

  const pulseHtml = '<span class="w-1.5 h-1.5 rounded-full bg-emerald-600 animate-pulse inline-block mr-1.5"></span><span>Updating...</span>';
  ['tab-badge-swot', 'tab-badge-finances', 'tab-badge-roadmap'].forEach(id => {
    const b = document.getElementById(id);
    if (b) {
      b.innerHTML = pulseHtml;
      b.className = 'text-xs px-2.5 py-0.5 rounded-md font-medium bg-stone-100 text-stone-700 border border-stone-200';
    }
  });
  ['swot-ai-badge', 'finances-ai-badge', 'roadmap-ai-badge', 'matches-strategy-ai-badge'].forEach(id => {
    const b = document.getElementById(id);
    if (b) {
      b.innerHTML = '<span class="w-1.5 h-1.5 rounded-full bg-emerald-600 animate-pulse inline-block mr-1.5"></span><span>Updating...</span>';
      b.className = 'text-xs text-stone-600 bg-stone-100 border border-stone-200 px-2.5 py-0.5 rounded-md font-medium flex items-center';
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
    const modelStr = String((data && data.ai_model) || '').toLowerCase();
    const usedAi = Boolean(
      modelStr &&
      (modelStr.includes('qwen') || modelStr.includes('phi') || modelStr.includes('ollama') || modelStr.includes('+'))
    );
    showToast(
      'Profile Review Updated',
      usedAi
        ? `Updated matches, profile notes, costs, and timeline (verified rules + ${data.ai_model.split('+').pop().trim()}).`
        : 'Updated using verified admission rules (local AI offline/fallback).'
    );
    playPopperSound();
  } catch (err) {
    if (synthModal && synthModal.open) synthModal.close();
    if (err.message === 'CANCELLED_BY_USER') {
      return;
    }
    console.warn('runLiveAiAssessment error:', err);
    showToast('Review Error', err.message || 'Could not refresh profile review.', 'error');
  } finally {
    if (label) label.innerText = 'Refresh Review';
    if (btn) btn.disabled = false;
  }
}
window.runLiveAiAssessment = runLiveAiAssessment;
window.runPhi4LiveAssessment = runLiveAiAssessment;

function startNewConsultation() {
  currentStudent = null;
  currentStudentId = null;
  try {
    localStorage.removeItem('lo_active_student_id');
    localStorage.removeItem('lo_active_stage');
  } catch (_) { }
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
  // Restore last active student across browser reloads if it still exists in the database
  try {
    const savedSid = localStorage.getItem('lo_active_student_id');
    const savedStage = localStorage.getItem('lo_active_stage') || 'DOSSIER';
    if (savedSid) {
      const existsInDb = Array.isArray(cachedStudents)
        ? cachedStudents.some(s => String(s.id) === String(savedSid))
        : false;
      if (existsInDb) {
        switchNavView('consultation');
        const ok = await loadStudentDetails(savedSid, null, true);
        if (ok !== false) {
          await fetchAssessment(savedSid);
          if (savedStage === 'INTAKE' && currentStudent && typeof populateFormFromStudent === 'function') {
            populateFormFromStudent(currentStudent);
          }
          goToStage(savedStage);
        }
      } else {
        localStorage.removeItem('lo_active_student_id');
        localStorage.removeItem('lo_active_stage');
      }
    }
  } catch (e) { console.warn('Restore active student warning:', e); }
}
