"""Tests for the controlled analysis catalogue."""

from unittest.mock import MagicMock

from backend.app.analysis.tools import AnalysisService


def test_volume_trend_is_filtered_by_the_scheme_named_in_the_question():
    """US-05: a Fleet Card trend must not aggregate every payment scheme."""
    service = AnalysisService(engine=MagicMock())
    service._frame_result = MagicMock(return_value={})

    service.run_for_question("Trace la tendance du volume Fleet Card sur les dernières 24 heures")
    assert service._frame_result.call_args.kwargs["params"] == {"scheme": "Fleet Card"}

    service.run_for_question("Volume de transactions sur 24 heures")
    assert service._frame_result.call_args.kwargs["params"] == {"scheme": None}
