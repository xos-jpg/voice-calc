#!/usr/bin/env python3
"""
Zero-dependency Static Site Generator for VoiceCalc.
Builds clean static HTML, sitemap.xml, robots.txt, and Cloudflare _headers into dist/.

Cloudflare Pages settings:
  Build command: python3 build.py
  Build output directory: dist
  Optional env var: SITE_URL (default: https://voice-calc-9rw.pages.dev)
"""

from __future__ import annotations

import html
import itertools
import json
import os
import shutil
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parent
DATA_DIR = ROOT / "data"
ASSETS_DIR = ROOT / "assets"
DIST_DIR = ROOT / "dist"

SITE_NAME = "VoiceCalc"
SITE_URL = os.environ.get("SITE_URL", "https://voice-calc-9rw.pages.dev").rstrip("/")
GOOGLE_SITE_VERIFICATION = os.environ.get(
    "GOOGLE_SITE_VERIFICATION", "aP_2zYNYJBff1dwqJyeQqQfZZq56hZFyhSS7xeX3CPY"
).strip()


def esc(value: Any) -> str:
    return html.escape(str(value), quote=True)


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
    gsc_meta = (
        f'<meta name="google-site-verification" content="{esc(GOOGLE_SITE_VERIFICATION)}" />'
        if GOOGLE_SITE_VERIFICATION
        else ""
    )
    return f"""<!DOCTYPE html>
<html lang="en">
<head>
  <meta charset="UTF-8" />
  <meta name="viewport" content="width=device-width, initial-scale=1.0" />
  <title>{esc(title)}</title>
  <meta name="description" content="{esc(description)}" />
  <link rel="canonical" href="{esc(canonical)}" />
  <meta property="og:title" content="{esc(title)}" />
  <meta property="og:description" content="{esc(description)}" />
  <meta property="og:type" content="website" />
  <meta property="og:url" content="{esc(canonical)}" />
  {gsc_meta}
  <link rel="stylesheet" href="/assets/styles.css" />
  {extra_head}
</head>
<body>
  <div class="disclosure-bar">
    <div class="container">
      <strong>Affiliate Disclosure:</strong> Some outbound links on {SITE_NAME} are affiliate links—if you sign up, we may earn a commission at zero extra cost to you. Rankings are sorted strictly by verified cost &amp; output capacity. <a href="/disclosure/">Read full disclosure</a>.
    </div>
  </div>
  <header class="site-header">
    <div class="container nav-row">
      <a class="brand" href="/"><span class="brand-dot"></span>{SITE_NAME}</a>
      <nav class="nav-links" aria-label="Primary">
        <a href="/#calculator">Calculator</a>
        <a href="/#scenarios">Usage Guides</a>
        <a href="/#comparisons">Comparisons</a>
        <a href="/updates/">Live Updates</a>
        <a href="/disclosure/">Disclosure</a>
      </nav>
    </div>
  </header>
  <main class="container">
    {body_html}
  </main>
  <footer class="site-footer">
    <div class="container footer-row">
      <div>
        <strong>{SITE_NAME}</strong> &middot; Independent AI Voice, Dubbing &amp; Video Cost Index &middot; Last verified: <span class="mono">{esc(last_verified)}</span><br />
        Prices and credit conversions are informational; always confirm final billing terms on the provider's official checkout page.
      </div>
      <div class="footer-links">
        <a href="/updates/">Changelog</a>
        <a href="/disclosure/">Affiliate Disclosure</a>
        <a href="/privacy/">Privacy (No Cookies)</a>
        <a href="/sitemap.xml">Sitemap</a>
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
            ok = p["clips"] >= clips or p["minutes"] >= minutes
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
    )

    scenario_cards = "\n".join(
        f"""<a class="link-card" href="/calc/{esc(s['slug'])}/">
          <div>
            <h3>{esc(s['name'])}</h3>
            <p>{esc(s['summary'])}</p>
          </div>
          <div class="link-meta">{esc(s['minutes'])} min &middot; {esc(s['charsK'])}k chars &middot; {esc(s['category'])}</div>
        </a>"""
        for s in scenarios
    )

    pairs = list(itertools.combinations(providers, 2))
    compare_cards = "\n".join(
        f"""<a class="link-card" href="/compare/{esc(a['id'])}-vs-{esc(b['id'])}/">
          <div>
            <h3>{esc(a['name'])} vs {esc(b['name'])}</h3>
            <p>{esc(a['bestFor'])} vs {esc(b['bestFor'])}.</p>
          </div>
          <div class="link-meta">From ${min(p['priceMonthly'] for p in a['plans']):.2f}/mo vs ${min(p['priceMonthly'] for p in b['plans']):.2f}/mo</div>
        </a>"""
        for a, b in pairs[:12]
    )

    recent_updates = "\n".join(
        f"<li><span class='mono'>{esc(e['date'])}</span> &mdash; <strong>{esc(e['title'])}</strong>: {esc(e['details'])}</li>"
        for e in changelog.get("entries", [])[:5]
    )

    schema = json.dumps(
        {
            "@context": "https://schema.org",
            "@type": "WebApplication",
            "name": f"{SITE_NAME} AI Voice, Dubbing & Video Cost Calculator",
            "url": f"{SITE_URL}/",
            "applicationCategory": "MultimediaApplication",
            "operatingSystem": "Web",
            "offers": {"@type": "Offer", "price": "0", "priceCurrency": "USD"},
        }
    )

    body = f"""
    <section class="hero">
      <div class="eyebrow">&#9679; Verified 2026 Pricing &middot; {esc(last_verified)}</div>
      <h1>Calculate Your True AI Voice, Dubbing &amp; Video Stack Cost</h1>
      <p>Dial in your monthly dubbing minutes, TTS characters, and short-form clips to compare <strong>ElevenLabs, HeyGen, Synthesia, OpusClip, PlayHT, Submagic, and OpenAI TTS API</strong> with zero credit-math guesswork.</p>
      <div class="meta-pills">
        <span class="pill">Providers: <strong>{len(providers)}</strong></span>
        <span class="pill">Usage Guides: <strong>{len(scenarios)}</strong></span>
        <span class="pill">Comparisons: <strong>{len(pairs)}</strong></span>
        <span class="pill">Zero Cookies</span>
      </div>
    </section>

    <section class="section" id="calculator">
      <div class="card calc-grid">
        <div>
          <h2 class="section-title" style="margin-bottom:4px;">1. Pick a Preset or Tune Your Monthly Output</h2>
          <div class="section-sub">Click a creator workload preset to auto-fill sliders—or adjust minutes, characters, and billing cycle below.</div>
          <div class="chip-grid" id="scenario-chips"></div>
        </div>
        <div class="controls-row">
          <div class="control">
            <label for="min-minutes">Audio / Dubbing <span id="minutes-val">100 min</span></label>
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
            <select id="billing-cycle">
              <option value="monthly">Monthly Billing</option>
              <option value="annual">Annual Billing (Discounted)</option>
            </select>
          </div>
        </div>
      </div>

      <div class="savings-banner" id="savings-banner">Calculating savings...</div>
      <div class="verdict-grid" id="verdict-cards"></div>

      <div class="section-header" style="margin-top:8px;">
        <h2 class="section-title">Full Qualifying Plan Matrix</h2>
        <span class="section-sub">Sorted strictly by lowest qualifying monthly cost</span>
      </div>
      <div class="table-wrap">
        <table>
          <thead>
            <tr>
              <th>Provider</th>
              <th>Plan</th>
              <th>Category</th>
              <th>Included Capacity</th>
              <th>Eff. $/Min</th>
              <th>Est. Price</th>
              <th>Action</th>
            </tr>
          </thead>
          <tbody id="results-body"></tbody>
        </table>
      </div>
    </section>

    <section class="section" id="scenarios">
      <div class="section-header">
        <h2 class="section-title">Exact Usage &amp; Volume Cost Guides</h2>
        <span class="section-sub">Pre-calculated pricing for specific minute, character, and clip milestones</span>
      </div>
      <div class="grid-cards">{scenario_cards}</div>
    </section>

    <section class="section" id="comparisons">
      <div class="section-header">
        <h2 class="section-title">Head-to-Head Tool Comparisons</h2>
        <span class="section-sub">Transparent credit limits, per-minute economics &amp; tradeoffs</span>
      </div>
      <div class="grid-cards">{compare_cards}</div>
    </section>

    <section class="section">
      <div class="card">
        <h2 class="section-title">Latest Automated Pricing Checks</h2>
        <ul style="margin:0;padding-left:18px;color:var(--muted);">{recent_updates}</ul>
        <p style="margin:12px 0 0;"><a href="/updates/">View full changelog &rarr;</a></p>
      </div>
    </section>

    <script id="catalog-data" type="application/json">{catalog_json}</script>
    """
    return render_layout(
        title=f"{SITE_NAME} — AI Voice, Dubbing & Video Cost Calculator (ElevenLabs, HeyGen, OpusClip)",
        description="Compare true per-minute and per-character pricing across ElevenLabs, HeyGen, Synthesia, OpusClip, PlayHT, Submagic, and OpenAI TTS API.",
        canonical_path="/",
        body_html=body,
        last_verified=last_verified,
        extra_head=f'<script type="application/ld+json">{schema}</script>',
    )


def build_scenario_page(
    sc: dict[str, Any],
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
    human_ref = float(sc.get("humanRefMonthly") or 0)
    savings_html = ""
    if human_ref > lowest and lowest > 0:
        annual_save = round((human_ref - lowest) * 12)
        savings_html = f"""
        <div class="savings-banner">
          <div>
            <strong>AI Stack Savings vs. Traditional Production</strong><br />
            <span style="font-size:0.86rem;color:var(--muted);">{esc(sc['humanRefName'])} (~${human_ref:,.0f}/mo) vs AI tools starting at ${lowest:.2f}/mo.</span>
          </div>
          <div class="savings-amount">Save ~${annual_save:,}/year</div>
        </div>
        """

    tr_html = "\n".join(
        f"""<tr>
          <td>
            <div class="prov-cell">
              <span class="prov-badge" style="background:{esc(prov['accent'])}">{esc(prov['badge'])}</span>
              <div><strong>{esc(prov['name'])}</strong>{'<span class="tag tag-best">Lowest Cost</span>' if i == 0 else ('<span class="tag tag-paas">PAYG API</span>' if prov.get('isPayg') else '')}<div style="font-size:0.78rem;color:var(--muted)">{esc(prov['perk'])}</div></div>
            </div>
          </td>
          <td class="mono">{esc(plan['name'])}</td>
          <td class="mono">{esc(prov['category'])}</td>
          <td class="mono">{'Metered API' if prov.get('isPayg') else f"{plan['minutes']:,}m / {plan['charsK']:,}k ch"}</td>
          <td class="mono">${(cost / max(1, sc['minutes'])):.2f}/min</td>
          <td class="price">${cost:.2f}/mo</td>
          <td><a class="cta-btn" href="{esc(aff['url'])}" target="_blank" rel="nofollow sponsored noopener noreferrer">{esc(aff['ctaLabel'])}</a></td>
        </tr>"""
        for i, (cost, prov, plan, aff) in enumerate(rows)
    )

    body = f"""
    <section class="hero">
      <p style="margin:0 0 10px;"><a href="/">&larr; Back to VoiceCalc Calculator</a></p>
      <div class="eyebrow">Verified {esc(last_verified)} &middot; {esc(sc['category'])}</div>
      <h1>{esc(sc['name'])} — 2026 Cost Breakdown</h1>
      <p>{esc(sc['summary'])}</p>
      <div class="meta-pills">
        <span class="pill">Minutes: <strong>{esc(sc['minutes'])} min/mo</strong></span>
        <span class="pill">Characters: <strong>{esc(sc['charsK'])}k/mo</strong></span>
        <span class="pill">Short Clips: <strong>{esc(sc['clips'])}/mo</strong></span>
      </div>
    </section>

    <section class="section">
      {savings_html}
      <div class="card" style="margin-bottom:22px;">
        <h2 class="section-title" style="margin-bottom:8px;">Sizing Notes &amp; Credit-Saving Tip</h2>
        <p style="margin:0 0 10px;color:var(--muted);">{esc(sc['sizingNotes'])}</p>
        <p style="margin:0;color:#6ee7b7;font-size:0.9rem;"><strong>Pro Tip:</strong> {esc(sc['workflowTip'])}</p>
      </div>

      <h2 class="section-title">Best Qualifying Plans for This Workload</h2>
      <div class="table-wrap">
        <table>
          <thead>
            <tr>
              <th>Provider</th>
              <th>Plan</th>
              <th>Category</th>
              <th>Capacity</th>
              <th>Eff. $/Min</th>
              <th>Est. Price</th>
              <th>Action</th>
            </tr>
          </thead>
          <tbody>{tr_html}</tbody>
        </table>
      </div>
    </section>
    """
    return render_layout(
        title=f"{sc['name']} — 2026 AI Pricing Comparison ({SITE_NAME})",
        description=sc["summary"],
        canonical_path=f"/calc/{sc['slug']}/",
        body_html=body,
        last_verified=last_verified,
    )


def build_compare_page(
    a: dict[str, Any],
    b: dict[str, Any],
    affiliates: dict[str, Any],
    last_verified: str,
) -> str:
    aff_a = affiliates.get(a["id"], {"url": "#", "ctaLabel": f"Visit {a['name']} →"})
    aff_b = affiliates.get(b["id"], {"url": "#", "ctaLabel": f"Visit {b['name']} →"})

    min_a = min(p["priceMonthly"] for p in a["plans"])
    min_b = min(p["priceMonthly"] for p in b["plans"])
    cheaper = a["name"] if min_a <= min_b else b["name"]

    def plan_rows(prov: dict[str, Any]) -> str:
        return "\n".join(
            f"<tr><td class='mono'>{esc(p['name'])}</td><td class='mono'>{'PAYG' if prov.get('isPayg') else str(p['minutes']) + 'm'}</td><td class='mono'>{esc(p.get('note', ''))}</td><td class='price'>${p['priceMonthly']:.2f}</td><td class='mono'>${p['priceAnnual']:.2f}</td></tr>"
            for p in prov["plans"]
        )

    body = f"""
    <section class="hero">
      <p style="margin:0 0 10px;"><a href="/">&larr; Back to VoiceCalc Calculator</a></p>
      <div class="eyebrow">Head-to-Head Comparison &middot; Verified {esc(last_verified)}</div>
      <h1>{esc(a['name'])} vs {esc(b['name'])} Pricing (2026)</h1>
      <p>Side-by-side breakdown of monthly tiers, annual discounts, credit models, and best use cases. <strong>{esc(cheaper)}</strong> offers the lower paid entry point.</p>
    </section>

    <section class="section">
      <div class="table-wrap" style="margin-bottom:22px;">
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
            <tr><td><strong>Entry Paid Tier</strong></td><td class="price">${min_a:.2f}/mo</td><td class="price">${min_b:.2f}/mo</td></tr>
            <tr>
              <td><strong>Official Plans</strong></td>
              <td><a class="cta-btn" href="{esc(aff_a['url'])}" target="_blank" rel="nofollow sponsored noopener noreferrer">{esc(aff_a['ctaLabel'])}</a></td>
              <td><a class="cta-btn" href="{esc(aff_b['url'])}" target="_blank" rel="nofollow sponsored noopener noreferrer">{esc(aff_b['ctaLabel'])}</a></td>
            </tr>
          </tbody>
        </table>
      </div>

      <div class="two-col">
        <div class="card">
          <h2 class="section-title">{esc(a['name'])} Plans</h2>
          <div class="table-wrap">
            <table>
              <thead><tr><th>Plan</th><th>Cap</th><th>Highlight</th><th>Monthly</th><th>Annual</th></tr></thead>
              <tbody>{plan_rows(a)}</tbody>
            </table>
          </div>
          <h3 style="margin:16px 0 6px;font-size:0.95rem;">Strengths</h3>
          <ul style="margin:0;padding-left:18px;color:var(--muted);">{''.join(f'<li>{esc(x)}</li>' for x in a['pros'])}</ul>
          <h3 style="margin:12px 0 6px;font-size:0.95rem;">Tradeoffs</h3>
          <ul style="margin:0;padding-left:18px;color:var(--muted);">{''.join(f'<li>{esc(x)}</li>' for x in a['cons'])}</ul>
        </div>
        <div class="card">
          <h2 class="section-title">{esc(b['name'])} Plans</h2>
          <div class="table-wrap">
            <table>
              <thead><tr><th>Plan</th><th>Cap</th><th>Highlight</th><th>Monthly</th><th>Annual</th></tr></thead>
              <tbody>{plan_rows(b)}</tbody>
            </table>
          </div>
          <h3 style="margin:16px 0 6px;font-size:0.95rem;">Strengths</h3>
          <ul style="margin:0;padding-left:18px;color:var(--muted);">{''.join(f'<li>{esc(x)}</li>' for x in b['pros'])}</ul>
          <h3 style="margin:12px 0 6px;font-size:0.95rem;">Tradeoffs</h3>
          <ul style="margin:0;padding-left:18px;color:var(--muted);">{''.join(f'<li>{esc(x)}</li>' for x in b['cons'])}</ul>
        </div>
      </div>
    </section>
    """
    return render_layout(
        title=f"{a['name']} vs {b['name']} Pricing & Credits (2026) — {SITE_NAME}",
        description=f"Compare {a['name']} (from ${min_a:.2f}/mo) vs {b['name']} (from ${min_b:.2f}/mo) for AI voiceovers, dubbing, and video creation.",
        canonical_path=f"/compare/{a['id']}-vs-{b['id']}/",
        body_html=body,
        last_verified=last_verified,
    )


def build_updates_page(changelog: dict[str, Any], last_verified: str) -> str:
    items = "\n".join(
        f"""<div class="card" style="margin-bottom:12px;">
          <div class="mono" style="font-size:0.78rem;color:#a5b4fc;">{esc(e['date'])} &middot; {esc(e['type'].upper())}</div>
          <h2 style="margin:4px 0 6px;font-size:1.05rem;">{esc(e['title'])}</h2>
          <p style="margin:0;color:var(--muted);font-size:0.9rem;">{esc(e['details'])}</p>
        </div>"""
        for e in changelog.get("entries", [])
    )
    body = f"""
    <section class="hero">
      <p style="margin:0 0 8px;"><a href="/">&larr; Back to VoiceCalc Calculator</a></p>
      <h1>Automated Pricing Verification Changelog</h1>
      <p>Our scheduled daily sync job checks official provider pricing pages and logs verified updates below.</p>
    </section>
    <section class="section">{items}</section>
    """
    return render_layout(
        title=f"Live Updates & Pricing Changelog — {SITE_NAME}",
        description=f"Automated log of AI voice, dubbing, and video pricing updates tracked by {SITE_NAME}.",
        canonical_path="/updates/",
        body_html=body,
        last_verified=last_verified,
    )


def build_disclosure_page(last_verified: str) -> str:
    body = f"""
    <section class="hero">
      <p style="margin:0 0 8px;"><a href="/">&larr; Back to VoiceCalc Calculator</a></p>
      <h1>Affiliate Disclosure &amp; Editorial Independence</h1>
    </section>
    <section class="section">
      <div class="prose-card">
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
    )


def build_privacy_page(last_verified: str) -> str:
    body = f"""
    <section class="hero">
      <p style="margin:0 0 8px;"><a href="/">&larr; Back to VoiceCalc Calculator</a></p>
      <h1>Privacy Policy (Zero Cookies, Zero PII)</h1>
    </section>
    <section class="section">
      <div class="prose-card">
        <p><strong>{SITE_NAME}</strong> is a static website built for maximum privacy:</p>
        <ul>
          <li><strong>No accounts or forms:</strong> We never collect emails, names, or payment information.</li>
          <li><strong>Zero tracking cookies:</strong> All slider calculations run 100% locally in your browser with zero advertising cookies.</li>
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
        write_page(f"calc/{sc['slug']}/index.html", build_scenario_page(sc, providers, affiliates, last_verified))

    for a, b in itertools.combinations(providers, 2):
        path = f"/compare/{a['id']}-vs-{b['id']}/"
        urls.append(path)
        write_page(f"compare/{a['id']}-vs-{b['id']}/index.html", build_compare_page(a, b, affiliates, last_verified))

    for static_path, builder in [
        ("/updates/", build_updates_page(changelog, last_verified)),
        ("/disclosure/", build_disclosure_page(last_verified)),
        ("/privacy/", build_privacy_page(last_verified)),
    ]:
        urls.append(static_path)
        write_page(f"{static_path.strip('/')}/index.html", builder)

    sitemap_items = "\n".join(
        f"  <url><loc>{esc(SITE_URL + u)}</loc><lastmod>{esc(last_verified)}</lastmod></url>"
        for u in urls
    )
    write_page(
        "sitemap.xml",
        f'<?xml version="1.0" encoding="UTF-8"?>\n<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n{sitemap_items}\n</urlset>\n',
    )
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
""",
    )

    print(f"Built {len(urls)} pages into {DIST_DIR} (SITE_URL={SITE_URL})")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
