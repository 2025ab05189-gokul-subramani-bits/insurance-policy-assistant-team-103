"""Execute all use cases + negative tests against the REAL application and save
unedited transcripts to evidence/transcripts/ (D3/D4 evidence).

    python scripts/run_scenarios.py
"""
from __future__ import annotations

import sys
from datetime import datetime
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from insurebot.config import SETTINGS            # noqa: E402
from insurebot.dialogue import InsuranceAssistant  # noqa: E402
from insurebot.scenarios import USE_CASES, NEGATIVE_TESTS  # noqa: E402

OUT = ROOT / "evidence" / "transcripts"


def run(case: dict, bot: InsuranceAssistant) -> tuple[str, bool, list]:
    bot.reset()
    lines = [f"# {case['id']} — {case['title']}",
             f"_Run: {datetime.now():%Y-%m-%d %H:%M:%S} · backend: {SETTINGS.llm_backend} · "
             f"session: {bot.state.session_id}_  ",
             f"_Lessons: {case.get('lessons', 'negative/edge test')}_\n"]
    all_ok, rows = True, []
    for i, turn in enumerate(case["turns"], 1):
        r = bot.respond(turn["user"])
        t = r.trace
        ok = r.intent == turn["intent"] and (
            "cite" not in turn or (r.citations and r.citations[0] == turn["cite"]))
        all_ok &= ok
        expected = turn["intent"] + (f" → {turn['cite']}" if "cite" in turn else "")
        actual = r.intent + (f" → {r.citations[0]}" if r.citations else "")
        rows.append(f"| {case['id']}.{i} | {turn['user'].strip() or '(blank)'} | {expected} | {actual} "
                    f"| {'PASS' if ok else 'FAIL'} | `transcripts/{case['id']}.md` |")
        lines += [f"## Turn {i}", f"**User:** {turn['user']!r}\n",
                  "**Bot:**\n", "```text", r.text, "```",
                  "| field | value |", "|---|---|",
                  f"| intent | `{r.intent}` (expected `{turn['intent']}`) |",
                  f"| citations | `{r.citations}` (expected first `{turn.get('cite', '-')}`) |",
                  f"| retrieval query | `{t.get('retrieval_query', '-')}` |",
                  f"| top hits (clause, hybrid score) | `{t.get('hits') or t.get('candidates') or '-'}` |",
                  f"| state before → after (active_policy) | "
                  f"`{t['state_before']['active_policy']}` → `{t['state_after']['active_policy']}` |",
                  f"| last_topic after | `{t['state_after']['last_topic']}` |",
                  f"| generator | `{t.get('backend', '-')}` {t.get('generator_notes') or ''} |",
                  f"| latency | {t['latency_ms']} ms |",
                  f"| result | **{'PASS' if ok else 'FAIL'}** |\n"]
    return "\n".join(lines), all_ok, rows


def main() -> None:
    OUT.mkdir(parents=True, exist_ok=True)
    bot = InsuranceAssistant()
    summary = []
    table = ["| Test ID | Input (context = earlier turns of same ID) | Expected | Actual | Result | Evidence |",
             "|---|---|---|---|---|---|"]
    for case in USE_CASES + NEGATIVE_TESTS:
        md, ok, rows = run(case, bot)
        table += rows
        (OUT / f"{case['id']}.md").write_text(md, encoding="utf-8")
        summary.append(f"{case['id']:4} {'PASS' if ok else 'FAIL'}  {case['title']}")
        print(summary[-1])
    (OUT / "SUMMARY.txt").write_text("\n".join(summary) + "\n", encoding="utf-8")
    (ROOT / "evidence" / "test_results.md").write_text(
        f"# Scenario test results — {datetime.now():%Y-%m-%d %H:%M}, backend `{SETTINGS.llm_backend}`\n\n"
        + "\n".join(table) + "\n", encoding="utf-8")


if __name__ == "__main__":
    main()
