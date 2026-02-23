/**
 * Claims Concierge - Web UI
 * Landing page with agent cards, chat interface, and admin backlog
 */

(function () {
  'use strict';

  var TAB_HOME = 'home';
  var TAB_CONFIG = 'config';
  var TAB_MONITORING = 'monitoring';
  var TAB_ADMIN = 'admin';
  var TAB_EXECUTIVE = 'executive';

  var selectors = {
    nav: '.nav-tabs',
    panels: '.tab-panel',
  };

  /* ── Agent card definitions ── */

  var AGENTS = [
    {
      id: 'claim-chat',
      title: 'Claim Submission & Fraud',
      description: 'Conversational claim intake with real-time AI fraud detection and risk assessment.',
      department: 'GB',
      tags: ['LLM', 'XGBoost Classifier'],
      status: 'available',
      icon: '\uD83D\uDEE1\uFE0F',
    },
    {
      id: 'claim-severity',
      title: 'Claim Severity Assessment',
      description: 'AI-powered severity scoring and triage prioritization for incoming claims.',
      department: 'GB',
      tags: ['XGBoost Regressor'],
      status: 'available',
      icon: '\uD83D\uDCCA',
    },
    {
      id: 'policy-recommendation',
      title: 'Policy Recommendation',
      description: 'Personalized policy suggestions based on customer profile and coverage needs.',
      department: 'Individual',
      tags: [],
      status: 'coming-soon',
      icon: '\uD83D\uDCCB',
    },
    {
      id: 'underwriting-assistant',
      title: 'Underwriting Assistant',
      description: 'Automated risk assessment and decision support for group benefits underwriting.',
      department: 'GB',
      tags: [],
      status: 'coming-soon',
      icon: '\u2696\uFE0F',
    },
    {
      id: 'wealth-advisor',
      title: 'Wealth Planning Advisor',
      description: 'AI-guided retirement and wealth planning insights for advisors and clients.',
      department: 'Wealth',
      tags: [],
      status: 'coming-soon',
      icon: '\uD83D\uDCC8',
    },
  ];

  /* ── Tab navigation ── */

  function initTabs() {
    var nav = document.querySelector(selectors.nav);
    if (!nav) return;

    nav.addEventListener('click', function (e) {
      var link = e.target.closest('a[data-tab]');
      if (!link) return;
      e.preventDefault();
      var tabId = link.getAttribute('data-tab');
      switchTab(tabId);
    });

    function setTabFromHash() {
      var hash = (window.location.hash || '').replace('#', '') || TAB_HOME;
      switchTab(hash);
    }
    setTabFromHash();
    window.addEventListener('hashchange', setTabFromHash);
  }

  function switchTab(tabId) {
    var nav = document.querySelector(selectors.nav);
    var panels = document.querySelectorAll(selectors.panels);
    if (!nav || !panels.length) return;

    nav.querySelectorAll('a[data-tab]').forEach(function (a) {
      a.classList.toggle('active', a.getAttribute('data-tab') === tabId);
    });

    panels.forEach(function (panel) {
      panel.classList.toggle('active', panel.getAttribute('data-tab') === tabId);
    });

    window.location.hash = tabId;

    if (tabId === TAB_ADMIN) {
      refreshAdminTable();
    }
    if (tabId === TAB_CONFIG) {
      initConfig();
    }
    if (tabId === TAB_MONITORING) {
      initMonitoring();
    }
    if (tabId === TAB_EXECUTIVE) {
      initExecutive();
    }
  }

  function showSubPanel(panelTab) {
    var nav = document.querySelector(selectors.nav);
    var panels = document.querySelectorAll(selectors.panels);
    if (!nav || !panels.length) return;

    nav.querySelectorAll('a[data-tab]').forEach(function (a) {
      a.classList.toggle('active', a.getAttribute('data-tab') === TAB_HOME);
    });

    panels.forEach(function (panel) {
      panel.classList.toggle('active', panel.getAttribute('data-tab') === panelTab);
    });

    window.location.hash = panelTab;

    if (panelTab === 'claim-severity') {
      initSeverity();
    }
  }

  /* ── Agent cards ── */

  function renderAgentCards() {
    var grid = document.getElementById('agent-cards-grid');
    if (!grid) return;

    grid.innerHTML = '';

    AGENTS.forEach(function (agent) {
      var isAvailable = agent.status === 'available';
      var card = document.createElement('div');
      card.className = 'agent-card' + (isAvailable ? ' agent-card-available' : ' agent-card-disabled');
      card.setAttribute('data-agent-id', agent.id);

      var statusClass = isAvailable ? 'status-available' : 'status-coming-soon';
      var statusLabel = isAvailable ? 'Available' : 'Coming Soon';

      var deptClass = 'dept-' + agent.department.toLowerCase().replace(/\s+/g, '');

      var tagsHtml = '';
      if (agent.tags && agent.tags.length) {
        tagsHtml = agent.tags.map(function (t) {
          return '<span class="tech-badge">' + escapeHtml(t) + '</span>';
        }).join('');
      }

      card.innerHTML =
        '<div class="agent-card-header">' +
          '<span class="agent-card-icon">' + agent.icon + '</span>' +
          '<span class="status-badge ' + statusClass + '">' + escapeHtml(statusLabel) + '</span>' +
        '</div>' +
        '<h4 class="agent-card-title">' + escapeHtml(agent.title) + '</h4>' +
        '<p class="agent-card-desc">' + escapeHtml(agent.description) + '</p>' +
        '<div class="agent-card-footer">' +
          '<div class="agent-card-badges">' +
            '<span class="dept-badge ' + deptClass + '">' + escapeHtml(agent.department) + '</span>' +
            tagsHtml +
          '</div>' +
          (isAvailable
            ? '<span class="agent-card-action">Launch &rarr;</span>'
            : '') +
        '</div>';

      if (isAvailable) {
        card.addEventListener('click', function () {
          showSubPanel(agent.id);
        });
      }

      grid.appendChild(card);
    });
  }

  function initBackLinks() {
    document.querySelectorAll('[data-back-home]').forEach(function (link) {
      link.addEventListener('click', function (e) {
        e.preventDefault();
        switchTab(TAB_HOME);
      });
    });
  }

  /* ── Session ── */

  function getSessionId() {
    var key = 'claim_chat_session_id';
    try {
      if (window.sessionStorage.getItem(key)) return window.sessionStorage.getItem(key);
      var id = 'sess-' + Math.random().toString(36).slice(2, 12) + '-' + Date.now().toString(36);
      window.sessionStorage.setItem(key, id);
      return id;
    } catch (_) {
      return 'sess-' + Math.random().toString(36).slice(2, 12);
    }
  }

  /* ── Chat ── */

  function initChat() {
    var form = document.getElementById('chat-form');
    var input = document.getElementById('user-input');
    var messagesEl = document.getElementById('chat-messages');

    if (!form || !input || !messagesEl) return;

    form.addEventListener('submit', function (e) {
      e.preventDefault();
      var text = (input.value || '').trim();
      if (!text) return;

      appendMessage('user', text);
      input.value = '';

      var sessionId = getSessionId();
      var submitBtn = form.querySelector('button[type="submit"]');
      if (submitBtn) {
        submitBtn.disabled = true;
        submitBtn.textContent = 'Sending\u2026';
      }

      fetch('/api/v1/chat/message', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ session_id: sessionId, message: text }),
      })
        .then(function (res) {
          if (!res.ok) return res.json().then(function (err) { throw new Error(err.detail || res.statusText); });
          return res.json();
        })
        .then(function (data) {
          var reply = (data.reply || '').replace(/\n/g, '<br>');
          appendMessage('assistant', reply, true);
          if (data.status === 'complete') {
            refreshAdminTable();
          }
        })
        .catch(function (err) {
          appendMessage('assistant', 'Sorry, something went wrong: ' + (err.message || 'Please try again.'), true);
        })
        .finally(function () {
          if (submitBtn) {
            submitBtn.disabled = false;
            submitBtn.textContent = 'Send';
          }
        });
    });
  }

  function appendMessage(role, text, isHtml) {
    var messagesEl = document.getElementById('chat-messages');
    if (!messagesEl) return;

    var empty = messagesEl.querySelector('.empty-state');
    if (empty) empty.remove();

    var div = document.createElement('div');
    div.className = 'message ' + role;
    var meta = role === 'user' ? 'You' : 'Assistant';
    var time = new Date().toLocaleTimeString([], { hour: '2-digit', minute: '2-digit' });
    var content = isHtml ? text : escapeHtml(text);
    div.innerHTML =
      '<span class="message-text">' + content + '</span>' +
      '<div class="message-meta">' + escapeHtml(meta) + ' \u00B7 ' + time + '</div>';
    messagesEl.appendChild(div);
    messagesEl.scrollTop = messagesEl.scrollHeight;
  }

  function escapeHtml(s) {
    var div = document.createElement('div');
    div.textContent = s;
    return div.innerHTML;
  }

  /* ── Admin claims backlog ── */

  function refreshAdminTable() {
    var tbody = document.getElementById('claims-tbody');
    if (!tbody) return;

    fetch('/api/v1/admin/claims')
      .then(function (res) { return res.json(); })
      .then(function (data) {
        var claims = data.claims || [];
        tbody.innerHTML = '';

        if (claims.length === 0) {
          tbody.innerHTML =
            '<tr id="claims-empty"><td colspan="4" class="claims-empty-cell">No claims filed yet.</td></tr>';
          return;
        }

        claims.forEach(function (c) {
          var tr = document.createElement('tr');
          var filed = new Date(c.filed_at);
          var filedStr = filed.toLocaleDateString(undefined, { year: 'numeric', month: 'short', day: 'numeric' }) +
            ' ' + filed.toLocaleTimeString([], { hour: '2-digit', minute: '2-digit' });

          var resultClass = 'result-badge ';
          if (c.result === 'fraud') resultClass += 'result-fraud';
          else if (c.result === 'suspicious') resultClass += 'result-suspicious';
          else resultClass += 'result-legitimate';

          var resultLabel = c.result.charAt(0).toUpperCase() + c.result.slice(1);

          var detailPairs = [];
          var details = c.details || {};
          var showKeys = ['Make', 'Age', 'VehicleCategory', 'AccidentArea', 'Fault',
            'PoliceReportFiled', 'WitnessPresent', 'MaritalStatus', 'BasePolicy'];
          showKeys.forEach(function (k) {
            if (details[k] != null) detailPairs.push('<strong>' + escapeHtml(k) + ':</strong> ' + escapeHtml(String(details[k])));
          });
          var detailHtml = detailPairs.length > 0
            ? detailPairs.join(' &middot; ')
            : '<span class="text-muted">\u2014</span>';

          tr.innerHTML =
            '<td class="cell-id">' + escapeHtml(c.claim_id) + '</td>' +
            '<td>' + escapeHtml(filedStr) + '</td>' +
            '<td><span class="' + resultClass + '">' + escapeHtml(resultLabel) + '</span></td>' +
            '<td class="cell-details">' + detailHtml + '</td>';
          tbody.appendChild(tr);
        });
      })
      .catch(function () {
        if (tbody) {
          tbody.innerHTML =
            '<tr><td colspan="4" class="claims-empty-cell">Failed to load claims.</td></tr>';
        }
      });
  }

  /* ── Severity panel ── */

  var _severityInitialised = false;

  function initSeverity() {
    if (_severityInitialised) return;
    _severityInitialised = true;

    loadSeverityModelInfo();

    var runBtn = document.getElementById('severity-run-btn');
    if (runBtn) {
      runBtn.addEventListener('click', runSeveritySample);
    }
  }

  function loadSeverityModelInfo() {
    var container = document.getElementById('severity-model-info');
    if (!container) return;

    fetch('/api/v1/severity/model-info')
      .then(function (res) { return res.json(); })
      .then(function (info) {
        var perf = info.xgboost_performance || {};
        var baseline = info.baseline_performance || {};
        var improvement = info.improvement || {};
        var topFeatures = (info.top_features || []).slice(0, 5);

        container.innerHTML =
          '<div class="severity-model-grid">' +
            '<div class="severity-stat">' +
              '<div class="severity-stat-value">XGBoost</div>' +
              '<div class="severity-stat-label">Model</div>' +
            '</div>' +
            '<div class="severity-stat">' +
              '<div class="severity-stat-value">' + (info.n_features || 0) + '</div>' +
              '<div class="severity-stat-label">Features</div>' +
            '</div>' +
            '<div class="severity-stat">' +
              '<div class="severity-stat-value">$' + formatNum(perf.mae) + '</div>' +
              '<div class="severity-stat-label">MAE</div>' +
            '</div>' +
            '<div class="severity-stat">' +
              '<div class="severity-stat-value">' + (perf.r2 ? perf.r2.toFixed(4) : '—') + '</div>' +
              '<div class="severity-stat-label">R²</div>' +
            '</div>' +
            '<div class="severity-stat">' +
              '<div class="severity-stat-value">' + (improvement.mae_improvement_pct ? improvement.mae_improvement_pct.toFixed(1) + '%' : '—') + '</div>' +
              '<div class="severity-stat-label">vs Baseline</div>' +
            '</div>' +
            '<div class="severity-stat">' +
              '<div class="severity-stat-value">' + formatNum(info.dataset_size) + '</div>' +
              '<div class="severity-stat-label">Training Size</div>' +
            '</div>' +
          '</div>' +
          (topFeatures.length > 0
            ? '<div class="severity-top-features"><strong>Top features:</strong> ' + topFeatures.map(escapeHtml).join(', ') + '</div>'
            : '');
      })
      .catch(function () {
        container.innerHTML = '<div class="severity-model-loading">Could not load model info.</div>';
      });
  }

  function runSeveritySample() {
    var resultsEl = document.getElementById('severity-results');
    var summaryEl = document.getElementById('severity-summary');
    var runBtn = document.getElementById('severity-run-btn');
    var countSel = document.getElementById('severity-sample-count');
    var n = countSel ? parseInt(countSel.value, 10) : 5;

    if (!resultsEl) return;

    resultsEl.innerHTML = '<div class="severity-loading">Running predictions&hellip;</div>';
    if (summaryEl) summaryEl.style.display = 'none';
    if (runBtn) { runBtn.disabled = true; runBtn.textContent = 'Running\u2026'; }

    fetch('/api/v1/severity/sample?n=' + n)
      .then(function (res) {
        if (!res.ok) return res.json().then(function (err) { throw new Error(err.detail || res.statusText); });
        return res.json();
      })
      .then(function (data) {
        renderSeverityResults(data, resultsEl, summaryEl);
        var predCountEl = document.getElementById('severity-pred-count');
        if (predCountEl && data.model_info) {
          predCountEl.textContent = 'Total predictions served: ' + data.model_info.predictions_served;
        }
      })
      .catch(function (err) {
        resultsEl.innerHTML = '<div class="severity-error">Error: ' + escapeHtml(err.message) + '</div>';
      })
      .finally(function () {
        if (runBtn) { runBtn.disabled = false; runBtn.textContent = 'Run Sample Predictions'; }
      });
  }

  function renderSeverityResults(data, resultsEl, summaryEl) {
    var preds = data.predictions || [];
    if (preds.length === 0) {
      resultsEl.innerHTML = '<div class="severity-empty-state">No predictions returned.</div>';
      return;
    }

    // Summary
    if (summaryEl) {
      summaryEl.style.display = 'block';
      summaryEl.innerHTML =
        '<h3 class="severity-summary-title">Summary (' + data.total_processed + ' claims)</h3>' +
        '<div class="severity-summary-grid">' +
          '<div class="severity-summary-stat">' +
            '<span class="severity-summary-value">$' + formatNum(data.average_predicted_amount) + '</span>' +
            '<span class="severity-summary-label">Avg Predicted</span>' +
          '</div>' +
          (data.average_actual_amount != null
            ? '<div class="severity-summary-stat">' +
                '<span class="severity-summary-value">$' + formatNum(data.average_actual_amount) + '</span>' +
                '<span class="severity-summary-label">Avg Actual</span>' +
              '</div>'
            : '') +
          (data.average_error != null
            ? '<div class="severity-summary-stat">' +
                '<span class="severity-summary-value">$' + formatNum(data.average_error) + '</span>' +
                '<span class="severity-summary-label">Avg Error</span>' +
              '</div>'
            : '') +
          (data.average_error_pct != null
            ? '<div class="severity-summary-stat">' +
                '<span class="severity-summary-value">' + data.average_error_pct.toFixed(1) + '%</span>' +
                '<span class="severity-summary-label">Avg Error %</span>' +
              '</div>'
            : '') +
        '</div>';
    }

    // Results table
    var html =
      '<div class="claims-table-wrap">' +
      '<table class="claims-table severity-table">' +
      '<thead><tr>' +
        '<th>Claim</th>' +
        '<th>Predicted</th>' +
        '<th>Actual</th>' +
        '<th>Error</th>' +
        '<th>Severity</th>' +
        '<th>Priority</th>' +
        '<th>Recommendation</th>' +
      '</tr></thead><tbody>';

    preds.forEach(function (p) {
      var sevClass = 'severity-badge severity-' + (p.severity_level || 'minimal');
      var prioClass = 'priority-badge priority-' + (p.priority || 'low');
      var errorCell = p.error != null
        ? '$' + formatNum(p.error) + ' <span class="severity-error-pct">(' + (p.error_pct != null ? p.error_pct.toFixed(1) : '?') + '%)</span>'
        : '—';

      html +=
        '<tr>' +
          '<td class="cell-id">' + escapeHtml(p.claim_id || '—') + '</td>' +
          '<td><strong>$' + formatNum(p.predicted_amount) + '</strong></td>' +
          '<td>' + (p.actual_amount != null ? '$' + formatNum(p.actual_amount) : '—') + '</td>' +
          '<td>' + errorCell + '</td>' +
          '<td><span class="' + sevClass + '">' + escapeHtml(capitalise(p.severity_level)) + '</span></td>' +
          '<td><span class="' + prioClass + '">' + escapeHtml(capitalise(p.priority)) + '</span></td>' +
          '<td class="cell-details">' + escapeHtml(p.recommendation || '') + '</td>' +
        '</tr>';
    });

    html += '</tbody></table></div>';
    resultsEl.innerHTML = html;
  }

  function formatNum(n) {
    if (n == null) return '—';
    return Number(n).toLocaleString(undefined, { minimumFractionDigits: 2, maximumFractionDigits: 2 });
  }

  function capitalise(s) {
    if (!s) return '';
    return s.charAt(0).toUpperCase() + s.slice(1);
  }

  /* ═══════════════════════════════════════════════
     Configuration Page
     ═══════════════════════════════════════════════ */

  var _configInitialised = false;

  /* Mock data */
  var FRAUD_MODEL_VERSIONS = [
    { version: 'v1', trained: '2026-02-15', roc_auc: 0.8389, desc: 'Baseline XGBoost (n_estimators=100, max_depth=5, lr=0.1)' },
    { version: 'v2-candidate', trained: '2026-02-10', roc_auc: 0.8612, desc: 'Tuned XGBoost (n_estimators=200, max_depth=7, lr=0.05)' },
    { version: 'v3-experimental', trained: '2026-02-01', roc_auc: 0.8201, desc: 'LightGBM experiment (n_estimators=150, num_leaves=31)' },
  ];

  var SEVERITY_MODEL_VERSIONS = [
    { version: 'severity_v1', trained: '2026-02-14', mae: 1161.26, r2: 0.5354, desc: 'XGBoost regressor with log1p transform' },
    { version: 'severity_v2-tuned', trained: '2026-02-08', mae: 1042.15, r2: 0.5891, desc: 'Tuned XGBoost with feature selection' },
  ];

  var LLM_MODELS_BY_PROVIDER = {
    openai: ['gpt-4o', 'gpt-4o-mini', 'gpt-4-turbo', 'gpt-3.5-turbo'],
    azure: ['gpt-4o (Azure)', 'gpt-4-turbo (Azure)', 'gpt-35-turbo (Azure)'],
    anthropic: ['claude-3.5-sonnet', 'claude-3-opus', 'claude-3-haiku'],
    ollama: ['llama3.1:70b', 'llama3.1:8b', 'mistral:7b', 'codellama:13b'],
  };

  var PROMPT_TEMPLATES = {
    'default': "You are an insurance claim intake assistant. Collect information about a new insurance claim through natural conversation.\n\nREQUIRED FIELDS \u2014 use these exact names and types so the fraud prediction API works:\n- claim_id, Age, AgeOfPolicyHolder, Year, Deductible\n- WeekOfMonthClaimed, WeekOfMonth, Fault, Make, Sex\n- MaritalStatus, PolicyType, BasePolicy, VehicleCategory\n- VehiclePrice, Month, MonthClaimed, DayOfWeek, DayOfWeekClaimed\n- AccidentArea, PoliceReportFiled, WitnessPresent, AgentType\n- NumberOfSuppliments, AddressChange_Claim, NumberOfCars\n- PastNumberOfClaims, AgeOfVehicle, DriverRating\n\nRULES:\n1. Ask in natural language for information the user has not yet provided.\n2. For this DEMO, make reasonable assumptions when needed.\n3. Keep replies concise and professional. Ask one or two questions at a time.\n4. When you have enough info, output CLAIM_JSON: followed by valid JSON.\n5. Do not output CLAIM_JSON until every field has a value.",
    'concise': "You are a fast-track insurance claim assistant. Collect claim details efficiently in as few turns as possible.\n\nAsk for key details (vehicle, accident, policyholder) in grouped questions. Use demo defaults aggressively. Output CLAIM_JSON as soon as minimum viable data is collected.\n\nBe brief. No unnecessary pleasantries.",
    'detailed': "You are a thorough insurance claim intake specialist. Your goal is to collect comprehensive and accurate information.\n\nREQUIRED FIELDS: claim_id, Age, AgeOfPolicyHolder, Year, Deductible, WeekOfMonthClaimed, WeekOfMonth, Fault, Make, Sex, MaritalStatus, PolicyType, BasePolicy, VehicleCategory, VehiclePrice, Month, MonthClaimed, DayOfWeek, DayOfWeekClaimed, AccidentArea, PoliceReportFiled, WitnessPresent, AgentType, NumberOfSuppliments, AddressChange_Claim, NumberOfCars, PastNumberOfClaims, AgeOfVehicle, DriverRating\n\nRULES:\n1. Ask ONE question at a time for maximum clarity.\n2. Confirm each answer before moving on.\n3. Explain WHY each piece of information is needed.\n4. Only use assumptions as a last resort \u2014 always ask first.\n5. Provide a summary of all collected fields before outputting CLAIM_JSON.",
  };

  var FRAUD_THRESHOLD_DEFAULTS = { high: 0.7, medium: 0.5, suspicious: 0.3 };
  var SEVERITY_THRESHOLD_DEFAULTS = { critical: 25000, high: 10000, medium: 5000, low: 2000 };

  function initConfig() {
    if (_configInitialised) return;
    _configInitialised = true;

    initConfigCollapse();
    initModelSelectors();
    initLLMConfig();
    initPromptConfig();
    initThresholds();
  }

  function initConfigCollapse() {
    document.querySelectorAll('.config-card-header[data-collapse]').forEach(function (header) {
      header.addEventListener('click', function () {
        var card = header.closest('.config-card');
        card.classList.toggle('collapsed');
      });
    });
  }

  function flashSaveMsg(id, text) {
    var el = document.getElementById(id);
    if (!el) return;
    el.textContent = text || 'Saved successfully';
    el.classList.add('visible');
    setTimeout(function () { el.classList.remove('visible'); }, 2000);
  }

  function cfgLoad(key, fallback) {
    try {
      var v = localStorage.getItem('cfg_' + key);
      return v ? JSON.parse(v) : fallback;
    } catch (_) { return fallback; }
  }

  function cfgSave(key, val) {
    try { localStorage.setItem('cfg_' + key, JSON.stringify(val)); } catch (_) {}
  }

  /* Model selectors */
  function initModelSelectors() {
    var fraudSel = document.getElementById('cfg-fraud-model');
    var sevSel = document.getElementById('cfg-severity-model');
    var fraudMeta = document.getElementById('cfg-fraud-model-meta');
    var sevMeta = document.getElementById('cfg-severity-model-meta');

    var savedFraud = cfgLoad('fraud_model', 'v1');
    var savedSev = cfgLoad('severity_model', 'severity_v1');

    FRAUD_MODEL_VERSIONS.forEach(function (m) {
      var opt = document.createElement('option');
      opt.value = m.version;
      opt.textContent = m.version + ' (ROC-AUC ' + m.roc_auc.toFixed(4) + ')';
      if (m.version === savedFraud) opt.selected = true;
      fraudSel.appendChild(opt);
    });

    SEVERITY_MODEL_VERSIONS.forEach(function (m) {
      var opt = document.createElement('option');
      opt.value = m.version;
      opt.textContent = m.version + ' (MAE $' + formatNum(m.mae) + ')';
      if (m.version === savedSev) opt.selected = true;
      sevSel.appendChild(opt);
    });

    function updateMeta() {
      var fm = FRAUD_MODEL_VERSIONS.find(function (m) { return m.version === fraudSel.value; });
      var sm = SEVERITY_MODEL_VERSIONS.find(function (m) { return m.version === sevSel.value; });
      if (fm) fraudMeta.textContent = 'Trained: ' + fm.trained + ' \u2022 ' + fm.desc;
      if (sm) sevMeta.textContent = 'Trained: ' + sm.trained + ' \u2022 R\u00B2 ' + sm.r2.toFixed(4) + ' \u2022 ' + sm.desc;
    }
    fraudSel.addEventListener('change', updateMeta);
    sevSel.addEventListener('change', updateMeta);
    updateMeta();

    document.getElementById('cfg-models-save').addEventListener('click', function () {
      cfgSave('fraud_model', fraudSel.value);
      cfgSave('severity_model', sevSel.value);
      flashSaveMsg('cfg-models-msg');
    });
  }

  /* LLM Config */
  function initLLMConfig() {
    var providerSel = document.getElementById('cfg-llm-provider');
    var modelSel = document.getElementById('cfg-llm-model');
    var tempSlider = document.getElementById('cfg-llm-temp');
    var tempVal = document.getElementById('cfg-llm-temp-val');
    var tokensInput = document.getElementById('cfg-llm-tokens');
    var keyInput = document.getElementById('cfg-llm-key');
    var keyToggle = document.getElementById('cfg-llm-key-toggle');

    var saved = cfgLoad('llm', { provider: 'openai', model: 'gpt-4o', temp: 0.4, tokens: 1024, key: '' });
    providerSel.value = saved.provider;
    tempSlider.value = saved.temp;
    tempVal.textContent = saved.temp;
    tokensInput.value = saved.tokens;
    keyInput.value = saved.key;

    function populateModels() {
      var models = LLM_MODELS_BY_PROVIDER[providerSel.value] || [];
      modelSel.innerHTML = '';
      models.forEach(function (m) {
        var opt = document.createElement('option');
        opt.value = m;
        opt.textContent = m;
        if (m === saved.model) opt.selected = true;
        modelSel.appendChild(opt);
      });
    }
    providerSel.addEventListener('change', populateModels);
    populateModels();

    tempSlider.addEventListener('input', function () {
      tempVal.textContent = parseFloat(tempSlider.value).toFixed(2);
    });

    keyToggle.addEventListener('click', function () {
      keyInput.type = keyInput.type === 'password' ? 'text' : 'password';
    });

    document.getElementById('cfg-llm-save').addEventListener('click', function () {
      cfgSave('llm', {
        provider: providerSel.value,
        model: modelSel.value,
        temp: parseFloat(tempSlider.value),
        tokens: parseInt(tokensInput.value, 10),
        key: keyInput.value,
      });
      flashSaveMsg('cfg-llm-msg');
    });
  }

  /* Prompt Config */
  function initPromptConfig() {
    var templateSel = document.getElementById('cfg-prompt-template');
    var preview = document.getElementById('cfg-prompt-preview');
    var customToggle = document.getElementById('cfg-prompt-custom-toggle');
    var customArea = document.getElementById('cfg-prompt-custom');

    var saved = cfgLoad('prompt', { template: 'default', customEnabled: false, customText: '' });
    templateSel.value = saved.template;
    customToggle.checked = saved.customEnabled;
    customArea.value = saved.customText;
    customArea.disabled = !saved.customEnabled;

    function updatePreview() {
      preview.value = PROMPT_TEMPLATES[templateSel.value] || '';
    }
    templateSel.addEventListener('change', updatePreview);
    updatePreview();

    customToggle.addEventListener('change', function () {
      customArea.disabled = !customToggle.checked;
      if (customToggle.checked && !customArea.value) {
        customArea.value = preview.value;
      }
    });

    document.getElementById('cfg-prompt-save').addEventListener('click', function () {
      cfgSave('prompt', {
        template: templateSel.value,
        customEnabled: customToggle.checked,
        customText: customArea.value,
      });
      flashSaveMsg('cfg-prompt-msg');
    });
  }

  /* Thresholds */
  function initThresholds() {
    var elFH = document.getElementById('cfg-thresh-fraud-high');
    var elFM = document.getElementById('cfg-thresh-fraud-med');
    var elFS = document.getElementById('cfg-thresh-fraud-sus');
    var elSC = document.getElementById('cfg-thresh-sev-critical');
    var elSH = document.getElementById('cfg-thresh-sev-high');
    var elSM = document.getElementById('cfg-thresh-sev-med');
    var elSL = document.getElementById('cfg-thresh-sev-low');

    var savedFraud = cfgLoad('thresh_fraud', FRAUD_THRESHOLD_DEFAULTS);
    var savedSev = cfgLoad('thresh_sev', SEVERITY_THRESHOLD_DEFAULTS);

    elFH.value = savedFraud.high;
    elFM.value = savedFraud.medium;
    elFS.value = savedFraud.suspicious;
    elSC.value = savedSev.critical;
    elSH.value = savedSev.high;
    elSM.value = savedSev.medium;
    elSL.value = savedSev.low;

    function renderFraudBar() {
      var h = parseFloat(elFH.value) || 0.7;
      var m = parseFloat(elFM.value) || 0.5;
      var s = parseFloat(elFS.value) || 0.3;
      var bar = document.getElementById('fraud-threshold-bar');
      var segHigh = (1 - h) * 100;
      var segMed = (h - m) * 100;
      var segSus = (m - s) * 100;
      var segLeg = s * 100;
      bar.innerHTML =
        '<div class="threshold-bar-segment threshold-seg-fraud" style="flex:' + segHigh + '">High (' + h.toFixed(2) + '-1.0)</div>' +
        '<div class="threshold-bar-segment threshold-seg-medium" style="flex:' + segMed + '">Medium (' + m.toFixed(2) + '-' + h.toFixed(2) + ')</div>' +
        '<div class="threshold-bar-segment threshold-seg-suspicious" style="flex:' + segSus + '">Suspicious (' + s.toFixed(2) + '-' + m.toFixed(2) + ')</div>' +
        '<div class="threshold-bar-segment threshold-seg-legit" style="flex:' + segLeg + '">Legit (0-' + s.toFixed(2) + ')</div>';
    }

    function renderSeverityBar() {
      var c = parseInt(elSC.value, 10) || 25000;
      var h = parseInt(elSH.value, 10) || 10000;
      var m = parseInt(elSM.value, 10) || 5000;
      var l = parseInt(elSL.value, 10) || 2000;
      var max = c * 1.5;
      var bar = document.getElementById('severity-threshold-bar');
      bar.innerHTML =
        '<div class="threshold-bar-segment threshold-seg-critical" style="flex:' + ((max - c) / max * 100) + '">Critical ($' + c.toLocaleString() + '+)</div>' +
        '<div class="threshold-bar-segment threshold-seg-high" style="flex:' + ((c - h) / max * 100) + '">High</div>' +
        '<div class="threshold-bar-segment threshold-seg-med" style="flex:' + ((h - m) / max * 100) + '">Medium</div>' +
        '<div class="threshold-bar-segment threshold-seg-low" style="flex:' + ((m - l) / max * 100) + '">Low</div>' +
        '<div class="threshold-bar-segment threshold-seg-minimal" style="flex:' + (l / max * 100) + '">Minimal</div>';
    }

    [elFH, elFM, elFS].forEach(function (el) { el.addEventListener('input', renderFraudBar); });
    [elSC, elSH, elSM, elSL].forEach(function (el) { el.addEventListener('input', renderSeverityBar); });
    renderFraudBar();
    renderSeverityBar();

    document.getElementById('cfg-thresholds-save').addEventListener('click', function () {
      cfgSave('thresh_fraud', {
        high: parseFloat(elFH.value),
        medium: parseFloat(elFM.value),
        suspicious: parseFloat(elFS.value),
      });
      cfgSave('thresh_sev', {
        critical: parseInt(elSC.value, 10),
        high: parseInt(elSH.value, 10),
        medium: parseInt(elSM.value, 10),
        low: parseInt(elSL.value, 10),
      });
      flashSaveMsg('cfg-thresholds-msg');
    });

    document.getElementById('cfg-thresholds-reset').addEventListener('click', function () {
      elFH.value = FRAUD_THRESHOLD_DEFAULTS.high;
      elFM.value = FRAUD_THRESHOLD_DEFAULTS.medium;
      elFS.value = FRAUD_THRESHOLD_DEFAULTS.suspicious;
      elSC.value = SEVERITY_THRESHOLD_DEFAULTS.critical;
      elSH.value = SEVERITY_THRESHOLD_DEFAULTS.high;
      elSM.value = SEVERITY_THRESHOLD_DEFAULTS.medium;
      elSL.value = SEVERITY_THRESHOLD_DEFAULTS.low;
      renderFraudBar();
      renderSeverityBar();
      cfgSave('thresh_fraud', FRAUD_THRESHOLD_DEFAULTS);
      cfgSave('thresh_sev', SEVERITY_THRESHOLD_DEFAULTS);
      flashSaveMsg('cfg-thresholds-msg', 'Reset to defaults');
    });
  }

  /* ═══════════════════════════════════════════════
     Monitoring Page
     ═══════════════════════════════════════════════ */

  var _monitoringInitialised = false;
  var _monCharts = {};

  var MON_KPI_DATA = [
    { label: 'Uptime', value: '99.97%', color: 'green' },
    { label: 'Predictions Served', value: '12,847', color: 'green' },
    { label: 'Active Models', value: '2', color: 'green' },
    { label: 'LLM Status', value: 'Connected', color: 'green' },
    { label: 'Avg Response Time', value: '142ms', color: 'green' },
    { label: 'Error Rate', value: '0.12%', color: 'green' },
  ];

  var MON_FRAUD_METRICS = [
    { label: 'ROC-AUC', value: '0.8389', trend: 'up', delta: '+0.012' },
    { label: 'Precision', value: '0.7654', trend: 'up', delta: '+0.008' },
    { label: 'Recall', value: '0.8380', trend: 'flat', delta: '+0.001' },
    { label: 'F1-Score', value: '0.8001', trend: 'up', delta: '+0.005' },
  ];

  var MON_SEVERITY_METRICS = [
    { label: 'MAE', value: '$1,161', trend: 'up', delta: '-$42' },
    { label: 'R\u00B2', value: '0.5354', trend: 'up', delta: '+0.018' },
    { label: 'RMSE', value: '$2,847', trend: 'up', delta: '-$63' },
    { label: 'MAPE', value: '18.4%', trend: 'down', delta: '+1.2%' },
  ];

  var MON_DRIFT_FEATURES = [
    { feature: 'VehiclePrice', psi: 0.032, status: 'ok' },
    { feature: 'Age', psi: 0.018, status: 'ok' },
    { feature: 'Deductible', psi: 0.112, status: 'warn' },
    { feature: 'AgeOfVehicle', psi: 0.009, status: 'ok' },
    { feature: 'DriverRating', psi: 0.005, status: 'ok' },
    { feature: 'NumberOfCars', psi: 0.187, status: 'alert' },
    { feature: 'PastNumberOfClaims', psi: 0.041, status: 'ok' },
    { feature: 'WeekOfMonth', psi: 0.022, status: 'ok' },
  ];

  var MON_ALERTS = [
    { ts: '2026-02-17 09:14:02', severity: 'critical', msg: 'Feature drift detected on NumberOfCars (PSI 0.187 > 0.15 threshold)' },
    { ts: '2026-02-17 08:45:18', severity: 'warning', msg: 'Deductible feature approaching drift threshold (PSI 0.112)' },
    { ts: '2026-02-17 07:30:00', severity: 'info', msg: 'Daily model evaluation completed \u2014 all metrics within tolerance' },
    { ts: '2026-02-16 22:15:33', severity: 'warning', msg: 'LLM response latency spike detected (avg 2.1s over 5-min window)' },
    { ts: '2026-02-16 18:02:11', severity: 'info', msg: 'Severity model prediction count crossed 5,000 milestone' },
    { ts: '2026-02-16 14:48:55', severity: 'critical', msg: 'Model retraining recommended \u2014 fraud recall dropped below 0.82 on validation set' },
    { ts: '2026-02-16 10:00:00', severity: 'info', msg: 'Scheduled health check passed \u2014 all systems operational' },
    { ts: '2026-02-15 23:30:12', severity: 'warning', msg: 'Prediction volume 40% above weekly average \u2014 monitor for capacity' },
    { ts: '2026-02-15 16:22:08', severity: 'info', msg: 'New fraud model v2-candidate registered in model registry' },
  ];

  function initMonitoring() {
    if (_monitoringInitialised) return;
    _monitoringInitialised = true;

    renderKPIs();
    renderPerfMetrics();
    renderCharts();
    renderDrift();
    renderAlerts();
    initAlertFilters();
  }

  function renderKPIs() {
    var grid = document.getElementById('mon-kpi-grid');
    if (!grid) return;
    grid.innerHTML = '';
    MON_KPI_DATA.forEach(function (kpi) {
      var card = document.createElement('div');
      card.className = 'mon-kpi-card';
      card.innerHTML =
        '<div class="mon-kpi-value"><span class="mon-kpi-indicator mon-kpi-' + kpi.color + '"></span>' + escapeHtml(kpi.value) + '</div>' +
        '<div class="mon-kpi-label">' + escapeHtml(kpi.label) + '</div>';
      grid.appendChild(card);
    });
  }

  function renderPerfMetrics() {
    var fraudGrid = document.getElementById('mon-fraud-metrics');
    var sevGrid = document.getElementById('mon-severity-metrics');
    var fraudDate = document.getElementById('mon-fraud-eval-date');
    var sevDate = document.getElementById('mon-severity-eval-date');

    if (fraudDate) fraudDate.textContent = 'Last evaluated: Feb 17, 2026 07:30';
    if (sevDate) sevDate.textContent = 'Last evaluated: Feb 17, 2026 07:30';

    function renderGrid(container, metrics) {
      if (!container) return;
      container.innerHTML = '';
      metrics.forEach(function (m) {
        var trendClass = m.trend === 'up' ? 'mon-trend-up' : m.trend === 'down' ? 'mon-trend-down' : 'mon-trend-flat';
        var arrow = m.trend === 'up' ? '\u25B2' : m.trend === 'down' ? '\u25BC' : '\u25C6';
        var div = document.createElement('div');
        div.className = 'mon-metric';
        div.innerHTML =
          '<div class="mon-metric-value">' + escapeHtml(m.value) + '</div>' +
          '<div class="mon-metric-label">' + escapeHtml(m.label) + '</div>' +
          '<div class="mon-metric-trend ' + trendClass + '">' + arrow + ' ' + escapeHtml(m.delta) + '</div>';
        container.appendChild(div);
      });
    }

    renderGrid(fraudGrid, MON_FRAUD_METRICS);
    renderGrid(sevGrid, MON_SEVERITY_METRICS);
  }

  function renderCharts() {
    if (typeof Chart === 'undefined') return;

    var sunDark = '#0E3846';
    var sunMarigold = '#ECAB23';
    var sunBorder = '#E2E8ED';

    /* ROC-AUC Trend */
    var rocCtx = document.getElementById('chart-roc-trend');
    if (rocCtx) {
      _monCharts.roc = new Chart(rocCtx, {
        type: 'line',
        data: {
          labels: ['Mar', 'Apr', 'May', 'Jun', 'Jul', 'Aug', 'Sep', 'Oct', 'Nov', 'Dec', 'Jan', 'Feb'],
          datasets: [{
            label: 'ROC-AUC',
            data: [0.8120, 0.8185, 0.8210, 0.8195, 0.8240, 0.8265, 0.8290, 0.8310, 0.8345, 0.8360, 0.8377, 0.8389],
            borderColor: sunDark,
            backgroundColor: 'rgba(14, 56, 70, 0.08)',
            fill: true,
            tension: 0.35,
            pointRadius: 4,
            pointBackgroundColor: sunDark,
          }],
        },
        options: {
          responsive: true,
          maintainAspectRatio: false,
          plugins: { legend: { display: false } },
          scales: {
            y: { min: 0.78, max: 0.88, grid: { color: sunBorder } },
            x: { grid: { display: false } },
          },
        },
      });
    }

    /* Prediction Volume */
    var volCtx = document.getElementById('chart-pred-volume');
    if (volCtx) {
      var days = [];
      var fraudVol = [];
      var sevVol = [];
      for (var d = 13; d >= 0; d--) {
        var dt = new Date();
        dt.setDate(dt.getDate() - d);
        days.push((dt.getMonth() + 1) + '/' + dt.getDate());
        fraudVol.push(Math.floor(300 + Math.random() * 250));
        sevVol.push(Math.floor(200 + Math.random() * 180));
      }
      _monCharts.vol = new Chart(volCtx, {
        type: 'bar',
        data: {
          labels: days,
          datasets: [
            { label: 'Fraud', data: fraudVol, backgroundColor: sunDark, borderRadius: 3 },
            { label: 'Severity', data: sevVol, backgroundColor: sunMarigold, borderRadius: 3 },
          ],
        },
        options: {
          responsive: true,
          maintainAspectRatio: false,
          plugins: { legend: { position: 'top', labels: { boxWidth: 12, font: { size: 11 } } } },
          scales: {
            y: { beginAtZero: true, grid: { color: sunBorder } },
            x: { grid: { display: false } },
          },
        },
      });
    }

    /* Fraud Risk Distribution */
    var fraudDistCtx = document.getElementById('chart-fraud-dist');
    if (fraudDistCtx) {
      _monCharts.fraudDist = new Chart(fraudDistCtx, {
        type: 'doughnut',
        data: {
          labels: ['High Risk', 'Medium Risk', 'Suspicious', 'Legitimate'],
          datasets: [{
            data: [812, 1543, 2876, 7616],
            backgroundColor: ['#991B1B', '#D97706', '#CA8A04', '#2D7D46'],
            borderWidth: 2,
            borderColor: '#fff',
          }],
        },
        options: {
          responsive: true,
          maintainAspectRatio: false,
          plugins: {
            legend: { position: 'bottom', labels: { padding: 14, boxWidth: 12, font: { size: 11 } } },
          },
        },
      });
    }

    /* Severity Distribution */
    var sevDistCtx = document.getElementById('chart-severity-dist');
    if (sevDistCtx) {
      _monCharts.sevDist = new Chart(sevDistCtx, {
        type: 'bar',
        data: {
          labels: ['Critical', 'High', 'Medium', 'Low', 'Minimal'],
          datasets: [{
            label: 'Claims',
            data: [234, 891, 1678, 2145, 3899],
            backgroundColor: ['#991B1B', '#C2410C', '#D97706', '#2563EB', '#2D7D46'],
            borderRadius: 4,
          }],
        },
        options: {
          indexAxis: 'y',
          responsive: true,
          maintainAspectRatio: false,
          plugins: { legend: { display: false } },
          scales: {
            x: { beginAtZero: true, grid: { color: sunBorder } },
            y: { grid: { display: false } },
          },
        },
      });
    }
  }

  function renderDrift() {
    var tbody = document.getElementById('mon-drift-tbody');
    if (tbody) {
      tbody.innerHTML = '';
      MON_DRIFT_FEATURES.forEach(function (f) {
        var tr = document.createElement('tr');
        var badgeClass = f.status === 'ok' ? 'drift-ok' : f.status === 'warn' ? 'drift-warn' : 'drift-alert';
        var statusLabel = f.status === 'ok' ? 'No Drift' : f.status === 'warn' ? 'Warning' : 'Drift Detected';
        tr.innerHTML =
          '<td><strong>' + escapeHtml(f.feature) + '</strong></td>' +
          '<td>' + f.psi.toFixed(3) + '</td>' +
          '<td><span class="drift-badge ' + badgeClass + '">' + escapeHtml(statusLabel) + '</span></td>';
        tbody.appendChild(tr);
      });
    }

    var predDrift = document.getElementById('mon-pred-drift');
    if (predDrift) {
      predDrift.innerHTML =
        '<div class="mon-drift-pred-title">Prediction Drift</div>' +
        '<div class="mon-drift-pred-stat">' +
          '<div class="mon-drift-pred-stat-label">Mean Prediction Shift</div>' +
          '<div class="mon-drift-pred-stat-value">+0.023</div>' +
        '</div>' +
        '<div class="mon-drift-pred-stat">' +
          '<div class="mon-drift-pred-stat-label">KL Divergence</div>' +
          '<div class="mon-drift-pred-stat-value">0.041</div>' +
        '</div>' +
        '<div class="mon-drift-pred-stat">' +
          '<div class="mon-drift-pred-stat-label">Status</div>' +
          '<span class="drift-badge drift-ok">Stable</span>' +
        '</div>';
    }
  }

  function renderAlerts(filter) {
    var tbody = document.getElementById('mon-alerts-tbody');
    if (!tbody) return;
    tbody.innerHTML = '';

    var filtered = !filter || filter === 'all'
      ? MON_ALERTS
      : MON_ALERTS.filter(function (a) { return a.severity === filter; });

    if (filtered.length === 0) {
      tbody.innerHTML = '<tr><td colspan="3" class="claims-empty-cell">No alerts match the selected filter.</td></tr>';
      return;
    }

    filtered.forEach(function (a) {
      var tr = document.createElement('tr');
      var badgeClass = 'alert-' + a.severity;
      var sevLabel = a.severity.charAt(0).toUpperCase() + a.severity.slice(1);
      tr.setAttribute('data-severity', a.severity);
      tr.innerHTML =
        '<td class="cell-ts">' + escapeHtml(a.ts) + '</td>' +
        '<td><span class="alert-badge ' + badgeClass + '">' + escapeHtml(sevLabel) + '</span></td>' +
        '<td>' + escapeHtml(a.msg) + '</td>';
      tbody.appendChild(tr);
    });
  }

  function initAlertFilters() {
    var container = document.getElementById('mon-alert-filters');
    if (!container) return;
    container.addEventListener('click', function (e) {
      var btn = e.target.closest('.mon-alert-filter');
      if (!btn) return;
      container.querySelectorAll('.mon-alert-filter').forEach(function (b) { b.classList.remove('active'); });
      btn.classList.add('active');
      renderAlerts(btn.getAttribute('data-filter'));
    });
  }

  /* ═══════════════════════════════════════════════
     Executive Dashboard
     ═══════════════════════════════════════════════ */

  var _execInitialised = false;
  var _execCharts = {};

  /* Headline KPI data */
  var EXEC_HEADLINE_KPIS = [
    { label: 'Total Revenue', value: '$11.5B', delta: '+6.2% YoY', trend: 'up', icon: '\uD83D\uDCB5' },
    { label: 'Active Policies', value: '5.53M', delta: '+340K', trend: 'up', icon: '\uD83D\uDCC4' },
    { label: 'AI Projects', value: '15', delta: '6 in Production', trend: 'up', icon: '\uD83E\uDD16' },
    { label: 'NPS (Overall)', value: '+42', delta: '+4 vs Q4', trend: 'up', icon: '\u2B50' },
    { label: 'Avg Lead Time', value: '3.2d', delta: '-0.5d MoM', trend: 'up', icon: '\u26A1' },
    { label: 'STP Rate', value: '62.4%', delta: '+4.8% MoM', trend: 'up', icon: '\uD83D\uDE80' },
    { label: 'Compliance', value: '98.7%', delta: 'All Green', trend: 'up', icon: '\u2705' },
    { label: 'Open Risks', value: '3', delta: '1 Critical', trend: 'down', icon: '\u26A0\uFE0F' },
  ];

  var EXEC_DIVISIONS = [
    {
      name: 'Group Retirement Solutions',
      abbr: 'GRS',
      icon: '\uD83C\uDFE6',
      revenue: '$2.4B',
      revenueGrowth: '+5.1%',
      policies: '1.2M',
      headcount: 3420,
      claimsProcessed: '48.2K',
      aiProjects: 4,
      aiInProduction: 2,
      satisfaction: 87,
      nps: 48,
      stp: '68.3%',
      color: '#1E40AF',
      bgColor: '#DBEAFE',
    },
    {
      name: 'Group Benefits',
      abbr: 'GB',
      icon: '\uD83D\uDC65',
      revenue: '$3.1B',
      revenueGrowth: '+7.8%',
      policies: '2.8M',
      headcount: 5180,
      claimsProcessed: '124.6K',
      aiProjects: 5,
      aiInProduction: 2,
      satisfaction: 82,
      nps: 38,
      stp: '58.1%',
      color: '#92400E',
      bgColor: '#FEF3C7',
    },
    {
      name: 'Individual',
      abbr: 'Individual',
      icon: '\uD83D\uDC64',
      revenue: '$1.8B',
      revenueGrowth: '+3.4%',
      policies: '890K',
      headcount: 2760,
      claimsProcessed: '31.8K',
      aiProjects: 3,
      aiInProduction: 1,
      satisfaction: 79,
      nps: 36,
      stp: '55.2%',
      color: '#9D174D',
      bgColor: '#FCE7F3',
    },
    {
      name: 'Wealth',
      abbr: 'Wealth',
      icon: '\uD83D\uDCB0',
      revenue: '$4.2B',
      revenueGrowth: '+8.9%',
      policies: '640K',
      headcount: 1890,
      claimsProcessed: '12.4K',
      aiProjects: 3,
      aiInProduction: 1,
      satisfaction: 91,
      nps: 52,
      stp: '71.6%',
      color: '#065F46',
      bgColor: '#D1FAE5',
    },
  ];

  var EXEC_AI_PROJECTS = [
    { project: 'Claims Fraud Detection', division: 'GB', phase: 'Production', status: 'on-track', owner: 'Sarah Chen', impact: 'High', target: '2025-11-01', desc: 'XGBoost classifier for real-time fraud scoring', progress: 100 },
    { project: 'Claim Severity Assessment', division: 'GB', phase: 'Production', status: 'on-track', owner: 'Sarah Chen', impact: 'High', target: '2026-01-15', desc: 'Regression model for claim dollar prediction', progress: 100 },
    { project: 'Underwriting Assistant', division: 'GB', phase: 'Development', status: 'on-track', owner: 'James Liu', impact: 'High', target: '2026-06-30', desc: 'Automated risk assessment for group benefits', progress: 55 },
    { project: 'Document Extraction (OCR)', division: 'GB', phase: 'Pilot', status: 'at-risk', owner: 'Priya Patel', impact: 'Medium', target: '2026-04-15', desc: 'Intelligent document processing for claims', progress: 72 },
    { project: 'Member Churn Prediction', division: 'GB', phase: 'Discovery', status: 'on-track', owner: 'David Kim', impact: 'Medium', target: '2026-09-30', desc: 'Predict group plan member attrition', progress: 18 },
    { project: 'Retirement Readiness Score', division: 'GRS', phase: 'Development', status: 'on-track', owner: 'Maria Santos', impact: 'High', target: '2026-05-30', desc: 'ML-powered retirement planning predictions', progress: 62 },
    { project: 'Plan Sponsor Analytics', division: 'GRS', phase: 'Pilot', status: 'on-track', owner: 'Tom Wilson', impact: 'Medium', target: '2026-03-31', desc: 'AI-driven insights dashboard for sponsors', progress: 85 },
    { project: 'Contribution Optimizer', division: 'GRS', phase: 'Discovery', status: 'delayed', owner: 'Lisa Zhang', impact: 'Medium', target: '2026-08-15', desc: 'Smart contribution allocation recommendations', progress: 12 },
    { project: 'Automated Enrollment', division: 'GRS', phase: 'Production', status: 'on-track', owner: 'Tom Wilson', impact: 'High', target: '2025-09-01', desc: 'AI-assisted plan enrollment processing', progress: 100 },
    { project: 'Policy Recommendation Engine', division: 'Individual', phase: 'Development', status: 'on-track', owner: 'Rachel Green', impact: 'High', target: '2026-07-15', desc: 'Personalized coverage recommendations', progress: 40 },
    { project: 'Needs Analysis Chatbot', division: 'Individual', phase: 'Pilot', status: 'at-risk', owner: 'Kevin Tran', impact: 'Medium', target: '2026-04-30', desc: 'Conversational insurance needs assessment', progress: 68 },
    { project: 'Risk Scoring (Life)', division: 'Individual', phase: 'Production', status: 'on-track', owner: 'Rachel Green', impact: 'High', target: '2025-12-01', desc: 'Automated life insurance risk classification', progress: 100 },
    { project: 'Wealth Planning Advisor', division: 'Wealth', phase: 'Development', status: 'on-track', owner: 'Alex Morgan', impact: 'High', target: '2026-08-30', desc: 'AI-guided retirement and wealth planning', progress: 35 },
    { project: 'Portfolio Risk Analyzer', division: 'Wealth', phase: 'Pilot', status: 'on-track', owner: 'Nina Patel', impact: 'High', target: '2026-03-15', desc: 'Real-time portfolio risk assessment', progress: 80 },
    { project: 'Client Sentiment Analysis', division: 'Wealth', phase: 'Production', status: 'on-track', owner: 'Alex Morgan', impact: 'Medium', target: '2026-01-15', desc: 'NLP analysis of advisor-client interactions', progress: 100 },
  ];

  var EXEC_LEAD_TIME = [
    { label: 'New Claim Processing', value: '3.2 days', target: '4.0 days', trend: 'up', delta: '-0.5d', pct: 80 },
    { label: 'Underwriting Decision', value: '5.8 days', target: '7.0 days', trend: 'up', delta: '-0.8d', pct: 83 },
    { label: 'Policy Issuance', value: '2.1 days', target: '3.0 days', trend: 'up', delta: '-0.3d', pct: 70 },
    { label: 'Claim Settlement', value: '12.4 days', target: '14.0 days', trend: 'up', delta: '-1.2d', pct: 89 },
  ];

  var EXEC_NPS = [
    { label: 'Overall NPS', value: '+42', benchmark: '+38', trend: 'up', delta: '+4' },
    { label: 'GRS', value: '+48', benchmark: '+40', trend: 'up', delta: '+3' },
    { label: 'GB', value: '+38', benchmark: '+35', trend: 'up', delta: '+2' },
    { label: 'Individual', value: '+36', benchmark: '+34', trend: 'flat', delta: '+1' },
    { label: 'Wealth', value: '+52', benchmark: '+45', trend: 'up', delta: '+5' },
  ];

  var EXEC_CALL_CENTRE = [
    { label: 'Avg Handle Time', value: '4m 32s', target: '5m 00s', trend: 'up', delta: '-18s', pct: 91 },
    { label: 'First Call Resolution', value: '78.3%', target: '75.0%', trend: 'up', delta: '+2.1%', pct: 104 },
    { label: 'Abandonment Rate', value: '3.8%', target: '5.0%', trend: 'up', delta: '-0.6%', pct: 76 },
    { label: 'Service Level', value: '84.2%', target: '80.0%', trend: 'up', delta: '+1.8%', pct: 105 },
    { label: 'CSAT Score', value: '4.3/5', target: '4.0/5', trend: 'up', delta: '+0.2', pct: 86 },
  ];

  var EXEC_STP = [
    { label: 'Claims STP Rate', value: '62.4%', target: '55.0%', trend: 'up', delta: '+4.8%', pct: 113 },
    { label: 'New Business STP', value: '71.2%', target: '65.0%', trend: 'up', delta: '+3.1%', pct: 110 },
    { label: 'Endorsement STP', value: '83.6%', target: '80.0%', trend: 'flat', delta: '+0.4%', pct: 105 },
    { label: 'AI-Assisted Rate', value: '34.7%', target: '30.0%', trend: 'up', delta: '+6.2%', pct: 116 },
  ];

  var EXEC_COMPLIANCE = [
    { label: 'Regulatory Compliance', value: '98.7%', status: 'good', pct: 98.7 },
    { label: 'Data Privacy (PIPEDA)', value: '100%', status: 'good', pct: 100 },
    { label: 'AI Model Governance', value: '94.2%', status: 'good', pct: 94.2 },
    { label: 'SOX Compliance', value: '99.1%', status: 'good', pct: 99.1 },
    { label: 'Audit Findings (Open)', value: '3', status: 'warning' },
    { label: 'Policy Exceptions', value: '7', status: 'warning' },
  ];

  var EXEC_SLA_VIOLATIONS = [
    { division: 'GRS', type: 'Processing Time', count: 4, severity: 'low' },
    { division: 'GB', type: 'Claim Response', count: 12, severity: 'medium' },
    { division: 'GB', type: 'Document Turnaround', count: 8, severity: 'low' },
    { division: 'Individual', type: 'Policy Issuance', count: 3, severity: 'low' },
    { division: 'Individual', type: 'Call Wait Time', count: 18, severity: 'high' },
    { division: 'Wealth', type: 'Advisor Response', count: 2, severity: 'low' },
  ];

  var EXEC_AUDIT_LOG = [
    { date: '2026-02-17', category: 'Model Governance', severity: 'warning', division: 'GB', desc: 'Fraud model retraining overdue by 5 days \u2014 retrain scheduled for Feb 18', status: 'In Progress' },
    { date: '2026-02-16', category: 'SLA Breach', severity: 'critical', division: 'Individual', desc: 'Call centre wait times exceeded 8-min SLA for 18 calls during peak hours', status: 'Under Review' },
    { date: '2026-02-16', category: 'Data Quality', severity: 'warning', division: 'GB', desc: 'Feature drift detected on NumberOfCars (PSI 0.187) \u2014 investigating root cause', status: 'In Progress' },
    { date: '2026-02-15', category: 'Compliance', severity: 'info', division: 'GRS', desc: 'Quarterly AI model bias audit completed \u2014 all models within acceptable thresholds', status: 'Resolved' },
    { date: '2026-02-14', category: 'Security', severity: 'warning', division: 'Wealth', desc: 'Unusual API access pattern detected from internal service \u2014 verified as load test', status: 'Resolved' },
    { date: '2026-02-13', category: 'SLA Breach', severity: 'medium', division: 'GB', desc: '12 claim responses exceeded 48-hour SLA due to system maintenance window', status: 'Resolved' },
    { date: '2026-02-12', category: 'Regulatory', severity: 'info', division: 'All', desc: 'OSFI AI/ML guidance update reviewed \u2014 no material impact on current operations', status: 'Resolved' },
    { date: '2026-02-10', category: 'Model Governance', severity: 'info', division: 'Individual', desc: 'Life risk scoring model v2.1 approved by Model Risk Committee', status: 'Resolved' },
    { date: '2026-02-08', category: 'Data Quality', severity: 'medium', division: 'GRS', desc: 'Missing contribution data for 142 plans \u2014 vendor data feed corrected', status: 'Resolved' },
  ];

  function initExecutive() {
    if (_execInitialised) return;
    _execInitialised = true;

    var updatedEl = document.getElementById('exec-last-updated');
    if (updatedEl) {
      updatedEl.textContent = 'Updated: ' + new Date().toLocaleDateString('en-US', { month: 'short', day: 'numeric', year: 'numeric' }) + ' ' + new Date().toLocaleTimeString([], { hour: '2-digit', minute: '2-digit' });
    }

    renderExecKPIStrip();
    renderDivisionPortfolio();
    renderExecPipeline();
    renderAIProjects();
    initProjectFilters();
    renderOperationsMetrics();
    renderExecCharts();
    renderComplianceSection();
    renderSLAViolations();
    renderAuditLog();
  }

  /* Headline KPI strip */
  function renderExecKPIStrip() {
    var strip = document.getElementById('exec-kpi-strip');
    if (!strip) return;
    strip.innerHTML = '';

    EXEC_HEADLINE_KPIS.forEach(function (kpi) {
      var trendClass = kpi.trend === 'up' ? 'exec-kpi-trend-up' : 'exec-kpi-trend-down';
      var card = document.createElement('div');
      card.className = 'exec-kpi-card';
      card.innerHTML =
        '<div class="exec-kpi-card-icon">' + kpi.icon + '</div>' +
        '<div class="exec-kpi-card-body">' +
          '<div class="exec-kpi-card-value">' + escapeHtml(kpi.value) + '</div>' +
          '<div class="exec-kpi-card-label">' + escapeHtml(kpi.label) + '</div>' +
          '<div class="exec-kpi-card-delta ' + trendClass + '">' + escapeHtml(kpi.delta) + '</div>' +
        '</div>';
      strip.appendChild(card);
    });
  }

  function renderDivisionPortfolio() {
    var grid = document.getElementById('exec-division-grid');
    if (!grid) return;
    grid.innerHTML = '';

    EXEC_DIVISIONS.forEach(function (div) {
      var card = document.createElement('div');
      card.className = 'exec-division-card';
      card.style.borderTopColor = div.color;

      var satClass = div.satisfaction >= 85 ? 'exec-sat-good' : div.satisfaction >= 75 ? 'exec-sat-ok' : 'exec-sat-low';
      var npsBarWidth = Math.min(Math.max(((div.nps + 100) / 200) * 100, 5), 100);

      card.innerHTML =
        '<div class="exec-div-header">' +
          '<span class="exec-div-icon" style="background:' + div.bgColor + ';color:' + div.color + '">' + div.icon + '</span>' +
          '<div class="exec-div-header-text">' +
            '<div class="exec-div-name">' + escapeHtml(div.name) + '</div>' +
            '<span class="dept-badge dept-' + div.abbr.toLowerCase() + '">' + escapeHtml(div.abbr) + '</span>' +
          '</div>' +
        '</div>' +
        '<div class="exec-div-revenue">' +
          '<span class="exec-div-revenue-val">' + escapeHtml(div.revenue) + '</span>' +
          '<span class="exec-div-revenue-growth">' + escapeHtml(div.revenueGrowth) + '</span>' +
        '</div>' +
        '<div class="exec-div-stats">' +
          '<div class="exec-div-stat">' +
            '<div class="exec-div-stat-val">' + escapeHtml(div.policies) + '</div>' +
            '<div class="exec-div-stat-lbl">Policies</div>' +
          '</div>' +
          '<div class="exec-div-stat">' +
            '<div class="exec-div-stat-val">' + div.headcount.toLocaleString() + '</div>' +
            '<div class="exec-div-stat-lbl">Headcount</div>' +
          '</div>' +
          '<div class="exec-div-stat">' +
            '<div class="exec-div-stat-val">' + escapeHtml(div.claimsProcessed) + '</div>' +
            '<div class="exec-div-stat-lbl">Claims/yr</div>' +
          '</div>' +
        '</div>' +
        '<div class="exec-div-ai-row">' +
          '<div class="exec-div-ai-chip"><span class="exec-div-ai-count">' + div.aiProjects + '</span> AI Projects</div>' +
          '<div class="exec-div-ai-chip exec-div-ai-chip-prod"><span class="exec-div-ai-count">' + div.aiInProduction + '</span> Live</div>' +
        '</div>' +
        '<div class="exec-div-meters">' +
          '<div class="exec-div-meter">' +
            '<div class="exec-div-meter-head"><span>Client Satisfaction</span><span class="' + satClass + '">' + div.satisfaction + '%</span></div>' +
            '<div class="exec-div-meter-track"><div class="exec-div-meter-fill ' + satClass + '" style="width:' + div.satisfaction + '%"></div></div>' +
          '</div>' +
          '<div class="exec-div-meter">' +
            '<div class="exec-div-meter-head"><span>NPS</span><span>+' + div.nps + '</span></div>' +
            '<div class="exec-div-meter-track"><div class="exec-div-meter-fill exec-sat-good" style="width:' + npsBarWidth + '%"></div></div>' +
          '</div>' +
          '<div class="exec-div-meter">' +
            '<div class="exec-div-meter-head"><span>STP Rate</span><span>' + escapeHtml(div.stp) + '</span></div>' +
            '<div class="exec-div-meter-track"><div class="exec-div-meter-fill exec-sat-ok" style="width:' + parseFloat(div.stp) + '%"></div></div>' +
          '</div>' +
        '</div>';

      grid.appendChild(card);
    });
  }

  /* Phase pipeline visualization */
  function renderExecPipeline(filterDivision) {
    var container = document.getElementById('exec-pipeline');
    if (!container) return;

    var projects = !filterDivision || filterDivision === 'all'
      ? EXEC_AI_PROJECTS
      : EXEC_AI_PROJECTS.filter(function (p) { return p.division === filterDivision; });

    var phases = ['Discovery', 'Development', 'Pilot', 'Production'];
    var phaseColors = { Discovery: '#D97706', Development: '#2563EB', Pilot: '#7C3AED', Production: '#065F46' };
    var phaseBgs = { Discovery: '#FEF3C7', Development: '#DBEAFE', Pilot: '#EDE9FE', Production: '#D1FAE5' };

    var html = '';
    phases.forEach(function (phase, idx) {
      var items = projects.filter(function (p) { return p.phase === phase; });
      var isLast = idx === phases.length - 1;

      html += '<div class="exec-pipe-stage">';
      html += '<div class="exec-pipe-stage-head" style="background:' + phaseBgs[phase] + ';color:' + phaseColors[phase] + '">';
      html += '<span class="exec-pipe-stage-name">' + phase + '</span>';
      html += '<span class="exec-pipe-stage-count">' + items.length + '</span>';
      html += '</div>';
      html += '<div class="exec-pipe-stage-body">';
      items.forEach(function (p) {
        var statusDot = p.status === 'on-track' ? 'exec-dot-green' : p.status === 'at-risk' ? 'exec-dot-yellow' : 'exec-dot-red';
        html += '<div class="exec-pipe-item">';
        html += '<span class="exec-pipe-dot ' + statusDot + '"></span>';
        html += '<span class="exec-pipe-item-name">' + escapeHtml(p.project) + '</span>';
        html += '<span class="dept-badge dept-' + p.division.toLowerCase() + '" style="font-size:0.5625rem;padding:0.1rem 0.35rem">' + escapeHtml(p.division) + '</span>';
        html += '</div>';
      });
      if (items.length === 0) {
        html += '<div class="exec-pipe-empty">No projects</div>';
      }
      html += '</div>';
      if (!isLast) {
        html += '<div class="exec-pipe-arrow">\u276F</div>';
      }
      html += '</div>';
    });

    container.innerHTML = html;
  }

  function renderAIProjects(filterDivision) {
    var tbody = document.getElementById('exec-projects-tbody');
    var summaryEl = document.getElementById('exec-project-summary');
    var badgeEl = document.getElementById('exec-proj-total-badge');
    if (!tbody) return;
    tbody.innerHTML = '';

    var projects = !filterDivision || filterDivision === 'all'
      ? EXEC_AI_PROJECTS
      : EXEC_AI_PROJECTS.filter(function (p) { return p.division === filterDivision; });

    var totalCount = projects.length;
    var prodCount = projects.filter(function (p) { return p.phase === 'Production'; }).length;
    var devCount = projects.filter(function (p) { return p.phase === 'Development'; }).length;
    var pilotCount = projects.filter(function (p) { return p.phase === 'Pilot'; }).length;
    var discCount = projects.filter(function (p) { return p.phase === 'Discovery'; }).length;
    var atRiskCount = projects.filter(function (p) { return p.status === 'at-risk' || p.status === 'delayed'; }).length;

    if (badgeEl) badgeEl.textContent = totalCount + ' Projects';

    if (summaryEl) {
      summaryEl.innerHTML =
        '<div class="exec-proj-sum-item"><span class="exec-proj-sum-num">' + totalCount + '</span><span class="exec-proj-sum-lbl">Total</span></div>' +
        '<div class="exec-proj-sum-item"><span class="exec-proj-sum-num exec-proj-prod">' + prodCount + '</span><span class="exec-proj-sum-lbl">Production</span></div>' +
        '<div class="exec-proj-sum-item"><span class="exec-proj-sum-num exec-proj-dev">' + devCount + '</span><span class="exec-proj-sum-lbl">Development</span></div>' +
        '<div class="exec-proj-sum-item"><span class="exec-proj-sum-num exec-proj-pilot">' + pilotCount + '</span><span class="exec-proj-sum-lbl">Pilot</span></div>' +
        '<div class="exec-proj-sum-item"><span class="exec-proj-sum-num exec-proj-disc">' + discCount + '</span><span class="exec-proj-sum-lbl">Discovery</span></div>' +
        (atRiskCount > 0 ? '<div class="exec-proj-sum-item exec-proj-sum-risk"><span class="exec-proj-sum-num exec-proj-risk">' + atRiskCount + '</span><span class="exec-proj-sum-lbl">At Risk</span></div>' : '');
    }

    renderExecPipeline(filterDivision);

    projects.forEach(function (p) {
      var tr = document.createElement('tr');
      var phaseClass = 'exec-phase-' + p.phase.toLowerCase();
      var statusClass = 'exec-status-' + p.status;
      var impactClass = 'exec-impact-' + p.impact.toLowerCase();
      var statusLabel = p.status === 'on-track' ? 'On Track' : p.status === 'at-risk' ? 'At Risk' : p.status === 'delayed' ? 'Delayed' : capitalise(p.status);
      var deptClass = 'dept-' + p.division.toLowerCase();
      var progBarClass = p.progress >= 100 ? 'exec-prog-done' : p.status === 'at-risk' ? 'exec-prog-risk' : p.status === 'delayed' ? 'exec-prog-delay' : 'exec-prog-ok';

      tr.innerHTML =
        '<td>' +
          '<div class="exec-proj-name">' + escapeHtml(p.project) + '</div>' +
          '<div class="exec-proj-desc">' + escapeHtml(p.desc) + '</div>' +
          '<div class="exec-proj-prog-wrap"><div class="exec-proj-prog-bar ' + progBarClass + '" style="width:' + p.progress + '%"></div></div>' +
        '</td>' +
        '<td><span class="dept-badge ' + deptClass + '">' + escapeHtml(p.division) + '</span></td>' +
        '<td><span class="exec-phase-badge ' + phaseClass + '">' + escapeHtml(p.phase) + '</span></td>' +
        '<td><span class="exec-status-badge ' + statusClass + '">' + escapeHtml(statusLabel) + '</span></td>' +
        '<td>' + escapeHtml(p.owner) + '</td>' +
        '<td><span class="exec-impact-badge ' + impactClass + '">' + escapeHtml(p.impact) + '</span></td>' +
        '<td class="cell-ts">' + escapeHtml(p.target) + '</td>';
      tbody.appendChild(tr);
    });
  }

  function initProjectFilters() {
    var container = document.getElementById('exec-project-filters');
    if (!container) return;
    container.addEventListener('click', function (e) {
      var btn = e.target.closest('.exec-filter-btn');
      if (!btn) return;
      container.querySelectorAll('.exec-filter-btn').forEach(function (b) { b.classList.remove('active'); });
      btn.classList.add('active');
      renderAIProjects(btn.getAttribute('data-division'));
    });
  }

  function renderMetricSet(containerId, metrics, showTarget) {
    var container = document.getElementById(containerId);
    if (!container) return;
    container.innerHTML = '';

    metrics.forEach(function (m) {
      var trendClass = m.trend === 'up' ? 'mon-trend-up' : m.trend === 'down' ? 'mon-trend-down' : 'mon-trend-flat';
      var arrow = m.trend === 'up' ? '\u25B2' : m.trend === 'down' ? '\u25BC' : '\u25C6';
      var barPct = m.pct ? Math.min(m.pct, 120) : 0;
      var barColor = barPct >= 100 ? 'exec-bar-great' : barPct >= 80 ? 'exec-bar-good' : 'exec-bar-ok';

      var html =
        '<div class="exec-metric-item">' +
          '<div class="exec-metric-item-val">' + escapeHtml(m.value) + '</div>' +
          '<div class="exec-metric-item-lbl">' + escapeHtml(m.label) + '</div>' +
          '<div class="exec-metric-item-trend ' + trendClass + '">' + arrow + ' ' + escapeHtml(m.delta) + '</div>';

      if (barPct) {
        html += '<div class="exec-metric-bar-wrap"><div class="exec-metric-bar ' + barColor + '" style="width:' + Math.min(barPct, 100) + '%"></div></div>';
      }

      if (showTarget && m.target) {
        html += '<div class="exec-metric-item-target">Target: ' + escapeHtml(m.target) + '</div>';
      } else if (m.benchmark) {
        html += '<div class="exec-metric-item-target">Benchmark: ' + escapeHtml(m.benchmark) + '</div>';
      }

      html += '</div>';
      container.insertAdjacentHTML('beforeend', html);
    });
  }

  function renderOperationsMetrics() {
    renderMetricSet('exec-lead-time-metrics', EXEC_LEAD_TIME, true);
    renderMetricSet('exec-nps-metrics', EXEC_NPS, false);
    renderMetricSet('exec-callcenter-metrics', EXEC_CALL_CENTRE, true);
    renderMetricSet('exec-stp-metrics', EXEC_STP, true);
  }

  function renderExecCharts() {
    if (typeof Chart === 'undefined') return;

    var sunDark = '#0E3846';
    var sunBorder = '#E2E8ED';

    var ltCtx = document.getElementById('chart-exec-leadtime');
    if (ltCtx) {
      _execCharts.leadtime = new Chart(ltCtx, {
        type: 'line',
        data: {
          labels: ['Sep', 'Oct', 'Nov', 'Dec', 'Jan', 'Feb'],
          datasets: [
            {
              label: 'Claims Processing',
              data: [4.8, 4.5, 4.1, 3.8, 3.5, 3.2],
              borderColor: sunDark,
              backgroundColor: 'rgba(14, 56, 70, 0.08)',
              fill: true,
              tension: 0.35,
              pointRadius: 5,
              pointBackgroundColor: sunDark,
              borderWidth: 2,
            },
            {
              label: 'Underwriting',
              data: [7.8, 7.4, 7.0, 6.5, 6.1, 5.8],
              borderColor: '#D97706',
              backgroundColor: 'rgba(217, 119, 6, 0.08)',
              fill: true,
              tension: 0.35,
              pointRadius: 5,
              pointBackgroundColor: '#D97706',
              borderWidth: 2,
            },
            {
              label: 'Settlement',
              data: [16.2, 15.5, 14.8, 14.0, 13.2, 12.4],
              borderColor: '#2D7D46',
              backgroundColor: 'rgba(45, 125, 70, 0.08)',
              fill: true,
              tension: 0.35,
              pointRadius: 5,
              pointBackgroundColor: '#2D7D46',
              borderWidth: 2,
            },
          ],
        },
        options: {
          responsive: true,
          maintainAspectRatio: false,
          plugins: { legend: { position: 'top', labels: { boxWidth: 12, font: { size: 11 } } } },
          scales: {
            y: { beginAtZero: true, grid: { color: sunBorder }, title: { display: true, text: 'Days', font: { size: 11 } } },
            x: { grid: { display: false } },
          },
        },
      });
    }

    var npsCtx = document.getElementById('chart-exec-nps');
    if (npsCtx) {
      _execCharts.nps = new Chart(npsCtx, {
        type: 'bar',
        data: {
          labels: ['Q2 2025', 'Q3 2025', 'Q4 2025', 'Q1 2026'],
          datasets: [
            { label: 'GRS', data: [42, 44, 45, 48], backgroundColor: '#1E40AF', borderRadius: 4 },
            { label: 'GB', data: [33, 34, 36, 38], backgroundColor: '#D97706', borderRadius: 4 },
            { label: 'Individual', data: [31, 33, 35, 36], backgroundColor: '#9D174D', borderRadius: 4 },
            { label: 'Wealth', data: [44, 46, 49, 52], backgroundColor: '#065F46', borderRadius: 4 },
          ],
        },
        options: {
          responsive: true,
          maintainAspectRatio: false,
          plugins: { legend: { position: 'top', labels: { boxWidth: 12, font: { size: 11 } } } },
          scales: {
            y: { beginAtZero: true, grid: { color: sunBorder }, title: { display: true, text: 'NPS Score', font: { size: 11 } } },
            x: { grid: { display: false } },
          },
        },
      });
    }
  }

  function renderComplianceSection() {
    var container = document.getElementById('exec-compliance-summary');
    if (!container) return;
    container.innerHTML = '';

    EXEC_COMPLIANCE.forEach(function (c) {
      var statusClass = c.status === 'good' ? 'exec-comp-good' : c.status === 'warning' ? 'exec-comp-warn' : 'exec-comp-bad';
      var iconChar = c.status === 'good' ? '\u2713' : c.status === 'warning' ? '\u26A0' : '\u2717';
      var barHtml = '';
      if (c.pct != null) {
        var barCls = c.pct >= 98 ? 'exec-comp-bar-great' : c.pct >= 90 ? 'exec-comp-bar-good' : 'exec-comp-bar-warn';
        barHtml = '<div class="exec-comp-bar-wrap"><div class="exec-comp-bar ' + barCls + '" style="width:' + c.pct + '%"></div></div>';
      }
      container.insertAdjacentHTML('beforeend',
        '<div class="exec-comp-item">' +
          '<span class="exec-comp-icon ' + statusClass + '">' + iconChar + '</span>' +
          '<div class="exec-comp-item-body">' +
            '<div class="exec-comp-item-top"><span class="exec-comp-label">' + escapeHtml(c.label) + '</span><span class="exec-comp-value ' + statusClass + '">' + escapeHtml(c.value) + '</span></div>' +
            barHtml +
          '</div>' +
        '</div>'
      );
    });
  }

  function renderSLAViolations() {
    var container = document.getElementById('exec-sla-violations');
    if (!container) return;
    container.innerHTML = '';

    var totalViolations = 0;
    EXEC_SLA_VIOLATIONS.forEach(function (v) { totalViolations += v.count; });

    container.insertAdjacentHTML('beforeend',
      '<div class="exec-sla-total">' +
        '<span class="exec-sla-total-num">' + totalViolations + '</span>' +
        '<span class="exec-sla-total-lbl">Total Violations</span>' +
      '</div>'
    );

    EXEC_SLA_VIOLATIONS.forEach(function (v) {
      var sevClass = 'exec-sla-' + v.severity;
      var deptClass = 'dept-' + v.division.toLowerCase();
      container.insertAdjacentHTML('beforeend',
        '<div class="exec-sla-item">' +
          '<span class="dept-badge ' + deptClass + '">' + escapeHtml(v.division) + '</span>' +
          '<span class="exec-sla-type">' + escapeHtml(v.type) + '</span>' +
          '<span class="exec-sla-count ' + sevClass + '">' + v.count + '</span>' +
        '</div>'
      );
    });
  }

  function renderAuditLog() {
    var tbody = document.getElementById('exec-audit-tbody');
    if (!tbody) return;
    tbody.innerHTML = '';

    EXEC_AUDIT_LOG.forEach(function (a) {
      var tr = document.createElement('tr');
      var sevClass = 'alert-' + a.severity;
      var statusClass = a.status === 'Resolved' ? 'exec-audit-resolved' : a.status === 'In Progress' ? 'exec-audit-progress' : 'exec-audit-review';
      var deptClass = a.division === 'All' ? '' : 'dept-' + a.division.toLowerCase();
      var sevLabel = a.severity.charAt(0).toUpperCase() + a.severity.slice(1);

      tr.innerHTML =
        '<td class="cell-ts">' + escapeHtml(a.date) + '</td>' +
        '<td><strong>' + escapeHtml(a.category) + '</strong></td>' +
        '<td><span class="alert-badge ' + sevClass + '">' + escapeHtml(sevLabel) + '</span></td>' +
        '<td>' + (deptClass ? '<span class="dept-badge ' + deptClass + '">' + escapeHtml(a.division) + '</span>' : escapeHtml(a.division)) + '</td>' +
        '<td class="cell-details">' + escapeHtml(a.desc) + '</td>' +
        '<td><span class="exec-audit-status ' + statusClass + '">' + escapeHtml(a.status) + '</span></td>';
      tbody.appendChild(tr);
    });
  }

  /* ── Init ── */

  function init() {
    initTabs();
    renderAgentCards();
    initBackLinks();
    initChat();
    refreshAdminTable();
  }

  if (document.readyState === 'loading') {
    document.addEventListener('DOMContentLoaded', init);
  } else {
    init();
  }
})();
