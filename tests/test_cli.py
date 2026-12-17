import json
import pytest

from policyweave.cli import main


def test_witness_and_filter(capsys):
    main(["cases", "--suite", "phase6", "--id", "W01"])
    assert json.loads(capsys.readouterr().out)[0]["id"] == "W01"
    main(["witness", "W01"])
    record = json.loads(capsys.readouterr().out)
    assert record["full"]["label"] == record["baseline"]["label"] == "A"


def test_no_overwrite(tmp_path):
    path = tmp_path / "old.json"
    path.write_text("preserved")
    with pytest.raises(SystemExit):
        main(["reproduce", "--output", str(path)])
    assert path.read_text() == "preserved"


def test_bad_case_id():
    with pytest.raises(SystemExit):
        main(["witness", "W99"])
