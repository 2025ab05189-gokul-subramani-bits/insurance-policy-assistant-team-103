# Step-by-step: from this repo to the LMS ZIP

`R` = repo root, `~/claude-projects/insurance-policy-assistant`. Do the steps in order.

## Day 1 — set up and understand (all 4 members)
1. **Get the code**
   ```bash
   cd ~/claude-projects/insurance-policy-assistant && git merge phase1-implementation
   source .venv/bin/activate && pip install -e .
   python -m insurebot.ingest && pytest -v          # expect 20 passed
   ```
2. **Agree on modules** (split in `report/team.json`): M1 ingest, M2 retriever, M3 generator, M4 dialogue/guardrails/UI.
3. **Each member reads `LEARNING_GUIDE.md`** and their own module until they can answer the viva questions there.

## Day 2–4 — make it yours (each member, own laptop and GitHub account)
4. **Create the GitHub repo** (coordinator): an empty private repo; add the 3 teammates and the faculty as collaborators.
   ```bash
   git remote add origin https://github.com/<you>/insurance-policy-assistant.git
   git push -u origin main
   ```
5. **Each member rewrites and customises their own module** (rename things, restructure, add one improvement of their
   own), then commits **from their own account**:
   ```bash
   git config user.name "<Your Name>"; git config user.email "<your github email>"
   git checkout -b m2-retriever        # own branch
   # ... edit your files ...
   pytest -v                           # must stay green
   git commit -am "M2: <what you changed>" && git push -u origin m2-retriever
   ```
   Open a PR; **another member reviews it** (that is your "cross-module review" evidence), then merge it.
   Ideas for an own improvement: M1 add a 4th synthetic policy; M2 fix the "tyre puncture" miss (synonyms);
   M3 run LLM mode (step 6); M4 rewrite "and the limit?"-style follow-ups.
6. **LLM mode evidence (M3):**
   ```bash
   brew install ollama && ollama serve &   # separate terminal
   ollama pull qwen2.5:1.5b-instruct
   LLM_BACKEND=openai_compat python scripts/run_scenarios.py
   ```
   Save the output as `evidence/transcripts_llm/`, then rerun once with the default (extractive) backend.

## Day 5 — evidence
7. **Regenerate all evidence** from the final code:
   ```bash
   python -m insurebot.ingest
   python scripts/run_scenarios.py
   python scripts/calibrate_retrieval.py > evidence/retrieval_calibration.txt
   pytest -v -p no:warnings > evidence/test_results.txt
   ```
   If your changes alter results, update the numbers quoted in `report/report_template.md` §4.2 and §6.5.
8. **Screenshots** (≥ 3) into `evidence/screenshots/` with ordered names, e.g.
   `01_cli_debug_UC2.png`, `02_streamlit_state_panel.png`, `03_pytest_20_passed.png`, `04_github_commits.png`.
   (macOS: Cmd+Shift+4. Run `python -m insurebot.cli --debug` and `streamlit run src/insurebot/web.py`.)
9. **Commit and push** everything, then tag:
   ```bash
   git add -A && git commit -m "Final Phase I evidence" && git push
   git tag assignment-1 && git push --tags
   ```

## Day 6 — video (12–20 min, all 4 on screen/voice)
10. Suggested script (≈ 4 min each):
    * 0:00 Coordinator: problem, P27 allotment calculation, architecture diagram, repository layout, app startup.
    * M1: `ingest.py` → run `python -m insurebot.ingest`; explain clause chunking; show the chunking test.
    * M2: `retriever.py` → `--debug` scores; calibration table; the NT3 fix.
    * M3: `generator.py` → citations, citation validator, LLM mode + fallback test.
    * M4: `dialogue.py` → UC2 (follow-up "that"), UC3 (clarification), NT1/NT4 guardrails, Streamlit state panel.
    * Each member: **"one challenge I solved"**.
11. Upload to **Microsoft Stream**; share it with faculty (institutional access); open the link in a private
    window to test. Write the timestamps down.

## Day 7 — report and ZIP
12. **Fill in `report/team.json`**: group ID, names, BITS IDs, GitHub and Stream URLs, real commit SHAs
    (`git log --author="<name>" --oneline`), video timestamps, each member's challenge and `ai_use`, and the group
    `ai_disclosure.changed_verified`.
13. **Build the PDF**
    ```bash
    python scripts/build_report.py      # → report/Group_<ID>_A1_PhaseI_Report.pdf
    ```
    It must finish **without** the "NOT READY" list. Open the PDF and read all of it: every member must agree with
    every sentence (edit `report/report_template.md` in your own words, then rebuild).
14. **Package**
    ```bash
    python scripts/package_submission.py       # generates CONTRIBUTIONS.md, AI_DECLARATIONS.md, link files
    git add -A && git commit -m "Submission docs" && git push    # if it reported uncommitted changes
    python scripts/package_submission.py       # → dist/Group_<ID>_A1_PhaseI.zip
    ```
    It refuses to build if anything is missing; `--draft` makes a practice ZIP only.
15. Print `AI_DECLARATIONS.md`, have each member sign it, scan it into the ZIP folder if required, and upload
    **only the single ZIP** to the LMS before the deadline.
