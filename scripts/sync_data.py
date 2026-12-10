#!/usr/bin/env python3
"""
Hands-free, zero-dependency pricing page monitor for VoiceCalc.
Checks HTTP reachability & extracted dollar-price fingerprints on official pricing pages.
Updates lastVerified & changelog.json only when real pricing text diffs occur.

Usage:
  python scripts/sync_data.py
  python scripts/sync_data.py --dry-run
"""

from __future__ import annotations

import argparse
import datetime as dt
import hashlib
import json
import os
import re
import sys
import urllib.request
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parent.parent
DATA_DIR = ROOT / "data"
USER_AGENT = "VoiceCalc-PricingMonitor/1.0 (+https://voice-calc-9rw.pages.dev)"
PRICE_RE = re.compile(r"\$\d+(?:\.\d{1,2})?")


def fetch_price_fingerprint(url: str, timeout: int = 15) -> tuple[int, str, list[str]]:
    req = urllib.request.Request(url, headers={"User-Agent": USER_AGENT, "Accept": "text/html"})
    with urllib.request.urlopen(req, timeout=timeout) as resp:
        raw = resp.read(250_000).decode("utf-8", errors="ignore")
        prices = sorted(set(PRICE_RE.findall(raw)))[:30]
        digest = hashlib.sha256(",".join(prices).encode("utf-8")).hexdigest()[:12]
        return resp.status, digest, prices


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--dry-run", action="store_true")
    args = parser.parse_args()

    today = dt.datetime.now(dt.timezone.utc).strftime("%Y-%m-%d")
    providers_path = DATA_DIR / "providers.json"
    changelog_path = DATA_DIR / "changelog.json"

    providers_data: dict[str, Any] = json.loads(providers_path.read_text(encoding="utf-8"))
    changelog: dict[str, Any] = json.loads(changelog_path.read_text(encoding="utf-8"))

    changes: list[dict[str, str]] = []
    summary_rows: list[str] = []
    total_with_url = 0
    valid_checked = 0

    for prov in providers_data.get("providers", []):
        url = prov.get("pricingUrl")
        if not url:
            continue
        total_with_url += 1
        try:
            status, digest, prices = fetch_price_fingerprint(url)
            prov["lastHttpStatus"] = status
            prov["priceTokenCount"] = len(prices)
            if len(prices) < 3:
                summary_rows.append(f"| `{prov['id']}` | HTTP {status} | {len(prices)} tokens (skipped JS/thin) |")
                print(f"[skip] {prov['id']}: HTTP {status}, only {len(prices)} price tokens (<3)")
                continue
            valid_checked += 1
            prov["lastVerified"] = today
            old_digest = prov.get("priceFingerprint")
            if old_digest and old_digest != digest:
                changes.append(
                    {
                        "date": today,
                        "type": "pricing_diff",
                        "title": f"{prov['name']} pricing page tokens changed",
                        "details": f"Detected updated public price tokens on {url} (HTTP {status}). Review tiers if needed.",
                    }
                )
            prov["priceFingerprint"] = digest
            summary_rows.append(f"| `{prov['id']}` | HTTP {status} | {len(prices)} tokens (`{digest}`) |")
            print(f"[ok] {prov['id']}: HTTP {status}, {len(prices)} price tokens ({digest})")
        except Exception as exc:
            prov["lastHttpStatus"] = 0
            summary_rows.append(f"| `{prov['id']}` | ERR | `{exc}` |")
            print(f"[warn] {prov['id']} ({url}): {exc}", file=sys.stderr)

    if valid_checked >= max(1, total_with_url // 2):
        providers_data["lastVerified"] = today

    step_summary = os.environ.get("GITHUB_STEP_SUMMARY")
    if step_summary:
        with open(step_summary, "a", encoding="utf-8") as fh:
            fh.write(f"### Pricing Sync ({today})\n\n| Provider | Status | Details |\n| :--- | :--- | :--- |\n")
            fh.write("\n".join(summary_rows) + f"\n\nValid: {valid_checked}/{total_with_url}, Changes: {len(changes)}\n")

    if args.dry_run:
        print(f"[dry-run] Validated {valid_checked}/{total_with_url} providers, {len(changes)} changes detected.")
        return 0

    if changes:
        entries = changelog.get("entries", [])
        changelog["entries"] = (changes + entries)[:50]
        changelog_path.write_text(json.dumps(changelog, indent=2) + "\n", encoding="utf-8")

    if total_with_url > 0:
        providers_path.write_text(json.dumps(providers_data, indent=2) + "\n", encoding="utf-8")

    print(f"Sync complete: valid={valid_checked}/{total_with_url}, changes={len(changes)}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
