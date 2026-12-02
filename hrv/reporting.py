"""Console and CSV reports in the original HRV format."""

import math
from pathlib import Path

import numpy as np
import pandas as pd

from hrv.subject import HRVSubject

SUMMARY_COLUMNS = ("subject", "mean", "sdnn", "rmssd", "stress_index", "lf_hf", "hurst", "state")


def _rounded(value: float, digits: int = 2) -> float:
    return float(np.round(value, digits))


def _ratio(numerator: float, denominator: float) -> float:
    return float(np.divide(numerator, denominator)) if denominator else math.nan


def print_subject_report(subject: HRVSubject) -> None:
    """Print individual analysis in the legacy order.

    Args:
        subject: Analyzed subject.
    """
    time = subject.time_metrics
    stress = subject.stress_metrics
    freq = subject.frequency_metrics
    nonlinear = subject.nonlinear_metrics
    if time is None or stress is None or freq is None or nonlinear is None:
        raise ValueError("Subject analysis has not completed")
    print("Прочитано интервалов: ", subject.interval_count)
    print("Удалено выбросов: ", subject.interval_count - len(subject.clean_intervals))
    print("Удалено экстрасистол: ", len(subject.clean_intervals) - len(subject.filtered_intervals))
    print("Среднее значение: ", _rounded(time.mean))
    print("Среднеквадратическое отклонение SDNN: ", _rounded(time.sdnn))
    print("Коэффициент вариации: ", _rounded(time.cv), "%")
    print("среднеквадратическая разностная характеристика RMSSD: ", _rounded(time.rmssd))
    print("Амплитуда моды: ", _rounded(stress.mode_amplitude, 4))
    print("Мода: ", stress.mode)
    print("Вариационный размах: ", stress.interval_range)
    print("Индекс напряжения регуляторных систем: ", _rounded(stress.stress_index))
    print("Автокорреляция, сдвиг 1: ", _rounded(subject.acf[1]))
    print(_rounded(freq.total_power))
    print("Высокочастотный диапазон: ", _rounded(_ratio(freq.hf, freq.total_power)))
    print("Низкочастотный диапазон: ", _rounded(_ratio(freq.lf, freq.total_power)))
    print("Очень низкочастотный диапазон: ", _rounded(_ratio(freq.vlf, freq.total_power)))
    print("Ультра низкочастотный компонент: ", _rounded(_ratio(freq.ulf, freq.total_power)))
    print("Индекс централизации: ", _rounded(_ratio(freq.vlf + freq.lf, freq.hf)))
    print("Индекс вагосимпатического взаимодействия: ", _rounded(freq.lf_hf))
    print("Индекс активации подкорковых нервных центров: ", _rounded(_ratio(freq.lf, freq.vlf)))
    print("Индекс Херста: ", _rounded(nonlinear.hurst))
    print("Показатель флуктуации a", _rounded(nonlinear.dfa))
    poincare = subject.poincare_metrics
    if poincare is not None:
        print("Poincare SD1, мс:", _rounded(poincare.sd1))
        print("Poincare SD2, мс:", _rounded(poincare.sd2))
    print("Состояние: ", subject.state)


def _summary_row(subject: HRVSubject) -> dict[str, str | float]:
    time = subject.time_metrics
    stress = subject.stress_metrics
    freq = subject.frequency_metrics
    nonlinear = subject.nonlinear_metrics
    state = subject.state
    if time is None or stress is None or freq is None or nonlinear is None or state is None:
        raise ValueError("Subject analysis has not completed")
    return {
        "subject": subject.subject_id,
        "mean": _rounded(time.mean),
        "sdnn": _rounded(time.sdnn),
        "rmssd": _rounded(time.rmssd),
        "stress_index": _rounded(stress.stress_index),
        "lf_hf": _rounded(freq.lf_hf),
        "hurst": _rounded(nonlinear.hurst),
        "state": state,
    }


def save_summary(subjects: list[HRVSubject], output_dir: Path) -> None:
    """Write the cohort summary and print it to stdout.

    Args:
        subjects: Successfully analyzed subjects in input order.
        output_dir: Directory for the summary CSV.
    """
    summary = pd.DataFrame(
        [_summary_row(subject) for subject in subjects], columns=list(SUMMARY_COLUMNS)
    )
    summary.to_csv(output_dir / "hrv_summary.csv", index=False)
    print("=====  Сводка  =====")
    print(summary.to_string())
