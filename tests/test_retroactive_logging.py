"""Tests for retroactive logging with event_time parameter."""
import time
from datetime import datetime, timedelta

from google.cloud import firestore

from huckleberry_api import HuckleberryAPI


class TestRetroactiveBottleFeeding:
    """Test retroactive logging for bottle feeding."""

    def test_log_bottle_feeding_with_iso_time(self, api: HuckleberryAPI, child_uid: str) -> None:
        """Test logging bottle feeding with ISO time string."""
        one_hour_ago = datetime.now() - timedelta(hours=1)
        event_time_iso = one_hour_ago.strftime("%Y-%m-%dT%H:%M:%S")

        api.log_bottle_feeding(
            child_uid,
            amount=100.0,
            bottle_type="Formula",
            units="ml",
            event_time=event_time_iso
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
        expected_start = one_hour_ago.timestamp()
        assert abs(interval_data["start"] - expected_start) < 60

    def test_log_bottle_feeding_with_datetime(self, api: HuckleberryAPI, child_uid: str) -> None:
        """Test logging bottle feeding with datetime object."""
        two_hours_ago = datetime.now() - timedelta(hours=2)

        api.log_bottle_feeding(
            child_uid,
            amount=90.0,
            bottle_type="Breast Milk",
            event_time=two_hours_ago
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

    def test_log_bottle_feeding_with_unix_timestamp(self, api: HuckleberryAPI, child_uid: str) -> None:
        """Test logging bottle feeding with Unix timestamp."""
        three_hours_ago = time.time() - (3 * 60 * 60)

        api.log_bottle_feeding(
            child_uid,
            amount=80.0,
            event_time=three_hours_ago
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


class TestRetroactiveDiaper:
    """Test retroactive logging for diaper changes."""

    def test_log_diaper_with_iso_time(self, api: HuckleberryAPI, child_uid: str) -> None:
        """Test logging diaper change with ISO time string."""
        one_hour_ago = datetime.now() - timedelta(hours=1)
        event_time_iso = one_hour_ago.strftime("%Y-%m-%dT%H:%M:%S")

        api.log_diaper(
            child_uid,
            mode="pee",
            pee_amount="medium",
            event_time=event_time_iso
        )
        time.sleep(2)

        intervals_ref = (
            api._get_firestore_client()
            .collection("diaper")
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
        expected_start = one_hour_ago.timestamp()
        assert abs(interval_data["start"] - expected_start) < 60
        assert interval_data["mode"] == "pee"

    def test_log_diaper_with_datetime(self, api: HuckleberryAPI, child_uid: str) -> None:
        """Test logging diaper change with datetime object."""
        two_hours_ago = datetime.now() - timedelta(hours=2)

        api.log_diaper(
            child_uid,
            mode="both",
            pee_amount="big",
            poo_amount="medium",
            event_time=two_hours_ago
        )
        time.sleep(2)

        intervals_ref = (
            api._get_firestore_client()
            .collection("diaper")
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
        assert interval_data["mode"] == "both"

    def test_log_diaper_with_unix_timestamp(self, api: HuckleberryAPI, child_uid: str) -> None:
        """Test logging diaper change with Unix timestamp."""
        four_hours_ago = time.time() - (4 * 60 * 60)

        api.log_diaper(
            child_uid,
            mode="poo",
            poo_amount="little",
            color="brown",
            event_time=four_hours_ago
        )
        time.sleep(2)

        intervals_ref = (
            api._get_firestore_client()
            .collection("diaper")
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
        assert abs(interval_data["start"] - four_hours_ago) < 1
        assert interval_data["mode"] == "poo"


class TestRetroactiveGrowth:
    """Test retroactive logging for growth measurements."""

    def test_log_growth_with_iso_time(self, api: HuckleberryAPI, child_uid: str) -> None:
        """Test logging growth with ISO time string."""
        one_day_ago = datetime.now() - timedelta(days=1)
        event_time_iso = one_day_ago.strftime("%Y-%m-%dT%H:%M:%S")

        api.log_growth(
            child_uid,
            weight=8.5,
            units="metric",
            event_time=event_time_iso
        )
        time.sleep(2)

        data_ref = (
            api._get_firestore_client()
            .collection("health")
            .document(child_uid)
            .collection("data")
        )

        recent_data = (
            data_ref
            .order_by("start", direction=firestore.Query.DESCENDING)
            .limit(1)
            .get()
        )

        data_list = list(recent_data)
        assert len(data_list) > 0

        data_entry = data_list[0].to_dict()
        assert data_entry is not None
        expected_start = one_day_ago.timestamp()
        assert abs(data_entry["start"] - expected_start) < 60
        assert data_entry["weight"] == 8.5

    def test_log_growth_with_datetime(self, api: HuckleberryAPI, child_uid: str) -> None:
        """Test logging growth with datetime object."""
        one_week_ago = datetime.now() - timedelta(weeks=1)

        api.log_growth(
            child_uid,
            height=65.0,
            units="metric",
            event_time=one_week_ago
        )
        time.sleep(2)

        data_ref = (
            api._get_firestore_client()
            .collection("health")
            .document(child_uid)
            .collection("data")
        )

        recent_data = (
            data_ref
            .order_by("start", direction=firestore.Query.DESCENDING)
            .limit(1)
            .get()
        )

        data_list = list(recent_data)
        assert len(data_list) > 0

        data_entry = data_list[0].to_dict()
        assert data_entry is not None
        expected_start = one_week_ago.timestamp()
        assert abs(data_entry["start"] - expected_start) < 60
        assert data_entry["height"] == 65.0

    def test_log_growth_with_unix_timestamp(self, api: HuckleberryAPI, child_uid: str) -> None:
        """Test logging growth with Unix timestamp."""
        two_weeks_ago = time.time() - (14 * 24 * 60 * 60)

        api.log_growth(
            child_uid,
            head=42.0,
            units="metric",
            event_time=two_weeks_ago
        )
        time.sleep(2)

        data_ref = (
            api._get_firestore_client()
            .collection("health")
            .document(child_uid)
            .collection("data")
        )

        recent_data = (
            data_ref
            .order_by("start", direction=firestore.Query.DESCENDING)
            .limit(1)
            .get()
        )

        data_list = list(recent_data)
        assert len(data_list) > 0

        data_entry = data_list[0].to_dict()
        assert data_entry is not None
        assert abs(data_entry["start"] - two_weeks_ago) < 1
        assert data_entry["head"] == 42.0
