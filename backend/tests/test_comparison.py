import pytest

from data_logic.comparison import (
    build_entry,
    compare,
    explain,
    get_confidence,
    is_stale,
)


def make_result(ground="G", pm25=100, km=0.5, age=10, station="Station"):
    """Build a result shaped like the output of judge() for one ground."""
    return {
        "ground": ground,
        "status": "ok",
        "reading": {"stationName": station, "pm25": pm25,
                    "measuredAt": "2026-12-17T11:50:00Z"},
        "distanceKm": km,
        "ageMinutes": age,
        "reason": "test",
    }


def make_empty(ground="G"):
    """Build a result for a ground with no usable reading."""
    return {"ground": ground, "status": "not_enough_data", "reading": None,
            "distanceKm": None, "ageMinutes": None, "reason": "none"}


# ---------- get_confidence ----------

def test_confidence_high_when_near_and_fresh():
    assert get_confidence(make_result(km=0.3, age=10)) == "high"


def test_confidence_medium_when_moderately_far():
    assert get_confidence(make_result(km=4, age=45)) == "medium"


def test_confidence_low_when_far_and_old():
    assert get_confidence(make_result(km=9, age=170)) == "low"


def test_confidence_none_when_no_reading():
    assert get_confidence(make_empty()) == "none"


def test_confidence_boundaries():
    assert get_confidence(make_result(km=2, age=30)) == "high"     # exactly at the limits
    assert get_confidence(make_result(km=2.1, age=30)) == "medium"  # just over NEAR_KM
    assert get_confidence(make_result(km=5, age=60)) == "medium"
    assert get_confidence(make_result(km=5, age=61)) == "low"       # just over STALE_AFTER_MIN


# ---------- is_stale ----------

def test_is_stale():
    assert is_stale(make_result(age=61)) is True
    assert is_stale(make_result(age=60)) is False
    assert is_stale(make_empty()) is False


# ---------- explain / build_entry ----------

def test_explain_adds_caution_only_for_low():
    low = explain(make_result(km=9, age=170), "low")
    high = explain(make_result(km=0.3, age=10), "high")
    assert "caution" in low
    assert "caution" not in high


def test_build_entry_for_ground_with_no_data():
    entry = build_entry(make_empty("X"))
    assert entry["pm25"] is None
    assert entry["lastReported"] is None
    assert entry["confidence"] == "none"


def test_build_entry_has_last_reported():
    entry = build_entry(make_result())
    assert entry["lastReported"] == "2026-12-17T11:50:00Z"


# ---------- compare: normal cases ----------

def test_trustworthy_reading_beats_lower_but_doubtful_one():
    """The hard part: a close fresh 150 should beat a far, stale 140."""
    a = make_result("A", pm25=150, km=0.3, age=5)
    b = make_result("B", pm25=140, km=9, age=170)
    result = compare([b, a])
    assert result["recommended"] == "A"
    assert [e["ground"] for e in result["grounds"]] == ["A", "B"]
    assert any("less reliable" in w for w in result["warnings"])


def test_lowest_pm25_wins_within_same_confidence():
    a = make_result("A", pm25=120, km=0.5, age=10)
    b = make_result("B", pm25=80, km=0.5, age=10)
    result = compare([a, b])
    assert result["recommended"] == "B"
    assert result["overallStatus"] == "ok"


def test_ranks_are_numbered_from_one():
    result = compare([make_result("A", pm25=90), make_result("B", pm25=50)])
    assert [e["rank"] for e in result["grounds"]] == [1, 2]


# ---------- compare: close call ----------

def test_close_call_when_equally_trustworthy():
    a = make_result("A", pm25=150, km=0.5, age=10)
    b = make_result("B", pm25=145, km=0.5, age=10)
    result = compare([a, b])
    assert result["overallStatus"] == "close_call"
    assert any("too close to call" in w for w in result["warnings"])


def test_no_close_call_when_gap_is_large():
    a = make_result("A", pm25=150, km=0.5, age=10)
    b = make_result("B", pm25=100, km=0.5, age=10)
    assert compare([a, b])["overallStatus"] == "ok"


# ---------- compare: edge cases ----------

def test_all_grounds_without_data():
    result = compare([make_empty("A"), make_empty("B")])
    assert result["recommended"] is None
    assert result["overallStatus"] == "not_enough_data"
    assert len(result["grounds"]) == 2


def test_one_ground_without_data_is_ranked_last_with_warning():
    result = compare([make_empty("X"), make_result("A", pm25=90)])
    assert result["recommended"] == "A"
    assert result["grounds"][-1]["ground"] == "X"
    assert any("X" in w for w in result["warnings"])


def test_single_ground():
    result = compare([make_result("Only", pm25=70)])
    assert result["recommended"] == "Only"
    assert result["overallStatus"] == "ok"


def test_empty_list():
    result = compare([])
    assert result["recommended"] is None
    assert result["overallStatus"] == "not_enough_data"


def test_zero_pm25_does_not_crash():
    a = make_result("A", pm25=0)
    b = make_result("B", pm25=0)
    result = compare([a, b])
    assert result["recommended"] in ("A", "B")


def test_best_reading_is_low_confidence_warns():
    result = compare([make_result("A", pm25=100, km=9, age=170)])
    assert result["recommended"] == "A"
    assert any("low-confidence" in w for w in result["warnings"])


# ---------- invalid input ----------

def test_missing_key_raises_key_error():
    """Documents current behaviour: a malformed result crashes loudly."""
    with pytest.raises(KeyError):
        compare([{"ground": "A"}])