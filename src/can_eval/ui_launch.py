"""Console-script launcher so ``can-eval-ui`` starts the Streamlit app."""

from __future__ import annotations

import sys
from pathlib import Path


def main() -> None:
    """Launch ``streamlit run`` on the bundled app module."""
    from streamlit.web import cli as stcli

    app_path = Path(__file__).resolve().parent / "app.py"
    sys.argv = ["streamlit", "run", str(app_path)]
    sys.exit(stcli.main())


if __name__ == "__main__":
    main()
