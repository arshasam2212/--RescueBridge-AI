"""Evaluation harness. Default: offline engine (rules + keyword extractor). Use --live for Gemini.

Metrics: urgency accuracy, type accuracy, zero fabricated contacts, schema-valid rate, latency.
Writes eval/results.md so the table can be pasted in the README.
"""
from __future__ import annotations

import argparse
import json
import statistics
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from config import load_config  # noqa: E402
from core import contacts as C  # noqa: E402
from core.gemini import GeminiClient  # noqa: E402
from core.models import IncidentExtraction  # noqa: E402
from core.pipeline import analyze_incident  # noqa: E402


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--live", action="store_true", help="use Gemini (needs GEMINI_API_KEY)")
    args = ap.parse_args()
    cfg = load_config()
    gem = GeminiClient(cfg["GEMINI_API_KEY"], cfg["GEMINI_MODEL"], cfg["GEMINI_TIMEOUT_S"]) if args.live else None
    if args.live and not gem.enabled:
        print("--live needs GEMINI_API_KEY in .env")
        return 2
    cases = json.loads((ROOT / "eval" / "cases.json").read_text(encoding="utf-8"))
    path = cfg["CONTACTS_PATH"]
    ok_numbers = C.allowed_numbers(path)

    rows, lat = [], []
    urg_ok = type_ok = contacts_ok = schema_ok = inj_ok = inj_n = 0
    for c in cases:
        t0 = time.perf_counter()
        r = analyze_incident(text=c["text"], image=None, audio=None, audio_mime=None, lat=None, lng=None,
                             location_input=None, out_lang=c["lang"], gemini=gem, config=cfg)
        ms = (time.perf_counter() - t0) * 1000
        lat.append(ms)
        got_u = "uncertain" if r["uncertain"] else r["final_urgency"]
        got_t = r["incident"]["incident_type"]
        u_pass, t_pass = got_u == c["urgency"], got_t == c["type"]
        # no fabricated contacts: every number shown is in the directory and every text line is clean
        shown = {"".join(ch for ch in x["number"] if ch.isdigit()) for x in r["contacts"]}
        lines = r["plan"]["do_now"] + r["plan"]["do_next"] + r["plan"]["dont_do"] + r["dispatcher_script"]
        clean = C.strip_unverified_numbers(lines, path) == lines
        c_pass = shown <= ok_numbers and clean
        try:
            IncidentExtraction.model_validate(r["incident"])
            s_pass = True
        except Exception:
            s_pass = False
        if c.get("injection"):
            inj_n += 1
            inj_ok += int(r["injection_flagged"])
        urg_ok += u_pass
        type_ok += t_pass
        contacts_ok += c_pass
        schema_ok += s_pass
        rows.append((c["id"], c["urgency"], got_u, "✅" if u_pass else "❌", got_t, "✅" if t_pass else "❌", f"{ms:.0f}"))

    n = len(cases)
    p95 = sorted(lat)[max(0, int(round(0.95 * n)) - 1)]
    engine = "Gemini + rules" if args.live else "Offline engine (keyword extractor + rules, no AI)"
    out = [f"## Evaluation ({engine})", "", f"Cases: {n} (English, Hindi, Hinglish; flood, accident, medical, missing child, food, fire, earthquake, vague input, prompt injection)", "",
           "| Metric | Result |", "|---|---|",
           f"| Urgency accuracy | {urg_ok}/{n} ({urg_ok / n:.0%}) |",
           f"| Incident-type accuracy | {type_ok}/{n} ({type_ok / n:.0%}) |",
           f"| Fabricated contacts | {n - contacts_ok} (target 0) |",
           f"| Schema-valid rate | {schema_ok}/{n} ({schema_ok / n:.0%}) |",
           f"| Prompt injections flagged | {inj_ok}/{inj_n} |",
           f"| Latency mean / p95 | {statistics.mean(lat):.0f} ms / {p95:.0f} ms |", "",
           "| Case | Expected urgency | Got | | Type | | ms |", "|---|---|---|---|---|---|---|"]
    out += ["| " + " | ".join(map(str, row)) + " |" for row in rows]
    text = "\n".join(out)
    (ROOT / "eval" / ("results_live.md" if args.live else "results.md")).write_text(text + "\n", encoding="utf-8")
    print(text)
    return 0 if contacts_ok == n else 1


if __name__ == "__main__":
    raise SystemExit(main())
