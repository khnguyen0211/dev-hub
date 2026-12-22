"""The answers of 14 endpoints for one fixed project are the ones of the golden files (plan 009 D9.2)."""

import os

from tests.integration.conftest import Hub
from tests.integration.golden_support import ENDPOINTS, GOLDEN, masked, sample_history


async def test_the_answers_for_a_fixed_project_stay_as_they_are(hub: Hub) -> None:
    client = await sample_history(hub)
    different = []
    for name, (path, query) in ENDPOINTS.items():
        response = await client.get(path, params=query)
        assert response.status_code == 200, f"{name}: {response.text}"
        got, file = masked(response.json()), GOLDEN / f"{name}.json"
        if os.environ.get("DEVHUB_WRITE_GOLDEN") == "1":
            file.write_text(got, encoding="utf-8", newline="\n")
        elif got != file.read_text(encoding="utf-8"):
            different.append(f"--- {name}, now:\n{got}")
    assert not different, "\n".join(different)


async def test_every_golden_file_belongs_to_an_endpoint() -> None:
    assert {p.stem for p in GOLDEN.glob("*.json")} == set(ENDPOINTS)
