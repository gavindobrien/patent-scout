# Known gaps

Deliberate design decisions that are worth revisiting later — not bugs, not
oversights, but lines drawn that may not hold up as the tool sees more real
inventions.

## 2026-08-06 — No §101 screen for firmware-heavy electrical inventions

`run_pipeline` in `agent.py` only adds the `section-101-screen` subagent when
`domain in ("software", "hybrid", "business-method")` (`agent.py:1703-1704`).
`electrical` is not in that list — an electrical invention runs the
novelty/obviousness path alone, with no eligibility screen at all, regardless
of what the invention actually contains.

This is a deliberate line: circuit topology, component arrangement, and
signal-processing method are treated as squarely non-abstract, the same way
`mechanical` and `chemical-process` are, and CLAUDE.md documents this
explicitly ("`mechanical`, `electrical`, and `chemical-process` run a
novelty/obviousness screen only, with no §101 screen").

But it's a line worth revisiting: a real `electrical` invention can be mostly
or entirely firmware/control logic running on generic hardware — an embedded
control algorithm, a signal-processing method implemented as code rather than
discrete circuit elements. That kind of invention is exactly the shape Alice/
Mayo eligibility risk attaches to, the same as a `software`-domain element
would be screened for, but under the current routing it never reaches
`section-101-screen` at all, purely because the user picked `--domain
electrical` rather than `--domain hybrid` or `--domain software`. The gap
isn't in the eligibility analysis itself — it's that domain selection alone
decides whether that analysis happens, with no check on whether the
invention's actual content (firmware/control logic vs. discrete circuit
hardware) matches the assumption baked into that domain's routing.

## 2026-08-08 — Separating retrieval from memorization in evals

Design decisions for the eval harness, recorded for later implementation.
None of this is built yet — no `run_eval.py`, no scoring logic exists at the
time of this entry. This section exists so the reasoning isn't lost between
now and whenever the harness is actually implemented.

The underlying problem, established earlier in this project's own design
discussion: a pipeline built on an LLM may already "know" a patent's
prosecution history from pretraining, independent of whatever its search
tools actually retrieve during a run. An eval built from real granted
patents can't tell "the pipeline found this" apart from "the model already
knew this" unless the harness is deliberately built to separate the two.

The principle underneath all four decisions below: a model can produce the
right answer without doing the work, and the output looks identical either
way — so the eval has to measure the work, not just the answer.

Four decisions toward that:

1. **Transcript check.** When scoring a run, check whether each patent
   number cited in the memo actually appeared in a search result captured
   in that run's logs, versus being produced with no supporting search
   result behind it at all. Cited-and-retrieved vs. cited-but-never-searched
   is a distinction the run logs already contain enough to observe — no new
   instrumentation required, just a scoring-time check across the existing
   transcript. Residual gap: this cannot catch a model that already knows
   the answer and simply writes a search query well-crafted enough to
   surface it — that still looks like a legitimate retrieval in the
   transcript, even though the query itself was reverse-engineered from
   memorized knowledge rather than honest exploration.

2. **Search-off control run.** Run each case twice: once normally, once
   with search tools disabled entirely. The search-off result establishes a
   per-case contamination floor — if the pipeline names the actual blocking
   art even with no search capability at all, that case's search-on result
   proves nothing about retrieval quality, since the same answer was
   available from memory alone. The delta between the two runs, not the
   search-on result in isolation, is the real measurement of what retrieval
   is contributing. Cost note: this doubles the run cost of every case in
   the harness, since each one now requires two full pipeline executions
   instead of one.

3. **The "novel" case bucket is contamination-immune, and should be built
   first.** Memorization cannot help produce a correct null result here —
   there is no blocking reference to recall, so a model "knowing" the
   patent's history has nothing useful to recall toward a clean answer. The
   bucket's failure mode runs the opposite direction: a false positive,
   inventing a blocker that doesn't actually apply. Because this bucket
   doesn't need either the transcript check or the search-off control to be
   trustworthy, it's the clean half of the eval and the part that can be
   built and start producing signal before decisions 1 and 2 are
   implemented.

4. **Case selection should hunt failures, not confirmations.** Prefer
   cases likely to break the pipeline over cases likely to look good:
   blocking art described in different terminology than the invention's own
   phrasing; foreign or non-patent prior art; obscure art from small or
   unfamiliar assignees; older art in fields where terminology has since
   drifted. Clean, famous, well-documented cases are the easiest to find and
   the least informative to run — they're also the most likely to be exactly
   what the model already has memorized, compounding the contamination
   problem decisions 1–2 exist to address rather than testing around it.
