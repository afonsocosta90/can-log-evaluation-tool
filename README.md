# CAN-log test-evaluation tool

Decode a CAN log against a DBC, plot the thermal signals interactively, check them against a
YAML test spec, and emit a JSON pass/fail report.

Built for thermal-management testing: ingest a `.blf` / `.asc` / `.mf4` log + a DBC, decode
the named signals, group them into interactive plots, and evaluate them against per-signal
pass/fail criteria (thresholds, valid ranges, rate-of-change limits, time-in-state).

## Pipeline

```
read_can_log         (reader.py)   ->  raw CAN frames
decode_log           (decode.py)   ->  named signal time-series
build_grouped_figure (plotting.py) ->  grouped Plotly figure
run_analysis         (pipeline.py) ->  decode + figure (+ evaluation)

load_spec            (spec.py)     ->  parsed YAML test spec
evaluate             (evaluate.py) ->  pass/fail result
write_report         (report.py)   ->  JSON report
```

Every stage is implemented and tested. The whole flow runs from either the UI or the CLI.

## Requirements

- **Python 3.11+**
- **[Poetry](https://python-poetry.org/docs/#installation)** for dependency management

## Install

```bash
git clone https://github.com/afonsocosta90/can-log-evaluation-tool.git
cd can-log-evaluation-tool
poetry install
```

This installs everything (cantools, python-can, asammdf, plotly, streamlit, …) into a Poetry
virtual environment. Prefix commands with `poetry run`, or run `poetry shell` once and drop the
prefix.

## Quick start

```bash
# launch the configuration UI (recommended) — opens in your browser
poetry run can-eval-ui

# ...or generate a sample log and plot it from the command line
poetry run python examples/make_sample_log.py sample.blf
poetry run can-eval --log sample.blf --dbc dbc/DBC_SW03.03.00_PWT_CAN_2.dbc --plot out.html
# then open out.html in a browser
```

A DBC is included at `dbc/DBC_SW03.03.00_PWT_CAN_2.dbc`, so the commands above work right after
cloning. Bring your own `.blf` / `.asc` / `.mf4` log, or generate the sample one as shown.

## Configuration UI (recommended)

A Streamlit UI to set up an analysis interactively — upload a DBC, pick signals, assign them
to per-graph **groups**, toggle test-case analysis, then run:

```bash
poetry run can-eval-ui
```

In the UI you:
1. **upload a DBC file**,
2. pick the signals to analyse — each is shown as `name · unit · frame`, where the **frame**
   identifier is `<message> (0x<id>)` to help you find a signal,
3. set a **group number** (1, 2, 3, …) for each signal — signals sharing a number go on the
   same graph, and within a group signals with different units are drawn as **stacked
   sub-charts per unit** so every unit keeps its own scale,
4. **upload a CAN log file** (`.blf` / `.asc` / `.mf4`),
5. optionally toggle **Run pass/fail test-case analysis** and point at a YAML spec — the
   verdict and a per-check table are shown, and a `*.report.json` is written,
6. **Run analysis** to see the interactive plot inline + write `out.html`, or **Save config**
   to a YAML you can re-run headlessly.

> Note: because the browser only exposes an uploaded file's name (not its full path), a
> **Save config** YAML records the DBC/log *filenames* — set real paths in it before re-running
> with `can-eval --config`.

## Command line

List every signal in a DBC (`name <tab> unit <tab> frame`, where frame is `<message> (0x<id>)`):

```bash
poetry run can-eval --dbc dbc/DBC_SW03.03.00_PWT_CAN_2.dbc --list-signals
```

Decode a log and write a single overlaid plot of every decoded signal:

```bash
poetry run can-eval --log path/to/log.blf --dbc dbc/DBC_SW03.03.00_PWT_CAN_2.dbc --plot out.html
```

Re-run a configuration saved from the UI (grouped, per-unit stacked plot):

```bash
poetry run can-eval --config analysis_config.yaml --plot out.html
```

Supported log formats: `.blf`, `.asc`, `.mf4` (`.mf4` uses `asammdf`).

Evaluate a log against a test spec and write a JSON report:

```bash
poetry run can-eval --log log.blf --dbc dbc/...dbc --spec examples/spec.example.yaml \
    --plot out.html --report report.json
```

This prints a `PASS`/`FAIL` summary (with the offending detail for each failed check) and
writes a report like:

```json
{
  "spec": "Thermal management — basic limits",
  "passed": false,
  "summary": {"checks_total": 5, "checks_failed": 1},
  "log": {"signals_decoded": 13, "duration_s": 19.9},
  "checks": [
    {"signal": "DC1_Temp", "check_kind": "threshold", "passed": false,
     "detail": "3/200 samples violate <= 90.0 degC; worst 94 degC at t=153.200s"}
  ]
}
```

## Test spec

A spec (see `examples/spec.example.yaml`) names signals and per-signal checks. Supported
check `type`s:

- `threshold` — stay on one side of a bound (`direction: max|min`, `bound`, `inclusive`)
- `range` — stay within `[low, high]`
- `rate_of_change` — `|d(value)/d(time)|` never exceeds `max_per_second`
- `time_in_state` — a `predicate` (`<`, `<=`, `>`, `>=`, `==`, `!=`) vs `value`, optionally
  with `within_seconds` ("reach the state within N s") and/or `for_at_least_seconds`
  ("hold the state continuously for N s")

```yaml
name: "Thermal management — basic limits"
signals:
  - signal: DC1_Temp
    checks:
      - type: threshold
        direction: max
        bound: 90.0
      - type: time_in_state
        predicate: ">="
        value: 45.0
        within_seconds: 120.0
```

## Project layout

```
src/can_eval/
  reader.py     read .blf/.asc/.mf4 into raw CAN frames
  decode.py     decode frames vs DBC; list_signals() catalogue
  models.py     SignalSeries / DecodedLog data types
  plotting.py   plot_signals (overlaid) + build_grouped_figure
  config.py     AnalysisConfig + YAML save/load
  spec.py       parse YAML test spec into TestSpec dataclasses
  evaluate.py   threshold / range / rate-of-change / time-in-state checks
  report.py     write JSON pass/fail report
  pipeline.py   run_analysis(): decode + figure + evaluation
  app.py        Streamlit configuration UI
  ui_launch.py  `can-eval-ui` launcher
  cli.py        `can-eval` command line
dbc/            the DBC database
examples/       spec.example.yaml, make_sample_log.py
tests/          synthetic-log fixtures + unit tests
```

## Development

```bash
poetry run pytest          # tests build a synthetic log from the real DBC — no recorded log needed
poetry run ruff check src tests
poetry run mypy src
```
