"""Issue #248 (A22.7.5, A22.13 "Bundle"): provenance.json, method.md and cite.md of the bundle.

Built from the synthetic fixture run and its register, offline. The two Markdown files are read
by the same claim-word rules as the fixtures (A22.3.6)."""

from __future__ import annotations

import json
import re
import shutil
from pathlib import Path

import pytest

from app.core.hunts.bundle_provenance import (
    BUNDLE_FILES,
    ExternalQuery,
    Sources,
    build_bundle_files,
    pinned_version,
    used_releases,
    write_bundle_files,
)
from app.core.hunts.register import register as app_register
from tests.test_hunt_fixtures import CLAIMS, HUNTS_DIR, REGISTER, _load

RUN = _load(HUNTS_DIR / "run.json")
ROOT = HUNTS_DIR.parents[2]

# A small synthetic query log: the run record holds none (Q-536).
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


@pytest.mark.parametrize("bad", ["Cost: $5 and $ alone", "Unknown $nope placeholder"])
def test_a_broken_template_does_not_fail_the_export(tmp_path: Path, bad: str) -> None:
    assets = tmp_path / "assets"
    shutil.copytree(Sources().assets, assets)
    (assets / "asteroids" / "method.md.tmpl").write_text(bad, encoding="utf-8")
    files = build_bundle_files(RUN, REGISTER, QUERIES, Sources(assets=assets))
    prov = json.loads(files["provenance.json"])
    assert "method.md: asteroids: methods template is broken" in prov["missing"]
    assert (
        "The methods template cannot be filled for hunt `asteroids`" in files["method.md"].decode()
    )


# ----------------------------------------------------------------------------- controls (#248)

CALIBRATION = _load(HUNTS_DIR / "variables" / "calibration.json")
CALIBRATIONS = {CALIBRATION["calibration_id"]: CALIBRATION}


def _built(calibrations: dict[str, dict] | None = None) -> dict[str, str]:  # type: ignore[type-arg]
    files = build_bundle_files(RUN, REGISTER, QUERIES, calibrations=calibrations)
    return {n: b.decode("utf-8") for n, b in files.items()}


def _variables_section(method: str) -> str:
    return next(s for s in method.split("### ") if s.startswith("Synthetic fixture: variable"))


def test_method_describes_the_controls_of_a_calibration_table_it_is_given() -> None:
    method = _built(CALIBRATIONS)["method.md"]
    section = _variables_section(method)
    assert "'magnitudes shuffled at fixed times' (95 false of 50000 searched)" in section
    assert "'constant stars' (130 false of 50000 searched)" in section
    assert "false-hit rate 0.0019 to 0.0026" in section
    assert "(model_dependent)" in section
    prov = json.loads(_built(CALIBRATIONS)["provenance.json"])
    assert not any("variables-1.0.0-fixture was not given" in m for m in prov["missing"])


def test_a_calibration_table_that_is_not_given_is_listed_not_described() -> None:
    built = _built()
    section = _variables_section(built["method.md"])
    assert "its controls were not given to the writer" in section
    assert "false of" not in section
    prov = json.loads(built["provenance.json"])
    assert any(
        "variables: calibration table variables-1.0.0-fixture was not given" in m
        for m in prov["missing"]
    )


def test_a_table_for_another_hunt_is_never_described_as_the_controls() -> None:
    wrong = {CALIBRATION["calibration_id"]: {**CALIBRATION, "hunt": "asteroids"}}
    section = _variables_section(_built(wrong)["method.md"])
    assert "false of" not in section
    assert "another hunt or table" in section


def test_the_markdown_with_controls_is_still_free_of_claim_words() -> None:
    built = _built(CALIBRATIONS)
    for name in ("method.md", "cite.md"):
        for pattern in CLAIMS:
            assert not re.search(pattern, built[name], re.IGNORECASE), (name, pattern)
    assert build_bundle_files(RUN, REGISTER, QUERIES, calibrations=CALIBRATIONS) == (
        build_bundle_files(RUN, REGISTER, QUERIES, calibrations=CALIBRATIONS)
    )


# ------------------------------------------------------------ release spellings (#248)


def _real_cite() -> str:
    """cite.md for the fixture run against the register the app serves (``GET /v1/hunts``): its
    spellings of a release ("Gaia", "WISE", "SPHEREx spectral images") differ from the fixture
    register's ("Gaia DR3", "AllWISE", "SPHEREx QR3")."""
    return build_bundle_files(RUN, app_register(), QUERIES)["cite.md"].decode("utf-8")


def test_the_register_spellings_of_a_release_the_repo_covers_are_cited() -> None:
    cite = _real_cite()
    cited, listed = cite.split("## Not cited")
    for release in ("Gaia", "WISE", "SPHEREx", "SPHEREx spectral images", "2MASS"):
        assert (
            f"- {release}: no acknowledgement text or DOI in the repo" not in listed.splitlines()
        ), release
    # the texts NOTICE.md holds for them are in the file, once each
    notice = (ROOT / "NOTICE.md").read_text(encoding="utf-8")
    two_mass = re.search(r'- \*\*2MASS:\*\* "(.*?)"\n', notice)
    assert two_mass and cited.count(two_mass.group(1)) == 1
    assert "Wide-field Infrared Survey Explorer" in cited
    assert "Spectro-Photometer for the History of the Universe" in cited


def test_a_release_the_repo_has_no_text_for_stays_listed() -> None:
    listed = _real_cite().split("## Not cited")[1]
    for release in ("ZTF DR24 light curves", "TESS light curves", "DECam archive images", "unWISE"):
        assert f"- {release}: no acknowledgement text or DOI in the repo" in listed.splitlines(), (
            release
        )
    # a release the register does not name is not guessed at: the gap is stated
    assert "the Gaia data release is not named" in listed
    assert "the WISE data release is not named" in listed
    assert "Giorgini et al. 1996" in listed
