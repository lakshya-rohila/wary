import json

from wary.cli import main


def test_json_output(capsys):
    code = main(["--json", "Your parcel is on hold, pay $1.99 at evri-fee.top"])
    out = json.loads(capsys.readouterr().out)
    assert out["label"] in ("scam", "suspicious", "spam", "safe")
    assert code == {"scam": 2, "suspicious": 1}.get(out["label"], 0)


def test_file_input(tmp_path, capsys):
    f = tmp_path / "msgs.txt"
    f.write_text("see you at 6\n\nlunch tomorrow?\n", encoding="utf-8")
    main(["--json", "--file", str(f)])
    lines = capsys.readouterr().out.strip().splitlines()
    assert len(lines) == 2


def test_human_output(capsys):
    main(["see you at the gym tomorrow"])
    assert "SAFE" in capsys.readouterr().out
