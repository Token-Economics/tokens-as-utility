#!/usr/bin/env python3
"""Turn the OpenRouter snapshot into LaTeX macros and tables."""
from __future__ import annotations

import csv
import json
import math
from collections import Counter
from datetime import datetime
from pathlib import Path
from statistics import median

ROOT = Path(__file__).resolve().parents[1]
DATA = ROOT / "data"
GEN = ROOT / "generated"

BLEND_IN = 0.75
BLEND_OUT = 0.25
# Open-weight heuristic: Hugging Face id, or a known open family even if HF is blank.
OPEN_PREFIXES = (
    "meta-llama/",
    "qwen/",
    "deepseek/",
    "mistralai/",
    "google/gemma",
    "openai/gpt-oss",
    "z-ai/glm",
    "moonshotai/kimi",
    "01-ai/",
    "nousresearch/",
    "huggingfaceh4/",
    "microsoft/phi",
    "nvidia/",
    "allenai/",
    "cohere/command-r",
    "x-ai/grok",  # not always open; exclude below
)


def fnum(x: float, digits: int = 1) -> str:
    return f"{x:.{digits}f}"


def tex_escape(s: str) -> str:
    return (
        s.replace("\\", "\\textbackslash{}")
        .replace("&", "\\&")
        .replace("%", "\\%")
        .replace("_", "\\_")
        .replace("#", "\\#")
    )


def usd_per_m(p: str | float | None) -> float | None:
    if p is None or p == "":
        return None
    try:
        v = float(p)
    except (TypeError, ValueError):
        return None
    if not math.isfinite(v) or v < 0:
        return None
    return v * 1_000_000.0


def blended(prompt: float, completion: float) -> float:
    return BLEND_IN * prompt + BLEND_OUT * completion


def is_open_weight(model: dict) -> bool:
    hf = (model.get("hugging_face_id") or "").strip()
    if hf:
        return True
    mid = model.get("id") or ""
    if mid.startswith("openai/gpt-oss"):
        return True
    if mid.startswith("x-ai/"):
        return False
    if mid.startswith(("deepseek/", "qwen/", "meta-llama/", "mistralai/", "z-ai/", "moonshotai/")):
        return True
    return False


def load() -> tuple[list[dict], dict, dict]:
    catalog = json.loads((DATA / "models.json").read_text())
    models = catalog.get("data") or []
    endpoints = json.loads((DATA / "endpoints.json").read_text())
    meta = json.loads((DATA / "snapshot_meta.json").read_text())
    return models, endpoints, meta


def paid_rows(ep_payload: dict) -> list[dict]:
    data = ep_payload.get("data") or {}
    rows = []
    for ep in data.get("endpoints") or []:
        pr = usd_per_m((ep.get("pricing") or {}).get("prompt"))
        co = usd_per_m((ep.get("pricing") or {}).get("completion"))
        if pr is None or co is None:
            continue
        if pr <= 0 and co <= 0:
            continue  # free tier: would explode ratios
        b = blended(pr, co)
        if b <= 0:
            continue
        rows.append(
            {
                "provider": ep.get("provider_name") or "",
                "tag": ep.get("tag") or "",
                "quantization": ep.get("quantization") or "",
                "context_length": ep.get("context_length"),
                "prompt_per_m": pr,
                "completion_per_m": co,
                "blended_per_m": b,
                "uptime_1d": ep.get("uptime_last_1d"),
                "status": ep.get("status"),
            }
        )
    return rows


def main() -> None:
    GEN.mkdir(parents=True, exist_ok=True)
    models, endpoints, meta = load()
    by_id = {m["id"]: m for m in models}

    records = []
    endpoint_csv = []
    for mid, payload in endpoints.items():
        m = by_id.get(mid) or {}
        rows = paid_rows(payload)
        for r in rows:
            endpoint_csv.append({"model_id": mid, **r})
        if not rows:
            continue
        prices = [r["blended_per_m"] for r in rows]
        prompts = [r["prompt_per_m"] for r in rows]
        lo, hi = min(prices), max(prices)
        spread = hi / lo if lo > 0 else float("nan")
        records.append(
            {
                "id": mid,
                "name": m.get("name") or mid,
                "open": is_open_weight(m),
                "hf": (m.get("hugging_face_id") or "").strip(),
                "n_endpoints": len(rows),
                "n_providers": len({r["provider"] for r in rows}),
                "n_quant": len({r["quantization"] for r in rows if r["quantization"]}),
                "min_blend": lo,
                "max_blend": hi,
                "spread": spread,
                "min_prompt": min(prompts),
                "max_prompt": max(prompts),
                "prompt_spread": (max(prompts) / min(prompts)) if min(prompts) > 0 else float("nan"),
            }
        )

    open_recs = [r for r in records if r["open"]]
    open3 = [r for r in open_recs if r["n_endpoints"] >= 3]
    open20 = [r for r in open_recs if r["n_endpoints"] >= 20]
    all3 = [r for r in records if r["n_endpoints"] >= 3]

    spreads3 = sorted(r["spread"] for r in open3)
    med_spread = median(spreads3) if spreads3 else float("nan")
    p90_spread = spreads3[int(0.9 * (len(spreads3) - 1))] if spreads3 else float("nan")

    top = sorted(open20, key=lambda r: r["spread"], reverse=True)[:10]

    llama = next((r for r in records if r["id"] == "meta-llama/llama-3.3-70b-instruct"), None)

    def spread_on(rows, pred) -> float | None:
        sub = [r for r in rows if pred(r)]
        if len(sub) < 2:
            return None
        prices = [r["blended_per_m"] for r in sub]
        lo, hi = min(prices), max(prices)
        return hi / lo if lo > 0 else None

    # Robustness: drop speed-tier tags; keep a single quantization.
    def not_speed(r: dict) -> bool:
        t = (r["tag"] or "").lower() + " " + (r["provider"] or "").lower()
        return not any(k in t for k in ("fast", "ultra", "nitro", "turbo"))

    robust_spreads = []
    fp8_spreads = []
    for rec in open3:
        rows = [r for r in endpoint_csv if r["model_id"] == rec["id"]]
        s = spread_on(rows, not_speed)
        if s is not None and sum(1 for r in rows if not_speed(r)) >= 3:
            robust_spreads.append(s)
        s8 = spread_on(rows, lambda r: (r["quantization"] or "").lower() in {"fp8", "float8"} and not_speed(r))
        n8 = sum(1 for r in rows if (r["quantization"] or "").lower() in {"fp8", "float8"} and not_speed(r))
        if s8 is not None and n8 >= 3:
            fp8_spreads.append(s8)

    med_robust = median(robust_spreads) if robust_spreads else float("nan")
    med_fp8 = median(fp8_spreads) if fp8_spreads else float("nan")
    n_spread_ge2 = sum(1 for r in open3 if r["spread"] >= 2)
    n_spread_ge5 = sum(1 for r in open3 if r["spread"] >= 5)
    n_spread_ge10 = sum(1 for r in open3 if r["spread"] >= 10)

    flash1017_rows = [r for r in endpoint_csv if r["model_id"] == "deepseek/deepseek-v4.1-flash-1017"]
    flash1017_fp8 = spread_on(
        flash1017_rows,
        lambda r: (r["quantization"] or "").lower() in {"fp8", "float8"} and not_speed(r),
    )
    flash1017_n_fp8 = sum(
        1
        for r in flash1017_rows
        if (r["quantization"] or "").lower() in {"fp8", "float8"} and not_speed(r)
    )

    n_catalog = len(models)
    n_open = sum(1 for m in models if is_open_weight(m) and not (m["id"].startswith("~") or ":batch" in m["id"]))
    n_closed = n_catalog - n_open

    pulled = meta.get("pulled_at_utc", "")
    try:
        dt = datetime.fromisoformat(pulled.replace("Z", "+00:00"))
        pulled_human = dt.strftime("%B %-d, %Y, %H:%M UTC")
    except Exception:
        pulled_human = pulled

    # Llama 3.3 70B prompt range if present
    llama_prompt_lo = llama_prompt_hi = llama_prompt_lo_prov = llama_prompt_hi_prov = ""
    if llama:
        llama_eps = [r for r in endpoint_csv if r["model_id"] == llama["id"]]
        if llama_eps:
            lo_row = min(llama_eps, key=lambda r: r["prompt_per_m"])
            hi_row = max(llama_eps, key=lambda r: r["prompt_per_m"])
            llama_prompt_lo = fnum(lo_row["prompt_per_m"], 2)
            llama_prompt_hi = fnum(hi_row["prompt_per_m"], 2)
            llama_prompt_lo_prov = lo_row["provider"]
            llama_prompt_hi_prov = hi_row["provider"]

    macros = {
        "SnapUTC": pulled.replace("_", "\\_"),
        "SnapHuman": pulled_human,
        "NCatalog": str(n_catalog),
        "NFetched": str(meta.get("n_fetched", len(endpoints))),
        "NEndpointModels": str(len(records)),
        "NOpenWeight": str(n_open),
        "NOpenThree": str(len(open3)),
        "NOpenTwenty": str(len(open20)),
        "NAllThree": str(len(all3)),
        "MedSpread": fnum(med_spread, 1),
        "PNinetySpread": fnum(p90_spread, 1),
        "MaxSpread": fnum(max((r["spread"] for r in open20), default=float("nan")), 1),
        "MaxSpreadName": tex_escape(top[0]["name"].split(":")[-1].strip()) if top else "",
        "MaxSpreadN": str(top[0]["n_endpoints"]) if top else "0",
        "LlamaPromptLo": llama_prompt_lo or "---",
        "LlamaPromptHi": llama_prompt_hi or "---",
        "LlamaPromptLoProv": tex_escape(llama_prompt_lo_prov or "---"),
        "LlamaPromptHiProv": tex_escape(llama_prompt_hi_prov or "---"),
        "LlamaSpread": fnum(llama["spread"], 1) if llama else "---",
        "LlamaN": str(llama["n_endpoints"]) if llama else "0",
        "BlendIn": "3",
        "BlendOut": "1",
        "MedSpreadRobust": fnum(med_robust, 1),
        "NRobust": str(len(robust_spreads)),
        "MedSpreadFpEight": fnum(med_fp8, 1),
        "NFpEight": str(len(fp8_spreads)),
        "NSpreadGeTwo": str(n_spread_ge2),
        "NSpreadGeFive": str(n_spread_ge5),
        "NSpreadGeTen": str(n_spread_ge10),
        "FlashFpEightSpread": fnum(flash1017_fp8, 1) if flash1017_fp8 else "---",
        "FlashFpEightN": str(flash1017_n_fp8),
        "FlashMinBlend": fnum(top[0]["min_blend"], 3) if top else "---",
        "FlashMaxBlend": fnum(top[0]["max_blend"], 3) if top else "---",
    }

    GEN.mkdir(parents=True, exist_ok=True)
    lines = ["% generated by experiments/analyze.py — do not edit\n"]
    for k, v in macros.items():
        lines.append(f"\\newcommand{{\\{k}}}{{{v}}}\n")
    (GEN / "stats.tex").write_text("".join(lines))

    # Top-spread table (open-weight, 20+ endpoints)
    tbl = [
        "\\begin{tabular}{lrrr}\n",
        "\\toprule\n",
        "Model & Endpoints & Spread ($p_{\\max}/p_{\\min}$) & Min blended \\\\\n",
        "\\midrule\n",
    ]
    for r in top:
        short = r["name"].split(":")[-1].strip()
        tbl.append(
            f"{tex_escape(short)} & {r['n_endpoints']} & {r['spread']:.1f}$\\times$ & "
            f"\\${r['min_blend']:.3f} \\\\\n"
        )
    tbl += ["\\bottomrule\n", "\\end{tabular}\n"]
    (GEN / "table_top_spread.tex").write_text("".join(tbl))

    # Compact JSON + CSV for the paper artifact
    (DATA / "model_spreads.json").write_text(json.dumps(records, indent=2))
    with (DATA / "endpoints.csv").open("w", newline="") as f:
        w = csv.DictWriter(
            f,
            fieldnames=[
                "model_id",
                "provider",
                "tag",
                "quantization",
                "context_length",
                "prompt_per_m",
                "completion_per_m",
                "blended_per_m",
                "uptime_1d",
                "status",
            ],
        )
        w.writeheader()
        w.writerows(endpoint_csv)

    print(f"open-weight with >=3 endpoints: {len(open3)}")
    print(f"median spread: {med_spread:.2f}x")
    print(f"open-weight with >=20 endpoints: {len(open20)}")
    for r in top:
        print(f"  {r['spread']:.1f}x  n={r['n_endpoints']:3d}  {r['name']}")
    if llama:
        print(f"llama 3.3 70B spread {llama['spread']:.1f}x n={llama['n_endpoints']}")
        print(f"  prompt ${llama_prompt_lo}/M ({llama_prompt_lo_prov}) to ${llama_prompt_hi}/M ({llama_prompt_hi_prov})")
    print(f"median spread drop-speed n={len(robust_spreads)}: {med_robust:.2f}x")
    print(f"median spread fp8+drop-speed n={len(fp8_spreads)}: {med_fp8:.2f}x")
    print(f"share >=2/5/10x: {n_spread_ge2}/{n_spread_ge5}/{n_spread_ge10} of {len(open3)}")
    print(f"flash-1017 fp8 no-speed: {flash1017_fp8} n={flash1017_n_fp8}")


if __name__ == "__main__":
    main()
