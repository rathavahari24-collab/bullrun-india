"""Offline smoke test: runs the whole app against synthetic data (no internet needed).
Usage:  python tests/smoke_test.py"""
import pathlib, sys, warnings
warnings.filterwarnings("ignore")
HERE = pathlib.Path(__file__).resolve().parent
sys.path.insert(0, str(HERE)); sys.path.insert(0, str(HERE.parent))
import mocks
mocks.install()
import pandas as pd
pd.Timestamp.now = staticmethod(lambda tz=None: mocks.NOW if tz else mocks.NOW.tz_localize(None))
from streamlit.testing.v1 import AppTest

at = AppTest.from_file(str(HERE.parent / "app.py"), default_timeout=300).run()
assert not at.exception, [e.value for e in at.exception]
for tf in ["1 day", "1 hour", "1 week"]:
    at.sidebar.selectbox[1].set_value(tf).run()
    assert not at.exception, (tf, [e.value for e in at.exception])
at.sidebar.radio[0].set_value("BSE").run()
assert not at.exception
btn = [b for b in at.button if b.label == "▶ Run scan"][0]
at.sidebar.radio[0].set_value("NSE").run()
[b for b in at.button if b.label == "▶ Run scan"][0].click().run()
assert not at.exception and len(at.session_state["scan_df"]) > 0
print("SMOKE TEST PASSED: all tabs, timeframes, exchanges and the screener ran without errors.")
