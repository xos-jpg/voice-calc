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
    checked = 0

    for prov in providers_data.get("providers", []):
        url = prov.get("pricingUrl")
        if not url:
            continue
        try:
            status, digest, prices = fetch_price_fingerprint(url)
            checked += 1
            old_digest = prov.get("priceFingerprint")
            if old_digest and old_digest != digest and prices:
                changes.append(
                    {
                        "date": today,
                        "type": "pricing_diff",
                        "title": f"{prov['name']} pricing page tokens changed",
                        "details": f"Detected updated public price tokens on {url} (HTTP {status}). Review tiers if needed.",
                    }
                )
            prov["priceFingerprint"] = digest
            print(f"[ok] {prov['id']}: HTTP {status}, {len(prices)} price tokens ({digest})")
        except Exception as exc:
            print(f"[warn] {prov['id']} ({url}): {exc}", file=sys.stderr)

    if checked > 0:
        providers_data["lastVerified"] = today

    if args.dry_run:
        print(f"[dry-run] Checked {checked} providers, {len(changes)} changes detected.")
        return 0

    if changes:
        entries = changelog.get("entries", [])
        changelog["entries"] = (changes + entries)[:50]
        changelog_path.write_text(json.dumps(changelog, indent=2) + "\n", encoding="utf-8")

    if checked > 0:
        providers_path.write_text(json.dumps(providers_data, indent=2) + "\n", encoding="utf-8")

    print(f"Sync complete: checked={checked}, changes={len(changes)}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
