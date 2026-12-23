from orchbench import score, selftest
from orchbench.records import measure


def test_records_lines_on_a_hand_made_export():
    assert selftest.check_records() == []


def test_live_lines_on_a_clean_stand_in_and_on_each_single_fault():
    assert selftest.check_live() == []


def test_a_level_needs_every_wall_below_it():
    got = score.score(measure(selftest.hand_export()), None)
    assert got["level"] == 0  # R1 is 10 of 11, so W1 fails and no level is reached
    assert {w["id"]: w["state"] for w in got["walls"]}["W3"] == "not measured"
    assert got["points_not_measured"] == 10  # the live tries
