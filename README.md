# 👻 Browser Ghost

An autonomous web agent that controls a real browser (clicking, scrolling, typing, reading pages) to complete tasks from plain-English instructions, plus an **evaluation harness** that measures how reliably it actually works.

![Demo of the agent navigating a website on its own](assets/demo.gif)

Built with [Browser-Use](https://github.com/browser-use/browser-use) (CDP browser control + LLM), Google Gemini, and Python.

---

## Results

The agent was evaluated on **20 auto-generated tasks** across 5 categories of [books.toscrape.com](https://books.toscrape.com) (a sandbox site built for automation practice), each graded against deterministic ground truth. Each setup was run twice.

| Setup | Runs | Pass rate per run | Mean pass rate | Visual correct | Avg time per task | Crashes |
|---|---|---|---|---|---|---|
| baseline | 2 | 95%, 90% | 92.5% | 8/10 | 60.7s | 1 |
| rating_tool | 2 | 100%, 100% | 100.0% | 10/10 | 39.2s | 0 |

*Generated automatically by `compare.py`. Model: `gemini-3.5-flash-lite`, fallback: `gemini-3.1-flash-lite`.*

**Takeaway:** giving the agent a small deterministic tool for reading star ratings fixed its only systematic error and made it ~35% faster, consistently across repeated runs. (20 tasks × 2 runs is a small sample, so these numbers show a consistent trend rather than statistical proof.)

---

## Features

- **Autonomous browsing:** the agent navigates, clicks, paginates and reads pages on its own in Microsoft Edge.
- **Structured output:** answers are returned as validated JSON (Pydantic schemas), not free text.
- **Observability:** every run can save a step-by-step history, a replay GIF, and a summary (steps, time, errors).
- **Human-in-the-loop:** before irreversible actions (like submitting a form), the agent must ask for approval in the terminal. Tested with both "yes" and "no".
- **Model fallback:** if the main model fails or hits a rate limit, the agent automatically switches to a backup model.
- **Domain allowlist:** a hard guardrail that physically prevents the browser from leaving approved sites.
- **Eval harness:** auto-generated ground truth, automatic grading, per-skill scores, crash tracking, re-grading, and experiment comparison.

---

## How the evaluation works

```mermaid
flowchart LR
    GT["ground_truth.py<br/>(requests + BeautifulSoup,<br/>no AI)"] --> T["tasks.json<br/>20 questions + answers"]
    T --> R["run_evals.py"]
    R --> A["Browser-Use Agent"]
    A <--> L["Gemini 3.5 Flash Lite<br/>(fallback: 3.1 Flash Lite)"]
    A <--> B["Edge, headless<br/>domain allowlist"]
    A <--> RT["rating_tool.py<br/>(optional)"]
    R --> C["checker.py<br/>grades answers"]
    C --> REP["evals/report_*.json"]
    REP --> CMP["compare.py"]
    CMP --> RES["evals/RESULTS.md"]
```

1. **`ground_truth.py`** scrapes the site with plain HTTP requests (no AI, no browser) and generates questions with known correct answers. Questions are skipped if they could have more than one right answer (for example, two books tied for most expensive).
2. **`run_evals.py`** gives each question to the agent in a fresh headless browser, records its answer, steps, time and any crash, then writes a timestamped report.
3. **`checker.py`** grades answers (numbers are parsed from text, including number words like "Five"; titles are matched case-insensitively).
4. **`rescore.py`** re-grades a saved report with the current checker, at zero API cost.
5. **`compare.py`** re-grades every report and builds the results table above.

Tasks are tagged by skill: **compare** (cheapest / most expensive), **count** (number of books, including multi-page categories), and **visual** (reading star ratings).

---

## Key findings

These are the most useful things I learned while building this, mostly about evaluating agents rather than building them.

**1. My grader was wrong before my agent was.**
The first 20-task run showed 0/5 on visual questions. Inspecting the raw answers showed the agent was answering "Five" while my checker only parsed digits. After fixing the checker and re-grading the saved answers, the score went from 75% to 95% with zero extra API calls. Lesson: validate the evaluation before trusting it, and always save raw outputs.

**2. Separate "agent was wrong" from "system crashed".**
Early runs had tasks that ended with 0 steps. They weren't wrong answers; the browser never started because the previous one hadn't fully closed. I added crash tracking with reasons, excluded crashes from step/time averages (they were silently dragging them down), and added a pause between tasks. Crashes went from 2 in 5 tasks to 1 in the next 80.

**3. Some errors are systematic, not random.**
The agent misread the rating of the same book (*Sharp Objects*, 4 stars → "3") in three separate runs. A systematic error has a cause you can target, which led to the rating tool.

**4. Hybrid beats pure vision for exact data.**
`rating_tool.py` lets the agent read the rating directly from the page's HTML instead of counting star images. The agent still finds the right book on its own; the tool only does the precise extraction. Visual accuracy went from 8/10 to 10/10 and average task time dropped ~35%. Trade-off: the tool is site-specific. It also only accepts `books.toscrape.com` URLs, so the AI can't make it fetch arbitrary pages.

**5. Don't trust the agent's report about itself.**
While testing the domain allowlist, the agent claimed it had successfully opened a blocked site. The browser's URL history showed it never left the allowed domain. The guardrail worked; the agent's self-report was a hallucination. This is why grading is done against ground truth and logs, never against what the agent says it did.

**6. One test isn't proof (for debugging either).**
I initially blamed the domain allowlist for a browser startup failure because it was the last thing I changed. Re-testing later showed the allowlist worked fine; the failure was an intermittent startup timeout that happened to coincide.

---

## Project structure

| File | What it does |
|---|---|
| `agent.py` | Single-task demo: structured output, replay GIF, run history and summary saved to `runs/` |
| `approval_agent.py` | Human-in-the-loop demo: fills a test form and asks for terminal approval before submitting |
| `ground_truth.py` | Deterministic scraper that generates `tasks.json` |
| `run_evals.py` | Runs the eval suite (toggle `USE_RATING_TOOL` to switch experiments) |
| `checker.py` | Grading logic shared by all eval scripts |
| `rating_tool.py` | Custom agent tool that reads a book's rating from the page HTML |
| `rescore.py` | Re-grades a saved report with the current checker |
| `compare.py` | Builds the results table from all reports |
| `fence_test.py` | Checks that the domain allowlist blocks off-limits sites |
| `evals/` | Eval reports and `RESULTS.md` |

---

## Setup

Requirements: Python 3.11+, [uv](https://docs.astral.sh/uv/), Microsoft Edge (or another Chromium-based browser), and a [Google AI Studio](https://aistudio.google.com) API key.

```bash
git clone https://github.com/veevijesh/browser-ghost.git
cd browser-ghost
uv sync
```

Create a `.env` file in the project root:

```
GOOGLE_API_KEY=your-key-here
```

The scripts use Edge on Windows. On another system, change the `EDGE` path (or the `executable_path` argument) to your browser's location.

## Usage

```bash
uv run agent.py              # single task demo
uv run approval_agent.py     # human-in-the-loop demo (type yes/no when asked)
uv run ground_truth.py       # regenerate tasks.json
uv run run_evals.py          # run the eval suite (~20-25 min)
uv run rescore.py            # re-grade the latest report
uv run compare.py            # rebuild the results table
```

---

## Limitations

- **Sandbox site:** tested only on books.toscrape.com, which is stable and bot-friendly. Real sites add logins, CAPTCHAs, bot detection and layout changes.
- **Small sample:** 20 tasks and 2 runs per setup. Results show a consistent trend, not statistical significance.
- **Shared blind spot:** the ground-truth scraper and the rating tool read ratings the same way, so a bug in that method could affect both. Mitigated by spot-checking answers by hand.
- **Soft vs hard guardrails:** the approval step relies on the agent choosing to call the approval tool (a soft guardrail). The domain allowlist is enforced by the browser (a hard guardrail).
- **Free-tier limits:** runs are paced to stay within Gemini's free-tier rate limits, which makes the suite slower than it needs to be.
- **Windows-specific paths** in the current scripts.

## Tech stack

Python · Browser-Use 0.13.1 · Chrome DevTools Protocol · Google Gemini (3.5 Flash Lite / 3.1 Flash Lite) · Pydantic · requests · BeautifulSoup · uv