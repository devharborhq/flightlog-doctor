import json

from flightlog import checks, report
from flightlog.checks import OK, PROBLEM, SKIP, WARN, vibration
from flightlog.cli import main
from flightlog.log import Log, read

from dataflash import vibe_log


def rows(levels, clip=0, imu=0):
    return {"VIBE": [{"TimeUS": 1_000_000 + i * 100_000, "IMU": imu, "VibeX": x, "VibeY": y, "VibeZ": z, "Clip": clip}
                     for i, (x, y, z) in enumerate(levels)]}


def test_low_vibration_is_ok():
    r = vibration.check(Log.from_rows(rows([(5, 6, 12)] * 50)))
    assert r.status == OK and r.cause is None


def test_warn_and_problem_levels():
    assert vibration.check(Log.from_rows(rows([(10, 10, 40)] * 50))).status == WARN
    r = vibration.check(Log.from_rows(rows([(10, 10, 70)] * 50)))
    assert r.status == PROBLEM and "Z axis" in r.summary and r.cause


def test_a_short_spike_is_not_a_problem():
    # a hard landing: one huge sample in an otherwise quiet flight
    levels = [(5, 5, 10)] * 99 + [(5, 5, 120)]
    assert vibration.check(Log.from_rows(rows(levels))).status == OK


def test_clipping_raises_ok_to_warn():
    log = Log.from_rows({"VIBE": rows([(5, 5, 10)] * 10)["VIBE"] + rows([(5, 5, 10)], clip=7)["VIBE"]})
    r = vibration.check(log)
    assert r.status == WARN and "clipped 7 times" in r.summary


def test_missing_vibe_is_skipped():
    assert vibration.check(Log.from_rows({})).status == SKIP


def test_percentile():
    assert vibration.percentile([1, 2, 3, 4, 5], 50) == 3
    assert vibration.percentile([], 95) == 0.0


def test_reads_a_real_dataflash_file(tmp_path):
    path = vibe_log(tmp_path / "flight.bin", [(4, 5, 70)] * 30, clips=(0, 3))
    log = read(path, checks.needed_types())
    assert len(log.get("VIBE")) == 30
    assert abs(log.get("VIBE")[0]["VibeZ"] - 70) < 1e-3
    r = vibration.check(log)
    assert r.status == PROBLEM and "clipped 3 times" in r.summary


def test_legacy_clip_columns(tmp_path):
    path = vibe_log(tmp_path / "old.bin", [(4, 5, 8)] * 20, clips=(0, 2), legacy=True)
    r = vibration.check(read(path))
    assert r.status == WARN and "clipped 2 times" in r.summary


def test_two_imus_are_reported_separately(tmp_path):
    path = vibe_log(tmp_path / "two.bin", [(4, 5, 8)] * 20, imu_count=2)
    r = vibration.check(read(path))
    assert [d.split(":")[0] for d in r.details] == ["IMU0", "IMU1"]


def test_cli_exit_codes_and_json(tmp_path, capsys):
    bad = vibe_log(tmp_path / "bad.bin", [(4, 5, 80)] * 20)
    assert main(["check", str(bad)]) == 1
    assert "Vibration" in capsys.readouterr().out
    good = vibe_log(tmp_path / "good.bin", [(4, 5, 8)] * 20)
    assert main(["check", str(good), "--json"]) == 0
    data = json.loads(capsys.readouterr().out)
    assert data["results"][0]["status"] == "ok"


def test_cli_rejects_unknown_files(tmp_path, capsys):
    p = tmp_path / "notes.txt"
    p.write_text("hi")
    assert main(["check", str(p)]) == 2
    assert "expected an ArduPilot .bin" in capsys.readouterr().err


def test_text_report_puts_problems_first():
    res = [checks.Result("A", OK, "fine"), checks.Result("B", PROBLEM, "bad", cause="because")]
    out = report.text(res, color=False)
    assert out.index("B: bad") < out.index("A: fine")
    assert "why: because" in out
