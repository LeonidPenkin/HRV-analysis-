# Тренажёр по рефакторингу

Скрипт [hrv_analysis.py](hrv/hrv_analysis.py) обрабатывает ряды чисел (интервалы между ударами сердца, мс) 
для нескольких испытуемых и печатает результаты. 
Разбираться в предметной области не нужно: работайте с ним как с чужим кодом, который достался вам по наследству.

## Файлы

| Файл | Что это |
|---|---|
| [hrv_analysis.py](hrv/hrv_analysis.py) | исходный скрипт |
| `data/subject_*.csv` | входные данные |
| [data/expected_output.txt](hrv/data/expected_output.txt) | эталонный вывод исходного скрипта |

## Как запускать

Все команды выполняются из корня проекта.

```bash
uv sync
uv run python hrv/hrv_analysis.py
```

Перед первым запуском создайте в корне папку `output`

## Критерии приёмки

### ✅ Обязательно

**1. Код проходит ruff проверки**

Обе команды завершаются без ошибок:

```bash
uv run ruff check .
uv run ruff format --check .
```

Правила проверки заданы в `pyproject.toml`, менять их нельзя. Отключать проверки через `# noqa` можно только с 
комментарием, объясняющим, почему вы так решили

**2. Код проходит проверку типов mypy**

Команда завершается без ошибок:

```bash
uv run mypy hrv
```

- У всех функций и методов аннотированы аргументы и возвращаемое значение.
- Одна переменная хранит значения одного типа и не используется повторно под что-то другое.
- `Any` используется только там, где тип действительно нельзя выразить.
- `# type: ignore` разрешён только с кодом ошибки и комментарием, почему иначе нельзя, например
  `# type: ignore[import-untyped]  # у библиотеки нет аннотаций`.

Настройки mypy заданы в `pyproject.toml`, ослаблять их нельзя.

**3. Соблюдаются PEP 8 и PEP 257**

- Имена переменных, функций и классов говорят, что в них лежит: никаких `x`, `data2`, `tmp`.
- Нет магических чисел: значимые константы вынесены и названы.
- Нет затенения встроенных имён (`list`, `sum`, `all` и т. п.).
- Импорты стоят в начале файла и сгруппированы.
- У каждого модуля, класса, публичной функции и метода есть docstring в формате Google. ruff
  проверяет их наличие и оформление, а вы следите, чтобы они объясняли смысл, а не пересказывали код:

  ```python
  def moving_average(values: list[float], window: int) -> list[float]:
      """Сглаживает ряд скользящим средним.

      Args:
          values: Исходный ряд.
          window: Размер окна, количество точек.

      Returns:
          Сглаженный ряд длиной len(values) - window + 1.

      Raises:
          ValueError: Если окно больше длины ряда.
      """
  ```

**4. Код разбит на функции**

- Каждая функция делает одну вещь, и её имя говорит, какую.
- Нет повторяющихся кусков кода.
- Вычисления отделены от вывода на экран и сохранения файлов.
- На верхнем уровне модуля нет логики. Точка входа выглядит так:

  ```python
  if __name__ == "__main__":
      # some logic 
  ```

**5. Есть хотя бы один класс**

Класс описывает осмысленную сущность из задачи и объединяет данные с методами, которые с ними работают. 

**6. Чистая структура репозитория**

- Код, данные и результаты лежат в отдельных папках.
- В репозитории нет мусора: `.venv/`, `__pycache__/`, `.idea/`, `output/`, 
временных и неиспользуемых файлов

**7. Красивая история коммитов**
Все изменения легко отслеживаются, у каждого коммита есть адекватное описание 

### ⭐ Дополнительно

**Запуск в Docker**

- Есть `Dockerfile`, образ собирается и запускает пайплайн.
- В `README.md` есть команды `docker build` и `docker run`.

**Тесты**

- Есть тесты на `pytest`, и `uv run pytest` проходит.
- Тесты проверяют вычисления на маленьких рядах, где ответ можно посчитать вручную, а не только то, что программа не падает.

**Сомнительное поведение** 
Если в процессе рефакторинга вы заметили откровенно сомнительный функционал - можете его исправить,
попутно добавив описание изменения функционала в раздел fixed bugs в readme.md 

**Бенчмарки** 
- Есть результаты замера перфоманса в readme.md 
- Код оптимизирован для кейсов с большими данными 

**Логирование**
- print заменен на logging 
- Добавлен функционал алертов при critical issues 

**Extra changes** 
- Добавьте все, что считаете best practices 

## Как сдать работу

1. Сделайте **форк** этого репозитория.
2. Выполняйте работу в отдельной ветке, например `refactoring`.
3. Откройте **Merge Request** из своей ветки в `main` **своего форка**.
4. В описании MR перечислите, что сделано по каждому критерию, и отметьте выполненные дополнительные пункты.
5. Убедитесь, что преподаватель может открыть ваш MR:
   - форк **публичный** (Settings → General → Visibility → Public),
   - **или** вы выдали преподавателю доступ к проекту (Manage → Members, роль не ниже Reporter).
6. Дождитесь комментариев на сданную работу. Комментарии будут в течение недели 
7. После получения комментариев у вас есть 3 опции: 
   - Порадоваться что все гуд и курс закрыт
   - Исправить замечания (внимание, это может привести к новой пачке замечаний при следующем ревью)
   - Поспорить с комментариями в MR (сложность S, преподаватель оставляет за собой право 
     использовать скилл "Диктатура и насилие")

По всем вопросам можно спрашивать в чате 

## OOP refactoring: encapsulation and object responsibilities

- `HRVSubject` owns the input RR intervals and individual results. It initializes
  all attributes in `__init__`, exposes read-only properties, and returns copies
  of mutable lists and spectrum arrays. The immutable scalar result dataclasses
  can be shared directly. `from_csv()` delegates file parsing to the existing
  reader, while the ordinary constructor still supports in-memory input.
- `HRVSubject.run()` computes results in local variables before publishing them.
  A calculation exception leaves the last complete result intact, or leaves a
  new subject unprocessed. This is a sequential-use guarantee, not thread safety.
- `HRVPipeline` owns the cohort and failed-file collections. Its count properties
  are derived from these collections; it does not store cohort data in a subject.
  The returned subject list is a shallow copy: the subject objects themselves
  are intentionally shared (aggregation).
- Numerical functions, input/output format and the original algorithms remain
  unchanged in this refactoring step. Tests cover ownership, object state,
  alternative construction and repeated cohort runs, alongside the legacy CSV
  regression test.

This is Python-style encapsulation by convention (`_name`) and a public API,
not a security boundary. No inheritance hierarchy or additional dependency is
introduced solely to demonstrate an OOP feature.

### Object relationships and result models (OOP demo 2)

- Composition: a subject owns one complete `SubjectAnalysis` result. The
  result groups its scalar metrics, spectrum, filtered intervals and state.
  A new subject has no result (`None`); the entire result is replaced only
  after every calculation succeeds. Public properties keep their existing
  return types, including empty lists and `None` before analysis.
- Aggregation: the pipeline collects independently usable `HRVSubject`
  instances. Reporting and plotting are associated with subjects through
  function arguments; they do not own or modify the subject's measurements.
- Scalar frozen dataclasses use value equality. `Spectrum` implements
  `__eq__` explicitly with `numpy.array_equal` because the default dataclass
  comparison of distinct NumPy arrays can raise an ambiguous-truth-value
  error. Matching NaNs compare equal; mutable spectra are not hashable.
  The internal analysis result uses identity equality, not automatic
  structural comparison. Public spectrum arrays are still defensive copies.
- `__repr__` on the two main classes provides compact diagnostic information
  (identifier, interval count, analysis state or cohort counts), without
  dumping RR values. The representation is diagnostic, not executable code.
- This follows the lessons on composition, aggregation, dataclasses and
  special methods. Inheritance and additional interfaces are not required
  for these responsibilities. No numerical formulas or output files change.

### Interchangeable recording sources (OOP demo 2 and internet demo)

`RRSource` is a small structural protocol: a file suffix and a `load()`
method returning an unprocessed `HRVSubject`. `CSVSource` delegates to
`HRVSubject.from_csv()`, while `JSONSource` decodes local UTF-8 JSON.
`HRVPipeline` receives the source as an optional keyword argument. It does
not branch on the concrete source type. This is Strategy and dependency
injection without a required inheritance hierarchy or a factory class.
The original CSV source remains the default. Tests also inject a source
that returns data directly from memory, without touching input files.

The original invocation still works:

```bash
uv run --locked python hrv/hrv_analysis.py
```

For JSON, place files named `subject_01.json` through `subject_04.json`
(as available) in a separate directory. Each file contains one object:

```json
{"rr_intervals_ms": [800, 850, 900, 820]}
```

The filename stem determines the subject identifier, just as for CSV.
The array must be non-empty and contain finite numbers, not booleans or
strings. The example illustrates the format, not a scientifically adequate
recording: use complete RR series for the legacy HRV calculations.

```bash
uv run --locked python hrv/hrv_analysis.py --input-format json \
    --input-dir path/to/json --output-dir output/json-run
```

Both sources use the same numerical analysis and CSV/PNG output. Missing
or malformed input files are tracked as before; unexpected programming
errors still propagate. Validation of both formats and short recordings is described below.
The four original subject IDs are retained.
No external API, network access, new dependency or Docker is needed.

### Recording validation and exception boundaries (B04)

`InvalidRecordingError` inherits from `ValueError` and is shared by the CSV
and JSON sources and the subject's analysis preconditions. CSV parsing now
requires exactly one numeric value per row; blank rows, extra columns,
invalid encoding, malformed content and nonfinite values are rejected.
JSON schema and decoding errors use the same exception type. File access
errors retain their `OSError` subclasses. Both loaders accept UTF-8 with
or without a BOM.

The pipeline catches only these expected input failures and continues with
other subjects. Programming errors (including unrelated `ValueError`) and
output errors are not swallowed. A rejected subject never publishes partial
results. The CLI returns exit status 1 if no subject succeeds; partial
success retains exit status 0. A new run still writes the summary CSV,
including a header-only summary if all inputs fail. Existing output folders
are not cleared automatically; use a fresh output directory for each run.

The original interval filters and ordinary numerical formulas are retained.
Finite values outside the legacy bounds are still filtered, not treated as
malformed input. At least four retained RR intervals are required for an
analysis. Hurst and DFA are unavailable (`NaN`) below 64 retained intervals
or for a constant series. These thresholds are technical guardrails, not
clinical validation. ACF for constant input, division by a zero spectral
band and a stress index with no occupied histogram bins are undefined and
represented by `NaN`. CSV serializes missing numeric summary values as empty
fields. Short plots use the available ACF lags and adjacent pairs up to the
original plotting limits. Figure saving closes the figure even on failure.
The original stress-index and spectral methods remain legacy calculations;
this validation step does not claim their scientific correctness.

### Test coverage and workflow contracts (B05)

Run the complete test suite using the locked development dependencies:

```bash
MPLBACKEND=Agg uv run --locked pytest -q
```

Tests cover the subject lifecycle, defensive copies, composition and value
semantics, interchangeable recording sources, validation and expected versus
unexpected failures. The integration tests run the original CSV and equivalent
JSON workflows against the current summary fixture and check the expected plots.
The original CSV fixture is retained separately as a historical baseline.
Additional contract tests check that a changed input cohort replaces old
results on a repeated run, that reporting rejects unprocessed subjects, and
that an image-write failure propagates while closing its figure.

For an optional local coverage audit, use a separately installed Coverage.py
(with the same Python environment and project dependencies), for example
`python -m coverage run --branch --source=hrv -m pytest -q` followed by
`python -m coverage report -m`. Subprocess integration tests are not included
in those coverage counts unless subprocess tracing is configured separately.
Coverage is a diagnostic aid, not a proof of numerical or clinical validity.
No coverage dependency or minimum percentage gate is added to the project.


## Fixed bugs (B06)

### Индекс напряжения (SI)

В исходном коде мода была фиксирована (975 мс), а вариационный размах
вычислялся по числу занятых бинов. Теперь мода определяется как середина
наиболее заполненного 50-мс бина (при равенстве выбирается первый),
амплитуда моды — процент отфильтрованных интервалов в нём, размах —
max(RR) − min(RR). Гистограмма покрывает диапазон фильтра 300–2000 мс,
включая правую границу. Используется не преобразованный квадратным корнем
индекс SI = AMo(%) × 10^6 / (2 × Mo(мс) × размах(мс)). При нулевом
размахе индекс не определён (NaN). Пороговые правила классификации
не изменены и не валидированы клинически.

| Subject | Original SI | Corrected SI |
|---|---:|---:|
| subject_01 | 32.83 | 39.34 |
| subject_02 | 40.70 | 66.98 |
| subject_03 | 25.31 | 32.54 |

Тесты CSV и JSON теперь используют `hrv_summary_stress_corrected.csv`.
`hrv_summary_legacy.csv` не изменён и хранится для сравнения с оригиналом.
Изменение SI может менять суффикс исходной эвристической классификации.
Спектральный алгоритм остаётся исходным: его сетка FFT задана в циклах
на интервал, а не физической частоте в Гц. Эта учебная программа не
предназначена для клинической интерпретации.

### Диаграмма Пуанкаре

Ранее для всех испытуемых использовались одинаковые центр (975, 975),
размеры эллипса 300 × 110 мс и только первые 299 пар RR. Теперь
используются все N−1 последовательных пар отфильтрованного ряда.
`PoincareMetrics` — неизменяемый датакласс в составе `SubjectAnalysis`;
он публикуется вместе с остальными результатами только после успешного
анализа. Визуализация получает рассчитанные метрики через свойство.

Центр — средние координаты пар; SD1 = std(RR[n+1] − RR[n], ddof=1)
/ sqrt(2), SD2 = std(RR[n+1] + RR[n], ddof=1) / sqrt(2).
Эллипс с полуосями SD2 и SD1 повернут на 45 градусов; масштаб осей
одинаков, пределы охватывают все пары и эллипс. Это описательный
эллипс одного стандартного отклонения, не доверительная область.
При постоянных RR эллипс вырождается.

| Subject | Pairs | SD1, ms | SD2, ms |
|---|---:|---:|---:|
| subject_01 | 327 | 43.99 | 99.14 |
| subject_02 | 323 | 27.29 | 91.50 |
| subject_03 | 311 | 53.36 | 99.64 |

Схема CSV не изменена; SD1 и SD2 выводятся в консоль и на график.
Ограничение: удаление интервалов может создавать соседство в очищенном
ряду, которого не было в исходной записи. Восстановление исходной
временной шкалы не входит в эту учебную версию. Эти метрики не являются
клиническими диагнозами.

## Logging and critical alerts (B07)

Диагностика выполняется стандартным модулем `logging`. Пайплайн
использует именованный логгер `hrv.pipeline`, точка входа — `hrv.cli`.
Импорт модулей не настраивает глобальное логирование: конфигурация
вызывается только в CLI. Численные отчёты по-прежнему выводятся в stdout;
события обработки и ошибки — в stderr. Уровень по умолчанию — INFO.

```bash
uv run --locked python -m hrv.hrv_analysis --log-level INFO
```

Для сохранения журнала отдельно от отчёта:

```bash
mkdir -p output
uv run --locked python -m hrv.hrv_analysis 2>output/hrv_analysis.log
```

- DEBUG: число загруженных интервалов.
- INFO: начало анализа, обработка записей, итоговые счётчики.
- WARNING: ожидаемая ошибка чтения или валидации отдельной записи.
- CRITICAL: все записи отклонены или произошла непредвиденная ошибка CLI.

При частичном успехе код завершения 0; при отсутствии успешных записей
или фатальной ошибке — 1. В CLI фатальная ошибка сопровождается traceback.
При прямом вызове `HRVPipeline.run()` неожиданные исключения по-прежнему
распространяются вызывающему коду. Критический алерт — сообщение журнала,
а не внешнее уведомление. Автоматическая ротация, сетевые отправители и
новые зависимости не добавляются. Формулы, CSV и графики не изменены.

## Performance and benchmarking (B08)

Автокорреляционная функция (ACF) сохраняет исходное определение:
корреляция центрированного ряда, делённая на сумму квадратов, для
неотрицательных лагов. Для N < 2048 оставлен `numpy.correlate`;
для N >= 2048 используется `scipy.signal.correlate(method="fft")`.
Прямой алгоритм имеет квадратичную сложность, FFT — примерно O(N log N)
с дополнительной линейной рабочей памятью. Порог 2048 — инженерный выбор,
а не универсальный оптимум. Постоянный ряд по-прежнему даёт NaN.
Семь тестов сравнивают все лаги с прямым вычислением, включая границу
переключения, и проверяют отдельные лаги ряда из 100 000 точек.
Допуск: rtol=1e-10, atol=1e-12 при сравнении всех лагов.

Воспроизводимый запуск из корня репозитория Linux (для полного измерения
нужен GNU `/usr/bin/time`):

```bash
OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 MKL_NUM_THREADS=1 MPLBACKEND=Agg \
  uv run --locked python -m benchmarks.benchmark_hrv --mode all --repeats 5 \
  --ref dc20268 --ref ba02739 --ref HEAD
```

Запускать после коммита B08, на чистой рабочей ветке. Каждый полный
запуск использует отдельный каталог со снимком `hrv/` из указанного
коммита, общий Python и зависимости, прогрев и чередование порядка
версий. Измеряются wall time, peak RSS (MiB), SHA256 итогового CSV;
проверяется наличие CSV и 18 PNG. Результаты всех повторов, версии
библиотек и окружение сохраняются в `output/benchmark.json` (gitignored).
Сравнивать следует медианы и диапазоны измерений. Для микробенчмарка
фиксируется seed; прямой алгоритм измеряется только до 8192 точек,
оптимизированный — до 100 000. Сравнение оригинала и B08 включает
все изменения рефакторинга. B07 и B08 отличаются только реализацией
ACF, но исходные записи слишком короткие для FFT-ветви, поэтому
ускорение длинных рядов оценивается отдельно. Численные эталоны
и остальные методы не изменены. Фактические серверные измерения
будут внесены в документацию после запуска.
