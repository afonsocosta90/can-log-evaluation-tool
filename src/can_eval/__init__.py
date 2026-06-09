"""CAN-log test-evaluation tool for thermal-management testing.

Pipeline overview:

    read_can_log  (reader.py)   ->  iterator of raw CAN frames        [implemented]
    decode_log    (decode.py)   ->  named signal time-series          [implemented]
    plot_signals  (plotting.py) ->  interactive Plotly HTML           [implemented]

    load_spec     (spec.py)     ->  parsed test spec                  [STUB - your logic]
    evaluate      (evaluate.py) ->  pass/fail evaluation result       [STUB - your logic]
    write_report  (report.py)   ->  JSON report                       [STUB - your logic]

The read -> decode -> plot path is fully runnable today. The spec / evaluation /
report pieces are typed stubs that raise ``NotImplementedError`` for you to fill in.
"""

from can_eval.config import AnalysisConfig
from can_eval.models import DecodedLog, SignalSeries

__all__ = ["AnalysisConfig", "DecodedLog", "SignalSeries"]
__version__ = "0.1.0"
