"""M0: the CLI records where a run's code came from (docs/APP.md 4.2)."""
import json

from lifesim import __main__ as cli


def test_provenance_fields():
    p = cli.provenance()
    assert set(p) == {"commit", "dirty", "created"}
    assert p["commit"] is None or len(p["commit"]) == 40
    assert p["dirty"] in (None, True, False)
    assert len(p["created"]) == 19            # YYYY-MM-DDTHH:MM:SS


def test_cli_writes_provenance(tmp_path, capsys):
    out = tmp_path / "run"
    cli.main(["run", "--years", "0.05", "--n0", "40", "--seed", "3", "--out", str(out)])
    meta = json.loads((out / "meta.json").read_text(encoding="utf-8"))
    for k in ("commit", "dirty", "created", "version", "seed"):
        assert k in meta
    assert meta["seed"] == 3
