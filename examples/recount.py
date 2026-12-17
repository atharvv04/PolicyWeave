"""Recount the derived ledger, without Web requests or access to original bodies."""
import json
from pathlib import Path

rows = json.loads((Path(__file__).resolve().parents[1]/"guide/archive-provenance.json").read_bytes())
for episode in sorted({r["episode"] for r in rows}):
    part = [r for r in rows if r["episode"] == episode]
    assert len(part) == len({r["origin"] for r in part})
    for row in part:
        assert row["pairs"] == row["excluded"] + row["unresolved"] + row["supported"]
    print(episode, dict(origins=len(part), complete=sum(r["a"] is not None for r in part),
                        both=sum(bool(r["a"] and r["c"]) for r in part),
                        pairs=sum(r["pairs"] for r in part),
                        supported=sum(r["supported"] for r in part)))
