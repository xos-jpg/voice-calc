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
  let latestMatches = [];

  const chipContainer = document.getElementById("scenario-chips");
  const minsInput = document.getElementById("min-minutes");
  const minsNumInput = document.getElementById("min-minutes-num");
  const charsInput = document.getElementById("min-chars");
  const clipsInput = document.getElementById("min-clips");
  const catSelect = document.getElementById("provider-category");
  const billingSelect = document.getElementById("billing-cycle");
  const billingButtons = document.querySelectorAll("[data-billing-val]");
  const resetBtn = document.getElementById("reset-calc");
  const copyLinkBtn = document.getElementById("copy-calc-link");
  const copyMdBtn = document.getElementById("copy-md");

  const minsVal = document.getElementById("minutes-val");
  const charsVal = document.getElementById("chars-val");
  const clipsVal = document.getElementById("clips-val");
  const savingsEl = document.getElementById("savings-banner");
  const verdictEl = document.getElementById("verdict-cards");
  const curveCard = document.getElementById("curve-card");
  const curveLegend = document.getElementById("curve-legend");
  const curveSvgWrap = document.getElementById("curve-svg-wrap");
  const tbody = document.getElementById("results-body");

  const featuredPresets = catalog.scenarios.slice(0, 8);
  const goHref = (m) => (window.location.protocol === "file:" ? m.aff.url : `/go/${m.provider.id}`);

  function syncUrlState() {
    if (!window.history || !window.history.replaceState) return;
    const params = new URLSearchParams();
    params.set("mins", minsInput.value);
    params.set("chars", charsInput.value);
    params.set("clips", clipsInput.value);
    if (catSelect.value !== "All") params.set("cat", catSelect.value);
    if (billingSelect.value !== "monthly") params.set("billing", billingSelect.value);
    const nextUrl = `${window.location.pathname}?${params.toString()}${window.location.hash || ""}`;
    window.history.replaceState(null, "", nextUrl);
  }

  function applyUrlParams() {
    const params = new URLSearchParams(window.location.search);
    if (!params.toString()) return false;
    let applied = false;
    const clamp = (val, min, max) => Math.max(min, Math.min(max, val));
    if (params.has("mins")) {
      const n = Number(params.get("mins"));
      if (!Number.isNaN(n)) {
        minsInput.value = String(clamp(Math.round(n / 10) * 10, 10, 1000));
        applied = true;
      }
    }
    if (params.has("chars")) {
      const n = Number(params.get("chars"));
      if (!Number.isNaN(n)) {
        charsInput.value = String(clamp(Math.round(n / 10) * 10, 10, 1000));
        applied = true;
      }
    }
    if (params.has("clips")) {
      const n = Number(params.get("clips"));
      if (!Number.isNaN(n)) {
        clipsInput.value = String(clamp(Math.round(n / 5) * 5, 5, 200));
        applied = true;
      }
    }
    if (params.has("cat")) {
      const c = params.get("cat");
      if ([...catSelect.options].some((o) => o.value === c)) {
        catSelect.value = c;
        applied = true;
      }
    }
    if (params.has("billing")) {
      const b = params.get("billing");
      if (b === "monthly" || b === "annual") {
        billingSelect.value = b;
        billingButtons.forEach((btn) => btn.classList.toggle("active", btn.getAttribute("data-billing-val") === b));
        applied = true;
      }
    }
    if (applied) activeSlug = "";
    return applied;
  }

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
        syncUrlState();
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

  function renderCurveChart(matches, mins, billing) {
    if (!curveCard || !curveSvgWrap || !curveLegend) return;
    if (matches.length < 2) {
      curveCard.hidden = true;
      return;
    }
    curveCard.hidden = false;

    const milestones = [30, 60, 120, 300, 600];
    const xLabels = ["30m", "60m", "120m", "300m", "600m"];

    const selected = [];
    const seen = new Set();
    const pick = (m) => {
      if (!m || seen.has(m.provider.id) || selected.length >= 5) return;
      seen.add(m.provider.id);
      selected.push(m.provider);
    };
    pick(matches[0]);
    pick(matches.find((m) => m.provider.id === "elevenlabs"));
    pick(matches.find((m) => m.provider.id === "openai-tts"));
    pick(matches.find((m) => m.provider.id === "opusclip"));
    pick(matches.find((m) => m.provider.id === "submagic"));
    pick(matches.find((m) => m.provider.id === "heygen"));
    matches.forEach((m) => pick(m));

    const series = selected.map((prov) => {
      const pts = milestones.map((ms) => {
        const estChars = ms;
        const estClips = Math.round(ms / 2);
        const qualifying = prov.plans
          .filter((p) => {
            if (prov.isPayg) return true;
            if (prov.category === "Voice / TTS") return p.charsK >= estChars && p.minutes >= ms;
            if (prov.category === "Short-Form Clips") return p.clips >= estClips;
            return p.minutes >= ms;
          })
          .map((p) => planCost(prov, p, estChars, billing))
          .sort((a, b) => a - b);
        return qualifying.length ? qualifying[0] : null;
      });
      return { prov, pts };
    });

    let maxVal = 50;
    series.forEach((s) => s.pts.forEach((v) => { if (v !== null && v > maxVal) maxVal = v; }));
    const yMax = Math.ceil(maxVal / 50) * 50;

    const W = 640;
    const H = 200;
    const padL = 52;
    const padR = 20;
    const padT = 16;
    const padB = 30;
    const plotW = W - padL - padR;
    const plotH = H - padT - padB;

    const xFor = (idx) => padL + (idx / (milestones.length - 1)) * plotW;
    const yFor = (val) => padT + plotH - (val / yMax) * plotH;

    let gridSvg = "";
    const yTicks = 4;
    for (let i = 0; i <= yTicks; i++) {
      const val = Math.round((yMax / yTicks) * i);
      const y = yFor(val);
      gridSvg += `<line x1="${padL}" y1="${y.toFixed(1)}" x2="${W - padR}" y2="${y.toFixed(1)}" stroke="#e7e5e4" stroke-width="1" />`;
      gridSvg += `<text x="${padL - 8}" y="${(y + 4).toFixed(1)}" text-anchor="end" font-size="11" fill="#71717a" font-family="ui-monospace,monospace">$${val}</text>`;
    }

    let xAxisSvg = "";
    milestones.forEach((ms, i) => {
      const x = xFor(i);
      xAxisSvg += `<text x="${x.toFixed(1)}" y="${H - 8}" text-anchor="middle" font-size="11" fill="#52525b" font-family="ui-monospace,monospace">${xLabels[i]}</text>`;
    });

    let markerSvg = "";
    if (mins >= 30 && mins <= 600) {
      let idxPos = 0;
      for (let i = 0; i < milestones.length - 1; i++) {
        if (mins >= milestones[i] && mins <= milestones[i + 1]) {
          idxPos = i + (mins - milestones[i]) / (milestones[i + 1] - milestones[i]);
          break;
        }
      }
      const mx = padL + (idxPos / (milestones.length - 1)) * plotW;
      markerSvg = `<line x1="${mx.toFixed(1)}" y1="${padT}" x2="${mx.toFixed(1)}" y2="${padT + plotH}" stroke="#1d4ed8" stroke-width="1.2" stroke-dasharray="4 3" opacity="0.65" />`;
    }

    let linesSvg = "";
    series.forEach(({ prov, pts }) => {
      const coords = [];
      pts.forEach((v, i) => {
        if (v !== null) coords.push(`${xFor(i).toFixed(1)},${yFor(v).toFixed(1)}`);
      });
      if (coords.length >= 2) {
        linesSvg += `<polyline fill="none" stroke="${prov.accent}" stroke-width="2.2" stroke-linejoin="round" stroke-linecap="round" points="${coords.join(" ")}" />`;
      }
      pts.forEach((v, i) => {
        if (v !== null) {
          linesSvg += `<circle cx="${xFor(i).toFixed(1)}" cy="${yFor(v).toFixed(1)}" r="3.2" fill="${prov.accent}" stroke="#ffffff" stroke-width="1.2"><title>${prov.name} at ${xLabels[i]}: $${v.toFixed(2)}/mo</title></circle>`;
        }
      });
    });

    curveSvgWrap.innerHTML = `<svg viewBox="0 0 ${W} ${H}" width="100%" role="img" aria-label="Monthly AI voice and video cost scaling from 30 to 600 minutes">${gridSvg}${markerSvg}${linesSvg}${xAxisSvg}</svg>`;
    curveLegend.innerHTML = series
      .map(({ prov }) => `<span class="legend-item"><span class="legend-dot" style="background:${prov.accent}"></span>${prov.name}</span>`)
      .join("");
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
        <a class="${btnClass}" href="${goHref(match)}" target="_blank" rel="nofollow sponsored noopener noreferrer">${match.aff.ctaLabel}</a>
      </div>
    `;
  }

  function renderResults() {
    const mins = Number(minsInput.value);
    const charsK = Number(charsInput.value);
    const clips = Number(clipsInput.value);
    const catFilter = catSelect.value;
    const billing = billingSelect.value;

    if (minsNumInput && document.activeElement !== minsNumInput) minsNumInput.value = String(mins);
    minsVal.textContent = `${mins} min`;
    charsVal.textContent = `${charsK}k chars`;
    clipsVal.textContent = `${clips} clips`;
    minsInput.setAttribute("aria-valuetext", `${mins} minutes per month`);
    charsInput.setAttribute("aria-valuetext", `${charsK}k characters per month`);
    clipsInput.setAttribute("aria-valuetext", `${clips} clips per month`);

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
            return p.clips >= clips;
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
    latestMatches = matches;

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

    renderCurveChart(matches, mins, billing);

    if (matches.length === 0) {
      tbody.innerHTML = `<tr><td colspan="5" style="text-align:center;color:var(--muted);padding:24px;">No single self-serve tier covers that exact volume. Lower sliders or switch Category to All.</td></tr>`;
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
        return `
          <tr>
            <td class="col-prov">
              <div class="prov-cell">
                <span class="prov-badge" style="background:${m.provider.accent}">${m.provider.badge}</span>
                <div>
                  <strong>${m.provider.name}</strong>${badge}
                  <div class="prov-sub">${m.provider.perk}</div>
                  ${m.provider.billingTrap ? `<div class="prov-trap">${m.provider.billingTrap}</div>` : ""}
                </div>
              </div>
            </td>
            <td class="mono td-plan">${m.plan.name}</td>
            <td class="num mono">$${perMin.toFixed(2)}/min</td>
            <td class="price">$${m.cost.toFixed(2)}<span class="price-unit">/mo</span></td>
            <td><a class="btn-row" href="${goHref(m)}" target="_blank" rel="nofollow sponsored noopener noreferrer">${m.aff.ctaLabel}</a></td>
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
      syncUrlState();
    });
  });

  if (copyLinkBtn) {
    copyLinkBtn.addEventListener("click", () => {
      syncUrlState();
      if (navigator.clipboard && navigator.clipboard.writeText) {
        navigator.clipboard.writeText(window.location.href).then(() => {
          copyLinkBtn.textContent = "Copied";
          copyLinkBtn.classList.add("copy-feedback");
          setTimeout(() => {
            copyLinkBtn.textContent = "Copy Link";
            copyLinkBtn.classList.remove("copy-feedback");
          }, 1800);
        }).catch(() => {});
      }
    });
  }

  if (copyMdBtn) {
    copyMdBtn.addEventListener("click", () => {
      syncUrlState();
      const rows = latestMatches.slice(0, 5).map(
        (m) => `| ${m.provider.name} | ${m.plan.name} | ${m.provider.category} | $${m.cost.toFixed(2)}/mo |`
      );
      const md = [
        `### VoiceCalc Breakdown (${minsInput.value} min, ${charsInput.value}k chars, ${clipsInput.value} clips, ${billingSelect.value})`,
        `| Provider | Plan | Category | Est. Cost |`,
        `| :--- | :--- | :--- | ---: |`,
        ...rows,
        ``,
        `Compare live: ${window.location.href}`,
      ].join("\n");
      if (navigator.clipboard && navigator.clipboard.writeText) {
        navigator.clipboard.writeText(md).then(() => {
          copyMdBtn.textContent = "Copied MD";
          copyMdBtn.classList.add("copy-feedback");
          setTimeout(() => {
            copyMdBtn.textContent = "Copy MD";
            copyMdBtn.classList.remove("copy-feedback");
          }, 1800);
        }).catch(() => {});
      }
    });
  }

  if (resetBtn) {
    resetBtn.addEventListener("click", () => {
      billingSelect.value = "monthly";
      billingButtons.forEach((b) => b.classList.toggle("active", b.getAttribute("data-billing-val") === "monthly"));
      applyScenario("faceless-youtube-stack");
      renderChips();
      renderResults();
      syncUrlState();
    });
  }

  if (minsNumInput) {
    minsNumInput.addEventListener("input", () => {
      const n = Math.max(10, Math.min(1000, Number(minsNumInput.value) || 100));
      minsInput.value = String(n);
      activeSlug = "";
      renderChips();
      renderResults();
      syncUrlState();
    });
  }

  [minsInput, charsInput, clipsInput, catSelect, billingSelect].forEach((el) => {
    el.addEventListener("input", () => {
      activeSlug = "";
      renderChips();
      renderResults();
      syncUrlState();
    });
    el.addEventListener("change", () => {
      renderResults();
      syncUrlState();
    });
  });

  if (!applyUrlParams()) {
    applyScenario(activeSlug);
  }
  renderChips();
  renderResults();
})();
