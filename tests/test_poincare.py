"""Check lag-one projections and the actual rendered ellipse geometry."""

import math
from pathlib import Path

import matplotlib.pyplot as plt
import numpy as np
import pytest
from matplotlib.patches import Ellipse

from hrv import metrics, plotting
from hrv.models import NonlinearMetrics
from hrv.subject import HRVSubject


def test_linear_rr() -> None:
    result = metrics.calculate_poincare_metrics(np.array([800.0, 850.0, 900.0]))
    assert result.center_x == 825.0
    assert result.center_y == 875.0
    assert result.sd1 == 0.0
    assert result.sd2 == pytest.approx(50.0)


def test_alternating_rr() -> None:
    result = metrics.calculate_poincare_metrics(np.array([800.0, 900.0, 800.0, 900.0]))
    assert result.sd1 == pytest.approx(math.sqrt(20000 / 3))
    assert result.sd2 == 0.0


def test_constant_rr() -> None:
    result = metrics.calculate_poincare_metrics(np.full(4, 800.0))
    assert result.center_x == result.center_y == 800.0
    assert result.sd1 == result.sd2 == 0.0


@pytest.mark.parametrize(
    "values",
    [
        [],
        [800.0],
        [800.0, 900.0],
        [800.0, 0.0, 900.0],
        [800.0, math.nan, 900.0],
        [800.0, math.inf, 900.0],
        [800.0, -1.0, 900.0],
        [[800.0, 850.0, 900.0]],
    ],
)
def test_invalid_rr(values: list[float] | list[list[float]]) -> None:
    with pytest.raises(ValueError, match="Poincare metrics require"):
        metrics.calculate_poincare_metrics(np.array(values, dtype=np.float64))


def test_plot_uses_all_pairs_and_calculated_ellipse(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    plt.switch_backend("Agg")
    intervals = [800.0, 850.0, 900.0, 810.0] * 83
    subject = HRVSubject("example", intervals)
    monkeypatch.setattr(
        metrics, "calculate_nonlinear_metrics", lambda _intervals: NonlinearMetrics(0.7, 1.0)
    )
    subject.run()
    result = subject.poincare_metrics
    assert result is not None
    assert subject.filtered_intervals == intervals

    def check_geometry(output_dir: Path, subject_id: str, plot_type: str) -> None:
        assert output_dir == tmp_path
        assert subject_id == "example"
        assert plot_type == "scatter"
        axes = plt.gca()
        assert len(axes.collections[0].get_offsets()) == len(intervals) - 1
        ellipse = axes.patches[0]
        assert isinstance(ellipse, Ellipse)
        assert ellipse.center == (result.center_x, result.center_y)
        assert ellipse.width == pytest.approx(2 * result.sd2)
        assert ellipse.height == pytest.approx(2 * result.sd1)
        assert ellipse.angle == 45
        assert axes.get_aspect() == 1.0
        assert axes.get_xlim() == axes.get_ylim()

    monkeypatch.setattr(plotting, "_save", check_geometry)
    try:
        plotting._scatter(subject, tmp_path)
    finally:
        plt.close("all")
