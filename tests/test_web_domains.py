import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent.parent))

from fastapi.testclient import TestClient

import agent
from web.app import app

client = TestClient(app)


def test_index_serves_html():
    response = client.get("/")
    assert response.status_code == 200
    assert "Patent Scout" in response.text


def test_domains_match_agent_source_of_truth():
    response = client.get("/api/domains")
    assert response.status_code == 200
    payload = response.json()

    assert [d["value"] for d in payload] == agent.VALID_DOMAINS
    for entry in payload:
        assert entry["label"] == agent.DOMAIN_LABELS[entry["value"]]
        assert entry["checklist"] == agent.INTERVIEW_CHECKLIST


def test_hybrid_domain_has_extra_notes_software_does_not_have():
    response = client.get("/api/domains")
    payload = {d["value"]: d for d in response.json()}

    assert len(payload["hybrid"]["extra_notes"]) > len(payload["software"]["extra_notes"])
    assert payload["mechanical"]["extra_notes"] == []
