from datetime import datetime, timedelta

from app.services.scheduling import compute_free_slots


def _dt(hour: int, minute: int = 0) -> datetime:
    return datetime(2026, 7, 20, hour, minute)


def test_no_busy_periods_fills_window_back_to_back():
    windows = [(_dt(9), _dt(10))]
    slots = compute_free_slots([], windows, timedelta(minutes=30))
    assert slots == [(_dt(9), _dt(9, 30)), (_dt(9, 30), _dt(10))]


def test_busy_period_blocks_overlapping_slot_only():
    windows = [(_dt(9), _dt(11))]
    busy = [(_dt(9, 30), _dt(10))]
    slots = compute_free_slots(busy, windows, timedelta(minutes=30))
    # 9:00-9:30 clear; 9:30-10:00 fully inside busy; 10:00-10:30 and 10:30-11:00 clear
    assert slots == [(_dt(9), _dt(9, 30)), (_dt(10), _dt(10, 30)), (_dt(10, 30), _dt(11))]


def test_busy_period_partially_overlapping_slot_excludes_it():
    windows = [(_dt(9), _dt(10))]
    busy = [(_dt(9, 15), _dt(9, 45))]
    slots = compute_free_slots(busy, windows, timedelta(minutes=30))
    # The single 9:00-9:30 slot overlaps [9:15,9:45) -> excluded entirely
    assert slots == []


def test_fully_busy_window_yields_no_slots():
    windows = [(_dt(9), _dt(10))]
    busy = [(_dt(9), _dt(10))]
    slots = compute_free_slots(busy, windows, timedelta(minutes=30))
    assert slots == []


def test_window_shorter_than_duration_yields_no_slots():
    windows = [(_dt(9), _dt(9, 15))]
    slots = compute_free_slots([], windows, timedelta(minutes=30))
    assert slots == []


def test_multiple_candidate_windows_are_independent():
    windows = [(_dt(9), _dt(9, 30)), (_dt(14), _dt(14, 30))]
    slots = compute_free_slots([], windows, timedelta(minutes=30))
    assert slots == [(_dt(9), _dt(9, 30)), (_dt(14), _dt(14, 30))]


def test_busy_period_touching_slot_boundary_does_not_block_it():
    # busy ends exactly when the slot starts -> no overlap (half-open interval)
    windows = [(_dt(9), _dt(9, 30))]
    busy = [(_dt(8, 30), _dt(9))]
    slots = compute_free_slots(busy, windows, timedelta(minutes=30))
    assert slots == [(_dt(9), _dt(9, 30))]
