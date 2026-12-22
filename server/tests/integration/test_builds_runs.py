"""S5–S7, S9, S11: builds record their revision, runs link to builds, log slices, pulls, overview."""

import hashlib

from tests.integration.conftest import Hub
from tests.integration.helpers import P, publish, push, push_run, standard_project

LOG = "\n".join(
    [f"09:00:{i:02d} INFO step {i}" for i in range(1, 40)]
    + [
        "09:01:00 ERROR BaseUpdate::ClearDisplay no ack",
        "09:01:02 WARN retry",
        "09:01:03 ERROR flash started while display on",
    ]
).encode()


async def test_build_records_revision_and_files(hub: Hub) -> None:
    _, dev, test, _, _ = await standard_project(hub)
    await push(dev, {"knowledge/flow.md": (b"# v1\n", None)})
    msi = b"MZ" + bytes(range(256)) * 50
    built = await publish(dev, "1.4.2-rc4", {"SampleSetup.msi": msi})
    assert built.status_code == 201, built.text
    body = built.json()
    assert body["revision"] == 1 and body["files"][0]["sha256"] == hashlib.sha256(msi).hexdigest()
    download = await test.get(f"{P}/builds/1.4.2-rc4/files/SampleSetup.msi")
    assert download.content == msi and download.headers["content-disposition"].startswith("attachment")
    duplicate = await publish(dev, "1.4.2-rc4", {"SampleSetup.msi": b"other"})
    assert duplicate.status_code == 409


async def test_run_links_build_counts_errors_and_slices(hub: Hub) -> None:
    _, dev, test, _, _ = await standard_project(hub)
    await publish(dev, "1.4.2-rc4", {"SampleSetup.msi": b"MZ-build"})
    run = await push_run(test, "rc4-bench-run", "1.4.2-rc4", {"bench.log": LOG, "screen.png": b"\x89PNG\x00\x01"})
    assert run.status_code == 201, run.text
    body = run.json()
    assert body["number"] == 1 and body["build"] == "1.4.2-rc4" and body["error_count"] == 2
    png = next(f for f in body["files"] if f["name"] == "screen.png")
    assert png["is_text"] is False
    grep = (await dev.get(f"{P}/runs/1/files/bench.log/lines", params={"grep": "error"})).json()
    assert [line["n"] for line in grep["lines"]] == [40, 42] and grep["total_lines"] == 42
    window = (await dev.get(f"{P}/runs/1/files/bench.log/lines", params={"from": 38, "limit": 3})).json()
    assert [line["n"] for line in window["lines"]] == [38, 39, 40] and window["next_from_line"] == 41
    unknown_build = await push_run(test, "x", "9.9.9", {"a.log": b"x"})
    assert unknown_build.status_code == 404


async def test_not_pulled_filter_and_pull_record(hub: Hub) -> None:
    _, dev, test, _, _ = await standard_project(hub)
    await push_run(test, "smoke", None, {"smoke.log": b"INFO ok\n"}, status="pass")
    assert len((await dev.get(f"{P}/runs", params={"not_pulled": True})).json()["runs"]) == 1
    await dev.get(f"{P}/runs/1/files/smoke.log")
    assert (await dev.get(f"{P}/runs", params={"not_pulled": True})).json()["runs"] == []
    assert (await dev.get(f"{P}/runs/1")).json()["pulled_by"] == ["An Tran @ dev-pc"]


async def test_a_pull_by_another_device_of_the_same_user_counts(hub: Hub) -> None:
    """FR-3: the usual case is one person with two devices, one that builds and one that tests."""
    an, dev, test, _, _ = await standard_project(hub)
    laptop, _ = await hub.device(an, "laptop")
    await push_run(dev, "mine", None, {"smoke.log": b"INFO ok\n"}, status="pass")

    async def waiting() -> list[int]:
        return [r["number"] for r in (await dev.get(f"{P}/runs", params={"not_pulled": True})).json()["runs"]]

    for reader in (dev, an):  # the device that pushed it, and the web: neither is a pull
        assert (await reader.get(f"{P}/runs/1/files/smoke.log")).status_code == 200
        assert (await reader.get(f"{P}/runs/1/files/smoke.log/lines")).status_code == 200
    assert await waiting() == [1]
    assert (await laptop.get(f"{P}/runs/1/files/smoke.log/lines")).status_code == 200
    assert await waiting() == []
    assert (await test.get(f"{P}/runs/1/files/smoke.log")).status_code == 200
    assert (await dev.get(f"{P}/runs/1")).json()["pulled_by"] == ["An Tran @ laptop", "Binh Le @ test-pc"]


async def test_overview_composes_lineage_and_readiness(hub: Hub) -> None:
    _, dev, test, _, _ = await standard_project(hub)
    await push(dev, {"knowledge/flow.md": (b"# v1\n", None)})
    await publish(dev, "1.4.2-rc4", {"SampleSetup.msi": b"MZ"})
    await push(dev, {"knowledge/flow.md": (b"# v2\n", 1)})
    await push_run(test, "rc4-bench-run", "1.4.2-rc4", {"bench.log": LOG})
    overview = (await dev.get(f"{P}/overview")).json()
    assert (overview["revision"], overview["build_count"], overview["run_count"]) == (2, 1, 1)
    assert overview["lineage"]["builds"] == [
        {"version": "1.4.2-rc4", "revision": 1, "created_at": overview["lineage"]["builds"][0]["created_at"]}
    ]
    states = {c["key"]: c["state"] for c in overview["readiness"]}
    assert states == {"files": "ok", "member": "ok", "build": "ok", "run": "ok", "unbuilt": "info"}
    builds = (await dev.get(f"{P}/builds")).json()
    assert builds[0]["run_count"] == 1 and builds[0]["error_count"] == 2 and builds[0]["failed_runs"] == 1
    detail = (await dev.get(f"{P}/builds/1.4.2-rc4")).json()
    assert detail["runs"][0]["name"] == "rc4-bench-run"
