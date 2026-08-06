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
