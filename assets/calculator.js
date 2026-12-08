(function () {
  // Mobile navigation drawer
  const navToggle = document.getElementById("nav-toggle");
  const primaryNav = document.getElementById("primary-nav");
  if (navToggle && primaryNav) {
    navToggle.addEventListener("click", () => {
      const open = primaryNav.classList.toggle("open");
      navToggle.setAttribute("aria-expanded", String(open));
    });
    primaryNav.querySelectorAll("a").forEach((link) => {
      link.addEventListener("click", () => {
        primaryNav.classList.remove("open");
        navToggle.setAttribute("aria-expanded", "false");
      });
    });
  }

  // Directory tabs + live search filter
  const dirTabs = document.querySelectorAll("[data-dir-tab]");
  const dirPanels = {
    scenarios: document.getElementById("dir-panel-scenarios"),
    comparisons: document.getElementById("dir-panel-comparisons"),
  };
  const dirFilter = document.getElementById("directory-filter");
  const dirEmpty = document.getElementById("dir-empty");
  let activeDirTab = "scenarios";

  function applyDirFilter() {
    const panel = dirPanels[activeDirTab];
    if (!panel) return;
    const q = (dirFilter ? dirFilter.value : "").trim().toLowerCase();
    let visibleCount = 0;
    panel.querySelectorAll(".dir-item").forEach((item) => {
      const text = item.getAttribute("data-search") || item.textContent.toLowerCase();
      const match = !q || text.includes(q);
      item.hidden = !match;
      if (match) visibleCount += 1;
    });
    if (dirEmpty) dirEmpty.hidden = visibleCount > 0;
  }

  function setDirTab(tabName) {
    if (!dirPanels[tabName]) return;
    activeDirTab = tabName;
    dirTabs.forEach((btn) => {
      const isCurrent = btn.getAttribute("data-dir-tab") === tabName;
      btn.classList.toggle("active", isCurrent);
      btn.setAttribute("aria-selected", String(isCurrent));
    });
    Object.keys(dirPanels).forEach((key) => {
      if (dirPanels[key]) dirPanels[key].hidden = key !== tabName;
    });
    applyDirFilter();
  }

  if (dirTabs.length > 0) {
    dirTabs.forEach((btn) => {
      btn.addEventListener("click", () => setDirTab(btn.getAttribute("data-dir-tab")));
    });
    if (dirFilter) {
      dirFilter.addEventListener("input", applyDirFilter);
    }
    const syncHashTab = () => {
      if (window.location.hash === "#comparisons") setDirTab("comparisons");
      else if (window.location.hash === "#scenarios") setDirTab("scenarios");
    };
    window.addEventListener("hashchange", syncHashTab);
    syncHashTab();
  }

  const dataEl = document.getElementById("catalog-data");
  if (!dataEl) return;

  const catalog = JSON.parse(dataEl.textContent);
  let activeSlug = "faceless-youtube-stack";

  const chipContainer = document.getElementById("scenario-chips");
  const minsInput = document.getElementById("min-minutes");
  const charsInput = document.getElementById("min-chars");
  const clipsInput = document.getElementById("min-clips");
  const catSelect = document.getElementById("provider-category");
  const billingSelect = document.getElementById("billing-cycle");
  const billingButtons = document.querySelectorAll("[data-billing-val]");
  const resetBtn = document.getElementById("reset-calc");

  const minsVal = document.getElementById("minutes-val");
  const charsVal = document.getElementById("chars-val");
  const clipsVal = document.getElementById("clips-val");
  const savingsEl = document.getElementById("savings-banner");
  const verdictEl = document.getElementById("verdict-cards");
  const tbody = document.getElementById("results-body");

  const featuredPresets = catalog.scenarios.slice(0, 8);

  function applyScenario(slug) {
    const sc = catalog.scenarios.find((s) => s.slug === slug);
    if (!sc) return;
    activeSlug = slug;
    minsInput.value = String(Math.min(1000, sc.minutes));
    charsInput.value = String(Math.min(1000, sc.charsK));
    clipsInput.value = String(Math.min(200, sc.clips));
    catSelect.value = sc.category || "All";
  }

  function renderChips() {
    chipContainer.innerHTML = "";
    featuredPresets.forEach((sc) => {
      const isActive = activeSlug === sc.slug;
      const btn = document.createElement("button");
      btn.type = "button";
      btn.className = "app-chip" + (isActive ? " active" : "");
      btn.innerHTML = `<span>${sc.shortLabel}</span><span class="chip-ram">${sc.minutes}m</span>`;
      btn.addEventListener("click", () => {
        applyScenario(sc.slug);
        renderChips();
        renderResults();
      });
      chipContainer.appendChild(btn);
    });
  }

  function planCost(prov, plan, charsK, billing) {
    if (prov.isPayg && plan.ratePer1kChars) {
      return Math.max(0.5, charsK * plan.ratePer1kChars);
    }
    return billing === "annual" ? plan.priceAnnual : plan.priceMonthly;
  }

  function renderVerdictCard(labelText, match, mins, featured) {
    if (!match) return "";
    const btnClass = featured ? "btn-primary" : "btn-secondary";
    const perMin = mins > 0 ? match.cost / mins : 0;
    return `
      <div class="verdict-card${featured ? " featured" : ""}">
        <div>
          <span class="verdict-label">${labelText}</span>
          <div class="verdict-top">
            <div class="prov-cell">
              <span class="prov-badge" style="background:${match.provider.accent}">${match.provider.badge}</span>
              <div>
                <strong>${match.provider.name}</strong>
                <div class="prov-sub">${match.plan.name}</div>
              </div>
            </div>
            <div class="verdict-price">$${match.cost.toFixed(2)}<span>/mo</span></div>
          </div>
          <div class="verdict-specs">
            ~$${perMin.toFixed(2)}/min &middot; ${match.provider.category} &middot; ${match.plan.note || match.provider.billingModel}
          </div>
          <div class="verdict-perk">${match.provider.perk}</div>
        </div>
        <a class="${btnClass}" href="${match.aff.url}" target="_blank" rel="nofollow sponsored noopener noreferrer">${match.aff.ctaLabel}</a>
      </div>
    `;
  }

  function renderResults() {
    const mins = Number(minsInput.value);
    const charsK = Number(charsInput.value);
    const clips = Number(clipsInput.value);
    const catFilter = catSelect.value;
    const billing = billingSelect.value;

    minsVal.textContent = `${mins} min`;
    charsVal.textContent = `${charsK}k chars`;
    clipsVal.textContent = `${clips} clips`;

    const matches = [];
    catalog.providers.forEach((prov) => {
      if (catFilter !== "All" && prov.category !== catFilter) return;
      const aff = catalog.affiliates[prov.id] || { url: "#", ctaLabel: "View Plan →" };

      const qualifying = prov.plans
        .filter((p) => {
          if (prov.isPayg) return true;
          if (prov.category === "Voice / TTS") {
            return p.charsK >= charsK && p.minutes >= mins;
          }
          if (prov.category === "Short-Form Clips") {
            return p.clips >= clips || p.minutes >= mins;
          }
          return p.minutes >= mins;
        })
        .map((p) => ({ plan: p, cost: planCost(prov, p, charsK, billing) }))
        .sort((a, b) => a.cost - b.cost);

      if (qualifying.length > 0) {
        const best = qualifying[0];
        matches.push({ provider: prov, plan: best.plan, cost: best.cost, aff });
      }
    });

    matches.sort((a, b) => a.cost - b.cost);

    const activeSc = catalog.scenarios.find((s) => s.slug === activeSlug);
    const humanMonthly = activeSc ? activeSc.humanRefMonthly : Math.round(mins * 12);
    const lowestMonthly = matches.length ? matches[0].cost : 0;

    if (humanMonthly > lowestMonthly && matches.length > 0) {
      const annualSavings = Math.round((humanMonthly - lowestMonthly) * 12);
      savingsEl.innerHTML = `
        <div>
          <div class="summary-main"><strong>${activeSc ? activeSc.name : "Custom AI Voice & Video Workload"}</strong> &rarr; <span class="mono">${mins} min / ${charsK}k chars / ${clips} clips</span></div>
          <div class="summary-sub">Human studio/editor benchmark (~$${humanMonthly.toLocaleString()}/mo) vs AI stack from $${lowestMonthly.toFixed(2)}/mo</div>
        </div>
        <div class="savings-pill">Save ~$${annualSavings.toLocaleString()}/yr</div>
      `;
    } else {
      savingsEl.innerHTML = `
        <div>
          <div class="summary-main"><strong>Custom AI Workload</strong> &rarr; <span class="mono">${mins} min / ${charsK}k chars / ${clips} clips</span></div>
          <div class="summary-sub">${matches.length} qualifying providers ranked by cost</div>
        </div>
      `;
    }

    if (matches.length > 0) {
      const cheapest = matches[0];
      const studio =
        matches.find((m) => m.provider.id === "elevenlabs") ||
        matches.find((m) => m.provider.category === "AI Avatar Video") ||
        matches[1];
      const apiPick =
        matches.find((m) => m.provider.isPayg) ||
        matches.find((m) => m.provider.id === "opusclip");

      const seen = new Set();
      const picks = [];
      const addPick = (lbl, m, feat) => {
        if (!m || seen.has(m.provider.id)) return;
        seen.add(m.provider.id);
        picks.push(renderVerdictCard(lbl, m, mins, feat));
      };
      addPick("Lowest Per-Minute Cost", cheapest, true);
      addPick("Best All-in-One Studio", studio, false);
      addPick("Best API / High-Volume Value", apiPick, false);
      verdictEl.innerHTML = picks.join("");
    } else {
      verdictEl.innerHTML = "";
    }

    if (matches.length === 0) {
      tbody.innerHTML = `<tr><td colspan="7" style="text-align:center;color:var(--muted);padding:24px;">No single self-serve tier covers that exact volume. Lower sliders or switch Category to All.</td></tr>`;
      return;
    }

    tbody.innerHTML = matches
      .map((m, idx) => {
        const perMin = mins > 0 ? m.cost / mins : 0;
        const badge =
          idx === 0
            ? `<span class="tag tag-best">Lowest Cost</span>`
            : m.provider.isPayg
            ? `<span class="tag tag-accent">Pay-As-You-Go</span>`
            : m.provider.category === "AI Avatar Video"
            ? `<span class="tag">Video Studio</span>`
            : "";
        const capText = m.provider.isPayg
          ? "Unlimited (metered)"
          : `${m.plan.minutes.toLocaleString()}m / ${m.plan.charsK.toLocaleString()}k ch`;
        return `
          <tr>
            <td>
              <div class="prov-cell">
                <span class="prov-badge" style="background:${m.provider.accent}">${m.provider.badge}</span>
                <div>
                  <strong>${m.provider.name}</strong>${badge}
                  <div class="prov-sub">${m.provider.perk}</div>
                </div>
              </div>
            </td>
            <td class="mono">${m.plan.name}</td>
            <td class="mono">${m.provider.category}</td>
            <td class="num mono">${capText}</td>
            <td class="num mono">$${perMin.toFixed(2)}/min</td>
            <td class="price">$${m.cost.toFixed(2)}<span class="price-unit">/mo</span></td>
            <td><a class="btn-row" href="${m.aff.url}" target="_blank" rel="nofollow sponsored noopener noreferrer">${m.aff.ctaLabel}</a></td>
          </tr>
        `;
      })
      .join("");
  }

  billingButtons.forEach((btn) => {
    btn.addEventListener("click", () => {
      const val = btn.getAttribute("data-billing-val");
      billingSelect.value = val;
      billingButtons.forEach((b) => b.classList.toggle("active", b === btn));
      renderResults();
    });
  });

  if (resetBtn) {
    resetBtn.addEventListener("click", () => {
      billingSelect.value = "monthly";
      billingButtons.forEach((b) => b.classList.toggle("active", b.getAttribute("data-billing-val") === "monthly"));
      applyScenario("faceless-youtube-stack");
      renderChips();
      renderResults();
    });
  }

  [minsInput, charsInput, clipsInput, catSelect, billingSelect].forEach((el) => {
    el.addEventListener("input", () => {
      activeSlug = "";
      renderChips();
      renderResults();
    });
    el.addEventListener("change", () => {
      renderResults();
    });
  });

  applyScenario(activeSlug);
  renderChips();
  renderResults();
})();
