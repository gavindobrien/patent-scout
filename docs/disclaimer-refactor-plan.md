# Plan: Disclaimer refactor

Reconfirmed against the current file (not from memory) before planning — all seven `## Disclaimer` blocks use the identical heading string `## Disclaimer`, which matters for the strip logic below.

## 1. Where the dict lives

A new module-level constant in `agent.py`, placed near `build_main_system_prompt` (same file, since it's specific to the domain-keyed patentability pipeline, not shared with `agents_common.py`'s cross-tool definitions):

The original draft of this dict copied the instructional phrasing from each domain's prompt template verbatim (e.g. "State clearly this is..."), which is wrong — those words are directions to the model, not the sentence a reader should see in a memo. Appended as-is, every memo would literally end with "State clearly this is an automated preliminary screen..." addressed to nobody. Corrected below: each value is now the actual declarative disclaimer text.

```python
DOMAIN_DISCLAIMERS: dict[str, str] = {
    "mechanical": (
        "This is an automated preliminary screen, not legal advice. It is not "
        "a formal patentability or freedom-to-operate opinion, and it does not "
        "replace a search and opinion from a licensed patent attorney or agent."
    ),
    "electrical": (
        # currently byte-for-byte identical to "mechanical" in agent.py today
        "This is an automated preliminary screen, not legal advice. It is not "
        "a formal patentability or freedom-to-operate opinion, and it does not "
        "replace a search and opinion from a licensed patent attorney or agent."
    ),
    "chemical-process": (
        "This is an automated preliminary screen, not legal advice. It is not "
        "a formal patentability or freedom-to-operate opinion, and it does not "
        "replace a search and opinion from a licensed patent attorney or agent.\n\n"
        "This screen assesses PROCESS/METHOD novelty only — the reaction "
        "sequence, conditions, and catalyst choice. It does NOT perform "
        "chemical structural search and is NOT appropriate for assessing "
        "whether any compound or molecule involved is itself novel. A "
        "compound/molecule novelty question requires a structural database "
        "search (e.g. SciFinder, Reaxys, PubChem, CAS Registry) and a "
        "chemistry-specialist patent search, neither of which this pipeline "
        "performs."
    ),
    "software": (
        "This is an automated preliminary screen, not legal advice. It is not "
        "a formal patentability, eligibility, or freedom-to-operate opinion, "
        "and it does not replace a search and opinion from a licensed patent "
        "attorney or agent. §101 eligibility outcomes are highly sensitive to "
        "exact claim drafting in ways this screen cannot fully anticipate."
    ),
    "hybrid": (
        "This is an automated preliminary screen, not legal advice. It is not "
        "a formal patentability, eligibility, or freedom-to-operate opinion, "
        "and it does not replace a search and opinion from a licensed patent "
        "attorney or agent. §101 eligibility outcomes are highly sensitive to "
        "exact claim drafting in ways this screen cannot fully anticipate."
    ),
    "business-method": (
        "This is an automated preliminary screen, not legal advice. It is not "
        "a formal patentability, eligibility, or freedom-to-operate opinion, "
        "and it does not replace a search and opinion from a licensed patent "
        "attorney or agent. Business-method claims face heightened §101 "
        "eligibility risk post-Alice, and eligibility outcomes are highly "
        "sensitive to exact claim drafting in ways this screen cannot fully "
        "anticipate."
    ),
    "pharma": (
        "This is an automated preliminary screen, not legal advice, not a "
        "formal patentability or freedom-to-operate opinion, and does not "
        "replace a search and opinion from a licensed patent attorney or "
        "agent — for pharmaceutical inventions, that consultation is not "
        "optional, it is essential.\n\n"
        "Structural search coverage is partial, not comprehensive. This "
        "screen's structure-search step queries PubChem, a large public "
        "compound database — not a comprehensive registry of every compound "
        "ever disclosed. It does not guarantee coverage of compounds "
        "disclosed only in patent claims/examples that were never deposited, "
        "older or non-English literature, unpublished proprietary compounds, "
        "or very recent disclosures not yet indexed. A 'no similar compound "
        "found' result means exactly that — no match found IN PUBCHEM, in "
        "this search — and must never be read as 'this compound is novel.' "
        "True compound novelty requires a professional structural search "
        "across commercial databases (CAS SciFinder, Reaxys) by a trained "
        "searcher, which this tool does not perform.\n\n"
        "This is not a comprehensive pharma patent search. Even combined "
        "with general web/patent search, this screen has no access to "
        "chemistry-specific patent search tools a professional pharma "
        "search would use.\n\n"
        "Hatch-Waxman Act, FDA Orange Book listings, and patent term "
        "extension (PTE) are entirely OUT OF SCOPE. This tool does not "
        "check Orange Book status, does not assess ANDA/Paragraph IV "
        "exposure, does not consider patent term adjustment/extension, and "
        "says nothing about regulatory exclusivity. These require separate, "
        "specialized analysis.\n\n"
        "Treat this screen as a rough, partial-coverage starting point for "
        "a conversation with a patent attorney experienced in "
        "pharmaceutical chemistry — never as a compound novelty "
        "determination or a pharma strategy assessment."
    ),
}
```

Note on `pharma` specifically: its current prompt text (`agent.py:1249-1284`) is structured differently from the other six — the opening paragraph is already declarative in the source, but it's followed by an instruction line ("State explicitly and in full:") that wraps the rest in literal outer quotation marks, because in the prompt those quotes delimit a string the model is told to reproduce verbatim. Moving this into `DOMAIN_DISCLAIMERS`, that wrapper is dropped — the outer quote marks were a prompt-authoring artifact, not part of the disclaimer's own text, and keeping them would make every pharma memo literally start and end its Disclaimer section with a stray `"` character. The single quotes around `'no similar compound found'` and `'this compound is novel'` are preserved since those are genuinely part of the sentence, not the wrapper.

Keys must be exactly the seven strings in the `--domain` `choices=[...]` list (`agent.py:1878-1886`), since that list is CLAUDE.md's stated source of truth for valid domains. See §4 for how the test suite ties `DOMAIN_DISCLAIMERS.keys()` to that list directly, so the two can't silently drift apart — this is exactly the kind of place a future edit could add an eighth domain to argparse and forget the dict entry, or vice versa.

## 2. Strip-then-append logic

New function in `agent.py`, called only from `run_pipeline` (not from `execute_and_report`, which is shared with the three non-domain pipelines — see §3):

```python
DISCLAIMER_HEADING_RE = re.compile(r"^#{1,6}[ \t]*disclaimer\b.*", re.IGNORECASE | re.MULTILINE | re.DOTALL)

def apply_canonical_disclaimer(output_path: Path, domain: str) -> None:
    text = output_path.read_text(encoding="utf-8")
    match = DISCLAIMER_HEADING_RE.search(text)
    if match:
        console.print("  [yellow]Model wrote its own Disclaimer section despite instructions — stripping it.[/yellow]")
        text = text[:match.start()]
    text = text.rstrip() + "\n\n## Disclaimer\n" + DOMAIN_DISCLAIMERS[domain] + "\n"
    output_path.write_text(text, encoding="utf-8")
```

**Correction applied to the code, not the prose:** the previous pattern (`r"\n#{1,6}[ \t]*disclaimer\b.*"`, flags `IGNORECASE | DOTALL`) had no `^` and no `re.MULTILINE` — it relied on a literal `\n` character preceding the heading, which cannot match a heading positioned at offset 0 (start of string, no preceding newline). That's a real edge case, not just a style nit: if a Disclaimer heading were ever the very first thing in the file content passed to this function, the old pattern would silently fail to match it. The fixed pattern adds `^` and `re.MULTILINE`, so `^` matches both the start of the string and the position right after any `\n` — genuinely line-anchored, matching a heading whether it's the first line or the tenth. `re.DOTALL` is kept so `.` in the trailing `.*` still consumes newlines, i.e. the match still runs to end-of-string once the heading line is found.

Behavior on formatting the model might use:
- **Expected/common case, after the prompt no longer asks for it:** model ends the memo after Overall Assessment, no heading matches, `match` is `None`, canonical text is appended cleanly. No console warning.
- **Model writes `## Disclaimer` or `### Disclaimer` anyway** (habit — LLMs like adding disclaimers): regex is line-anchored (`^#{1,6}` at the start of any line, via `re.MULTILINE`) and requires "disclaimer" as the first word after the hashes, so it matches, truncates from there to EOF (safe because Disclaimer is specified as the memo's last section in every domain template), and the console warning fires — that warning is a deliberate signal that the "don't write your own" prompt instruction isn't being followed, useful for noticing prompt drift over time.
- **Model uses a non-heading format instead** — bold (`**Disclaimer**`), a differently worded heading (`## Legal Notice`), or folds disclaimer-like caveats into Overall Assessment prose with no separate section at all: **the regex will not match**, nothing is stripped, and the canonical text is appended after whatever the model wrote. This means a redundant, model-authored disclaimer-ish paragraph can persist in the final file, un-flagged. I'm not proposing to widen the regex to chase every possible phrasing — an open-ended "detect disclaimer-like prose" matcher is a different, much fuzzier problem (it starts to require its own classifier), and I'd rather have a narrow, predictable heading-based rule with a known gap than a loose one that occasionally eats real content. This gap is listed explicitly in §5, not silently absorbed into "handled."
- **False-positive guard:** the regex requires "disclaimer" as the literal first word of the heading text (not just present anywhere in a heading line), so a heading like `## Overall Assessment (see disclaimer notes below)` won't match and get wrongly truncated.

## 3. Which functions change

- **`build_main_system_prompt(domain)`** — all seven branches (the six `if domain == "...":` branches plus the unconditional fallthrough `return` for `mechanical`, confirmed structurally in the previous turn). In each, remove the `## Disclaimer\n   <text>` block from the "Structure it as:" memo template, and replace it with something like: `End the memo after ## Overall Assessment. Do not write your own "## Disclaimer" section — a standard one is appended automatically after you save the file.` This touches all seven, including the fallthrough — per the note that branch must not be skipped, since it's the one that actually serves `mechanical`.
- **New `DOMAIN_DISCLAIMERS` dict** — new constant, described above.
- **New `apply_canonical_disclaimer(output_path, domain)`** — new function, described above.
- **`run_pipeline(invention_text, output_path, domain)`** — one new call site, right after `execute_and_report(prompt, options, output_path)` and guarded by the same `output_path.exists()` check `execute_and_report` already does internally for its own reporting (so we don't try to post-process a file that was never written):

```python
    await execute_and_report(prompt, options, output_path)
    if output_path.exists():
        apply_canonical_disclaimer(output_path, domain)
```

- **`main()`** — gets one small, mechanical extraction: the parser construction currently lives inline in `main()`, built and immediately consumed by `parser.parse_args()` with no way to inspect it from outside. Pull the construction (everything from `parser = argparse.ArgumentParser(...)` through the final `parser.add_argument("--domain", ...)` call) into a new `build_arg_parser() -> argparse.ArgumentParser` that returns the parser without parsing anything, and have `main()` call `parser = build_arg_parser()` followed by `args = parser.parse_args()`. No CLI behavior changes — this exists purely so §4's test can inspect the real `--domain` choices instead of a second, driftable copy of the list. (This walks back the previous draft's claim that `main()` is unchanged — it isn't, though the change is additive/structural, not behavioral.)
- **Unchanged, explicitly:** `execute_and_report` (shared with `run_trend_scan`/`run_gap_finder`/`run_brainstorm`, none of which are domain-keyed or in scope here), `async_main()`, the argparse contents themselves (no new flags, no changed choices — this is a pure internal refactor, nothing user-facing changes except the memo's Disclaimer text becoming byte-identical across runs of the same domain), and the three non-`run_pipeline` pipelines' own prompt builders (`build_trend_system_prompt`, `build_gap_system_prompt`, `build_brainstorm_system_prompt`), which have their own "Search Notes & Limitations"-style sections that aren't part of this ask.
- **Why `encoding="utf-8"` explicitly, both read and write:** this codebase already hit a real Windows bug in this exact area — `044ea80`/`d287e41` ("Fix UnicodeEncodeError crash on Windows console output") — because `sys.stdout` defaults to cp1252 on Windows and chokes on characters like `→`/`§`/em-dash that this project's own prompts use throughout (including inside the disclaimer text itself, e.g. "§101"). `Path.read_text()`/`write_text()` have the same default-encoding trap on Windows (falls back to the locale encoding, not UTF-8), so an implicit-encoding read/write here would risk reintroducing the same class of bug on the very file whose content is guaranteed to contain non-ASCII characters.

## 4. Test asserting the canonical text appears verbatim

New `tests/test_disclaimer.py` (the only existing test file is `tests/test_console_encoding.py`, so this is a new, narrowly-scoped file, not an addition to an unrelated one):

The previous draft parametrized these tests over a hardcoded `ALL_DOMAINS` list — which is exactly the second, driftable copy of the domain list that §1 says to avoid. Corrected: pull the real choices from `build_arg_parser()` (§3) instead of retyping them.

```python
import pytest
from pathlib import Path
from agent import apply_canonical_disclaimer, DOMAIN_DISCLAIMERS, build_arg_parser


def _domain_choices():
    parser = build_arg_parser()
    domain_action = next(a for a in parser._actions if a.dest == "domain")
    return domain_action.choices


@pytest.mark.parametrize("domain", _domain_choices())
def test_appends_canonical_disclaimer_when_model_wrote_none(tmp_path, domain):
    p = tmp_path / "memo.md"
    p.write_text("## Overall Assessment\nSome analysis.\n", encoding="utf-8")
    apply_canonical_disclaimer(p, domain)
    result = p.read_text(encoding="utf-8")
    assert result.endswith("## Disclaimer\n" + DOMAIN_DISCLAIMERS[domain] + "\n")

@pytest.mark.parametrize("domain", _domain_choices())
def test_strips_model_authored_disclaimer_before_appending(tmp_path, domain):
    p = tmp_path / "memo.md"
    p.write_text(
        "## Overall Assessment\nSome analysis.\n\n"
        "## Disclaimer\nThe model's own improvised disclaimer text.\n",
        encoding="utf-8",
    )
    apply_canonical_disclaimer(p, domain)
    result = p.read_text(encoding="utf-8")
    assert "improvised" not in result
    assert result.endswith("## Disclaimer\n" + DOMAIN_DISCLAIMERS[domain] + "\n")

def test_every_domain_choice_has_a_disclaimer_entry():
    assert set(DOMAIN_DISCLAIMERS.keys()) == set(_domain_choices())
```

`_domain_choices()` reads `parser._actions` to find the `--domain` action and return its `choices` — this is the actual list argparse will enforce at the CLI, not a restatement of it. Worth flagging honestly: `_actions` is a leading-underscore, technically-private attribute of `ArgumentParser` — argparse has no fully public "get action by dest" accessor. It's extremely stable in practice (this is a common, widely-used pattern for introspecting parsers in tests), but it's still reaching past the public API, which is a real trade-off against the alternative (a hardcoded list) rather than a free win. I'd take that trade — the whole point of this test is to fail when the two lists diverge, and a hardcoded list can never do that by construction.

The third test is the direct regression guard for the fallthrough concern: it fails loudly if `mechanical` (or any domain) is ever missing from the dict, independent of whichever domain a developer happens to be thinking about when they touch this code next. The parametrization over the real argparse choices — not just `mechanical` and one `if`-branch domain, and not a copy-pasted list that could go stale — is what actually exercises the fallthrough case rather than assuming it behaves like the others.

## 5. What this does NOT fix

- **The strip is heuristic, not guaranteed.** It only catches a markdown heading literally starting with the word "Disclaimer" (1-6 `#`s). A model that writes bold text, a differently worded heading ("Legal Notice", "Important Caveats"), or folds disclaimer-like caveats into Overall Assessment prose instead of its own section will not be caught — the canonical text still gets appended, but a redundant/uncontrolled disclaimer-ish paragraph can persist elsewhere in the file. This is a known, disclosed gap, not a solved one.
- **Only the Disclaimer section becomes deterministic.** Element-by-Element Analysis, Overall Assessment, and Citation Verification remain fully model-authored prose — the actual substantive judgments in the memo are exactly as reliable (or unreliable) as before this change.
- **Doesn't touch `--trends`, `--gaps`, or `--brainstorm`.** Their prompt builders have their own limitations/caveats language (`Search Notes & Limitations`, `Next Steps & Caveats`) and aren't domain-keyed at all — deterministic-izing those would be a separate follow-on change with a different shape (no `domain` parameter to key off of).
- **Doesn't fix the correctness of the disclaimer text itself.** This guarantees byte-identical reproduction of whatever's in `DOMAIN_DISCLAIMERS`, not that the legal content is right — an error in the canonical string now reproduces 100% of the time instead of inconsistently, which is a trade of variance for correctness-of-the-source, not a guarantee of correctness.
- **Doesn't address the reasoning-layer/pretraining-knowledge issue or the citation-verifier scoping gap** raised earlier in the broader retrieval-refactor discussion — unrelated to this refactor, still open.
- **If the memo file was never written** (the existing `execute_and_report` "Expected output file was not found" case), there's nothing to post-process — that failure mode is unchanged.
- **`DISCLAIMER_HEADING_RE` (the runtime regex in `apply_canonical_disclaimer`) has the same indentation blind spot that the test suite was caught making, at implementation time, against the prompt template.** It's `r"^#{1,6}[ \t]*disclaimer\b.*"` — `^` requires the `#` to be the very first character on the line, with no tolerance for leading whitespace. This is fine for a real memo file, where markdown headings normally start at column 0, but it means an indented `   ## Disclaimer` in an actual saved memo — whether from unusual model formatting or copy/paste of indented text from somewhere — would not be matched, would not be stripped, and would end up duplicated alongside the canonical appended text instead of replaced by it. This was found empirically while proving the new `test_build_main_system_prompt_does_not_instruct_a_disclaimer_section` test was non-trivial: the first version of that test used this exact runtime regex against the (indented) prompt template text and silently failed to catch a reinserted `## Disclaimer` block, which is what exposed the blind spot. The test was fixed by defining its own, separately-anchored pattern (`PROMPT_DISCLAIMER_HEADING_RE` in `tests/test_disclaimer.py`, which tolerates leading whitespace) rather than changing `DISCLAIMER_HEADING_RE` itself — so the runtime function's blind spot for indented headings in real memo files is noted here, not fixed.
