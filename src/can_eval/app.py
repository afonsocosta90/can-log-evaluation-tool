"""Streamlit configuration UI for the CAN-log evaluation tool.

Run with ``poetry run can-eval-ui`` (or ``streamlit run src/can_eval/app.py``).

The UI lets you: upload a DBC, pick which signals to analyse (each shown with its frame
identifier), assign them to numbered per-graph groups (1, 2, 3, ...; one graph per group;
within a group, mixed units split into stacked per-unit sub-charts), toggle pass/fail
test-case analysis, then run — showing the interactive plot inline.
"""

from __future__ import annotations

import tempfile
from pathlib import Path
from typing import Any

import pandas as pd
import streamlit as st

from can_eval.config import AnalysisConfig, save_config
from can_eval.decode import SignalInfo, list_signals
from can_eval.pipeline import run_analysis

_REPO_ROOT = Path(__file__).resolve().parents[2]


def _save_upload(uploaded: Any, suffix: str) -> Path:
    """Persist a Streamlit UploadedFile to a temp file and return its path."""
    tmp = tempfile.NamedTemporaryFile(delete=False, suffix=suffix)
    tmp.write(uploaded.getvalue())
    tmp.close()
    return Path(tmp.name)


def _load_dbc_from_upload(uploaded: Any) -> None:
    """Load an uploaded DBC into session state, populating the signal catalogue."""
    import cantools

    dbc_path = _save_upload(uploaded, ".dbc")
    db = cantools.database.load_file(str(dbc_path))
    infos = list_signals(db)  # type: ignore[arg-type]
    st.session_state["dbc_path"] = dbc_path
    st.session_state["dbc_name"] = uploaded.name
    st.session_state["dbc_file_id"] = uploaded.file_id
    st.session_state["signals"] = infos
    st.session_state["info_by_name"] = {s.name: s for s in infos}


def _groups_from_table(table: pd.DataFrame) -> dict[str, list[str]]:
    """Turn the edited table into an ordered ``"Group N" -> signals`` map (by group number)."""
    by_number: dict[int, list[str]] = {}
    for _, row in table.iterrows():
        try:
            number = int(row["group"])
        except (TypeError, ValueError):
            number = 1
        by_number.setdefault(max(number, 1), []).append(str(row["signal"]))
    return {f"Group {n}": by_number[n] for n in sorted(by_number)}


def render() -> None:
    """Render the whole UI. Called when Streamlit executes this file."""
    st.set_page_config(page_title="CAN-log evaluation", layout="wide")
    st.title("CAN-log evaluation — analysis setup")

    # --- 1. DBC ---------------------------------------------------------------
    st.header("1. DBC")
    dbc_upload = st.file_uploader("Upload a DBC file", type=["dbc"])
    if dbc_upload is not None and dbc_upload.file_id != st.session_state.get("dbc_file_id"):
        try:
            _load_dbc_from_upload(dbc_upload)
            st.success(
                f"Loaded {len(st.session_state['signals'])} signals from {dbc_upload.name}."
            )
        except Exception as exc:  # noqa: BLE001 - surface any load error to the user
            st.error(f"Could not load DBC: {exc}")

    if "signals" not in st.session_state:
        st.info("Upload a DBC file to continue.")
        return

    infos: list[SignalInfo] = st.session_state["signals"]
    info_by_name: dict[str, SignalInfo] = st.session_state["info_by_name"]
    st.caption(f"Using DBC: {st.session_state.get('dbc_name', '?')}")

    # --- 2. Signal selection --------------------------------------------------
    st.header("2. Signals to include")
    options = [s.name for s in infos]
    labels = {s.name: f"{s.name}  ·  {s.unit or 'NoUnit'}  ·  {s.frame_label}" for s in infos}
    # Keep only still-valid selections if the DBC changed under us.
    if "selected_signals" in st.session_state:
        st.session_state["selected_signals"] = [
            n for n in st.session_state["selected_signals"] if n in labels
        ]
    selected = st.multiselect(
        "Pick the signals to analyse (shown as  name · unit · frame)",
        options=options,
        format_func=lambda n: labels.get(n, n),
        key="selected_signals",  # key-based state persists across reruns (e.g. file uploads)
    )

    if not selected:
        st.info("Select at least one signal to configure groups and run the analysis.")
        return

    # --- 3. Grouping (numbered) ----------------------------------------------
    st.header("3. Group signals per graph")
    st.caption(
        "Set a **group number** (1, 2, 3, ...) for each signal — signals sharing a number go on "
        "the same graph. Within a group, signals with different units are drawn as stacked "
        "sub-charts so every unit keeps its own scale. The **frame** column helps you find a signal."
    )
    prev_groups: dict[str, int] = st.session_state.get("group_by_name", {})
    table = pd.DataFrame(
        {
            "signal": selected,
            "frame": [info_by_name[n].frame_label for n in selected],
            "unit": [info_by_name[n].unit or "NoUnit" for n in selected],
            "group": [int(prev_groups.get(n, 1)) for n in selected],
        }
    )
    edited = st.data_editor(
        table,
        disabled=["signal", "frame", "unit"],
        hide_index=True,
        use_container_width=True,
        column_config={
            "group": st.column_config.NumberColumn(
                "group", min_value=1, step=1, format="%d", help="Graph number for this signal"
            )
        },
        key="group_editor",
    )
    st.session_state["group_by_name"] = {
        str(s): int(g) for s, g in zip(edited["signal"], edited["group"], strict=False)
    }
    groups = _groups_from_table(edited)
    st.caption("Graphs: " + ", ".join(f"{name} ({len(sigs)} signals)" for name, sigs in groups.items()))

    # --- 4. Log ---------------------------------------------------------------
    st.header("4. CAN log")
    log_upload = st.file_uploader("Upload a CAN log file", type=["blf", "asc", "mf4"])

    # --- 5. Test-case analysis ------------------------------------------------
    st.header("5. Test-case analysis")
    run_tests = st.checkbox("Run pass/fail test-case analysis", key="run_tests")
    spec_path = ""
    if run_tests:
        st.session_state.setdefault("spec_path", str(_REPO_ROOT / "examples" / "spec.example.yaml"))
        spec_path = st.text_input("Test spec (YAML) path", key="spec_path")

    # --- 6. Run / save --------------------------------------------------------
    st.header("6. Run")
    st.session_state.setdefault("out_html", "out.html")
    out_html = st.text_input("Output HTML path", key="out_html")
    col_run, col_save = st.columns(2)

    if col_save.button("Save config (YAML)"):
        # Save with the original filenames so the YAML is meaningful for headless re-runs.
        cfg = AnalysisConfig(
            dbc_path=Path(st.session_state.get("dbc_name", "dbc.dbc")),
            log_path=Path(log_upload.name if log_upload is not None else "log.blf"),
            groups=groups,
            run_tests=run_tests,
            spec_path=Path(spec_path) if (run_tests and spec_path) else None,
        )
        path = save_config(cfg, "analysis_config.yaml")
        st.success(f"Saved configuration to {path} (set the dbc/log paths before re-running headlessly).")

    if col_run.button("Run analysis", type="primary"):
        if log_upload is None:
            st.error("Please upload a CAN log file.")
            return
        log_path = _save_upload(log_upload, Path(log_upload.name).suffix.lower())
        config = AnalysisConfig(
            dbc_path=st.session_state["dbc_path"],
            log_path=log_path,
            groups=groups,
            run_tests=run_tests,
            spec_path=Path(spec_path) if (run_tests and spec_path) else None,
        )
        try:
            # Plot first (always), evaluate separately so a stubbed evaluator can't block the plot.
            result = run_analysis(config, run_evaluation=False)
        except Exception as exc:  # noqa: BLE001
            st.error(f"Analysis failed: {exc}")
            return

        s = result.stats
        st.success(
            f"Decoded {s.frames_decoded}/{s.frames_total} frames into {len(result.decoded)} "
            f"signals (unknown id: {s.frames_unknown_id}, failed: {s.frames_failed})."
        )
        if result.skipped_signals:
            st.warning(
                "These selected signals were not present in the log and were skipped: "
                + ", ".join(sorted(set(result.skipped_signals)))
            )

        st.plotly_chart(result.figure, use_container_width=True)
        try:
            result.figure.write_html(out_html, include_plotlyjs="cdn")
            st.caption(f"Saved interactive plot to {out_html}")
        except Exception as exc:  # noqa: BLE001
            st.warning(f"Could not write HTML to {out_html}: {exc}")

        if run_tests:
            try:
                from can_eval.evaluate import evaluate
                from can_eval.report import write_report
                from can_eval.spec import load_spec

                spec = load_spec(config.spec_path)  # type: ignore[arg-type]
                eval_result = evaluate(result.decoded, spec)
            except Exception as exc:  # noqa: BLE001
                st.error(f"Evaluation failed: {exc}")
            else:
                st.subheader(f"Test-case result: {eval_result.spec_name}")
                n_pass = len(eval_result.checks) - len(eval_result.failed_checks)
                if eval_result.passed:
                    st.success(f"PASS — {n_pass}/{len(eval_result.checks)} checks passed.")
                else:
                    st.error(
                        f"FAIL — {n_pass}/{len(eval_result.checks)} checks passed, "
                        f"{len(eval_result.failed_checks)} failed."
                    )
                st.dataframe(
                    pd.DataFrame(
                        [
                            {
                                "signal": c.signal,
                                "check": c.check_kind,
                                "result": "PASS" if c.passed else "FAIL",
                                "detail": c.detail,
                            }
                            for c in eval_result.checks
                        ]
                    ),
                    hide_index=True,
                    use_container_width=True,
                )
                report_path = Path(out_html).with_suffix(".report.json")
                write_report(eval_result, result.decoded, spec, report_path)
                st.caption(f"Saved JSON report to {report_path}")


if __name__ == "__main__":
    # Streamlit executes this file with __name__ == "__main__"; importing it (e.g. in tests)
    # does not, so importing the module stays side-effect-free.
    render()
