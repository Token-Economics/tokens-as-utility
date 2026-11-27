#!/usr/bin/env python3
"""Download OpenRouter catalog + per-provider endpoints.

Writes:
  data/models.json          raw /api/v1/models payload
  data/endpoints.json       {model_id: endpoints payload}
  data/snapshot_meta.json   pull time and counts
"""
from __future__ import annotations

import json
import time
import urllib.request
from concurrent.futures import ThreadPoolExecutor, as_completed
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
DATA = ROOT / "data"
BASE = "https://openrouter.ai/api/v1"
UA = "Token-Economics/tokens-as-utility (research snapshot; parag@rigai.co)"


def get_json(url: str, retries: int = 4) -> dict:
    last = None
    for i in range(retries):
        try:
            req = urllib.request.Request(url, headers={"User-Agent": UA, "Accept": "application/json"})
            with urllib.request.urlopen(req, timeout=60) as resp:
                return json.loads(resp.read().decode("utf-8"))
        except Exception as e:
            last = e
            time.sleep(0.4 * (i + 1))
    raise RuntimeError(f"GET {url} failed: {last}")


def skip_model(m: dict) -> bool:
    mid = m.get("id") or ""
    if mid.startswith("~"):
        return True
    if ":batch" in mid or mid.endswith(":free"):
        return True
    return False


def main() -> None:
    DATA.mkdir(parents=True, exist_ok=True)
    pulled_at = datetime.now(timezone.utc).isoformat(timespec="seconds")
    catalog = get_json(f"{BASE}/models")
    models = catalog.get("data") or []
    (DATA / "models.json").write_text(json.dumps(catalog))
    targets = [m for m in models if not skip_model(m)]
    print(f"catalog={len(models)} fetch={len(targets)} at {pulled_at}")

    endpoints: dict[str, dict] = {}
    errors: list[str] = []

    def fetch_one(m: dict) -> tuple[str, dict | None, str | None]:
        mid = m["id"]
        url = f"{BASE}/models/{mid}/endpoints"
        try:
            return mid, get_json(url), None
        except Exception as e:
            return mid, None, str(e)

    with ThreadPoolExecutor(max_workers=12) as pool:
        futs = [pool.submit(fetch_one, m) for m in targets]
        done = 0
        for fut in as_completed(futs):
            mid, payload, err = fut.result()
            done += 1
            if err:
                errors.append(f"{mid}: {err}")
            else:
                endpoints[mid] = payload
            if done % 50 == 0 or done == len(targets):
                print(f"  endpoints {done}/{len(targets)}")

    (DATA / "endpoints.json").write_text(json.dumps(endpoints))
    meta = {
        "pulled_at_utc": pulled_at,
        "n_catalog": len(models),
        "n_fetched": len(targets),
        "n_endpoints_ok": len(endpoints),
        "errors": errors,
        "source": f"{BASE}/models",
        "blend_input_weight": 0.75,
        "blend_output_weight": 0.25,
    }
    (DATA / "snapshot_meta.json").write_text(json.dumps(meta, indent=2))
    print(f"wrote {DATA / 'endpoints.json'} models={len(endpoints)} errors={len(errors)}")


if __name__ == "__main__":
    main()
