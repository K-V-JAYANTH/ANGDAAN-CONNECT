(function () {
  "use strict";

  var state = {
    language: "en",
    instType: "all",
    procedure: "all",
    searchQuery: "",
    verifiedOnly: true,
    showAll: false,
    institutions: [],
    wholeBodyInstitutions: []
  };

  var promptMap = {
    pledge: "How do I register an official NOTTO Form 7 pledge and why is family consent needed?",
    homedeath: "What should a family do after a death at home for eye or tissue donation within 6 hours?",
    living: "What are the legal rules and safeguards for living kidney donation under THOA 1994?",
    wholebody: "How does whole-body medical college donation work and is acceptance guaranteed?"
  };

  function tr(key) {
    return window.ANGDAAN_I18N ? window.ANGDAAN_I18N.t(state.language, key) : "";
  }

  function escapeHtml(str) {
    if (str === null || str === undefined) return "";
    return String(str)
      .replace(/&/g, "&amp;")
      .replace(/</g, "&lt;")
      .replace(/>/g, "&gt;")
      .replace(/"/g, "&quot;")
      .replace(/'/g, "&#39;");
  }

  // 1. Multilingual Switcher (Full-page translation + localized institution cards)
  var langBtns = document.querySelectorAll(".lang-btn");
  langBtns.forEach(function (btn) {
    btn.addEventListener("click", function () {
      var code = btn.getAttribute("data-lang") || "en";
      state.language = code;
      if (window.ANGDAAN_I18N) {
        window.ANGDAAN_I18N.apply(code);
      }
      renderInstitutions(state.institutions);

      langBtns.forEach(function (b) {
        b.classList.remove("bg-light-primary", "text-light-on-primary");
        b.classList.add("text-light-inverse-on-surface", "hover:bg-light-primary-container");
      });
      btn.classList.add("bg-light-primary", "text-light-on-primary");
      btn.classList.remove("text-light-inverse-on-surface", "hover:bg-light-primary-container");
    });
  });

  // 2. KNOW AI Guidance Assistant
  var aiForm = document.getElementById("ai-query-form");
  var aiInput = document.getElementById("ai-query-input");
  var aiTag = document.getElementById("ai-response-tag");
  var aiMode = document.getElementById("ai-mode-badge");
  var aiText = document.getElementById("ai-response-text");
  var aiCitations = document.getElementById("ai-citations");
  var aiDisclaimer = document.getElementById("ai-disclaimer");

  function queryAssistant(questionText) {
    var trimmed = (questionText || "").trim();
    if (trimmed.length < 2) return;
    aiTag.textContent = "RETRIEVING VERIFIED SOURCES...";
    aiText.textContent = "Searching curated official documents...";
    aiCitations.innerHTML = "";

    fetch("/api/assistant/ask", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ question: trimmed, language: state.language })
    })
      .then(function (res) {
        if (!res.ok) throw new Error("Assistant request failed");
        return res.json();
      })
      .then(function (data) {
        aiTag.textContent = data.tag || "GUIDANCE · VERIFIED SOURCE";
        aiMode.textContent = data.mode || "Demo Mode (Grounded KB)";
        aiText.textContent = data.answer;
        aiDisclaimer.textContent = data.disclaimer || "";
        if (Array.isArray(data.citations) && data.citations.length > 0) {
          aiCitations.innerHTML = data.citations
            .map(function (c) {
              return (
                '<a href="' + escapeHtml(c.url) + '" target="_blank" rel="noopener noreferrer" ' +
                'class="inline-flex items-center gap-1 px-2.5 py-1 rounded-full bg-light-surface-container-lowest border border-light-outline-variant font-mono text-label-sm text-light-tertiary hover:border-light-primary">' +
                "<span>" + escapeHtml(c.organisation) + " · Checked " + escapeHtml(c.checked_at) + "</span>" +
                '<span class="material-symbols-outlined text-body-sm" aria-hidden="true">open_in_new</span>' +
                "</a>"
              );
            })
            .join("");
        } else {
          aiCitations.innerHTML = '<span class="font-mono text-label-sm text-light-outline">No matching approved passage found.</span>';
        }
      })
      .catch(function () {
        aiTag.textContent = "CONNECTION ERROR";
        aiText.textContent = "Unable to reach the guidance service right now. For official help, call NOTTO at 1800-11-4770 or visit https://notto.mohfw.gov.in/.";
      });
  }

  if (aiForm) {
    aiForm.addEventListener("submit", function (e) {
      e.preventDefault();
      queryAssistant(aiInput.value);
    });
  }

  document.querySelectorAll(".ai-chip").forEach(function (chip) {
    chip.addEventListener("click", function () {
      var key = chip.getAttribute("data-prompt");
      var q = promptMap[key] || chip.textContent.trim();
      aiInput.value = q;
      queryAssistant(q);
    });
  });

  // 3. 4-Pathway Tab Workspace
  var tabButtons = Array.prototype.slice.call(document.querySelectorAll(".pathway-tab"));
  var tabPanels = Array.prototype.slice.call(document.querySelectorAll(".pathway-panel"));

  function activateTab(key) {
    tabButtons.forEach(function (btn) {
      var isTarget = btn.id === "tab-" + key;
      btn.setAttribute("aria-selected", isTarget ? "true" : "false");
      btn.setAttribute("tabindex", isTarget ? "0" : "-1");
      if (isTarget) {
        btn.classList.add("bg-light-surface-container-lowest", "text-light-on-surface", "border", "border-light-outline-variant");
        btn.classList.remove("text-light-on-surface-variant");
      } else {
        btn.classList.remove("bg-light-surface-container-lowest", "text-light-on-surface", "border", "border-light-outline-variant");
        btn.classList.add("text-light-on-surface-variant");
      }
    });
    tabPanels.forEach(function (panel) {
      if (panel.id === "panel-" + key) {
        panel.removeAttribute("hidden");
      } else {
        panel.setAttribute("hidden", "");
      }
    });
  }

  tabButtons.forEach(function (btn, idx) {
    btn.addEventListener("click", function () {
      activateTab(btn.id.replace("tab-", ""));
    });
    btn.addEventListener("keydown", function (e) {
      if (e.key === "ArrowRight") {
        var next = tabButtons[(idx + 1) % tabButtons.length];
        next.focus();
        activateTab(next.id.replace("tab-", ""));
      } else if (e.key === "ArrowLeft") {
        var prev = tabButtons[(idx - 1 + tabButtons.length) % tabButtons.length];
        prev.focus();
        activateTab(prev.id.replace("tab-", ""));
      }
    });
  });

  document.querySelectorAll("[data-jump-tab]").forEach(function (link) {
    link.addEventListener("click", function () {
      var target = link.getAttribute("data-jump-tab");
      if (target) activateTab(target);
    });
  });

  // 4. Institution Directory (Dynamic from API)
  var instGrid = document.getElementById("institution-grid");
  var searchInput = document.getElementById("hospital-search");
  var procFilter = document.getElementById("procedure-filter");
  var instFilterBtns = document.querySelectorAll(".inst-filter-btn");
  var verifiedCountLabel = document.getElementById("verified-count-label");
  var showMoreWrap = document.getElementById("show-more-wrap");
  var showMoreBtn = document.getElementById("show-more-inst-btn");

  function statusBadgeHtml(status) {
    if (status === "verified") {
      return '<span class="px-2 py-0.5 rounded-full bg-light-secondary-container text-light-on-secondary-container font-mono text-label-sm">VERIFIED</span>';
    }
    if (status === "needs_review") {
      return '<span class="px-2 py-0.5 rounded-full bg-light-surface-container text-light-primary border border-light-outline-variant font-mono text-label-sm">NEEDS REVIEW</span>';
    }
    return '<span class="px-2 py-0.5 rounded-full bg-light-surface-container text-light-on-surface-variant border border-light-outline-variant font-mono text-label-sm">DEMO DATA</span>';
  }

  function renderInstitutions(items) {
    if (!instGrid) return;
    if (verifiedCountLabel) {
      var citiesCount = new Set((items || []).map(function (x) { return x.city; })).size;
      var statesCount = new Set((items || []).map(function (x) { return x.state; })).size;
      if (state.verifiedOnly) {
        verifiedCountLabel.textContent =
          "Showing " + (items ? items.length : 0) + " verified official hospitals across " +
          citiesCount + " cities (" + statesCount + " states: Maharashtra, Telangana, Kerala, Rajasthan)";
      } else {
        verifiedCountLabel.textContent =
          "Showing " + (items ? items.length : 0) + " whole-body medical college directory entries (see status badges)";
      }
    }
    if (!items || items.length === 0) {
      if (showMoreWrap) { showMoreWrap.classList.add("hidden"); showMoreWrap.classList.remove("flex"); }
      instGrid.innerHTML =
        '<div class="col-span-full bg-light-surface-container-lowest border border-light-outline-variant rounded-md p-gutter-lg text-center">' +
        '<p class="font-title text-title-md text-light-on-surface">' + escapeHtml(tr("noMatchTitle") || "No matching institutions found") + "</p>" +
        '<p class="font-body text-body-sm text-light-on-surface-variant mt-1">' + escapeHtml(tr("noMatchSub") || "Try another city, PIN code, or clear the procedure filter.") + "</p>" +
        "</div>";
      return;
    }

    var visibleItems = state.showAll ? items : items.slice(0, 12);
    if (showMoreWrap && showMoreBtn) {
      if (!state.showAll && items.length > 12) {
        showMoreWrap.classList.remove("hidden");
        showMoreWrap.classList.add("flex");
        showMoreBtn.textContent = "Show All " + items.length + " Verified Hospitals";
      } else {
        showMoreWrap.classList.add("hidden");
        showMoreWrap.classList.remove("flex");
      }
    }

    instGrid.innerHTML = visibleItems
      .map(function (inst) {
        var procs = (inst.procedures || [])
          .map(function (p) {
            return '<span class="px-2 py-0.5 rounded bg-light-surface-container-low border border-light-outline-variant font-mono text-label-sm text-light-on-surface-variant">' + escapeHtml(p.procedure_name) + "</span>";
          })
          .join("");
        return (
          '<article data-category="' + escapeHtml(inst.institution_type) + '" data-city="' + escapeHtml(inst.city.toLowerCase()) + '" class="inst-card h-full bg-light-surface-container-lowest border border-light-outline-variant rounded-md p-gutter-lg flex flex-col justify-between gap-gutter-md">' +
          '<div class="flex flex-col gap-gutter-sm">' +
          '<div class="flex flex-wrap items-center justify-between gap-gutter-xs">' +
          '<span class="px-2.5 py-0.5 rounded-full bg-light-secondary-container text-light-on-secondary-container font-mono text-label-sm">' + escapeHtml(inst.authority_badge) + "</span>" +
          statusBadgeHtml(inst.verification_status) +
          "</div>" +
          '<div class="flex items-center justify-between gap-gutter-xs">' +
          '<h3 class="font-headline text-headline-md text-light-on-surface">' + escapeHtml(inst.name) + "</h3>" +
          '<span class="font-mono text-label-sm text-light-on-surface-variant shrink-0">' + escapeHtml(inst.city.toUpperCase()) + "</span>" +
          "</div>" +
          '<p class="font-body text-body-sm text-light-on-surface-variant">' + escapeHtml(inst.programme_or_procedure_details) + "</p>" +
          (procs ? '<div class="flex flex-wrap gap-1 pt-1">' + procs + "</div>" : "") +
          '<p class="font-mono text-label-sm text-light-outline">' + escapeHtml(tr("checkedLabel") || "Checked:") + " " + escapeHtml(inst.last_verified_at) + "</p>" +
          "</div>" +
          '<footer class="pt-gutter-sm border-t border-light-outline-variant flex items-center justify-between gap-gutter-sm">' +
          '<span class="font-mono text-label-sm text-light-on-surface tabular-nums">' + escapeHtml(inst.official_phone) + "</span>" +
          '<button type="button" class="inst-connect-btn inline-flex items-center gap-gutter-xs font-label text-label-lg text-light-primary hover:text-light-primary-container" data-inst-id="' + inst.id + '">' +
          "<span>" + escapeHtml(tr("viewDesk") || "View Desk") + "</span>" +
          '<span class="material-symbols-outlined text-title-md" aria-hidden="true">arrow_forward</span>' +
          "</button>" +
          "</footer>" +
          "</article>"
        );
      })
      .join("");

    instGrid.querySelectorAll(".inst-connect-btn").forEach(function (btn) {
      btn.addEventListener("click", function () {
        var id = Number(btn.getAttribute("data-inst-id"));
        var found = state.institutions.find(function (i) { return i.id === id; });
        if (found) openInstitutionModal(found);
      });
    });
  }

  function fetchInstitutions() {
    var params = new URLSearchParams();
    params.set("verified_only", state.verifiedOnly ? "true" : "false");
    if (state.searchQuery.trim()) params.set("q", state.searchQuery.trim());
    if (state.instType && state.instType !== "all") params.set("institution_type", state.instType);
    if (state.procedure && state.procedure !== "all") params.set("procedure", state.procedure);

    fetch("/api/institutions?" + params.toString())
      .then(function (r) { return r.json(); })
      .then(function (items) {
        state.institutions = items;
        renderInstitutions(items);
      })
      .catch(function () {});
  }

  function loadWholeBodyInstitutions() {
    fetch("/api/institutions?procedure=whole_body&verified_only=false")
      .then(function (r) { return r.json(); })
      .then(function (items) {
        state.wholeBodyInstitutions = items;
      })
      .catch(function () {});
  }

  if (showMoreBtn) {
    showMoreBtn.addEventListener("click", function () {
      state.showAll = true;
      renderInstitutions(state.institutions);
    });
  }

  var searchTimer = null;
  if (searchInput) {
    searchInput.addEventListener("input", function () {
      state.searchQuery = searchInput.value;
      clearTimeout(searchTimer);
      searchTimer = setTimeout(fetchInstitutions, 180);
    });
  }

  if (procFilter) {
    procFilter.addEventListener("change", function () {
      state.procedure = procFilter.value;
      fetchInstitutions();
    });
  }

  function setCategoryFilter(cat) {
    state.instType = cat;
    state.verifiedOnly = cat !== "college";
    state.showAll = false;
    instFilterBtns.forEach(function (btn) {
      var active = btn.getAttribute("data-inst-filter") === cat;
      btn.setAttribute("aria-selected", active ? "true" : "false");
      if (active) {
        btn.classList.add("bg-light-secondary", "text-light-on-secondary");
        btn.classList.remove("bg-light-surface-container-lowest", "border", "border-light-outline-variant", "text-light-on-surface-variant");
      } else {
        btn.classList.remove("bg-light-secondary", "text-light-on-secondary");
        btn.classList.add("bg-light-surface-container-lowest", "border", "border-light-outline-variant", "text-light-on-surface-variant");
      }
    });
    fetchInstitutions();
  }

  instFilterBtns.forEach(function (btn) {
    btn.addEventListener("click", function () {
      setCategoryFilter(btn.getAttribute("data-inst-filter") || "all");
    });
  });

  var filterCollegesLink = document.getElementById("filter-colleges-link");
  if (filterCollegesLink) {
    filterCollegesLink.addEventListener("click", function () {
      setCategoryFilter("college");
    });
  }

  // 5. Modal Controller
  var modal = document.getElementById("action-modal");
  var modalEyebrow = document.getElementById("modal-eyebrow");
  var modalTitle = document.getElementById("modal-title");
  var modalBody = document.getElementById("modal-body");
  var modalFooter = document.getElementById("modal-footer");
  var closeModalBtn = document.getElementById("close-modal-btn");

  function openModal(eyebrow, title, bodyHtml, footerHtml) {
    modalEyebrow.textContent = eyebrow;
    modalTitle.textContent = title;
    modalBody.innerHTML = bodyHtml;
    modalFooter.innerHTML =
      footerHtml ||
      '<button type="button" id="modal-done-btn" class="px-5 py-2.5 rounded bg-light-primary text-light-on-primary font-label text-label-lg hover:bg-light-primary-container transition-colors duration-state-change">Close</button>';
    modal.classList.remove("hidden");
    modal.classList.add("flex");
    var doneBtn = document.getElementById("modal-done-btn");
    if (doneBtn) doneBtn.addEventListener("click", closeModal);
  }

  function closeModal() {
    modal.classList.add("hidden");
    modal.classList.remove("flex");
  }

  if (closeModalBtn) closeModalBtn.addEventListener("click", closeModal);
  if (modal) {
    modal.addEventListener("click", function (e) {
      if (e.target === modal) closeModal();
    });
  }
  document.addEventListener("keydown", function (e) {
    if (e.key === "Escape" && modal && !modal.classList.contains("hidden")) closeModal();
  });

  // 5A. Official Pledge Readiness Modal (No Aadhaar/OTP collected here!)
  function openPledgeModal() {
    var html =
      '<div class="p-3 rounded bg-light-surface-container-low border border-light-outline-variant text-light-on-surface text-body-sm">' +
      "<strong>Official Notice:</strong> ANGDAAN CONNECT does not register pledges or collect Aadhaar, OTP, or portal passwords. Use the official Government of India NOTTO portal below." +
      "</div>" +
      '<div class="flex flex-col gap-2 pt-1">' +
      '<label class="flex items-start gap-2 cursor-pointer"><input type="checkbox" class="mt-1 rounded border-light-outline"> <span>I am an Indian resident aged 18 years or older.</span></label>' +
      '<label class="flex items-start gap-2 cursor-pointer"><input type="checkbox" class="mt-1 rounded border-light-outline"> <span>I understand a pledge expresses my wishes—after death, prescribed family/next-of-kin consent and hospital medical assessment still apply.</span></label>' +
      '<label class="flex items-start gap-2 cursor-pointer"><input type="checkbox" class="mt-1 rounded border-light-outline"> <span>I have informed (or will inform) my family members about my decision.</span></label>' +
      "</div>" +
      '<div class="flex flex-col sm:flex-row gap-2 pt-2">' +
      '<a href="https://notto.abdm.gov.in/" target="_blank" rel="noopener noreferrer" class="flex-1 inline-flex items-center justify-center gap-2 px-4 py-2.5 rounded bg-light-primary text-light-on-primary font-label text-label-lg hover:bg-light-primary-container">' +
      "<span>Official NOTTO Pledge Portal</span>" +
      '<span class="material-symbols-outlined text-title-md">open_in_new</span>' +
      "</a>" +
      '<a href="https://notto.mohfw.gov.in/" target="_blank" rel="noopener noreferrer" class="flex-1 inline-flex items-center justify-center gap-2 px-4 py-2.5 rounded bg-light-surface-container-lowest border border-light-outline-variant text-light-on-surface font-label text-label-lg hover:border-light-primary">' +
      "<span>NOTTO Information Portal</span>" +
      '<span class="material-symbols-outlined text-title-md">open_in_new</span>' +
      "</a>" +
      "</div>";
    openModal("OFFICIAL PLEDGE · EXTERNAL RESOURCE", "NOTTO Organ & Tissue Pledge Readiness", html);
  }

  ["hero-pledge-btn", "panel-pledge-cta"].forEach(function (id) {
    var el = document.getElementById(id);
    if (el) el.addEventListener("click", openPledgeModal);
  });

  // 5B. Guided Home-Death Flow Modal (Emergency-First + Simulated Demo Routing)
  function openHomeDeathModal() {
    var html =
      '<div class="p-3 rounded bg-light-error-container border border-light-error text-light-on-error-container text-body-sm">' +
      "<strong>Important Safety Rule:</strong> This website cannot determine if a person has died, certify death, or dispatch retrieval teams. If there is ANY uncertainty whether the person is alive, call <strong>112</strong> immediately." +
      "</div>" +
      '<form id="homedeath-flow-form" class="flex flex-col gap-3 pt-1">' +
      '<fieldset class="flex flex-col gap-1.5">' +
      '<legend class="font-label text-label-md text-light-on-surface">1. Immediate Situation Check *</legend>' +
      '<label class="flex items-start gap-2 p-2.5 rounded border border-light-outline-variant bg-light-surface-container-low cursor-pointer">' +
      '<input type="radio" name="life_status" value="uncertain_alive" class="mt-1"> ' +
      '<span class="text-body-sm text-light-on-surface">I am uncertain whether the person is still alive / need urgent medical help</span>' +
      "</label>" +
      '<label class="flex items-start gap-2 p-2.5 rounded border border-light-outline-variant bg-light-surface-container-low cursor-pointer">' +
      '<input type="radio" name="life_status" value="confirmed_deceased" checked class="mt-1"> ' +
      '<span class="text-body-sm text-light-on-surface">A death has occurred at home and I need next-step contact guidance</span>' +
      "</label>" +
      "</fieldset>" +
      '<div class="grid grid-cols-1 sm:grid-cols-2 gap-3">' +
      '<label class="flex flex-col gap-1"><span class="font-label text-label-md text-light-on-surface">City / District *</span>' +
      '<input id="hd-location" type="text" required placeholder="e.g. Bengaluru, New Delhi" class="px-3 py-2 rounded border border-light-outline-variant bg-light-surface text-light-on-surface text-body-md">' +
      "</label>" +
      '<label class="flex flex-col gap-1"><span class="font-label text-label-md text-light-on-surface">Guidance Needed</span>' +
      '<select id="hd-category" class="px-3 py-2 rounded border border-light-outline-variant bg-light-surface text-light-on-surface text-body-md">' +
      '<option value="eye_skin_tissue">Eye / Cornea or Tissue Guidance</option>' +
      '<option value="whole_body">Whole-Body Donation Guidance</option>' +
      '<option value="general_guidance">General Home-Death Checklist</option>' +
      "</select></label>" +
      "</div>" +
      '<div class="grid grid-cols-1 sm:grid-cols-2 gap-3">' +
      '<label class="flex flex-col gap-1"><span class="font-label text-label-md text-light-on-surface">Doctor / Authority Contacted?</span>' +
      '<select id="hd-prof" class="px-3 py-2 rounded border border-light-outline-variant bg-light-surface text-light-on-surface text-body-md">' +
      '<option value="not_yet">Not yet</option>' +
      '<option value="yes_doctor_certified">Yes, doctor contacted/certified</option>' +
      '<option value="need_doctor_guidance">Need guidance on certification</option>' +
      "</select></label>" +
      '<label class="flex flex-col gap-1"><span class="font-label text-label-md text-light-on-surface">Donation Wishes Known? (Optional)</span>' +
      '<select id="hd-wishes" class="px-3 py-2 rounded border border-light-outline-variant bg-light-surface text-light-on-surface text-body-md">' +
      '<option value="unknown">Unknown</option>' +
      '<option value="known">Known</option>' +
      '<option value="not_applicable">Not applicable</option>' +
      "</select></label>" +
      "</div>" +
      '<button type="submit" class="w-full py-2.5 px-4 rounded bg-light-error text-light-on-error font-label text-label-lg hover:bg-light-primary transition-colors">Get Guided Steps &amp; Official Contacts</button>' +
      '<button type="button" id="hd-switch-raisehand" class="w-full py-2 px-4 rounded bg-light-primary text-light-on-primary font-label text-label-md hover:bg-light-primary-container transition-colors">Registered Donor Expired? Raise Hand to Notify Selected Hospital</button>' +
      "</form>" +
      '<div id="hd-result" class="hidden flex-col gap-2 pt-2 border-t border-light-outline-variant"></div>';

    openModal("24/7 GUIDED HOME-DEATH PROTOCOL · DEMO", "Guided Home-Death Next Steps", html);

    var switchRh = document.getElementById("hd-switch-raisehand");
    if (switchRh) {
      switchRh.addEventListener("click", function () {
        openRaiseHandModal("organ_tissue");
      });
    }

    var form = document.getElementById("homedeath-flow-form");
    var resultBox = document.getElementById("hd-result");
    form.addEventListener("submit", function (e) {
      e.preventDefault();
      var lifeStatus = form.querySelector('input[name="life_status"]:checked').value;
      var locVal = document.getElementById("hd-location").value.trim() || "India";
      fetch("/api/home-death/route", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({
          life_status: lifeStatus,
          broad_location: locVal,
          guidance_category: document.getElementById("hd-category").value,
          contacted_professional: document.getElementById("hd-prof").value,
          pledge_status_known: document.getElementById("hd-wishes").value
        })
      })
        .then(function (r) { return r.json(); })
        .then(function (data) {
          resultBox.classList.remove("hidden");
          resultBox.classList.add("flex");
          var boxClass = data.emergency_redirect
            ? "bg-light-error-container border-light-error text-light-on-error-container"
            : "bg-light-surface-container-low border-light-outline-variant text-light-on-surface";
          var contactsHtml = (data.recommended_contacts || [])
            .map(function (c) {
              return (
                '<div class="flex items-center justify-between gap-2 p-2 rounded bg-light-surface-container-lowest border border-light-outline-variant">' +
                '<div><div class="font-title text-body-md text-light-on-surface">' + escapeHtml(c.label) + '</div><div class="font-mono text-label-sm text-light-outline">' + escapeHtml(c.type) + "</div></div>" +
                '<span class="font-mono text-label-lg text-light-primary font-bold">' + escapeHtml(c.phone) + "</span>" +
                "</div>"
              );
            })
            .join("");
          var stepsHtml = (data.steps || [])
            .map(function (s) { return "<p class='text-body-sm'>" + escapeHtml(s) + "</p>"; })
            .join("");
          resultBox.innerHTML =
            '<div class="p-3 rounded border ' + boxClass + ' flex flex-col gap-2">' +
            '<div class="font-mono text-label-sm font-bold">' + escapeHtml(data.simulated_notice) + "</div>" +
            '<h4 class="font-headline text-title-lg">' + escapeHtml(data.headline) + "</h4>" +
            stepsHtml +
            '<div class="flex flex-col gap-1.5 pt-1">' + contactsHtml + "</div>" +
            '<p class="text-body-sm opacity-90 pt-1 border-t border-light-outline-variant">' + escapeHtml(data.disclaimer) + "</p>" +
            "</div>";
        });
    });
  }

  ["open-homedeath-top", "open-homedeath-hero", "open-homedeath-panel"].forEach(function (id) {
    var el = document.getElementById(id);
    if (el) el.addEventListener("click", openHomeDeathModal);
  });

  // 5C. Institution Desk Modal
  function openInstitutionModal(inst) {
    var procsHtml = (inst.procedures || [])
      .map(function (p) {
        return (
          '<div class="p-2.5 rounded bg-light-surface-container-low border border-light-outline-variant flex items-center justify-between gap-2">' +
          '<div><div class="font-title text-body-md text-light-on-surface">' + escapeHtml(p.procedure_name) + '</div><div class="font-mono text-label-sm text-light-outline">Ref: ' + escapeHtml(p.authorisation_reference) + "</div></div>" +
          '<span class="font-mono text-label-sm uppercase text-light-secondary">' + escapeHtml(p.verification_status) + "</span>" +
          "</div>"
        );
      })
      .join("");
    var supportsWholeBody =
      inst.institution_type === "college" ||
      (inst.procedures || []).some(function (p) { return p.procedure_code === "whole_body"; });

    var html =
      '<div class="flex flex-wrap items-center gap-2">' +
      '<span class="px-2.5 py-0.5 rounded-full bg-light-secondary-container text-light-on-secondary-container font-mono text-label-sm">' + escapeHtml(inst.authority_badge) + "</span>" +
      statusBadgeHtml(inst.verification_status) +
      '<span class="font-mono text-label-sm text-light-outline">Last checked: ' + escapeHtml(inst.last_verified_at) + "</span>" +
      "</div>" +
      '<p class="text-body-md text-light-on-surface">' + escapeHtml(inst.programme_or_procedure_details) + "</p>" +
      '<div class="grid grid-cols-1 sm:grid-cols-2 gap-2 text-body-sm bg-light-surface-container-low p-3 rounded border border-light-outline-variant">' +
      "<div><strong>Address:</strong> " + escapeHtml(inst.address) + ", " + escapeHtml(inst.city) + " — " + escapeHtml(inst.pin_code) + "</div>" +
      "<div><strong>Official Phone:</strong> <span class='font-mono'>" + escapeHtml(inst.official_phone) + "</span></div>" +
      "</div>" +
      (procsHtml ? '<div class="flex flex-col gap-1.5"><span class="font-label text-label-md text-light-on-surface">Listed Procedures / Programmes</span>' + procsHtml + "</div>" : "") +
      '<div class="flex flex-wrap gap-3 text-body-sm pt-1">' +
      '<a href="' + escapeHtml(inst.official_website) + '" target="_blank" rel="noopener noreferrer" class="inline-flex items-center gap-1 text-light-tertiary underline">Official Website <span class="material-symbols-outlined text-body-sm">open_in_new</span></a>' +
      '<a href="' + escapeHtml(inst.verification_source_url) + '" target="_blank" rel="noopener noreferrer" class="inline-flex items-center gap-1 text-light-tertiary underline">' + escapeHtml(inst.verification_source_title) + ' <span class="material-symbols-outlined text-body-sm">open_in_new</span></a>' +
      "</div>" +
      '<p class="text-body-sm text-light-outline border-t border-light-outline-variant pt-2">Note: Directory listings do not imply organ availability or guaranteed transplant/body acceptance.</p>';

    var footer =
      (supportsWholeBody
        ? '<button type="button" id="desk-enquiry-btn" class="px-4 py-2.5 rounded bg-light-secondary text-light-on-secondary font-label text-label-lg hover:bg-light-tertiary">Send Non-Binding Body Donation Enquiry</button>'
        : "") +
      '<button type="button" id="modal-done-btn" class="px-5 py-2.5 rounded bg-light-primary text-light-on-primary font-label text-label-lg hover:bg-light-primary-container">Close</button>';

    openModal("INSTITUTION DIRECTORY · DETAILS", inst.name, html, footer);
    var enqBtn = document.getElementById("desk-enquiry-btn");
    if (enqBtn) {
      enqBtn.addEventListener("click", function () {
        openBodyDonationEnquiryModal(inst.id);
      });
    }
  }

  // 5D. Body Donation Connect (Non-Binding Enquiry + Explicit Consent)
  function openBodyDonationEnquiryModal(preselectId) {
    var options = state.wholeBodyInstitutions.length
      ? state.wholeBodyInstitutions
      : state.institutions.filter(function (i) {
          return i.institution_type === "college" || (i.procedures || []).some(function (p) { return p.procedure_code === "whole_body"; });
        });

    var checkboxesHtml = options
      .map(function (inst) {
        var checked = preselectId && Number(preselectId) === inst.id ? "checked" : "";
        return (
          '<label class="flex items-start gap-2 p-2.5 rounded border border-light-outline-variant bg-light-surface-container-low cursor-pointer">' +
          '<input type="checkbox" name="recipient_inst" value="' + inst.id + '" data-inst-name="' + escapeHtml(inst.name) + '" ' + checked + ' class="mt-1 rounded border-light-outline">' +
          '<span class="text-body-sm text-light-on-surface"><strong>' + escapeHtml(inst.name) + "</strong> (" + escapeHtml(inst.city) + ") — <span class='font-mono text-label-sm text-light-outline'>" + escapeHtml(inst.verification_status.toUpperCase()) + "</span></span>" +
          "</label>"
        );
      })
      .join("");

    var html =
      '<div class="p-3 rounded bg-light-surface-container-low border border-light-outline-variant text-body-sm text-light-on-surface">' +
      "<strong>Non-Binding Enquiry Only:</strong> Submitting this form is NOT a legal body donation declaration or registration. Your contact details are shared <strong>only</strong> with the specific institution(s) you check below." +
      "</div>" +
      '<form id="body-enquiry-form" class="flex flex-col gap-3">' +
      '<div class="flex flex-col gap-1.5"><span class="font-label text-label-md text-light-on-surface">1. Select Institution(s) to Receive This Enquiry *</span>' +
      (checkboxesHtml || '<p class="text-body-sm text-light-error">Loading institutions...</p>') +
      "</div>" +
      '<div class="grid grid-cols-1 sm:grid-cols-2 gap-3">' +
      '<label class="flex flex-col gap-1"><span class="font-label text-label-md text-light-on-surface">Your Name *</span><input id="enq-name" type="text" required minlength="2" maxlength="120" class="px-3 py-2 rounded border border-light-outline-variant bg-light-surface text-light-on-surface"></label>' +
      '<label class="flex flex-col gap-1"><span class="font-label text-label-md text-light-on-surface">Mobile Number (10 digits) *</span><input id="enq-mobile" type="tel" required minlength="10" maxlength="15" placeholder="9876543210" class="px-3 py-2 rounded border border-light-outline-variant bg-light-surface text-light-on-surface"></label>' +
      '<label class="flex flex-col gap-1"><span class="font-label text-label-md text-light-on-surface">City *</span><input id="enq-city" type="text" required minlength="2" class="px-3 py-2 rounded border border-light-outline-variant bg-light-surface text-light-on-surface"></label>' +
      '<label class="flex flex-col gap-1"><span class="font-label text-label-md text-light-on-surface">District *</span><input id="enq-district" type="text" required minlength="2" class="px-3 py-2 rounded border border-light-outline-variant bg-light-surface text-light-on-surface"></label>' +
      "</div>" +
      '<label class="flex flex-col gap-1"><span class="font-label text-label-md text-light-on-surface">Preferred Contact Method</span>' +
      '<select id="enq-method" class="px-3 py-2 rounded border border-light-outline-variant bg-light-surface text-light-on-surface">' +
      '<option value="phone">Phone Call</option><option value="sms">SMS</option><option value="whatsapp_demo">WhatsApp (Demo)</option>' +
      "</select></label>" +
      '<label class="flex flex-col gap-1"><span class="font-label text-label-md text-light-on-surface">Optional Short Note (max 300 chars; no medical records or Aadhaar)</span>' +
      '<textarea id="enq-msg" rows="2" maxlength="300" placeholder="e.g. Requesting official Anatomy Dept. brochure and witness form guidance." class="px-3 py-2 rounded border border-light-outline-variant bg-light-surface text-light-on-surface"></textarea></label>' +
      '<div id="enq-recipient-preview" class="p-2.5 rounded bg-light-surface-container border border-light-outline-variant text-body-sm text-light-on-surface"></div>' +
      '<label class="flex items-start gap-2 p-2.5 rounded border border-light-primary bg-light-surface-container-lowest cursor-pointer">' +
      '<input id="enq-consent" type="checkbox" required class="mt-1 rounded border-light-outline">' +
      '<span class="text-body-sm text-light-on-surface"><strong>Explicit Consent:</strong> I explicitly consent to share my name, mobile number, and city/district <strong>only</strong> with the selected institution(s) above so they can explain their official whole-body donation process.</span>' +
      "</label>" +
      '<div id="enq-feedback" class="hidden text-body-sm"></div>' +
      '<button type="submit" class="w-full py-2.5 px-4 rounded bg-light-primary text-light-on-primary font-label text-label-lg hover:bg-light-primary-container">Submit Non-Binding Enquiry</button>' +
      "</form>";

    openModal("BODY DONATION CONNECT · NON-BINDING ENQUIRY", "Enquire With Selected Medical College(s)", html);

    var form = document.getElementById("body-enquiry-form");
    var preview = document.getElementById("enq-recipient-preview");
    var feedback = document.getElementById("enq-feedback");

    function updatePreview() {
      var checked = Array.prototype.slice.call(form.querySelectorAll('input[name="recipient_inst"]:checked'));
      if (checked.length === 0) {
        preview.textContent = "Selected recipients: None yet (select at least one institution above).";
      } else {
        preview.innerHTML =
          "<strong>Will be shared ONLY with:</strong> " +
          checked.map(function (c) { return escapeHtml(c.getAttribute("data-inst-name")); }).join(", ");
      }
    }

    form.querySelectorAll('input[name="recipient_inst"]').forEach(function (cb) {
      cb.addEventListener("change", updatePreview);
    });
    updatePreview();

    form.addEventListener("submit", function (e) {
      e.preventDefault();
      var selectedIds = Array.prototype.slice
        .call(form.querySelectorAll('input[name="recipient_inst"]:checked'))
        .map(function (c) { return Number(c.value); });
      if (selectedIds.length === 0) {
        feedback.className = "p-2.5 rounded bg-light-error-container text-light-on-error-container text-body-sm";
        feedback.textContent = "Please select at least one institution.";
        return;
      }
      if (!document.getElementById("enq-consent").checked) {
        feedback.className = "p-2.5 rounded bg-light-error-container text-light-on-error-container text-body-sm";
        feedback.textContent = "Explicit consent is required before sharing your details.";
        return;
      }

      fetch("/api/enquiries", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({
          submitter_name: document.getElementById("enq-name").value,
          mobile_number: document.getElementById("enq-mobile").value,
          city: document.getElementById("enq-city").value,
          district: document.getElementById("enq-district").value,
          preferred_contact_method: document.getElementById("enq-method").value,
          message: document.getElementById("enq-msg").value,
          institution_ids: selectedIds,
          consent_given: true
        })
      })
        .then(function (res) {
          return res.json().then(function (body) { return { ok: res.ok, body: body }; });
        })
        .then(function (result) {
          if (!result.ok) {
            feedback.className = "p-2.5 rounded bg-light-error-container text-light-on-error-container text-body-sm";
            feedback.textContent = result.body.detail || "Please check your details and try again.";
            return;
          }
          var d = result.body;
          modalBody.innerHTML =
            '<div class="p-4 rounded bg-light-secondary-container text-light-on-secondary-container flex flex-col gap-2">' +
            '<span class="font-mono text-label-sm">ENQUIRY RECORDED · STATUS: ' + escapeHtml(d.status.toUpperCase()) + "</span>" +
            '<h4 class="font-headline text-headline-md">Reference: ' + escapeHtml(d.reference_code) + "</h4>" +
            '<p class="text-body-sm"><strong>Withdrawal Code:</strong> <span class="font-mono font-bold">' + escapeHtml(d.withdrawal_code) + "</span> (Save this code to check status or withdraw consent at any time.)</p>" +
            '<p class="text-body-sm"><strong>Shared only with:</strong> ' + escapeHtml(d.selected_institutions.join(", ")) + "</p>" +
            "</div>" +
            '<p class="text-body-sm text-light-on-surface">' + escapeHtml(d.non_binding_notice) + "</p>" +
            '<p class="font-mono text-label-sm text-light-tertiary">' + escapeHtml(d.simulated_notice) + "</p>";
        });
    });
  }

  // 5E. Check / Withdraw Enquiry Modal
  function openWithdrawModal() {
    var html =
      '<form id="withdraw-lookup-form" class="flex flex-col gap-3">' +
      '<div class="grid grid-cols-1 sm:grid-cols-2 gap-3">' +
      '<label class="flex flex-col gap-1"><span class="font-label text-label-md text-light-on-surface">Reference Code *</span><input id="wd-ref" type="text" required placeholder="ANG-XXXXXX" class="px-3 py-2 rounded border border-light-outline-variant bg-light-surface font-mono"></label>' +
      '<label class="flex flex-col gap-1"><span class="font-label text-label-md text-light-on-surface">Withdrawal Code *</span><input id="wd-code" type="text" required placeholder="8-char code" class="px-3 py-2 rounded border border-light-outline-variant bg-light-surface font-mono"></label>' +
      "</div>" +
      '<button type="submit" class="px-4 py-2.5 rounded bg-light-secondary text-light-on-secondary font-label text-label-lg hover:bg-light-tertiary">Check Enquiry Status</button>' +
      "</form>" +
      '<div id="wd-result" class="hidden flex-col gap-2 pt-2 border-t border-light-outline-variant"></div>';

    openModal("BODY DONATION CONNECT · PRIVACY CONTROL", "Check or Withdraw Enquiry", html);
    var form = document.getElementById("withdraw-lookup-form");
    var resBox = document.getElementById("wd-result");

    form.addEventListener("submit", function (e) {
      e.preventDefault();
      var ref = document.getElementById("wd-ref").value.trim();
      var code = document.getElementById("wd-code").value.trim();
      fetch("/api/enquiries/status?reference_code=" + encodeURIComponent(ref) + "&withdrawal_code=" + encodeURIComponent(code))
        .then(function (r) { return r.json().then(function (b) { return { ok: r.ok, b: b }; }); })
        .then(function (out) {
          resBox.classList.remove("hidden");
          resBox.classList.add("flex");
          if (!out.ok) {
            resBox.innerHTML = '<p class="text-body-sm text-light-error">' + escapeHtml(out.b.detail || "Not found.") + "</p>";
            return;
          }
          var d = out.b;
          var list = (d.recipients || [])
            .map(function (r) { return "<li>" + escapeHtml(r.institution_name) + " — <strong>" + escapeHtml(r.recipient_status) + "</strong></li>"; })
            .join("");
          var withdrawBtn =
            d.status !== "Withdrawn"
              ? '<button type="button" id="confirm-withdraw-btn" class="mt-2 px-4 py-2 rounded bg-light-error text-light-on-error font-label text-label-md hover:bg-light-primary">Withdraw Enquiry &amp; Stop Contact</button>'
              : '<span class="font-mono text-label-sm text-light-error">This enquiry is already withdrawn.</span>';

          resBox.innerHTML =
            '<div class="p-3 rounded bg-light-surface-container-low border border-light-outline-variant flex flex-col gap-1.5">' +
            '<div><strong>Reference:</strong> <span class="font-mono">' + escapeHtml(d.reference_code) + '</span> · <strong>Status:</strong> ' + escapeHtml(d.status) + "</div>" +
            '<ul class="list-disc pl-5 text-body-sm">' + list + "</ul>" +
            withdrawBtn +
            "</div>";

          var confirmBtn = document.getElementById("confirm-withdraw-btn");
          if (confirmBtn) {
            confirmBtn.addEventListener("click", function () {
              fetch("/api/enquiries/withdraw", {
                method: "POST",
                headers: { "Content-Type": "application/json" },
                body: JSON.stringify({ reference_code: ref, withdrawal_code: code })
              })
                .then(function (r) { return r.json(); })
                .then(function (w) {
                  resBox.innerHTML = '<div class="p-3 rounded bg-light-secondary-container text-light-on-secondary-container text-body-sm">' + escapeHtml(w.message) + "</div>";
                });
            });
          }
        });
    });
  }

  var openEnquiryBtn = document.getElementById("open-enquiry-btn");
  if (openEnquiryBtn) openEnquiryBtn.addEventListener("click", function () { openBodyDonationEnquiryModal(null); });

  var openWithdrawBtn = document.getElementById("open-withdraw-btn");
  if (openWithdrawBtn) openWithdrawBtn.addEventListener("click", openWithdrawModal);

  // 5F. Privacy & Disclaimer Modal
  var openPrivacyBtn = document.getElementById("open-privacy-btn");
  if (openPrivacyBtn) {
    openPrivacyBtn.addEventListener("click", function () {
      var html =
        "<p><strong>1. Information &amp; Connection Only:</strong> ANGDAAN CONNECT is not a government portal, medical service, organ-allocation system, or legal authority. It cannot certify death, assess clinical eligibility, or guarantee organ/body acceptance.</p>" +
        "<p><strong>2. Data Minimisation:</strong> We do not collect Aadhaar numbers, OTPs, payment details, or medical records.</p>" +
        "<p><strong>3. Recipient-Specific Consent:</strong> Whole-body donation enquiries are non-binding and shared only with the exact institution(s) you select with explicit consent, and can be withdrawn anytime.</p>" +
        "<p><strong>4. Hackathon Demo Labels:</strong> Prototype staff accounts, authority routing logs, and institution notifications are simulated in-app and clearly labelled <em>Demo / Simulated</em>.</p>";
      openModal("GOVERNANCE · PRIVACY & SAFETY", "Privacy Notice & Platform Disclaimer", html);
    });
  }

  // 5G. Raise Hand Modal (Organ/Tissue Selected Hospitals OR Whole-Body City Alert)
  function openRaiseHandModal(pathwayType) {
    var isOrgan = pathwayType !== "whole_body";
    var allVerified = state.institutions || [];

    var hospitalPickerHtml = "";
    if (isOrgan) {
      hospitalPickerHtml =
        '<div class="flex flex-col gap-1.5">' +
        '<span class="font-label text-label-md text-light-on-surface">3. Select Registered / Target Hospital(s) (1–3) *</span>' +
        '<input id="rh-hosp-filter" type="text" placeholder="Filter hospitals by city or name (e.g. Mumbai, Pune, Hyderabad, Jaipur)..." class="px-3 py-2 rounded border border-light-outline-variant bg-light-surface text-body-sm">' +
        '<div id="rh-hosp-list" class="max-h-44 overflow-y-auto flex flex-col gap-1.5 p-2 rounded border border-light-outline-variant bg-light-surface-container-low"></div>' +
        '<div id="rh-selected-preview" class="text-body-sm text-light-on-surface-variant">Selected hospitals: None yet</div>' +
        "</div>";
    } else {
      hospitalPickerHtml =
        '<div class="p-3 rounded bg-light-surface-container-low border border-light-outline-variant text-body-sm text-light-on-surface">' +
        "<strong>City-Wide Whole-Body Alert &amp; Privacy:</strong> This Raise Hand alert will be visible to registered institutions in the entered city. " +
        "Your phone number stays <strong>hidden</strong> until one institution clicks <strong>Accept Request</strong>, after which details and offline agreements are handled directly with that institution." +
        "</div>";
    }

    var html =
      '<div class="p-3 rounded bg-light-error-container border border-light-error text-light-on-error-container text-body-sm">' +
      "<strong>Safety &amp; Demo Notice:</strong> ANGDAAN CONNECT cannot certify death or guarantee retrieval/acceptance. If there is ANY uncertainty whether the person is alive, select the first option below or call <strong>112</strong> immediately." +
      "</div>" +
      '<form id="raise-hand-form" class="flex flex-col gap-3">' +
      '<fieldset class="flex flex-col gap-1.5">' +
      '<legend class="font-label text-label-md text-light-on-surface">1. Emergency Situation Check *</legend>' +
      '<label class="flex items-start gap-2 p-2 rounded border border-light-outline-variant bg-light-surface-container-low cursor-pointer">' +
      '<input type="radio" name="rh_life_status" value="uncertain_alive" class="mt-1"> ' +
      '<span class="text-body-sm text-light-on-surface">Uncertain whether the person is alive / need urgent emergency help (112)</span>' +
      "</label>" +
      '<label class="flex items-start gap-2 p-2 rounded border border-light-outline-variant bg-light-surface-container-low cursor-pointer">' +
      '<input type="radio" name="rh_life_status" value="confirmed_deceased" checked class="mt-1"> ' +
      '<span class="text-body-sm text-light-on-surface">Person has expired and family wants to notify ' + (isOrgan ? "selected hospital(s)" : "institutions in this city") + "</span>" +
      "</label>" +
      "</fieldset>" +
      '<div class="grid grid-cols-1 sm:grid-cols-2 gap-3">' +
      '<label class="flex flex-col gap-1"><span class="font-label text-label-md text-light-on-surface">Family Contact Name *</span><input id="rh-name" type="text" required minlength="2" class="px-3 py-2 rounded border border-light-outline-variant bg-light-surface"></label>' +
      '<label class="flex flex-col gap-1"><span class="font-label text-label-md text-light-on-surface">Mobile Number (10 digits) *</span><input id="rh-mobile" type="tel" required minlength="10" maxlength="15" placeholder="9876543210" class="px-3 py-2 rounded border border-light-outline-variant bg-light-surface"></label>' +
      '<label class="flex flex-col gap-1"><span class="font-label text-label-md text-light-on-surface">City *</span><input id="rh-city" type="text" required minlength="2" placeholder="e.g. Mumbai, Pune, Hyderabad" class="px-3 py-2 rounded border border-light-outline-variant bg-light-surface"></label>' +
      '<label class="flex flex-col gap-1"><span class="font-label text-label-md text-light-on-surface">District *</span><input id="rh-district" type="text" required minlength="2" placeholder="e.g. Mumbai City, Pune" class="px-3 py-2 rounded border border-light-outline-variant bg-light-surface"></label>' +
      "</div>" +
      '<div class="grid grid-cols-1 sm:grid-cols-2 gap-3">' +
      '<label class="flex flex-col gap-1"><span class="font-label text-label-md text-light-on-surface">2. Doctor Death Certificate (Form 4/4A)</span>' +
      '<select id="rh-cert" class="px-3 py-2 rounded border border-light-outline-variant bg-light-surface">' +
      '<option value="available_form_4">Available (Doctor certified)</option>' +
      '<option value="pending_doctor">Doctor contacted / Pending</option>' +
      '<option value="need_guidance">Need guidance on certification</option>' +
      "</select></label>" +
      '<label class="flex flex-col gap-1"><span class="font-label text-label-md text-light-on-surface">Donor Registration Status</span>' +
      '<select id="rh-donor-status" class="px-3 py-2 rounded border border-light-outline-variant bg-light-surface">' +
      (isOrgan
        ? '<option value="registered_notto_hospital">Registered for Organ/Tissue Donation (NOTTO / Hospital)</option>'
        : '<option value="registered_college">Registered / Pledged for Whole-Body Donation</option>') +
      '<option value="family_confirmed_wishes">Family confirms donor wishes</option>' +
      "</select></label>" +
      "</div>" +
      hospitalPickerHtml +
      '<label class="flex flex-col gap-1"><span class="font-label text-label-md text-light-on-surface">Optional Note (max 300 chars; no Aadhaar or medical files)</span>' +
      '<textarea id="rh-note" rows="2" maxlength="300" placeholder="e.g. Expired at home 1 hour ago; family ready for verification call." class="px-3 py-2 rounded border border-light-outline-variant bg-light-surface"></textarea></label>' +
      '<label class="flex items-start gap-2 p-2.5 rounded border border-light-primary bg-light-surface-container-lowest cursor-pointer">' +
      '<input id="rh-consent" type="checkbox" required class="mt-1 rounded border-light-outline">' +
      '<span class="text-body-sm text-light-on-surface"><strong>Explicit Consent:</strong> I consent to send this Raise Hand alert ' +
      (isOrgan
        ? "ONLY to the hospital(s) selected above"
        : "to registered institutions in the entered city (with phone number hidden until accepted)") +
      " so they can contact the family to verify certification, consent, and suitability.</span>" +
      "</label>" +
      '<div id="rh-feedback" class="hidden text-body-sm"></div>' +
      '<button type="submit" class="w-full py-2.5 px-4 rounded bg-light-primary text-light-on-primary font-label text-label-lg hover:bg-light-primary-container">Submit Raise Hand Alert</button>' +
      "</form>";

    openModal(
      isOrgan ? "HOME DEATH · RAISE HAND (ORGAN / TISSUE)" : "WHOLE-BODY DONATION · RAISE HAND (CITY ALERT)",
      isOrgan ? "Notify Registered Transplant Hospital" : "Notify Medical Institutions in Your City",
      html
    );

    var form = document.getElementById("raise-hand-form");
    var feedback = document.getElementById("rh-feedback");
    var selectedIds = [];

    if (isOrgan) {
      var listEl = document.getElementById("rh-hosp-list");
      var filterEl = document.getElementById("rh-hosp-filter");
      var previewEl = document.getElementById("rh-selected-preview");

      function renderPicker(filterText) {
        var q = (filterText || "").trim().toLowerCase();
        var matches = allVerified.filter(function (inst) {
          if (!q) return true;
          return (
            inst.name.toLowerCase().includes(q) ||
            inst.city.toLowerCase().includes(q) ||
            inst.state.toLowerCase().includes(q)
          );
        }).slice(0, 25);

        if (!matches.length) {
          listEl.innerHTML = '<p class="text-body-sm text-light-outline p-1">No verified hospitals match that filter.</p>';
          return;
        }

        listEl.innerHTML = matches.map(function (inst) {
          var checked = selectedIds.indexOf(inst.id) !== -1 ? "checked" : "";
          return (
            '<label class="flex items-start gap-2 p-2 rounded bg-light-surface-container-lowest border border-light-outline-variant cursor-pointer">' +
            '<input type="checkbox" class="rh-inst-cb mt-1 rounded border-light-outline" value="' + inst.id + '" data-name="' + escapeHtml(inst.name) + '" ' + checked + ">" +
            '<span class="text-body-sm text-light-on-surface"><strong>' + escapeHtml(inst.name) + "</strong> · " + escapeHtml(inst.city) + ", " + escapeHtml(inst.state) + "</span>" +
            "</label>"
          );
        }).join("");

        listEl.querySelectorAll(".rh-inst-cb").forEach(function (cb) {
          cb.addEventListener("change", function () {
            var id = Number(cb.value);
            if (cb.checked) {
              if (selectedIds.length >= 3) {
                cb.checked = false;
                return;
              }
              if (selectedIds.indexOf(id) === -1) selectedIds.push(id);
            } else {
              selectedIds = selectedIds.filter(function (x) { return x !== id; });
            }
            var names = selectedIds.map(function (sid) {
              var found = allVerified.find(function (i) { return i.id === sid; });
              return found ? found.name : "#" + sid;
            });
            previewEl.innerHTML = names.length
              ? "<strong>Selected (" + names.length + "/3):</strong> " + escapeHtml(names.join(", "))
              : "Selected hospitals: None yet";
          });
        });
      }

      renderPicker("");
      filterEl.addEventListener("input", function () {
        renderPicker(filterEl.value);
      });
    }

    form.addEventListener("submit", function (e) {
      e.preventDefault();
      var lifeStatus = form.querySelector('input[name="rh_life_status"]:checked').value;
      if (isOrgan && lifeStatus === "confirmed_deceased" && selectedIds.length === 0) {
        feedback.className = "p-2.5 rounded bg-light-error-container text-light-on-error-container text-body-sm";
        feedback.textContent = "Please select at least 1 hospital to notify.";
        return;
      }

      fetch("/api/raise-hand", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({
          life_status: lifeStatus,
          pathway_type: isOrgan ? "organ_tissue" : "whole_body",
          family_contact_name: document.getElementById("rh-name").value,
          mobile_number: document.getElementById("rh-mobile").value,
          city: document.getElementById("rh-city").value,
          district: document.getElementById("rh-district").value,
          death_certificate_status: document.getElementById("rh-cert").value,
          registered_donor_status: document.getElementById("rh-donor-status").value,
          institution_ids: isOrgan ? selectedIds : [],
          note: document.getElementById("rh-note").value,
          consent_given: document.getElementById("rh-consent").checked
        })
      })
        .then(function (r) { return r.json().then(function (b) { return { ok: r.ok, b: b }; }); })
        .then(function (res) {
          if (!res.ok) {
            feedback.className = "p-2.5 rounded bg-light-error-container text-light-on-error-container text-body-sm";
            feedback.textContent = res.b.detail || "Please check the fields and try again.";
            return;
          }
          var d = res.b;
          if (d.emergency_redirect) {
            modalBody.innerHTML =
              '<div class="p-4 rounded bg-light-error-container border border-light-error text-light-on-error-container flex flex-col gap-2">' +
              '<h4 class="font-headline text-headline-md">' + escapeHtml(d.headline) + "</h4>" +
              (d.steps || []).map(function (s) { return "<p class='text-body-sm'>" + escapeHtml(s) + "</p>"; }).join("") +
              '<p class="font-mono text-label-sm pt-1">' + escapeHtml(d.simulated_notice) + "</p>" +
              "</div>";
            return;
          }

          modalBody.innerHTML =
            '<div class="p-4 rounded bg-light-secondary-container text-light-on-secondary-container flex flex-col gap-2">' +
            '<span class="font-mono text-label-sm">RAISE HAND RECORDED · STATUS: ' + escapeHtml(d.status.toUpperCase()) + "</span>" +
            '<h4 class="font-headline text-headline-md">Reference: ' + escapeHtml(d.reference_code) + "</h4>" +
            '<p class="text-body-sm"><strong>Withdrawal Code:</strong> <span class="font-mono font-bold">' + escapeHtml(d.withdrawal_code) + "</span> (Use these codes to check when a hospital accepts or to withdraw.)</p>" +
            '<p class="text-body-sm"><strong>Notified:</strong> ' + escapeHtml((d.notified_institutions || []).join(", ")) + "</p>" +
            "</div>" +
            '<div class="flex flex-col gap-1.5 text-body-sm text-light-on-surface">' +
            (d.steps || []).map(function (s) { return "<p>• " + escapeHtml(s) + "</p>"; }).join("") +
            "</div>" +
            '<p class="font-mono text-label-sm text-light-tertiary">' + escapeHtml(d.simulated_notice) + "</p>" +
            '<p class="text-body-sm text-light-outline border-t border-light-outline-variant pt-2">' + escapeHtml(d.disclaimer) + "</p>";
        });
    });
  }

  function openRaiseHandStatusModal() {
    var html =
      '<form id="rh-status-form" class="flex flex-col gap-3">' +
      '<div class="grid grid-cols-1 sm:grid-cols-2 gap-3">' +
      '<label class="flex flex-col gap-1"><span class="font-label text-label-md text-light-on-surface">Reference Code *</span><input id="rhs-ref" type="text" required placeholder="RH-XXXXXX" class="px-3 py-2 rounded border border-light-outline-variant bg-light-surface font-mono"></label>' +
      '<label class="flex flex-col gap-1"><span class="font-label text-label-md text-light-on-surface">Withdrawal Code *</span><input id="rhs-code" type="text" required placeholder="8-char code" class="px-3 py-2 rounded border border-light-outline-variant bg-light-surface font-mono"></label>' +
      "</div>" +
      '<button type="submit" class="px-4 py-2.5 rounded bg-light-secondary text-light-on-secondary font-label text-label-lg hover:bg-light-tertiary">Check Raise Hand Status</button>' +
      "</form>" +
      '<div id="rhs-result" class="hidden flex-col gap-2 pt-2 border-t border-light-outline-variant"></div>';

    openModal("RAISE HAND · LIVE STATUS & WITHDRAWAL", "Track Hospital Acceptance", html);

    var form = document.getElementById("rh-status-form");
    var resBox = document.getElementById("rhs-result");
    form.addEventListener("submit", function (e) {
      e.preventDefault();
      var ref = document.getElementById("rhs-ref").value.trim();
      var code = document.getElementById("rhs-code").value.trim();
      fetch("/api/raise-hand/status?reference_code=" + encodeURIComponent(ref) + "&withdrawal_code=" + encodeURIComponent(code))
        .then(function (r) { return r.json().then(function (b) { return { ok: r.ok, b: b }; }); })
        .then(function (out) {
          resBox.classList.remove("hidden");
          resBox.classList.add("flex");
          if (!out.ok) {
            resBox.innerHTML = '<p class="text-body-sm text-light-error">' + escapeHtml(out.b.detail || "Not found.") + "</p>";
            return;
          }
          var d = out.b;
          var accHtml = d.accepted_by_institution
            ? '<p class="text-body-sm text-light-secondary"><strong>Accepted by:</strong> ' + escapeHtml(d.accepted_by_institution) + ' (<span class="font-mono">' + escapeHtml(d.accepted_by_phone) + "</span>)</p>"
            : '<p class="text-body-sm text-light-on-surface-variant">Waiting for an institution to accept and contact the family.</p>';
          var wdBtn = d.status !== "Withdrawn"
            ? '<button type="button" id="rhs-withdraw-btn" class="mt-2 px-4 py-2 rounded bg-light-error text-light-on-error font-label text-label-md hover:bg-light-primary">Withdraw Raise Hand Request</button>'
            : '<span class="font-mono text-label-sm text-light-error">This request has been withdrawn.</span>';

          resBox.innerHTML =
            '<div class="p-3 rounded bg-light-surface-container-low border border-light-outline-variant flex flex-col gap-1.5">' +
            '<div><strong>Reference:</strong> <span class="font-mono">' + escapeHtml(d.reference_code) + '</span> · <strong>Status:</strong> ' + escapeHtml(d.status) + "</div>" +
            '<div class="text-body-sm"><strong>Pathway:</strong> ' + escapeHtml(d.pathway_type) + " · <strong>City:</strong> " + escapeHtml(d.city) + "</div>" +
            accHtml +
            wdBtn +
            "</div>";

          var wdBtnEl = document.getElementById("rhs-withdraw-btn");
          if (wdBtnEl) {
            wdBtnEl.addEventListener("click", function () {
              fetch("/api/raise-hand/withdraw", {
                method: "POST",
                headers: { "Content-Type": "application/json" },
                body: JSON.stringify({ reference_code: ref, withdrawal_code: code })
              })
                .then(function (r) { return r.json(); })
                .then(function (w) {
                  resBox.innerHTML = '<div class="p-3 rounded bg-light-secondary-container text-light-on-secondary-container text-body-sm">' + escapeHtml(w.message) + "</div>";
                });
            });
          }
        });
    });
  }

  ["open-rh-hero-btn", "open-rh-organ-btn"].forEach(function (id) {
    var el = document.getElementById(id);
    if (el) el.addEventListener("click", function () { openRaiseHandModal("organ_tissue"); });
  });
  var rhBodyBtn = document.getElementById("open-rh-body-btn");
  if (rhBodyBtn) rhBodyBtn.addEventListener("click", function () { openRaiseHandModal("whole_body"); });

  ["open-rh-status-btn", "open-rh-body-status-btn"].forEach(function (id) {
    var el = document.getElementById(id);
    if (el) el.addEventListener("click", openRaiseHandStatusModal);
  });

  // Initial data load
  fetchInstitutions();
  loadWholeBodyInstitutions();
})();
