# CAN-log test-evaluation tool

Decode a CAN log against a DBC, plot the thermal signals interactively, and (once the
evaluation logic is implemented) check them against a YAML test spec and emit a JSON report.

Built for thermal-management testing: ingest a `.blf` / `.asc` / `.mf4` log + a DBC, decode
the named signals, group them into interactive plots, and evaluate them against per-signal
pass/fail criteria.

## Pipeline

```
read_can_log         (reader.py)   ->  raw CAN frames            [implemented]
decode_log           (decode.py)   ->  named signal time-series  [implemented]
build_grouped_figure (plotting.py) ->  grouped Plotly figure     [implemented]
run_analysis         (pipeline.py) ->  decode + figure (+ eval)  [implemented]

load_spec            (spec.py)     ->  parsed test spec          [STUB — your logic]
evaluate             (evaluate.py) ->  pass/fail result          [STUB — your logic]
write_report         (report.py)   ->  JSON report               [STUB — your logic]
```

The `read -> decode -> plot` path runs today. The spec / evaluation / report modules are
typed stubs that raise `NotImplementedError("TODO: ...")` — that's the logic you're writing.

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
5. optionally toggle **Run pass/fail test-case analysis** (shows a stub notice until you
   implement the evaluation logic),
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

Once you implement the evaluation logic, add a spec and report:

```bash
poetry run can-eval --log log.blf --dbc dbc/...dbc --spec examples/spec.example.yaml \
    --plot out.html --report report.json
```

## Project layout

```
src/can_eval/
  reader.py     read .blf/.asc/.mf4 into raw CAN frames           [implemented]
  decode.py     decode frames vs DBC; list_signals() catalogue    [implemented]
  models.py     SignalSeries / DecodedLog data types              [implemented]
  plotting.py   plot_signals (overlaid) + build_grouped_figure    [implemented]
  config.py     AnalysisConfig + YAML save/load                   [implemented]
  pipeline.py   run_analysis(): decode + figure (+ eval)          [implemented]
  app.py        Streamlit configuration UI                        [implemented]
  ui_launch.py  `can-eval-ui` launcher                            [implemented]
  cli.py        `can-eval` command line                           [implemented]
  spec.py       parse YAML test spec                              [STUB — your logic]
  evaluate.py   threshold/range/rate/time-in-state checks         [STUB — your logic]
  report.py     write JSON report                                 [STUB — your logic]
dbc/            the DBC database
examples/       spec.example.yaml, make_sample_log.py
tests/          synthetic-log fixtures + unit tests
```

## What you implement

- `src/can_eval/spec.py` — parse the YAML spec (see `examples/spec.example.yaml`) into the
  provided `TestSpec` dataclasses.
- `src/can_eval/evaluate.py` — the per-check logic (threshold / range / rate-of-change /
  time-in-state) and aggregation into an `EvaluationResult`.
- `src/can_eval/report.py` — serialize the result to JSON.

The dataclass shapes are provided as a typed contract; reshape them as your design evolves.
The UI and CLI build the plot first and call evaluation separately, so an unimplemented stub
shows a friendly notice instead of blocking the plot.

## Development

```bash
poetry run pytest          # tests build a synthetic log from the real DBC — no recorded log needed
poetry run ruff check src tests
poetry run mypy src
```
