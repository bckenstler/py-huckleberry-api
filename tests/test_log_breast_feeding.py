"""Tests for log_breast_feeding retroactive logging."""
import time
from datetime import datetime, timedelta

from google.cloud import firestore

from huckleberry_api import HuckleberryAPI


class TestLogBreastFeeding:
    """Test log_breast_feeding functionality for instant/retroactive logging."""

    def test_log_breast_feeding_basic(self, api: HuckleberryAPI, child_uid: str) -> None:
        """Test basic breast feeding logging with durations."""
        # Log breast feeding with left and right durations
        api.log_breast_feeding(
            child_uid,
            left_duration_minutes=10.0,
            right_duration_minutes=8.0,
            last_side="right"
        )
        time.sleep(2)

        # Check interval created
        intervals_ref = (
            api._get_firestore_client()
            .collection("feed")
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
        assert interval_data["mode"] == "breast"
        assert interval_data["leftDuration"] == 10.0 * 60  # Converted to seconds
        assert interval_data["rightDuration"] == 8.0 * 60
        assert interval_data["lastSide"] == "right"
        assert "start" in interval_data
        assert "offset" in interval_data

    def test_log_breast_feeding_left_only(self, api: HuckleberryAPI, child_uid: str) -> None:
        """Test breast feeding logging with only left side."""
        api.log_breast_feeding(
            child_uid,
            left_duration_minutes=15.0,
            right_duration_minutes=0.0,
            last_side="left"
        )
        time.sleep(2)

        intervals_ref = (
            api._get_firestore_client()
            .collection("feed")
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
        assert interval_data["mode"] == "breast"
        assert interval_data["leftDuration"] == 15.0 * 60
        assert interval_data["rightDuration"] == 0.0
        assert interval_data["lastSide"] == "left"

    def test_log_breast_feeding_with_start_time(self, api: HuckleberryAPI, child_uid: str) -> None:
        """Test breast feeding logging with explicit start time."""
        # Log a feeding that started 1 hour ago
        one_hour_ago = datetime.now() - timedelta(hours=1)
        start_time_iso = one_hour_ago.strftime("%Y-%m-%dT%H:%M:%S")

        api.log_breast_feeding(
            child_uid,
            left_duration_minutes=5.0,
            right_duration_minutes=7.0,
            start_time=start_time_iso
        )
        time.sleep(2)

        intervals_ref = (
            api._get_firestore_client()
            .collection("feed")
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
        # Start time should be approximately 1 hour ago
        expected_start = one_hour_ago.timestamp()
        assert abs(interval_data["start"] - expected_start) < 60  # Within 1 minute tolerance

    def test_log_breast_feeding_with_end_time(self, api: HuckleberryAPI, child_uid: str) -> None:
        """Test breast feeding logging with end time (calculates start)."""
        # Feeding ended 30 minutes ago, lasted 12 minutes total
        thirty_min_ago = datetime.now() - timedelta(minutes=30)
        end_time_iso = thirty_min_ago.strftime("%Y-%m-%dT%H:%M:%S")

        api.log_breast_feeding(
            child_uid,
            left_duration_minutes=6.0,
            right_duration_minutes=6.0,
            end_time=end_time_iso
        )
        time.sleep(2)

        intervals_ref = (
            api._get_firestore_client()
            .collection("feed")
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
        # Start should be end_time - duration (30 min ago - 12 min = 42 min ago)
        expected_start = thirty_min_ago.timestamp() - (12 * 60)
        assert abs(interval_data["start"] - expected_start) < 60

    def test_log_breast_feeding_updates_prefs(self, api: HuckleberryAPI, child_uid: str) -> None:
        """Test that logging updates lastNursing and lastSide prefs."""
        api.log_breast_feeding(
            child_uid,
            left_duration_minutes=8.0,
            right_duration_minutes=10.0,
            last_side="right"
        )
        time.sleep(2)

        feed_doc = api._get_firestore_client().collection("feed").document(child_uid).get()
        data = feed_doc.to_dict()
        assert data is not None
        prefs = data.get("prefs", {})

        # Check lastNursing
        assert "lastNursing" in prefs
        assert prefs["lastNursing"]["mode"] == "breast"
        assert prefs["lastNursing"]["leftDuration"] == 8.0 * 60
        assert prefs["lastNursing"]["rightDuration"] == 10.0 * 60
        assert prefs["lastNursing"]["duration"] == 18.0 * 60

        # Check lastSide
        assert "lastSide" in prefs
        assert prefs["lastSide"]["lastSide"] == "right"

    def test_log_breast_feeding_with_datetime_object(self, api: HuckleberryAPI, child_uid: str) -> None:
        """Test breast feeding logging with datetime object."""
        two_hours_ago = datetime.now() - timedelta(hours=2)

        api.log_breast_feeding(
            child_uid,
            left_duration_minutes=5.0,
            right_duration_minutes=5.0,
            start_time=two_hours_ago
        )
        time.sleep(2)

        intervals_ref = (
            api._get_firestore_client()
            .collection("feed")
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
        expected_start = two_hours_ago.timestamp()
        assert abs(interval_data["start"] - expected_start) < 60

    def test_log_breast_feeding_with_unix_timestamp(self, api: HuckleberryAPI, child_uid: str) -> None:
        """Test breast feeding logging with Unix timestamp."""
        three_hours_ago = time.time() - (3 * 60 * 60)

        api.log_breast_feeding(
            child_uid,
            left_duration_minutes=7.0,
            right_duration_minutes=3.0,
            start_time=three_hours_ago
        )
        time.sleep(2)

        intervals_ref = (
            api._get_firestore_client()
            .collection("feed")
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
        assert abs(interval_data["start"] - three_hours_ago) < 1
