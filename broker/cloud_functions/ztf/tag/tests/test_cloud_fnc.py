"""Unit tests for the ZTF tag Cloud Function."""

# pylint: disable=protected-access

from unittest import TestCase, mock

with mock.patch("google.cloud.logging.Client"):
    import main


def _make_alert(source_jd: float, prv_sources: list, source_isdiffpos="t") -> dict:
    """Build a minimal alert_lite dict for `_is_extragalactic_transient`."""
    return {
        "source": {"jd": source_jd, "isdiffpos": source_isdiffpos},
        "prvSources": prv_sources,
        "xmatch": {"distpsnr1": None, "sgscore1": None, "ssdistnr": None},
    }


class ExtragalacticTransientNotMovingTests(TestCase):
    """Tests for `not_moving` baseline calculation in `_is_extragalactic_transient`."""

    def test_two_detections_separated_by_days(self) -> None:
        """Two positive detections separated by 48 hours mark the source stationary."""
        alert = _make_alert(2460002.50, [{"jd": 2460000.50, "isdiffpos": "t"}])
        result = main._is_extragalactic_transient(alert)
        self.assertEqual(result["not_moving"], 1)
        self.assertEqual(result["is_extragalactic_transient"], 1)

    def test_three_detections_with_short_initial_gap(self) -> None:
        """A multi-day baseline passes even when earlier detections are <30 minutes apart."""
        alert = _make_alert(
            2460002.50,
            [
                {"jd": 2460000.50, "isdiffpos": "t"},
                {"jd": 2460000.51, "isdiffpos": "t"},
            ],
        )
        result = main._is_extragalactic_transient(alert)
        self.assertEqual(result["not_moving"], 1)
        self.assertEqual(result["is_extragalactic_transient"], 1)

    def test_detections_within_thirty_minutes(self) -> None:
        """Detections spanning less than 30 minutes fail the stationary check."""
        alert = _make_alert(2460000.51, [{"jd": 2460000.50, "isdiffpos": "t"}])
        result = main._is_extragalactic_transient(alert)
        self.assertEqual(result["not_moving"], 0)
        self.assertEqual(result["is_extragalactic_transient"], 0)

    def test_negative_and_nondetection_history_ignored(self) -> None:
        """Negative subtractions and non-detections do not count toward stationary baseline."""
        alert = _make_alert(
            2460002.50,
            [
                {"jd": 2460000.50, "isdiffpos": "f"},
                {"jd": 2460001.50, "isdiffpos": None},
            ],
        )
        result = main._is_extragalactic_transient(alert)
        self.assertEqual(result["not_moving"], 0)

    def test_alternate_positive_isdiffpos_encodings(self) -> None:
        """String '1' and integer 1 encodings count as positive detections."""
        for pos_val in ("1", 1):
            alert = _make_alert(
                2460002.50,
                [{"jd": 2460000.50, "isdiffpos": pos_val}],
                source_isdiffpos=pos_val,
            )
            result = main._is_extragalactic_transient(alert)
            self.assertEqual(result["is_positive_sub"], 1)
            self.assertEqual(result["not_moving"], 1)
            self.assertEqual(result["is_extragalactic_transient"], 1)
