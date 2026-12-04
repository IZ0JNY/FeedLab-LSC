# SPDX-License-Identifier: GPL-3.0-or-later
# Copyright (C) 2026 Ivan De Cesaris, IZ0JNY
"""FeedLab entry point for the desktop program (feedlab.desktop) and for `streamlit run feedlab_main.py` on your PC.

FeedLab is distributed as a Windows program only: it is not meant to be hosted as a web app, and it refuses to
start on Streamlit Community Cloud.
"""
import runpy
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent
if str(ROOT).startswith("/mount/src/"):            # Streamlit Community Cloud checkout
    import streamlit as st
    st.error("FeedLab non è disponibile come app web: scarica il programma per Windows da "
             "https://github.com/IZ0JNY/FeedLab-LSC/releases")
    st.stop()
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from feedlab import diagnostics as _diag  # noqa: E402

_diag.setup()                                       # errors go to <config>/FeedLab/logs/feedlab.log
try:
    runpy.run_path(str(ROOT / "feedlab" / "app.py"), run_name="__main__")
except Exception:                                   # Streamlit shows it; the log keeps the traceback
    _diag.log_exc("error in the app", level=40)
    raise
