"""Issue #248 (A22.7.5, A22.13 "Bundle"): provenance.json, method.md and cite.md of the bundle.

Built from the synthetic fixture run and its register, offline. The two Markdown files are read
by the same claim-word rules as the fixtures (A22.3.6)."""

from __future__ import annotations

import json
import re
import shutil
from pathlib import Path

from app.core.hunts.bundle_provenance import (
    BUNDLE_FILES,
    ExternalQuery,
    Sources,
    build_bundle_files,
    pinned_version,
    used_releases,
    write_bundle_files,
)
from tests.test_hunt_fixtures import CLAIMS, HUNTS_DIR, REGISTER, _load

RUN = _load(HUNTS_DIR / "run.json")
ROOT = HUNTS_DIR.parents[2]

# A small synthetic query log: the run record holds none (Q-535).
QUERIES = [
    ExternalQuery(
        url="https://example.org/fixture/tap",
        params={"query": "SELECT 1", "format": "votable"},
        fetched_at="2026-11-17T08:02:00Z",
        cache_key="fixture-tap-0002",
        hunt="runaways",
    ),
    ExternalQuery(
        url="https://example.org/fixture/sia",
        params={"pos": "150,2", "size": 1.6},
        fetched_at="2026-11-17T08:01:00Z",
        cache_key="fixture-sia-0001",
    ),
]


def _files() -> dict[str, str]:
    return {n: b.decode("utf-8") for n, b in build_bundle_files(RUN, REGISTER, QUERIES).items()}


def test_three_files_are_built() -> None:
    assert tuple(_files()) == BUNDLE_FILES


def test_method_names_every_release_and_version() -> None:
    method = _files()["method.md"]
    for release in used_releases(RUN, REGISTER):
        assert release in method
    for hunt in RUN["hunts"]:
        assert f"Hunt version: {hunt['version']} " in method
        assert hunt["id"] in method
    assert RUN["software"]["app"] in method and RUN["software"]["python"] in method
    assert f"Seed {RUN['seed']}." in method


def test_failed_and_not_covered_hunts_read_as_such() -> None:
    method = _files()["method.md"]
    assert "This hunt failed (hunt:slow_movers:archive:tess)" in method
    assert "It gave no result" in method
    assert "did not cover the patch" in method
    assert "Synthetic fixture: no real data was read" in method


def test_claim_words_are_absent_from_both_markdown_files() -> None:
    for name in ("method.md", "cite.md"):
        text = _files()[name]
        for pattern in CLAIMS:
            assert not re.search(pattern, text, re.IGNORECASE), (name, pattern)


def test_two_builds_are_byte_identical_and_written_files_match(tmp_path: Path) -> None:
    first = build_bundle_files(RUN, REGISTER, QUERIES)
    assert first == build_bundle_files(RUN, REGISTER, list(reversed(QUERIES)))
    for path in write_bundle_files(RUN, REGISTER, tmp_path / "b", QUERIES):
        data = path.read_bytes()
        assert data == first[path.name]
        assert data.endswith(b"\n") and not data.endswith(b"\n\n") and b"\r" not in data


def test_provenance_records_run_software_queries_and_cache_keys() -> None:
    prov = json.loads(_files()["provenance.json"])
    assert prov["run_id"] == RUN["run_id"] and prov["seed"] == RUN["seed"]
    for key in ("app", "python", "packages"):
        assert prov["software"][key] == RUN["software"][key]
    assert prov["software"]["pinned"]["astropy"] == pinned_version("astropy")
    assert [q["fetched_at"] for q in prov["external_queries"]] == sorted(
        q.fetched_at for q in QUERIES
    )
    assert prov["external_queries"][1]["params"] == {"format": "votable", "query": "SELECT 1"}
    assert prov["cache_keys"] == ["fixture-sia-0001", "fixture-tap-0002"]
    assert all(h["synthetic"] for h in prov["hunts"])


def test_a_missing_query_log_is_listed() -> None:
    prov = json.loads(build_bundle_files(RUN, REGISTER)["provenance.json"].decode())
    assert prov["external_queries"] == []
    assert any("no external query log" in m for m in prov["missing"])


def test_a_reference_without_a_doi_is_left_out_and_listed() -> None:
    cite = _files()["cite.md"]
    prov = json.loads(_files()["provenance.json"])
    assert "## Not cited" in cite
    listed = cite.split("## Not cited")[1]
    assert "Chen et al. 2020" in listed and "no DOI in the repo" in listed
    assert "Chen et al. 2020" not in cite.split("## Not cited")[0]
    assert "ZTF DR24: no acknowledgement text or DOI in the repo" in listed
    assert any("astroquery" in m for m in prov["missing"])
    assert any("Chen et al. 2020" in m for m in prov["missing"])


def test_cited_papers_and_acknowledgements_come_from_the_repo() -> None:
    cite = _files()["cite.md"]
    notice = (ROOT / "NOTICE.md").read_text(encoding="utf-8")
    cff = (ROOT / "CITATION.cff").read_text(encoding="utf-8")
    archives = _load(Path(__file__).parents[1] / "assets" / "hunts" / "archives.json")
    for text in archives["acknowledgements"].values():
        assert text in notice
    for text in ("Gaia", "SPHEREx", "NASA/IPAC Infrared Science Archive"):
        assert text in cite
    for rel in archives["releases"].values():
        for doi in rel["papers"]:
            assert doi in cff
        for item in rel["datasets"]:
            assert item["doi"] in notice
    for doi in re.findall(r"doi:(10\.\S+?)(?=[ ,)]|$)", cite.split("## Not cited")[0]):
        assert doi in cff or doi in notice
    assert "Odysseus" in cite and "BSD-3-Clause" in cite
    assert f"astropy {pinned_version('astropy')} (pinned in uv.lock)" in cite


def test_an_unknown_hunt_is_listed_and_never_builds_a_path() -> None:
    run = json.loads(json.dumps(RUN))
    run["hunts"].append({**run["hunts"][0], "id": "../../etc"})
    run["hunts"].append({**run["hunts"][0], "id": "mystery"})
    files = build_bundle_files(run, REGISTER, QUERIES)
    prov = json.loads(files["provenance.json"])
    assert "method.md: mystery: not in the register" in prov["missing"]
    assert "method.md: ../../etc: not in the register" in prov["missing"]
    assert "cite.md: mystery: not in the register, so no method papers are read" in prov["missing"]
    assert "not in the register" in files["method.md"].decode()


def test_a_missing_template_is_listed(tmp_path: Path) -> None:
    assets = tmp_path / "assets"
    shutil.copytree(Sources().assets, assets)
    (assets / "asteroids" / "method.md.tmpl").unlink()
    files = build_bundle_files(RUN, REGISTER, QUERIES, Sources(assets=assets))
    prov = json.loads(files["provenance.json"])
    assert "method.md: asteroids: no methods template" in prov["missing"]
    assert "No methods template exists for hunt `asteroids`" in files["method.md"].decode()
