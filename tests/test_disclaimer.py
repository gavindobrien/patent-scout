import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent.parent))

import pytest

from agent import (
    apply_canonical_disclaimer,
    build_main_system_prompt,
    DOMAIN_DISCLAIMERS,
    VALID_DOMAINS,
)

PROMPT_DISCLAIMER_HEADING_RE = re.compile(
    r"^[ \t]*#{1,6}[ \t]*disclaimer\b.*", re.IGNORECASE | re.MULTILINE | re.DOTALL
)


@pytest.mark.parametrize("domain", VALID_DOMAINS)
def test_appends_canonical_disclaimer_when_model_wrote_none(tmp_path, domain):
    p = tmp_path / "memo.md"
    p.write_text("## Overall Assessment\nSome analysis.\n", encoding="utf-8")
    apply_canonical_disclaimer(p, domain)
    result = p.read_text(encoding="utf-8")
    assert result.endswith("## Disclaimer\n" + DOMAIN_DISCLAIMERS[domain] + "\n")


@pytest.mark.parametrize("domain", VALID_DOMAINS)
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
    assert set(DOMAIN_DISCLAIMERS.keys()) == set(VALID_DOMAINS)


@pytest.mark.parametrize("domain", VALID_DOMAINS)
def test_build_main_system_prompt_does_not_instruct_a_disclaimer_section(domain):
    prompt = build_main_system_prompt(domain)
    assert PROMPT_DISCLAIMER_HEADING_RE.search(prompt) is None
