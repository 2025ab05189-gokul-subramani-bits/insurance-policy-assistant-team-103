"""Create the single LMS submission ZIP (mandatory: one folder -> one ZIP).

    python scripts/package_submission.py            # strict: refuses if anything is missing
    python scripts/package_submission.py --draft    # builds anyway, marks the ZIP as DRAFT

What it does
1. Pre-flight checks (placeholders in team.json, report PDF present and up to date,
   screenshots, evidence, tests passing, git clean, tag `assignment-1`).
2. Generates CONTRIBUTIONS.md, AI_DECLARATIONS.md, STREAM_LINK.txt, GITHUB_LINK.txt
   from report/team.json, so report, repository and ZIP state the same facts.
3. Copies only git-tracked files (so .venv/, chroma_db/, .env never leak) plus the
   report PDF and screenshots into dist/Group_<ID>_A1_PhaseI/ and zips it.
"""
from __future__ import annotations

import argparse
import json
import re
import shutil
import subprocess
import zipfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
DIST = ROOT / "dist"
EXCLUDE_PREFIXES = ("report/build/", "report/vendor/", "dist/", ".claude/")
FORBIDDEN = re.compile(r"(^|/)(\.env$|\.venv/|chroma_db/|__pycache__/)")


def git(*args: str) -> str:
    return subprocess.run(["git", *args], cwd=ROOT, capture_output=True, text=True).stdout.strip()


def placeholder(s) -> bool:
    return isinstance(s, str) and "<" in s and ">" in s


def generate_docs(team: dict) -> None:
    m = team["members"]
    rows = "\n".join(
        f"| {x['name']} | {x['bits_id']} | {x['module']} | {x['files']} | {x['tests']} | "
        f"{x['experiment']}; {x['review']} | {x['commits']} | {x['video']} |" for x in m)
    (ROOT / "CONTRIBUTIONS.md").write_text(
        "# Contribution matrix\n\n_Generated from `report/team.json` by `scripts/package_submission.py`._\n\n"
        "| Member | BITS ID | Technical contribution | Owned files / functions | Tests owned | "
        "Experiment / review | Commit IDs | Video timestamp |\n|---|---|---|---|---|---|---|---|\n"
        + rows + "\n\n## Technical challenge resolved\n\n"
        + "\n".join(f"* **{x['name']}:** {x['challenge']}" for x in m) + "\n", encoding="utf-8")
    (ROOT / "AI_DECLARATIONS.md").write_text(
        "# Individual AI-use declarations\n\n"
        + "\n\n".join(f"## {x['name']} ({x['bits_id']})\n\n{x.get('ai_use', '')}\n\n"
                      "I declare that I understand, can explain and have executed the code credited to me, "
                      "and that the evidence for my part is authentic.\n\nSignature / date: ______________"
                      for x in m) + "\n", encoding="utf-8")
    (ROOT / "STREAM_LINK.txt").write_text(f"Microsoft Stream URL: {team['stream_url']}\n", encoding="utf-8")
    (ROOT / "GITHUB_LINK.txt").write_text(
        f"GitHub repository: {team['github_url']}\nPhase tag: assignment-1\n", encoding="utf-8")


def preflight(team: dict, pdf: Path | None) -> list[str]:
    problems = []
    for k in ("group_id", "github_url", "stream_url"):
        if placeholder(team[k]):
            problems.append(f"team.json: {k} is a placeholder")
    for x in team["members"]:
        for k in ("name", "bits_id", "commits", "video", "challenge", "ai_use"):
            if placeholder(x.get(k, "<missing>")):
                problems.append(f"team.json: member '{x['name']}' field '{k}' is a placeholder")
    if placeholder(team["ai_disclosure"][0]["changed_verified"]):
        problems.append("team.json: ai_disclosure.changed_verified is a placeholder")

    if not pdf:
        problems.append("report PDF missing — run: python scripts/build_report.py")
    else:
        newest_evidence = max(p.stat().st_mtime for p in (ROOT / "evidence").rglob("*") if p.is_file())
        newest_input = max(newest_evidence, (ROOT / "report" / "team.json").stat().st_mtime,
                           (ROOT / "report" / "report_template.md").stat().st_mtime)
        if pdf.stat().st_mtime < newest_input:
            problems.append("report PDF is older than evidence/team.json — rebuild it")

    shots = [p for p in (ROOT / "evidence" / "screenshots").glob("*") if p.suffix.lower() in (".png", ".jpg", ".jpeg")]
    if len(shots) < 3:
        problems.append(f"only {len(shots)} screenshot(s) in evidence/screenshots/ (add CLI, Streamlit, pytest)")
    for f in ["evidence/test_results.md", "evidence/test_results.txt", "evidence/retrieval_calibration.txt",
              *[f"evidence/transcripts/{c}.md" for c in ("UC1", "UC2", "UC3", "UC4", "UC5")]]:
        if not (ROOT / f).exists():
            problems.append(f"missing {f}")
    tr = (ROOT / "evidence" / "test_results.txt")
    if tr.exists() and re.search(r"\b\d+ failed\b", tr.read_text()):
        problems.append("evidence/test_results.txt contains failing tests")
    if "FAIL" in (ROOT / "evidence" / "test_results.md").read_text():
        problems.append("evidence/test_results.md contains FAIL rows (fine to submit if explained in report)")

    if git("status", "--porcelain", "--untracked-files=no"):
        problems.append("git has uncommitted changes — commit and push before packaging")
    if "assignment-1" not in git("tag", "--list", "assignment-1"):
        problems.append("git tag 'assignment-1' missing — run: git tag assignment-1 && git push --tags")
    authors = set(git("log", "--format=%ae").splitlines())
    if len(authors) < 4:
        problems.append(f"only {len(authors)} distinct commit author(s) — all four members must commit their own work")
    return problems


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--draft", action="store_true", help="package even if checks fail (NOT for submission)")
    args = ap.parse_args()

    team = json.loads((ROOT / "report" / "team.json").read_text())
    gid = re.sub(r"[^A-Za-z0-9_-]", "", team["group_id"]) or "ID"
    pdfs = sorted((ROOT / "report").glob("Group_*_A1_PhaseI_Report.pdf"))
    pdf = pdfs[-1] if pdfs else None

    generate_docs(team)
    problems = preflight(team, pdf)
    if problems:
        print("Pre-flight problems:")
        for p in problems:
            print("  ✗", p)
        if not args.draft:
            raise SystemExit("\nNot packaged. Fix the above (or use --draft for a practice ZIP).")

    name = f"Group_{gid}_A1_PhaseI" + ("_DRAFT" if problems else "")
    stage = DIST / name
    if stage.exists():
        shutil.rmtree(stage)
    stage.mkdir(parents=True)

    files = [f for f in git("ls-files").splitlines() if not f.startswith(EXCLUDE_PREFIXES)]
    files += ["CONTRIBUTIONS.md", "AI_DECLARATIONS.md", "STREAM_LINK.txt", "GITHUB_LINK.txt"]
    files += [str(p.relative_to(ROOT)) for p in (ROOT / "evidence" / "screenshots").glob("*") if p.is_file()]
    if pdf:
        files.append(str(pdf.relative_to(ROOT)))
    for f in sorted(set(files)):
        if FORBIDDEN.search(f):
            raise SystemExit(f"refusing to package forbidden path: {f}")
        src = ROOT / f
        if src.is_file():
            dst = stage / f
            dst.parent.mkdir(parents=True, exist_ok=True)
            shutil.copy2(src, dst)

    zpath = DIST / f"{name}.zip"
    with zipfile.ZipFile(zpath, "w", zipfile.ZIP_DEFLATED) as z:
        for p in sorted(stage.rglob("*")):
            if p.is_file():
                z.write(p, p.relative_to(DIST))
    n = sum(1 for p in stage.rglob("*") if p.is_file())
    print(f"\n{'DRAFT ' if problems else ''}ZIP created: {zpath.relative_to(ROOT)}  "
          f"({n} files, {zpath.stat().st_size // 1024} KB)")
    print("Upload this ONE file to the LMS." if not problems else "Draft only — do NOT upload.")


if __name__ == "__main__":
    main()
