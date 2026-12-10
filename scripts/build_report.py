"""Build the technical report PDF from real evidence.

    python scripts/build_report.py

Pipeline: report/report_template.md + report/team.json + evidence/* + source code
          -> report/build/report.md -> (pandoc) HTML -> (headless Chrome) PDF
Output:   report/Group_<ID>_A1_PhaseI_Report.pdf

Nothing in the report is typed by hand: transcripts, test tables, pytest output,
calibration numbers and code excerpts are pulled from the files produced by the
real runs (scripts/run_scenarios.py, pytest, scripts/calibrate_retrieval.py).
Re-run those first whenever the code changes.

Requires: pandoc, Google Chrome (or Chromium). Mermaid.js is downloaded once into
report/vendor/ to render the architecture diagrams.
"""
from __future__ import annotations

import ast
import html
import json
import re
import shutil
import statistics
import subprocess
import sys
import urllib.request
from datetime import datetime
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
REPORT = ROOT / "report"
BUILD = REPORT / "build"
VENDOR = REPORT / "vendor"
EVID = ROOT / "evidence"
MERMAID_URL = "https://cdnjs.cloudflare.com/ajax/libs/mermaid/10.9.1/mermaid.min.js"
CHROME_CANDIDATES = [
    "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome",
    "/Applications/Chromium.app/Contents/MacOS/Chromium",
    shutil.which("google-chrome") or "", shutil.which("chromium") or "",
]

warnings: list[str] = []


# ---------------------------------------------------------------- helpers
def read(p: Path) -> str:
    if not p.exists():
        raise SystemExit(f"[missing] {p.relative_to(ROOT)} — run the evidence scripts first (see README).")
    return p.read_text(encoding="utf-8")


def shift_headings(md: str, by: int, strip_h1: bool = False) -> str:
    out = []
    in_code = False
    for line in md.splitlines():
        if line.startswith("```"):
            in_code = not in_code
        if not in_code and re.match(r"^#{1,6} ", line):
            if strip_h1 and line.startswith("# "):
                continue
            line = "#" * by + line
        out.append(line)
    return "\n".join(out)


def code_excerpt(spec: str) -> str:
    """spec = 'path::Name' or 'path::Class.method' -> fenced code block with file/line reference."""
    path_s, name = spec.split("::")
    path = ROOT / path_s
    src = read(path)
    tree = ast.parse(src)
    parts = name.split(".")
    nodes = tree.body
    target = None
    for i, part in enumerate(parts):
        target = None
        for n in nodes:
            if isinstance(n, (ast.FunctionDef, ast.ClassDef, ast.AsyncFunctionDef)) and n.name == part:
                target = n
            elif isinstance(n, ast.Assign) and any(getattr(t, "id", None) == part for t in n.targets):
                target = n
        if target is None:
            raise SystemExit(f"[code] {name} not found in {path_s}")
        nodes = getattr(target, "body", [])
    start = target.lineno
    if getattr(target, "decorator_list", None):
        start = min(d.lineno for d in target.decorator_list)
    lines = src.splitlines()[start - 1:target.end_lineno]
    return (f"*`{path_s}` lines {start}–{target.end_lineno}*\n\n```python\n"
            + "\n".join(lines) + "\n```")


def transcripts(ids: str) -> str:
    blocks = []
    for cid in ids.split(","):
        md = read(EVID / "transcripts" / f"{cid.strip()}.md")
        blocks.append(shift_headings(md, 2))
    return "\n\n".join(blocks)


def nowrap(s: str) -> str:
    """Keep short identifiers (names, BITS IDs, timestamps) on one line in narrow table columns."""
    return f'<span style="white-space:nowrap">{s}</span>' if s and not is_placeholder(s) else s


def md_table(headers: list[str], rows: list[list[str]]) -> str:
    esc = lambda s: str(s).replace("|", "\\|").replace("\n", " ")
    out = ["| " + " | ".join(headers) + " |", "|" + "---|" * len(headers)]
    out += ["| " + " | ".join(esc(c) for c in r) + " |" for r in rows]
    return "\n".join(out)


def is_placeholder(s: str) -> bool:
    return "<" in str(s) and ">" in str(s)


def count_loc(paths) -> int:
    return sum(len([l for l in p.read_text().splitlines() if l.strip() and not l.strip().startswith("#")])
               for p in paths)


# ---------------------------------------------------------------- metrics
def metrics() -> dict:
    rows = [l for l in read(EVID / "test_results.md").splitlines() if l.startswith("| UC") or l.startswith("| NT")]
    parse = [[c.strip() for c in r.strip("|").split("|")] for r in rows]
    uc = [r for r in parse if r[0].startswith("UC")]
    nt = [r for r in parse if r[0].startswith("NT")]
    uc_cite = [r for r in uc if "→" in r[2]]
    s1_ok = sum(1 for r in uc_cite if r[4] == "PASS")
    answers = [r for r in parse if r[3].startswith("answer")]
    s2_ok = sum(1 for r in answers if "→" in r[3])
    s3_ok = sum(1 for r in nt if r[4] == "PASS")
    total_pass = sum(1 for r in parse if r[4] == "PASS")

    uc2 = read(EVID / "transcripts" / "UC2.md")
    s4 = "✅ yes — `Is there a waiting period for Maternity Benefit?`" \
        if "waiting period for Maternity Benefit" in uc2 else "❌ not observed"

    lat = []
    for f in (EVID / "transcripts").glob("*.md"):
        lat += [float(x) for x in re.findall(r"\| latency \| ([\d.]+) ms", f.read_text())]
    pct = lambda a, b: f"{a}/{b} ({100 * a / b:.0f} %)" if b else "n/a"
    return {
        "S1": pct(s1_ok, len(uc_cite)), "S2": pct(s2_ok, len(answers)), "S3": pct(s3_ok, len(nt)), "S4": s4,
        "MEDIAN_LATENCY": f"{statistics.median(lat):.1f}" if lat else "n/a",
        "PASS_SUMMARY": f"{total_pass}/{len(parse)} scenario turns passed "
                        f"({len(uc)} use-case turns, {len(nt)} negative/edge turns)",
    }


def pytest_summary() -> str:
    txt = read(EVID / "test_results.txt")
    keep = [l for l in txt.splitlines() if "PASSED" in l or "FAILED" in l or "ERROR" in l
            or re.search(r"=+ .*(passed|failed).* =+", l)]
    return "\n".join(keep)


# ---------------------------------------------------------------- team data
def team_sections(team: dict) -> dict:
    m = team["members"]
    members_table = md_table(
        ["#", "Name", "BITS ID", "Role"],
        [[i + 1, x["name"], x["bits_id"], "Coordinator" if x.get("coordinator") else "Member"]
         for i, x in enumerate(m)])

    digits = []
    for x in m:
        d = re.search(r"(\d{4})\D*$", x["bits_id"])
        digits.append(int(d.group(1)) if d else None)
    if None in digits:
        raise SystemExit("[team.json] every bits_id must end with 4 digits")
    total = sum(digits)
    p = total % 50 + 1
    if p != 27:
        warnings.append(f"Allotment computes to P{p:02d}, not P27 — check BITS IDs in team.json!")
    letters = "ABCD"
    allot = (f"Last four digits: " + ", ".join(f"{letters[i]} = {d}" for i, d in enumerate(digits)) + ".  \n"
             f"P = ((A + B + C + D) mod 50) + 1 = (({' + '.join(map(str, digits))}) mod 50) + 1 "
             f"= ({total:,} mod 50) + 1 = {total % 50} + 1 = **{p} → P{p:02d}**.")

    contrib = md_table(
        ["Member", "BITS ID", "Technical contribution", "Owned files / functions", "Tests owned",
         "Experiment / review", "Commit IDs", "Video timestamp"],
        [[nowrap(x["name"]), nowrap(x["bits_id"]), x["module"], x["files"], x["tests"],
          f'{x["experiment"]}; {x["review"]}', x["commits"], nowrap(x["video"])] for x in m])
    challenges = "\n".join(f"* **{x['name']}:** {x['challenge']}" for x in m)
    ai = md_table(["Tool", "Purpose", "Parts assisted / generated", "What the group changed, tested and verified"],
                  [[a["tool"], a["purpose"], a["parts"], a["changed_verified"]] for a in team["ai_disclosure"]])
    ai += "\n\n**Individual AI-use declarations**\n\n" + "\n".join(
        f"* **{x['name']}** ({x['bits_id']}): {x.get('ai_use', '')}" for x in m)
    for x in m:
        if is_placeholder(x.get("ai_use", "<missing>")):
            warnings.append(f"team.json: {x['name']} → 'ai_use' is still a placeholder")

    for label, val in [("group_id", team["group_id"]), ("github_url", team["github_url"]),
                       ("stream_url", team["stream_url"])]:
        if is_placeholder(val):
            warnings.append(f"team.json: {label} is still a placeholder")
    for x in m:
        for k in ("name", "bits_id", "commits", "video", "challenge"):
            if is_placeholder(x[k]):
                warnings.append(f"team.json: {x['name']} → '{k}' is still a placeholder")
    if is_placeholder(team["ai_disclosure"][0]["changed_verified"]):
        warnings.append("team.json: AI disclosure 'changed_verified' is still a placeholder")
    return {"MEMBERS_TABLE": members_table, "ALLOTMENT": allot, "CONTRIB_TABLE": contrib,
            "CHALLENGES": challenges, "AI_TABLE": ai}


def screenshots() -> str:
    """Embed every image in evidence/screenshots/ (sorted by file name; name becomes the caption)."""
    shots = sorted(p for p in (EVID / "screenshots").glob("*") if p.suffix.lower() in (".png", ".jpg", ".jpeg"))
    if not shots:
        warnings.append("no screenshots in evidence/screenshots/ (CLI --debug, Streamlit, pytest)")
        return "*No screenshots added yet — place PNG files in `evidence/screenshots/` and rebuild.*"
    out = []
    for p in shots:
        caption = re.sub(r"^\d+[_-]?", "", p.stem).replace("_", " ").replace("-", " ")
        out.append(f"![{caption}](../../evidence/screenshots/{p.name}){{width=100%}}\n\n*Figure: {caption}*")
    return "\n\n".join(out)


# ---------------------------------------------------------------- render
def render_markdown(team: dict) -> str:
    md = read(REPORT / "report_template.md")
    src = list((ROOT / "src" / "insurebot").glob("*.py"))
    tests = list((ROOT / "tests").glob("*.py"))
    simple = {
        "COURSE": team["course"], "GROUP_ID": team["group_id"], "GITHUB_URL": team["github_url"],
        "STREAM_URL": team["stream_url"], "BUILD_DATE": datetime.now().strftime("%d %b %Y"),
        "LOC": str(count_loc(src)), "TEST_LOC": str(count_loc(tests)),
        "ARCHITECTURE": shift_headings(read(ROOT / "docs" / "architecture.md"), 1, strip_h1=True),
        "PYTEST": pytest_summary(), "SCREENSHOTS": screenshots(),
        **metrics(), **team_sections(team),
    }
    md = re.sub(r"\{\{CODE:([^}]+)\}\}", lambda m: code_excerpt(m.group(1)), md)
    md = re.sub(r"\{\{TRANSCRIPTS:([^}]+)\}\}", lambda m: transcripts(m.group(1)), md)

    def file_inc(m):
        path, _, opt = m.group(1).partition("|")
        text = read(ROOT / path).rstrip()
        return shift_headings(text, 1, strip_h1=True) if opt == "strip_h1" else text
    md = re.sub(r"\{\{FILE:([^}]+)\}\}", file_inc, md)
    for k, v in simple.items():
        md = md.replace("{{" + k + "}}", v)
    left = re.findall(r"\{\{[A-Z_0-9:]+\}\}", md)
    if left:
        raise SystemExit(f"[template] unresolved placeholders: {left}")
    return md


CSS = """
@page { size: A4; margin: 16mm 14mm 16mm 14mm; }
@page wide { size: A4 landscape; margin: 12mm 12mm 12mm 12mm; }
.wide { page: wide; }
body { font-family: -apple-system, 'Helvetica Neue', Arial, sans-serif; font-size: 10.5pt; line-height: 1.45;
       color: #1d1d1f; max-width: 100%; }
h1 { font-size: 17pt; border-bottom: 2px solid #1f4e79; padding-bottom: 4px; color: #1f4e79;
     page-break-before: always; margin-top: 0; }
h2 { font-size: 13.5pt; color: #1f4e79; margin-top: 18px; }
h3 { font-size: 12pt; margin-top: 14px; } h4 { font-size: 11pt; margin-top: 12px; }
.cover h1 { page-break-before: avoid; font-size: 26pt; border: none; margin-top: 40mm; }
.cover h2 { font-size: 15pt; color: #444; }
.cover { page-break-after: always; }
table { border-collapse: collapse; width: 100%; margin: 8px 0 12px; font-size: 8.8pt; page-break-inside: auto; }
th, td { border: 1px solid #c8c8c8; padding: 4px 6px; vertical-align: top; text-align: left; overflow-wrap: anywhere; }
th { background: #eaf1f8; } tr { page-break-inside: avoid; }
code { font-family: Menlo, Consolas, monospace; font-size: 8.6pt; background: #f4f4f4; padding: 0 2px; }
pre { background: #f6f8fa; border: 1px solid #ddd; padding: 8px; font-size: 8pt; line-height: 1.35;
      white-space: pre-wrap; word-break: break-word; page-break-inside: auto; }
pre code { background: none; padding: 0; }
pre.mermaid { background: #fff; border: 1px solid #ccc; text-align: center; page-break-inside: avoid; }
pre.mermaid svg { max-width: 100%; max-height: 250mm; height: auto; }
"""


def to_html(md: str) -> str:
    # mermaid fences -> <pre class="mermaid"> (escaped so <br/> survives as mermaid text)
    md = re.sub(r"```mermaid\n(.*?)```",
                lambda m: f'<pre class="mermaid">{html.escape(m.group(1))}</pre>', md, flags=re.S)
    if not shutil.which("pandoc"):
        raise SystemExit("pandoc not found — install with `brew install pandoc`")
    body = subprocess.run(["pandoc", "-f", "markdown", "-t", "html5"], input=md, text=True,
                          capture_output=True, check=True).stdout
    VENDOR.mkdir(parents=True, exist_ok=True)
    js = VENDOR / "mermaid.min.js"
    if not js.exists():
        print("downloading mermaid.min.js (one-time) ...")
        urllib.request.urlretrieve(MERMAID_URL, js)
    return f"""<!doctype html><html><head><meta charset="utf-8"><title>P27 Report</title>
<style>{CSS}</style><script src="../vendor/mermaid.min.js"></script></head><body>{body}
<script>mermaid.initialize({{startOnLoad: false, theme: 'neutral', flowchart: {{useMaxWidth: true, nodeSpacing: 18, rankSpacing: 22, padding: 6}}, themeVariables: {{fontSize: '15px'}}}});
mermaid.run().then(() => document.body.setAttribute('data-done', '1'));</script></body></html>"""


def to_pdf(html_path: Path, pdf_path: Path) -> None:
    chrome = next((c for c in CHROME_CANDIDATES if c and Path(c).exists()), None)
    if not chrome:
        raise SystemExit("Chrome/Chromium not found — open report/build/report.html and 'Print → Save as PDF'.")
    subprocess.run([chrome, "--headless=new", "--disable-gpu", "--no-pdf-header-footer",
                    "--allow-file-access-from-files", "--virtual-time-budget=20000",
                    f"--print-to-pdf={pdf_path}", html_path.as_uri()],
                   check=True, capture_output=True)


def main() -> None:
    team = json.loads(read(REPORT / "team.json"))
    BUILD.mkdir(parents=True, exist_ok=True)
    md = render_markdown(team)
    (BUILD / "report.md").write_text(md, encoding="utf-8")
    html_path = BUILD / "report.html"
    html_path.write_text(to_html(md), encoding="utf-8")
    gid = re.sub(r"[^A-Za-z0-9_-]", "", team["group_id"]) or "ID"
    pdf = REPORT / f"Group_{gid}_A1_PhaseI_Report.pdf"
    for old in REPORT.glob("Group_*_A1_PhaseI_Report.pdf"):
        old.unlink()
    to_pdf(html_path, pdf)
    print(f"PDF written: {pdf.relative_to(ROOT)}  ({pdf.stat().st_size // 1024} KB)")
    if warnings:
        print("\n⚠️  NOT READY TO SUBMIT — fix these, then rebuild:")
        for w in warnings:
            print("   -", w)
        sys.exit(2)


if __name__ == "__main__":
    main()
