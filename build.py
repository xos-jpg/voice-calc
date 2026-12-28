#!/usr/bin/env python3
"""
Zero-dependency Static Site Generator for VoiceCalc.
Builds clean static HTML, sitemap.xml, robots.txt, 404.html, and Cloudflare _headers/_redirects into dist/.

Cloudflare Pages settings:
  Build command: python3 build.py
  Build output directory: dist
  Optional env var: SITE_URL (default: https://voice-cost.pages.dev)
"""

from __future__ import annotations

import html
import itertools
import json
import os
import shutil
from pathlib import Path
from typing import Any
from urllib.parse import urlencode

ROOT = Path(__file__).resolve().parent
DATA_DIR = ROOT / "data"
ASSETS_DIR = ROOT / "assets"
DIST_DIR = ROOT / "dist"

SITE_NAME = "VoiceCalc"
SITE_URL = os.environ.get("SITE_URL", "https://voice-cost.pages.dev").rstrip("/")
GOOGLE_SITE_VERIFICATION = os.environ.get(
    "GOOGLE_SITE_VERIFICATION", "aP_2zYNYJBff1dwqJyeQqQfZZq56hZFyhSS7xeX3CPY"
).strip()

BRAND_SVG = (
    '<svg width="15" height="15" viewBox="0 0 16 16" fill="none" aria-hidden="true">'
    '<path d="M3.5 5v6M8 2.5v11M12.5 4.5v7" stroke="currentColor" stroke-width="1.8" stroke-linecap="round"/>'
    "</svg>"
)

MENU_SVG = (
    '<svg width="18" height="18" viewBox="0 0 20 20" fill="none" aria-hidden="true">'
    '<path d="M3 5.5h14M3 10h14M3 14.5h14" stroke="currentColor" stroke-width="1.7" stroke-linecap="round"/>'
    "</svg>"
)


def esc(value: Any) -> str:
    return html.escape(str(value), quote=True)


def json_ld(payload: dict[str, Any]) -> str:
    raw = json.dumps(payload, separators=(",", ":")).replace("</", "<\\/")
    return f'<script type="application/ld+json">{raw}</script>'


def breadcrumb_schema(items: list[tuple[str, str]]) -> str:
    return json_ld(
        {
            "@context": "https://schema.org",
            "@type": "BreadcrumbList",
            "itemListElement": [
                {
                    "@type": "ListItem",
                    "position": idx,
                    "name": name,
                    "item": f"{SITE_URL}{path}",
                }
                for idx, (name, path) in enumerate(items, start=1)
            ],
        }
    )


def faq_schema_block(faqs: list[tuple[str, str]]) -> str:
    return json_ld(
        {
            "@context": "https://schema.org",
            "@type": "FAQPage",
            "mainEntity": [
                {
                    "@type": "Question",
                    "name": q,
                    "acceptedAnswer": {"@type": "Answer", "text": ans},
                }
                for q, ans in faqs
            ],
        }
    )


def render_faq_section(faqs: list[tuple[str, str]]) -> str:
    items = "\n".join(
        f"""<div class="faq-item">
          <h3>{esc(q)}</h3>
          <p>{esc(ans)}</p>
        </div>"""
        for q, ans in faqs
    )
    return f"""
      <section class="faq-section">
        <h2 class="section-title" style="margin-bottom:12px;">Frequently Asked Questions</h2>
        <div class="faq-list">{items}</div>
      </section>
    """


def render_related_section(title: str, links: list[tuple[str, str, str]]) -> str:
    cards = "\n".join(
        f'<a class="related-card" href="{esc(href)}"><strong>{esc(label)}</strong><span>{esc(meta)}</span></a>'
        for label, meta, href in links
    )
    return f"""
      <section class="related-section">
        <h2 class="section-title">{esc(title)}</h2>
        <div class="related-grid">{cards}</div>
      </section>
    """


def load_data() -> tuple[dict[str, Any], dict[str, Any], dict[str, Any], dict[str, Any]]:
    providers = json.loads((DATA_DIR / "providers.json").read_text(encoding="utf-8"))
    scenarios = json.loads((DATA_DIR / "scenarios.json").read_text(encoding="utf-8"))
    affiliates = json.loads((DATA_DIR / "affiliates.json").read_text(encoding="utf-8"))
    changelog = json.loads((DATA_DIR / "changelog.json").read_text(encoding="utf-8"))
    return providers, scenarios, affiliates, changelog


def render_layout(
    title: str,
    description: str,
    canonical_path: str,
    body_html: str,
    last_verified: str,
    extra_head: str = "",
) -> str:
    canonical = f"{SITE_URL}{canonical_path}"
    og_image = f"{SITE_URL}/assets/og-card.png"
    gsc_meta = (
        f'<meta name="google-site-verification" content="{esc(GOOGLE_SITE_VERIFICATION)}" />'
        if GOOGLE_SITE_VERIFICATION
        else ""
    )

    def nav_attr(href: str) -> str:
        if href == "/#calculator" and canonical_path == "/":
            return ' aria-current="page"'
        if href == canonical_path:
            return ' aria-current="page"'
        return ""

    return f"""<!DOCTYPE html>
<html lang="en">
<head>
  <meta charset="UTF-8" />
  <meta name="viewport" content="width=device-width, initial-scale=1.0" />
  <title>{esc(title)}</title>
  <meta name="description" content="{esc(description)}" />
  <link rel="canonical" href="{esc(canonical)}" />
  <link rel="icon" type="image/svg+xml" href="/assets/favicon.svg" />
  <meta property="og:site_name" content="{esc(SITE_NAME)}" />
  <meta property="og:title" content="{esc(title)}" />
  <meta property="og:description" content="{esc(description)}" />
  <meta property="og:type" content="website" />
  <meta property="og:url" content="{esc(canonical)}" />
  <meta property="og:image" content="{esc(og_image)}" />
  <meta property="og:image:width" content="1200" />
  <meta property="og:image:height" content="630" />
  <meta name="twitter:card" content="summary_large_image" />
  <meta name="twitter:title" content="{esc(title)}" />
  <meta name="twitter:description" content="{esc(description)}" />
  <meta name="twitter:image" content="{esc(og_image)}" />
  {gsc_meta}
  <link rel="stylesheet" href="/assets/styles.css" />
  {extra_head}
</head>
<body>
  <header class="site-header">
    <div class="container nav-row">
      <a class="brand" href="/">
        <span class="brand-mark">{BRAND_SVG}</span>
        <span>{SITE_NAME}</span>
      </a>
      <button type="button" class="nav-toggle" id="nav-toggle" aria-expanded="false" aria-controls="primary-nav" aria-label="Toggle navigation">
        {MENU_SVG}
      </button>
      <nav class="nav-links" id="primary-nav" aria-label="Primary">
        <a href="/#calculator"{nav_attr('/#calculator')}>Calculator</a>
        <a href="/#scenarios">Usage Guides</a>
        <a href="/#comparisons">Comparisons</a>
        <a href="/about/"{nav_attr('/about/')}>About</a>
        <a href="/updates/"{nav_attr('/updates/')}>Updates</a>
        <a href="/disclosure/"{nav_attr('/disclosure/')}>Disclosure</a>
      </nav>
    </div>
  </header>
  <main class="container">
    {body_html}
  </main>
  <footer class="site-footer">
    <div class="container">
      <div class="footer-row">
        <div>
          <strong>{SITE_NAME}</strong> &middot; Independent AI Voice, Dubbing &amp; Video Cost Index &middot; Verified <span class="mono">{esc(last_verified)}</span><br />
          Prices and credit conversions are informational; always confirm final billing terms on the provider's official checkout page.
        </div>
        <div class="footer-links">
          <a href="/about/">About &amp; Methodology</a>
          <a href="/contact/">Contact</a>
          <a href="/updates/">Changelog</a>
          <a href="/disclosure/">Affiliate Disclosure</a>
          <a href="/privacy/">Privacy (No Cookies)</a>
          <a href="/sitemap.xml">Sitemap</a>
        </div>
      </div>
      <div class="network-strip" aria-label="Sister Cost Calculators">
        <span class="network-label">Sister Calculators:</span>
        <a href="https://selfhost-cost.pages.dev/" target="_blank" rel="noopener">SelfHostCost (VPS &amp; Cloud)</a>
        <a href="https://creator-stack-cost.pages.dev/" target="_blank" rel="noopener">CreatorStackCost (Email &amp; Courses)</a>
        <span class="network-current">VoiceCalc (AI Voice &amp; Video)</span>
      </div>
    </div>
  </footer>
  <script src="/assets/calculator.js" defer></script>
</body>
</html>
"""


def calc_plan_cost(prov: dict[str, Any], plan: dict[str, Any], chars_k: int) -> float:
    if prov.get("isPayg") and plan.get("ratePer1kChars"):
        return max(0.5, round(chars_k * float(plan["ratePer1kChars"]), 2))
    return float(plan["priceMonthly"])


def cheapest_plan_for(
    prov: dict[str, Any], minutes: int, chars_k: int, clips: int, category: str
) -> tuple[dict[str, Any], float] | None:
    if category != "All" and prov["category"] != category:
        return None
    qualifying: list[tuple[float, dict[str, Any]]] = []
    for p in prov["plans"]:
        ok = False
        if prov.get("isPayg"):
            ok = True
        elif prov["category"] == "Voice / TTS":
            ok = p["charsK"] >= chars_k and p["minutes"] >= minutes
        elif prov["category"] == "Short-Form Clips":
            ok = p["clips"] >= clips
        else:
            ok = p["minutes"] >= minutes
        if ok:
            qualifying.append((calc_plan_cost(prov, p, chars_k), p))
    if not qualifying:
        return None
    qualifying.sort(key=lambda x: x[0])
    cost, best_plan = qualifying[0]
    return best_plan, cost


def build_index(
    providers_data: dict[str, Any],
    scenarios_data: dict[str, Any],
    affiliates: dict[str, Any],
    changelog: dict[str, Any],
) -> str:
    providers = providers_data["providers"]
    scenarios = scenarios_data["scenarios"]
    last_verified = providers_data["lastVerified"]

    catalog_json = json.dumps(
        {"providers": providers, "scenarios": scenarios, "affiliates": affiliates},
        separators=(",", ":"),
    ).replace("</", "<\\/")

    scenario_items = "\n".join(
        f"""<a class="dir-item" href="/calc/{esc(s['slug'])}/" data-search="{esc((s['name'] + ' ' + s['summary'] + ' ' + s['category']).lower())}">
          <div>
            <div class="dir-item-title">{esc(s['name'])}</div>
            <div class="dir-item-desc">{esc(s['summary'])}</div>
          </div>
          <div class="dir-item-meta">{esc(s['minutes'])}m &middot; {esc(s['charsK'])}k ch</div>
        </a>"""
        for s in scenarios
    )

    pairs = list(itertools.combinations(providers, 2))
    compare_items = "\n".join(
        f"""<a class="dir-item" href="/compare/{esc(a['id'])}-vs-{esc(b['id'])}/" data-search="{esc((a['name'] + ' vs ' + b['name'] + ' ' + a['bestFor'] + ' ' + b['bestFor']).lower())}">
          <div>
            <div class="dir-item-title">{esc(a['name'])} vs {esc(b['name'])}</div>
            <div class="dir-item-desc">{esc(a['bestFor'])} vs {esc(b['bestFor'])}</div>
          </div>
          <div class="dir-item-meta">${min(p['priceMonthly'] for p in a['plans']):.2f} vs ${min(p['priceMonthly'] for p in b['plans']):.2f}/mo</div>
        </a>"""
        for a, b in pairs
    )

    recent_updates = "\n".join(
        f"""<li>
          <span class="updates-date">{esc(e['date'])}</span>
          <span><strong>{esc(e['title'])}</strong> &mdash; {esc(e['details'])}</span>
        </li>"""
        for e in changelog.get("entries", [])[:3]
    )

    # SSR default workload (faceless-youtube-stack)
    default_sc = next((s for s in scenarios if s["slug"] == "faceless-youtube-stack"), scenarios[0])
    ssr_matches = []
    for prov in providers:
        res = cheapest_plan_for(prov, default_sc["minutes"], default_sc["charsK"], default_sc["clips"], default_sc["category"])
        if res:
            pl, cost = res
            ssr_matches.append((cost, prov, pl, affiliates.get(prov["id"], {"url": "#", "ctaLabel": "View Plan →"})))
    ssr_matches.sort(key=lambda x: x[0])
    ssr_low = ssr_matches[0] if ssr_matches else None
    human_ref = float(default_sc.get("humanRefMonthly") or 1200)
    ssr_save_yr = round((human_ref - ssr_low[0]) * 12) if (ssr_low and human_ref > ssr_low[0]) else 0
    ssr_banner = (
        f'<div><div class="summary-main"><strong>{esc(default_sc["name"])}</strong> &rarr; <span class="mono">{default_sc["minutes"]} min / {default_sc["charsK"]}k chars / {default_sc["clips"]} clips</span></div>'
        f'<div class="summary-sub">Human studio/editor (~${human_ref:,.0f}/mo) vs AI stack from ${ssr_low[0]:.2f}/mo</div></div>'
        f'<div class="savings-pill">Save ~${ssr_save_yr:,}/yr</div>'
        if ssr_low
        else "Calculating savings..."
    )
    ssr_mobile_jump = (
        f'<a class="mobile-jump" href="#results-anchor"><span>Cheapest: <strong>{esc(ssr_low[1]["name"])}</strong> ${ssr_low[0]:.2f}/mo</span><span class="mj-cta">Jump to Verdict &darr;</span></a>'
        if ssr_low
        else ""
    )
    ssr_rows_html = "\n".join(
        f"""<tr>
          <td class="col-prov">
            <div class="prov-cell">
              <span class="prov-badge" style="background:{esc(prov['accent'])}">{esc(prov['badge'])}</span>
              <div>
                <strong>{esc(prov['name'])}</strong>{'<span class="tag tag-best">Lowest Cost</span>' if i == 0 else ('<span class="tag tag-accent">PAYG API</span>' if prov.get('isPayg') else '')}
                <div class="prov-sub">{esc(prov['perk'])}</div>
                {f'<div class="prov-trap">{esc(prov["billingTrap"])}</div>' if prov.get('billingTrap') else ''}
              </div>
            </div>
          </td>
          <td class="mono td-plan">{esc(pl['name'])}</td>
          <td class="num mono">${(cost / max(1, default_sc['minutes'])):.2f}/min</td>
          <td class="price">${cost:.2f}<span class="price-unit">/mo</span></td>
          <td><a class="btn-row" href="/go/{esc(prov['id'])}" target="_blank" rel="nofollow sponsored noopener noreferrer">{esc(aff['ctaLabel'])}</a></td>
        </tr>"""
        for i, (cost, prov, pl, aff) in enumerate(ssr_matches)
    )

    home_faqs = [
        (
            "What happens to OpenAI tts-1 and tts-1-hd on January 6, 2027?",
            "OpenAI shuts down legacy tts-1, tts-1-hd, and gpt-4o-mini-tts on the /v1/audio/speech REST endpoint on Jan 6, 2027, pushing migration to Realtime API WebSockets (~$20/1M audio tokens). ElevenLabs Flash v2.5 and PlayHT remain drop-in REST alternatives.",
        ),
        (
            "Is ElevenLabs or OpenAI TTS cheaper per million characters?",
            "OpenAI's legacy tts-1 billed $15/1M chars vs ~$40-$180/1M chars across ElevenLabs tiers. However, ElevenLabs includes Instant & Pro Voice Cloning, Dubbing Studio, and ~75ms Flash latency with commercial rights starting at $6/mo.",
        ),
        (
            "How many characters equal 1 minute of AI voiceover?",
            "Natural English speech runs ~150 words/min, which equals roughly 900-1,000 characters (including spaces). A 100k-character plan covers ~100 minutes of spoken narration.",
        ),
        (
            "Which AI video clipping tool is cheapest for Shorts and Reels?",
            "OpusClip Pro runs $14.50/mo billed annually for 150 clips (300 source minutes), while Descript Hobbyist ($16/mo annual) bundles full text-based podcast editing, Studio Sound, and 10 media hours/mo.",
        ),
    ]

    schema = json_ld(
        {
            "@context": "https://schema.org",
            "@type": "WebApplication",
            "name": f"{SITE_NAME} AI Voice, Dubbing & Video Cost Calculator",
            "url": f"{SITE_URL}/",
            "applicationCategory": "MultimediaApplication",
            "operatingSystem": "Web",
            "offers": {"@type": "Offer", "price": "0", "priceCurrency": "USD"},
        }
    ) + faq_schema_block(home_faqs)

    body = f"""
    <section class="hero hero-compact">
      <div class="kicker">Verified {esc(last_verified)} &middot; {len(providers)} Providers &middot; {len(scenarios)} Usage Guides &middot; {len(pairs)} Comparisons</div>
      <h1>AI Voice, Dubbing &amp; Video Cost Calculator</h1>
      <p>Dial in monthly dubbing minutes, TTS characters, and short-form clips to compare <strong>ElevenLabs, HeyGen, Synthesia, OpusClip, Descript, PlayHT, Submagic, and OpenAI TTS API</strong>.</p>
      {ssr_mobile_jump}
    </section>

    <section class="section" id="calculator">
      <div class="urgent-alert">
        <span><strong>Deprecation Alert:</strong> OpenAI shuts down <code>tts-1</code>, <code>tts-1-hd</code> &amp; <code>gpt-4o-mini-tts</code> on <strong>Jan 6, 2027</strong>.</span>
        <a href="/calc/openai-tts-1-shutdown-alternatives/">Compare Drop-In REST Alternatives &rarr;</a>
      </div>
      <div class="calc-layout">
        <aside class="calc-panel" aria-label="Workload configuration">
          <div class="panel-head">
            <h2 class="panel-title">1. Your Monthly Output</h2>
            <div class="panel-actions">
              <button type="button" class="reset-btn" id="copy-md">Copy MD</button>
              <button type="button" class="reset-btn" id="copy-calc-link">Copy Link</button>
              <button type="button" class="reset-btn" id="reset-calc">Reset</button>
            </div>
          </div>
          <p class="panel-sub">Pick a creator preset or adjust sliders below.</p>
          <div class="chip-grid" id="scenario-chips"></div>

          <div class="controls-stack">
            <div class="control">
              <label for="min-minutes">Audio / Dubbing <span class="num-input-wrap"><input id="min-minutes-num" class="num-input" type="number" min="10" max="1000" step="10" value="100" aria-label="Exact audio minutes" /><span id="minutes-val" style="display:none">100 min</span><small style="color:var(--muted)">min</small></span></label>
              <input id="min-minutes" type="range" min="10" max="1000" step="10" value="100" />
            </div>
            <div class="control">
              <label for="min-chars">Voice Characters <span id="chars-val">100k chars</span></label>
              <input id="min-chars" type="range" min="10" max="1000" step="10" value="100" />
            </div>
            <div class="control">
              <label for="min-clips">Short Clips / Exports <span id="clips-val">30 clips</span></label>
              <input id="min-clips" type="range" min="5" max="200" step="5" value="30" />
            </div>
            <div class="control">
              <label for="provider-category">Tool Category</label>
              <select id="provider-category">
                <option value="All">All Tools (Voice + Video + Clips)</option>
                <option value="Voice / TTS">Voice / TTS &amp; API Only</option>
                <option value="AI Avatar Video">AI Avatar &amp; Lip-Sync Video</option>
                <option value="Short-Form Clips">Short-Form Clipping &amp; Captions</option>
              </select>
            </div>
            <div class="control">
              <label for="billing-cycle">Billing Cycle</label>
              <div class="segmented" role="group" aria-label="Billing Cycle">
                <button type="button" class="seg-btn active" data-billing-val="monthly">Monthly</button>
                <button type="button" class="seg-btn" data-billing-val="annual">Annual (Discounted)</button>
              </div>
              <select id="billing-cycle" hidden>
                <option value="monthly">Monthly Billing</option>
                <option value="annual">Annual Billing (Discounted)</option>
              </select>
            </div>
          </div>
        </aside>

        <div class="results-panel" id="results-anchor">
          <div class="summary-strip" id="savings-banner" aria-live="polite">{ssr_banner}</div>
          <div class="verdict-grid" id="verdict-cards"></div>

          <div class="curve-card" id="curve-card" aria-label="Output scaling cost curve">
            <div class="curve-head">
              <div>
                <h2 class="section-title">Output Scaling Cost Curve</h2>
                <span class="section-sub">Lowest qualifying monthly cost from 30 to 600 minutes/month</span>
              </div>
              <div class="curve-legend" id="curve-legend"></div>
            </div>
            <div class="curve-wrap" id="curve-svg-wrap"></div>
          </div>

          <div class="section-header">
            <h2 class="section-title">Qualifying Plan Matrix</h2>
            <span class="section-sub">Sorted strictly by lowest qualifying monthly cost</span>
          </div>
          <div class="table-wrap">
            <table>
              <thead>
                <tr>
                  <th>Provider</th>
                  <th>Plan</th>
                  <th class="num">Eff. $/Min</th>
                  <th class="price">Est. Price</th>
                  <th>Action</th>
                </tr>
              </thead>
              <tbody id="results-body">{ssr_rows_html}</tbody>
            </table>
          </div>
          <p class="disclosure-note">
            <strong>Affiliate Disclosure:</strong> Some outbound links earn a commission at zero extra cost to you. Rankings are sorted strictly by verified cost &amp; output capacity. <a href="/disclosure/">Read full disclosure</a>.
          </p>
        </div>
      </div>
    </section>

    <section class="dir-section" id="directory">
      <span id="scenarios"></span>
      <span id="comparisons"></span>
      <div class="dir-toolbar">
        <div class="dir-tabs" role="tablist" aria-label="Browse usage guides and comparisons">
          <button type="button" class="dir-tab active" role="tab" aria-selected="true" data-dir-tab="scenarios">Usage Guides ({len(scenarios)})</button>
          <button type="button" class="dir-tab" role="tab" aria-selected="false" data-dir-tab="comparisons">Tool Comparisons ({len(pairs)})</button>
        </div>
        <input type="search" class="dir-search" id="directory-filter" placeholder="Filter guides or tools..." aria-label="Filter guides and comparisons" />
      </div>

      <div id="dir-panel-scenarios" role="tabpanel">
        <div class="dir-grid">{scenario_items}</div>
      </div>
      <div id="dir-panel-comparisons" role="tabpanel" hidden>
        <div class="dir-grid">{compare_items}</div>
      </div>
      <div class="dir-empty" id="dir-empty" hidden>No matching guides or comparisons found.</div>
    </section>

    <section class="updates-strip">
      <div class="section-header">
        <h2 class="section-title">Latest Automated Pricing Checks</h2>
        <a href="/updates/" style="font-size:0.84rem;">View full changelog &rarr;</a>
      </div>
      <ul class="updates-list">{recent_updates}</ul>
    </section>

    {render_faq_section(home_faqs)}

    <script id="catalog-data" type="application/json">{catalog_json}</script>
    """
    return render_layout(
        title="AI Voice & Dubbing Cost Calculator: 2026 TTS Pricing",
        description="Compare per-minute & per-char pricing across ElevenLabs, HeyGen, Synthesia, OpusClip, Descript, PlayHT, Submagic & OpenAI TTS (Jan 6 shutdown guide).",
        canonical_path="/",
        body_html=body,
        last_verified=last_verified,
        extra_head=schema,
    )


def build_scenario_page(
    sc: dict[str, Any],
    all_scenarios: list[dict[str, Any]],
    providers: list[dict[str, Any]],
    affiliates: dict[str, Any],
    last_verified: str,
) -> str:
    rows = []
    for prov in providers:
        res = cheapest_plan_for(prov, sc["minutes"], sc["charsK"], sc["clips"], sc["category"])
        if not res:
            continue
        plan, cost = res
        aff = affiliates.get(prov["id"], {"url": "#", "ctaLabel": "View Plan →"})
        rows.append((cost, prov, plan, aff))
    rows.sort(key=lambda x: x[0])

    lowest = rows[0][0] if rows else 0.0
    winner_name = rows[0][1]["name"] if rows else "an AI platform"
    winner_plan = rows[0][2]["name"] if rows else "Starter"
    per_min_low = lowest / max(1, sc["minutes"])
    human_ref = float(sc.get("humanRefMonthly") or 0)
    annual_save = round((human_ref - lowest) * 12) if (human_ref > lowest and lowest > 0) else 0

    savings_html = ""
    if annual_save > 0:
        savings_html = f"""
        <div class="summary-strip">
          <div>
            <div class="summary-main"><strong>AI Stack Savings vs. Traditional Production</strong></div>
            <div class="summary-sub">{esc(sc['humanRefName'])} (~${human_ref:,.0f}/mo) vs AI tools starting at ${lowest:.2f}/mo.</div>
          </div>
          <div class="savings-pill">Save ~${annual_save:,}/yr</div>
        </div>
        """

    tr_html = "\n".join(
        f"""<tr>
          <td class="col-prov">
            <div class="prov-cell">
              <span class="prov-badge" style="background:{esc(prov['accent'])}">{esc(prov['badge'])}</span>
              <div>
                <strong>{esc(prov['name'])}</strong>{'<span class="tag tag-best">Lowest Cost</span>' if i == 0 else ('<span class="tag tag-accent">PAYG API</span>' if prov.get('isPayg') else '')}
                <div class="prov-sub">{esc(prov['perk'])}</div>
                {f'<div class="prov-trap">{esc(prov["billingTrap"])}</div>' if prov.get('billingTrap') else ''}
              </div>
            </div>
          </td>
          <td class="mono td-plan">{esc(plan['name'])}</td>
          <td class="num mono">${(cost / max(1, sc['minutes'])):.2f}/min</td>
          <td class="price">${cost:.2f}<span class="price-unit">/mo</span></td>
          <td><a class="btn-row" href="/go/{esc(prov['id'])}" target="_blank" rel="nofollow sponsored noopener noreferrer">{esc(aff['ctaLabel'])}</a></td>
        </tr>"""
        for i, (cost, prov, plan, aff) in enumerate(rows)
    )

    faqs = [
        (
            f"What is the cheapest AI tool for {sc['name']}?",
            f"For {sc['minutes']} min/mo ({sc['charsK']}k chars, {sc['clips']} clips), {winner_name} ({winner_plan}) starts at ${lowest:.2f}/mo (~${per_min_low:.2f}/min).",
        ),
        (
            f"How much does this AI workflow save vs traditional production?",
            f"Compared to {sc['humanRefName']} (~${human_ref:,.0f}/mo), an AI stack starting at ${lowest:.2f}/mo saves roughly ${annual_save:,}/year."
            if annual_save > 0
            else f"An AI stack for this workload starts at ${lowest:.2f}/mo with predictable monthly credit or API billing.",
        ),
        (
            f"How can I minimize wasted AI credits for {sc['name']}?",
            sc["workflowTip"],
        ),
    ]

    siblings = [s for s in all_scenarios if s["slug"] != sc["slug"]][:3]
    top_ids = [prov["id"] for _, prov, _, _ in rows[:3]]
    pair_links: list[tuple[str, str, str]] = []
    for p1, p2 in itertools.combinations(providers, 2):
        if p1["id"] in top_ids or p2["id"] in top_ids:
            pair_links.append((f"{p1['name']} vs {p2['name']}", "Head-to-head AI pricing", f"/compare/{p1['id']}-vs-{p2['id']}/"))
        if len(pair_links) >= 3:
            break
    related_links = [
        (s["name"], f"{s['minutes']}m · {s['charsK']}k chars", f"/calc/{s['slug']}/")
        for s in siblings
    ] + pair_links

    calc_qs = urlencode({
        "mins": min(1000, sc["minutes"]),
        "chars": min(1000, sc["charsK"]),
        "clips": min(200, sc["clips"]),
        "cat": sc["category"],
    })
    body = f"""
    <section class="hero">
      <nav class="breadcrumb" aria-label="Breadcrumb">
        <a href="/">Calculator</a>
        <span>/</span>
        <a href="/#scenarios">Usage Guides</a>
        <span>/</span>
        <span>{esc(sc['name'])}</span>
      </nav>
      <div class="kicker">Verified {esc(last_verified)} &middot; {esc(sc['category'])}</div>
      <h1>{esc(sc['name'])} — 2026 Cost Breakdown</h1>
      <p>{esc(sc['summary'])}</p>
      <div class="hero-actions">
        <a class="btn-secondary" href="/?{esc(calc_qs)}#calculator">Customize this workload in Calculator &rarr;</a>
      </div>
      <div class="stat-strip">
        <div class="stat-cell"><span class="stat-label">Minutes</span><span class="stat-val">{esc(sc['minutes'])} min/mo</span></div>
        <div class="stat-cell"><span class="stat-label">Characters</span><span class="stat-val">{esc(sc['charsK'])}k/mo</span></div>
        <div class="stat-cell"><span class="stat-label">Short Clips</span><span class="stat-val">{esc(sc['clips'])}/mo</span></div>
        <div class="stat-cell"><span class="stat-label">Category</span><span class="stat-val">{esc(sc['category'])}</span></div>
      </div>
    </section>

    <section class="section">
      {savings_html}
      <div class="card" style="margin-bottom:20px;">
        <h2 class="section-title" style="margin-bottom:6px;">Sizing Notes &amp; Credit-Saving Tip</h2>
        <p style="margin:0 0 8px;color:var(--ink-secondary);font-size:0.9rem;">{esc(sc['sizingNotes'])}</p>
        <p style="margin:0;color:var(--positive);font-size:0.88rem;"><strong>Pro Tip:</strong> {esc(sc['workflowTip'])}</p>
      </div>

      <div class="section-header">
        <h2 class="section-title">Best Qualifying Plans for This Workload</h2>
        <span class="section-sub">Sorted by lowest monthly cost</span>
      </div>
      <div class="table-wrap">
        <table>
          <thead>
            <tr>
              <th>Provider</th>
              <th>Plan</th>
              <th class="num">Eff. $/Min</th>
              <th class="price">Est. Price</th>
              <th>Action</th>
            </tr>
          </thead>
          <tbody>{tr_html}</tbody>
        </table>
      </div>
      {render_faq_section(faqs)}
      {render_related_section("Related Usage Guides & Comparisons", related_links)}
      <p class="disclosure-note">
        <strong>Affiliate Disclosure:</strong> Some outbound links earn a commission at zero extra cost to you. <a href="/disclosure/">Read full disclosure</a>.
      </p>
    </section>
    """
    extra = breadcrumb_schema([("Calculator", "/"), ("Usage Guides", "/#scenarios"), (sc["name"], f"/calc/{sc['slug']}/")]) + faq_schema_block(faqs)
    sc_title = f"{sc['shortLabel']}: From ${lowest:.2f}/mo (2026 AI Cost)"
    if sc["slug"] == "openai-tts-1-shutdown-alternatives":
        sc_title = "OpenAI tts-1 Shutdown (Jan 2027): Best Alternatives"
    return render_layout(
        title=sc_title,
        description=sc["summary"][:154],
        canonical_path=f"/calc/{sc['slug']}/",
        body_html=body,
        last_verified=last_verified,
        extra_head=extra,
    )


def build_compare_page(
    a: dict[str, Any],
    b: dict[str, Any],
    providers: list[dict[str, Any]],
    scenarios: list[dict[str, Any]],
    affiliates: dict[str, Any],
    last_verified: str,
) -> str:
    aff_a = affiliates.get(a["id"], {"url": "#", "ctaLabel": f"Visit {a['name']} →"})
    aff_b = affiliates.get(b["id"], {"url": "#", "ctaLabel": f"Visit {b['name']} →"})

    min_a = min(p["priceMonthly"] for p in a["plans"])
    min_b = min(p["priceMonthly"] for p in b["plans"])
    ann_a = min(p["priceAnnual"] for p in a["plans"])
    ann_b = min(p["priceAnnual"] for p in b["plans"])
    cheaper = a["name"] if min_a <= min_b else b["name"]

    faqs = [
        (
            f"Is {a['name']} or {b['name']} cheaper to start?",
            f"{a['name']} starts at ${min_a:.2f}/mo (${ann_a:.2f}/mo annual), while {b['name']} starts at ${min_b:.2f}/mo (${ann_b:.2f}/mo annual). {cheaper} offers the lower monthly entry point.",
        ),
        (
            f"How do {a['name']} and {b['name']} bill for AI usage?",
            f"{a['name']} uses {a['billingModel']}. {b['name']} uses {b['billingModel']}.",
        ),
        (
            f"Which tool is better for my workflow: {a['name']} or {b['name']}?",
            f"Choose {a['name']} for {a['bestFor'].lower()}. Choose {b['name']} for {b['bestFor'].lower()}.",
        ),
    ]

    def plan_rows(prov: dict[str, Any]) -> str:
        return "\n".join(
            f"<tr><td class='mono'>{esc(p['name'])}</td><td class='num mono'>{'PAYG' if prov.get('isPayg') else str(p['minutes']) + 'm'}</td><td class='mono'>{esc(p.get('note', ''))}</td><td class='price'>${p['priceMonthly']:.2f}</td><td class='num mono'>${p['priceAnnual']:.2f}</td></tr>"
            for p in prov["plans"]
        )

    other_pairs: list[tuple[str, str, str]] = []
    for p1, p2 in itertools.combinations(providers, 2):
        if {p1["id"], p2["id"]} == {a["id"], b["id"]}:
            continue
        if a["id"] in (p1["id"], p2["id"]) or b["id"] in (p1["id"], p2["id"]):
            other_pairs.append((f"{p1['name']} vs {p2['name']}", "AI tool pricing comparison", f"/compare/{p1['id']}-vs-{p2['id']}/"))
        if len(other_pairs) >= 4:
            break
    guide_links = [
        (s["name"], f"{s['minutes']}m · {s['category']}", f"/calc/{s['slug']}/")
        for s in scenarios[:2]
    ]

    body = f"""
    <section class="hero">
      <nav class="breadcrumb" aria-label="Breadcrumb">
        <a href="/">Calculator</a>
        <span>/</span>
        <a href="/#comparisons">Comparisons</a>
        <span>/</span>
        <span>{esc(a['name'])} vs {esc(b['name'])}</span>
      </nav>
      <div class="kicker">Head-to-Head Comparison &middot; Verified {esc(last_verified)}</div>
      <h1>{esc(a['name'])} vs {esc(b['name'])} Pricing (2026)</h1>
      <p>Side-by-side breakdown of monthly tiers, annual discounts, credit models, and best use cases. <strong>{esc(cheaper)}</strong> offers the lower paid entry point.</p>
      {'<div class="urgent-alert" style="margin-top:12px;"><span><strong>Deprecation Alert:</strong> OpenAI shuts down <code>tts-1</code> &amp; <code>tts-1-hd</code> on <strong>Jan 6, 2027</strong>.</span><a href="/calc/openai-tts-1-shutdown-alternatives/">See migration guide &rarr;</a></div>' if 'openai-tts' in (a['id'], b['id']) else ''}
      <div class="compare-verdict">
        <div class="cv-card{' winner' if min_a <= min_b else ''}">
          <div>
            <div class="cv-head"><strong>{esc(a['name'])}{' <span class="tag tag-best">Lower Entry</span>' if min_a <= min_b else ''}</strong><span class="cv-price">${min_a:.2f}<small>/mo</small></span></div>
            <div class="cv-meta">Annual: ${ann_a:.2f}/mo &middot; {esc(a['category'])}</div>
          </div>
          <a class="{'btn-primary' if min_a <= min_b else 'btn-secondary'}" href="/go/{esc(a['id'])}" target="_blank" rel="nofollow sponsored noopener noreferrer">{esc(aff_a['ctaLabel'])}</a>
        </div>
        <div class="cv-card{' winner' if min_b < min_a else ''}">
          <div>
            <div class="cv-head"><strong>{esc(b['name'])}{' <span class="tag tag-best">Lower Entry</span>' if min_b < min_a else ''}</strong><span class="cv-price">${min_b:.2f}<small>/mo</small></span></div>
            <div class="cv-meta">Annual: ${ann_b:.2f}/mo &middot; {esc(b['category'])}</div>
          </div>
          <a class="{'btn-primary' if min_b < min_a else 'btn-secondary'}" href="/go/{esc(b['id'])}" target="_blank" rel="nofollow sponsored noopener noreferrer">{esc(aff_b['ctaLabel'])}</a>
        </div>
      </div>
      <div class="hero-actions">
        <a class="btn-secondary" href="/?mins=100&amp;chars=100&amp;clips=30#calculator">Test your exact output in Calculator &rarr;</a>
      </div>
    </section>

    <section class="section">
      <div class="table-wrap" style="margin-bottom:20px;">
        <table>
          <thead>
            <tr>
              <th>Metric</th>
              <th>{esc(a['name'])}</th>
              <th>{esc(b['name'])}</th>
            </tr>
          </thead>
          <tbody>
            <tr><td><strong>Category</strong></td><td>{esc(a['category'])}</td><td>{esc(b['category'])}</td></tr>
            <tr><td><strong>Best For</strong></td><td>{esc(a['bestFor'])}</td><td>{esc(b['bestFor'])}</td></tr>
            <tr><td><strong>Billing Model</strong></td><td>{esc(a['billingModel'])}</td><td>{esc(b['billingModel'])}</td></tr>
            <tr><td><strong>Entry Paid Tier</strong></td><td class="mono"><strong>${min_a:.2f}/mo</strong></td><td class="mono"><strong>${min_b:.2f}/mo</strong></td></tr>
            <tr><td><strong>Entry Annual Rate</strong></td><td class="mono">${ann_a:.2f}/mo</td><td class="mono">${ann_b:.2f}/mo</td></tr>
            <tr>
              <td><strong>Official Plans</strong></td>
              <td><a class="btn-row" href="/go/{esc(a['id'])}" target="_blank" rel="nofollow sponsored noopener noreferrer">{esc(aff_a['ctaLabel'])}</a></td>
              <td><a class="btn-row" href="/go/{esc(b['id'])}" target="_blank" rel="nofollow sponsored noopener noreferrer">{esc(aff_b['ctaLabel'])}</a></td>
            </tr>
          </tbody>
        </table>
      </div>

      <div class="two-col">
        <div class="card">
          <h2 class="section-title" style="margin-bottom:12px;">{esc(a['name'])} Plans</h2>
          <div class="table-wrap">
            <table>
              <thead><tr><th>Plan</th><th class="num">Cap</th><th>Highlight</th><th class="price">Monthly</th><th class="num">Annual</th></tr></thead>
              <tbody>{plan_rows(a)}</tbody>
            </table>
          </div>
          <h3 style="margin:16px 0 6px;font-size:0.9rem;">Strengths</h3>
          <ul style="margin:0;padding-left:18px;color:var(--ink-secondary);font-size:0.86rem;">{''.join(f'<li>{esc(x)}</li>' for x in a['pros'])}</ul>
          <h3 style="margin:12px 0 6px;font-size:0.9rem;">Tradeoffs</h3>
          <ul style="margin:0;padding-left:18px;color:var(--ink-secondary);font-size:0.86rem;">{''.join(f'<li>{esc(x)}</li>' for x in a['cons'])}</ul>
        </div>
        <div class="card">
          <h2 class="section-title" style="margin-bottom:12px;">{esc(b['name'])} Plans</h2>
          <div class="table-wrap">
            <table>
              <thead><tr><th>Plan</th><th class="num">Cap</th><th>Highlight</th><th class="price">Monthly</th><th class="num">Annual</th></tr></thead>
              <tbody>{plan_rows(b)}</tbody>
            </table>
          </div>
          <h3 style="margin:16px 0 6px;font-size:0.9rem;">Strengths</h3>
          <ul style="margin:0;padding-left:18px;color:var(--ink-secondary);font-size:0.86rem;">{''.join(f'<li>{esc(x)}</li>' for x in b['pros'])}</ul>
          <h3 style="margin:12px 0 6px;font-size:0.9rem;">Tradeoffs</h3>
          <ul style="margin:0;padding-left:18px;color:var(--ink-secondary);font-size:0.86rem;">{''.join(f'<li>{esc(x)}</li>' for x in b['cons'])}</ul>
        </div>
      </div>

      {render_faq_section(faqs)}
      {render_related_section("Related Comparisons & Usage Guides", other_pairs + guide_links)}

      <p class="disclosure-note">
        <strong>Affiliate Disclosure:</strong> Some outbound links earn a commission at zero extra cost to you. <a href="/disclosure/">Read full disclosure</a>.
      </p>
    </section>
    """
    extra = breadcrumb_schema([("Calculator", "/"), ("Comparisons", "/#comparisons"), (f"{a['name']} vs {b['name']}", f"/compare/{a['id']}-vs-{b['id']}/")]) + faq_schema_block(faqs)
    return render_layout(
        title=f"{a['name']} vs {b['name']} (2026): ${min_a:.0f} vs ${min_b:.0f}/mo",
        description=f"{a['name']} (from ${min_a:.2f}/mo) vs {b['name']} (from ${min_b:.2f}/mo) for AI voice, dubbing & video. Winner: {cheaper}.",
        canonical_path=f"/compare/{a['id']}-vs-{b['id']}/",
        body_html=body,
        last_verified=last_verified,
        extra_head=extra,
    )


def build_about_page(last_verified: str, provider_count: int) -> str:
    body = f"""
    <section class="hero">
      <nav class="breadcrumb" aria-label="Breadcrumb">
        <a href="/">Calculator</a>
        <span>/</span>
        <span>About &amp; Methodology</span>
      </nav>
      <h1>About {SITE_NAME} &amp; Credit Normalization</h1>
      <p>How we normalize opaque AI credits, characters, and export minutes across {provider_count} voice, dubbing, and video platforms.</p>
    </section>
    <section class="section">
      <div class="prose">
        <h2>Why We Built This Index</h2>
        <p>AI voice and video tools rarely use the same unit: ElevenLabs bills in characters/credits, HeyGen and Synthesia bill in rendering credits per minute, OpusClip bills in source minutes, and OpenAI TTS bills strictly pay-as-you-go per 1,000 characters. <strong>{SITE_NAME}</strong> converts every tier to an apples-to-apples monthly and per-minute cost.</p>
        <h2>Normalization Rules</h2>
        <ul>
          <li><strong>Voice / TTS Plans:</strong> Require both included character allowance and estimated spoken minutes (~1,000 characters &approx; 1 minute of natural speech) to cover your sliders.</li>
          <li><strong>Short-Form Clipping Tools:</strong> Qualify strictly when the tier's monthly clip allowance meets or exceeds your requested clip count.</li>
          <li><strong>Pay-As-You-Go APIs (OpenAI TTS):</strong> Computed directly as <code>characters &times; per-1k-char rate</code> with no monthly subscription floor.</li>
        </ul>
        <h2>Verification &amp; Independence</h2>
        <ul>
          <li><strong>Automated Pricing Checks:</strong> Official public pricing pages are monitored daily and logged on the <a href="/updates/">Changelog</a>.</li>
          <li><strong>No Pay-to-Rank:</strong> Tables sort strictly by lowest qualifying monthly cost, including non-affiliate benchmarks like OpenAI TTS API.</li>
        </ul>
      </div>
    </section>
    """
    return render_layout(
        title=f"About & Methodology — {SITE_NAME}",
        description=f"AI credit normalization rules, per-minute cost formulas, and editorial standards behind {SITE_NAME}.",
        canonical_path="/about/",
        body_html=body,
        last_verified=last_verified,
        extra_head=breadcrumb_schema([("Calculator", "/"), ("About & Methodology", "/about/")]),
    )


def build_contact_page(last_verified: str) -> str:
    body = f"""
    <section class="hero">
      <nav class="breadcrumb" aria-label="Breadcrumb">
        <a href="/">Calculator</a>
        <span>/</span>
        <span>Contact</span>
      </nav>
      <h1>Contact &amp; Pricing Corrections</h1>
      <p>Report a credit-tier change, suggest an AI voice/video platform, or inquire about affiliate partnerships.</p>
    </section>
    <section class="section">
      <div class="prose">
        <h2>Pricing Updates &amp; Platform Requests</h2>
        <p>AI credit multipliers and annual promo tiers change frequently. If you spot a discrepancy, please include:</p>
        <ul>
          <li>The platform name, plan tier, and whether it is monthly or annual billing.</li>
          <li>A link to the official public pricing page or announcement.</li>
        </ul>
        <h2>How to Reach Us</h2>
        <ul>
          <li><strong>Email:</strong> <a href="mailto:tan.vincentchristian@gmail.com">tan.vincentchristian@gmail.com</a></li>
          <li><strong>Response Window:</strong> Verified pricing updates are typically published within 48 hours and logged on the <a href="/updates/">Changelog</a>.</li>
          <li><strong>Editorial Policy:</strong> We do not accept paid placements or sponsored rankings. Read our <a href="/disclosure/">Affiliate Disclosure</a>.</li>
        </ul>
      </div>
    </section>
    """
    return render_layout(
        title=f"Contact & Corrections — {SITE_NAME}",
        description=f"Contact {SITE_NAME} for AI pricing corrections, tool additions, or affiliate partnerships.",
        canonical_path="/contact/",
        body_html=body,
        last_verified=last_verified,
        extra_head=breadcrumb_schema([("Calculator", "/"), ("Contact", "/contact/")]),
    )


def build_updates_page(changelog: dict[str, Any], last_verified: str) -> str:
    items = "\n".join(
        f"""<div class="timeline-item">
          <div class="timeline-meta">{esc(e['date'])} &middot; {esc(e['type'].upper())}</div>
          <h2>{esc(e['title'])}</h2>
          <p>{esc(e['details'])}</p>
        </div>"""
        for e in changelog.get("entries", [])
    )
    body = f"""
    <section class="hero">
      <nav class="breadcrumb" aria-label="Breadcrumb">
        <a href="/">Calculator</a>
        <span>/</span>
        <span>Updates</span>
      </nav>
      <h1>Automated Pricing Verification Changelog</h1>
      <p>Official provider pricing pages are checked regularly; changes are logged below.</p>
    </section>
    <section class="section">
      <div class="timeline">{items}</div>
    </section>
    """
    return render_layout(
        title=f"Pricing Changelog — {SITE_NAME}",
        description=f"Automated log of AI voice, dubbing, and video pricing updates tracked by {SITE_NAME}.",
        canonical_path="/updates/",
        body_html=body,
        last_verified=last_verified,
        extra_head=breadcrumb_schema([("Calculator", "/"), ("Updates", "/updates/")]),
    )


def build_disclosure_page(last_verified: str) -> str:
    body = f"""
    <section class="hero">
      <nav class="breadcrumb" aria-label="Breadcrumb">
        <a href="/">Calculator</a>
        <span>/</span>
        <span>Affiliate Disclosure</span>
      </nav>
      <h1>Affiliate Disclosure &amp; Editorial Independence</h1>
    </section>
    <section class="section">
      <div class="prose">
        <p><strong>{SITE_NAME}</strong> is an independent, free cost calculator funded through affiliate partnerships. In accordance with U.S. FTC 16 CFR Part 255 guidelines:</p>
        <ul>
          <li>Some outbound links to AI voice and video platforms are affiliate or referral links. If you subscribe through our links, we may earn a recurring commission at <strong>zero extra cost to you</strong>.</li>
          <li>All outbound provider links carry <code>rel="nofollow sponsored noopener noreferrer"</code>.</li>
          <li><strong>No pay-to-rank:</strong> Tables are sorted strictly by objective numerical cost for your selected minutes, characters, and clips. We intentionally include non-affiliate benchmarks (such as OpenAI TTS API) for complete transparency.</li>
          <li><strong>Pricing accuracy:</strong> AI credit models and annual promo rates change frequently. Always confirm final billing terms on the provider's official checkout page.</li>
        </ul>
      </div>
    </section>
    """
    return render_layout(
        title=f"Affiliate Disclosure — {SITE_NAME}",
        description=f"FTC-compliant affiliate disclosure and editorial independence policy for {SITE_NAME}.",
        canonical_path="/disclosure/",
        body_html=body,
        last_verified=last_verified,
        extra_head=breadcrumb_schema([("Calculator", "/"), ("Affiliate Disclosure", "/disclosure/")]),
    )


def build_privacy_page(last_verified: str) -> str:
    body = f"""
    <section class="hero">
      <nav class="breadcrumb" aria-label="Breadcrumb">
        <a href="/">Calculator</a>
        <span>/</span>
        <span>Privacy Policy</span>
      </nav>
      <h1>Privacy Policy</h1>
    </section>
    <section class="section">
      <div class="prose">
        <p><strong>{SITE_NAME}</strong> is a static website built for maximum privacy:</p>
        <ul>
          <li><strong>No accounts or forms:</strong> We never collect emails, names, or payment information.</li>
          <li><strong>Zero tracking cookies:</strong> No tracking or advertising cookies are used.</li>
          <li><strong>Cookieless aggregate analytics:</strong> We use Cloudflare Web Analytics solely to count aggregate pageviews without cross-site tracking.</li>
          <li><strong>Third-party links:</strong> Clicking an outbound provider link subjects you to that provider's privacy policy.</li>
        </ul>
      </div>
    </section>
    """
    return render_layout(
        title=f"Privacy Policy — {SITE_NAME}",
        description=f"Zero-cookie, zero-PII privacy policy for {SITE_NAME}.",
        canonical_path="/privacy/",
        body_html=body,
        last_verified=last_verified,
        extra_head=breadcrumb_schema([("Calculator", "/"), ("Privacy Policy", "/privacy/")]),
    )


def build_404_page(last_verified: str) -> str:
    body = """
    <section class="error-page">
      <div class="kicker">404 &middot; Page Not Found</div>
      <h1>That AI voice or video guide moved</h1>
      <p>Use the interactive calculator to compare monthly minutes, characters, and short-form clips across all tracked tools.</p>
      <div class="hero-actions">
        <a class="btn-primary" style="width:auto;" href="/#calculator">Open Calculator</a>
        <a class="btn-secondary" href="/#scenarios">Usage Guides</a>
        <a class="btn-secondary" href="/#comparisons">Comparisons</a>
      </div>
    </section>
    """
    return render_layout(
        title=f"Page Not Found — {SITE_NAME}",
        description=f"The requested page could not be found on {SITE_NAME}.",
        canonical_path="/404.html",
        body_html=body,
        last_verified=last_verified,
        extra_head='<meta name="robots" content="noindex" />',
    )


def write_page(rel_path: str, content: str) -> None:
    target = DIST_DIR / rel_path
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_text(content, encoding="utf-8")


def main() -> int:
    providers_data, scenarios_data, affiliates, changelog = load_data()
    providers = providers_data["providers"]
    scenarios = scenarios_data["scenarios"]
    last_verified = providers_data["lastVerified"]

    if DIST_DIR.exists():
        shutil.rmtree(DIST_DIR)
    DIST_DIR.mkdir(parents=True, exist_ok=True)
    shutil.copytree(ASSETS_DIR, DIST_DIR / "assets")

    urls: list[str] = ["/"]
    write_page("index.html", build_index(providers_data, scenarios_data, affiliates, changelog))

    for sc in scenarios:
        path = f"/calc/{sc['slug']}/"
        urls.append(path)
        write_page(f"calc/{sc['slug']}/index.html", build_scenario_page(sc, scenarios, providers, affiliates, last_verified))

    for a, b in itertools.combinations(providers, 2):
        path = f"/compare/{a['id']}-vs-{b['id']}/"
        urls.append(path)
        write_page(f"compare/{a['id']}-vs-{b['id']}/index.html", build_compare_page(a, b, providers, scenarios, affiliates, last_verified))

    for static_path, builder in [
        ("/about/", build_about_page(last_verified, len(providers))),
        ("/contact/", build_contact_page(last_verified)),
        ("/updates/", build_updates_page(changelog, last_verified)),
        ("/disclosure/", build_disclosure_page(last_verified)),
        ("/privacy/", build_privacy_page(last_verified)),
    ]:
        urls.append(static_path)
        write_page(f"{static_path.strip('/')}/index.html", builder)

    write_page("404.html", build_404_page(last_verified))

    sitemap_items = "\n".join(
        f"  <url><loc>{esc(SITE_URL + u)}</loc><lastmod>{esc(last_verified)}</lastmod></url>"
        for u in urls
    )
    write_page(
        "sitemap.xml",
        f'<?xml version="1.0" encoding="UTF-8"?>\n<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n{sitemap_items}\n</urlset>\n',
    )
    write_page("de07a825f8869f4a82ff604c3dfb9dc3.txt", "de07a825f8869f4a82ff604c3dfb9dc3")
    write_page("robots.txt", f"User-agent: *\nAllow: /\nSitemap: {SITE_URL}/sitemap.xml\n")
    write_page(
        "_headers",
        """/*
  X-Frame-Options: DENY
  X-Content-Type-Options: nosniff
  Referrer-Policy: strict-origin-when-cross-origin
  Permissions-Policy: camera=(), microphone=(), geolocation=()
/assets/*
  Cache-Control: public, max-age=86400
/go/*
  X-Robots-Tag: noindex, nofollow
""",
    )

    redirect_lines = [
        "https://voice-calc-9rw.pages.dev/* https://voice-cost.pages.dev/:splat 301"
    ] + [
        f"/go/{k} {v['url']} 302"
        for k, v in affiliates.items()
        if not k.startswith("_") and isinstance(v, dict) and v.get("url")
    ]
    write_page("_redirects", "\n".join(redirect_lines) + "\n")

    print(f"Built {len(urls)} pages into {DIST_DIR} (SITE_URL={SITE_URL})")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
