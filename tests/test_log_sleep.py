"""Tests for log_sleep retroactive logging."""
import time
from datetime import datetime, timedelta

import pytest
from google.cloud import firestore

from huckleberry_api import HuckleberryAPI


class TestLogSleep:
    """Test log_sleep functionality for instant/retroactive logging."""

    def test_log_sleep_with_duration_only(self, api: HuckleberryAPI, child_uid: str) -> None:
        """Test logging sleep with only duration (assumes just ended)."""
        api.log_sleep(child_uid, duration_minutes=45.0)
        time.sleep(2)

        intervals_ref = (
            api._get_firestore_client()
            .collection("sleep")
            .document(child_uid)
            .collection("intervals")
        )

        recent_intervals = (
            intervals_ref
            .order_by("start", direction=firestore.Query.DESCENDING)
            .limit(1)
            .get()
        )

        intervals_list = list(recent_intervals)
        assert len(intervals_list) > 0

        interval_data = intervals_list[0].to_dict()
        assert interval_data is not None
        assert interval_data["duration"] == 45 * 60  # Converted to seconds
        assert "start" in interval_data
        assert "offset" in interval_data

    def test_log_sleep_with_start_and_end_time(self, api: HuckleberryAPI, child_uid: str) -> None:
        """Test logging sleep with start and end times."""
        two_hours_ago = datetime.now() - timedelta(hours=2)
        one_hour_ago = datetime.now() - timedelta(hours=1)

        api.log_sleep(
            child_uid,
            start_time=two_hours_ago.strftime("%Y-%m-%dT%H:%M:%S"),
            end_time=one_hour_ago.strftime("%Y-%m-%dT%H:%M:%S")
        )
        time.sleep(2)

        intervals_ref = (
            api._get_firestore_client()
            .collection("sleep")
            .document(child_uid)
            .collection("intervals")
        )

        recent_intervals = (
            intervals_ref
            .order_by("start", direction=firestore.Query.DESCENDING)
            .limit(1)
            .get()
        )

        intervals_list = list(recent_intervals)
        assert len(intervals_list) > 0

        interval_data = intervals_list[0].to_dict()
        assert interval_data is not None
        # Duration should be approximately 1 hour (3600 seconds)
        assert abs(interval_data["duration"] - 3600) < 60
        # Start should be approximately 2 hours ago
        expected_start = two_hours_ago.timestamp()
        assert abs(interval_data["start"] - expected_start) < 60

    def test_log_sleep_with_start_and_duration(self, api: HuckleberryAPI, child_uid: str) -> None:
        """Test logging sleep with start time and duration."""
        three_hours_ago = datetime.now() - timedelta(hours=3)

        api.log_sleep(
            child_uid,
            start_time=three_hours_ago,
            duration_minutes=90.0
        )
        time.sleep(2)

        intervals_ref = (
            api._get_firestore_client()
            .collection("sleep")
            .document(child_uid)
            .collection("intervals")
        )

        recent_intervals = (
            intervals_ref
            .order_by("start", direction=firestore.Query.DESCENDING)
            .limit(1)
            .get()
        )

        intervals_list = list(recent_intervals)
        assert len(intervals_list) > 0

        interval_data = intervals_list[0].to_dict()
        assert interval_data is not None
        assert interval_data["duration"] == 90 * 60
        expected_start = three_hours_ago.timestamp()
        assert abs(interval_data["start"] - expected_start) < 60

    def test_log_sleep_with_end_and_duration(self, api: HuckleberryAPI, child_uid: str) -> None:
        """Test logging sleep with end time and duration (calculates start)."""
        one_hour_ago = datetime.now() - timedelta(hours=1)

        api.log_sleep(
            child_uid,
            end_time=one_hour_ago,
            duration_minutes=30.0
        )
        time.sleep(2)

        intervals_ref = (
            api._get_firestore_client()
            .collection("sleep")
            .document(child_uid)
            .collection("intervals")
        )

        recent_intervals = (
            intervals_ref
            .order_by("start", direction=firestore.Query.DESCENDING)
            .limit(1)
            .get()
        )

        intervals_list = list(recent_intervals)
        assert len(intervals_list) > 0

        interval_data = intervals_list[0].to_dict()
        assert interval_data is not None
        assert interval_data["duration"] == 30 * 60
        # Start should be 1.5 hours ago (1 hour ago - 30 minutes)
        expected_start = one_hour_ago.timestamp() - (30 * 60)
        assert abs(interval_data["start"] - expected_start) < 60

    def test_log_sleep_updates_prefs(self, api: HuckleberryAPI, child_uid: str) -> None:
        """Test that logging sleep updates lastSleep prefs."""
        api.log_sleep(child_uid, duration_minutes=60.0)
        time.sleep(2)

        sleep_doc = api._get_firestore_client().collection("sleep").document(child_uid).get()
        data = sleep_doc.to_dict()
        assert data is not None
        prefs = data.get("prefs", {})

        assert "lastSleep" in prefs
        assert prefs["lastSleep"]["duration"] == 60.0 * 60
        assert "start" in prefs["lastSleep"]
        assert "offset" in prefs["lastSleep"]

    def test_log_sleep_with_unix_timestamp(self, api: HuckleberryAPI, child_uid: str) -> None:
        """Test logging sleep with Unix timestamp."""
        four_hours_ago = time.time() - (4 * 60 * 60)
        two_hours_ago = time.time() - (2 * 60 * 60)

        api.log_sleep(
            child_uid,
            start_time=four_hours_ago,
            end_time=two_hours_ago
        )
        time.sleep(2)

        intervals_ref = (
            api._get_firestore_client()
            .collection("sleep")
            .document(child_uid)
            .collection("intervals")
        )

        recent_intervals = (
            intervals_ref
            .order_by("start", direction=firestore.Query.DESCENDING)
            .limit(1)
            .get()
        )

        intervals_list = list(recent_intervals)
        assert len(intervals_list) > 0

        interval_data = intervals_list[0].to_dict()
        assert interval_data is not None
        # Duration should be 2 hours
        assert abs(interval_data["duration"] - (2 * 60 * 60)) < 60
        assert abs(interval_data["start"] - four_hours_ago) < 1

    def test_log_sleep_validation_no_params(self, api: HuckleberryAPI, child_uid: str) -> None:
        """Test that log_sleep raises error when no time parameters provided."""
        with pytest.raises(ValueError, match="Must provide either"):
            api.log_sleep(child_uid)

    def test_log_sleep_validation_end_before_start(self, api: HuckleberryAPI, child_uid: str) -> None:
        """Test that log_sleep raises error when end_time is before start_time."""
        one_hour_ago = datetime.now() - timedelta(hours=1)
        two_hours_ago = datetime.now() - timedelta(hours=2)

        with pytest.raises(ValueError, match="end_time must be after start_time"):
            api.log_sleep(
                child_uid,
                start_time=one_hour_ago,
                end_time=two_hours_ago
            )

    def test_log_sleep_iso_format_with_timezone(self, api: HuckleberryAPI, child_uid: str) -> None:
        """Test logging sleep with ISO format including timezone."""
        # Use ISO format with explicit timezone
        start_time = "2024-06-15T10:30:00+00:00"
        end_time = "2024-06-15T12:00:00+00:00"

        api.log_sleep(
            child_uid,
            start_time=start_time,
            end_time=end_time
        )
        time.sleep(2)

        intervals_ref = (
            api._get_firestore_client()
            .collection("sleep")
            .document(child_uid)
            .collection("intervals")
        )

        recent_intervals = (
            intervals_ref
            .order_by("start", direction=firestore.Query.DESCENDING)
            .limit(1)
            .get()
        )

        intervals_list = list(recent_intervals)
        assert len(intervals_list) > 0

        interval_data = intervals_list[0].to_dict()
        assert interval_data is not None
        # Duration should be 1.5 hours (90 minutes = 5400 seconds)
        assert abs(interval_data["duration"] - 5400) < 60
