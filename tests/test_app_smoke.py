import pathlib

from streamlit.testing.v1 import AppTest


def test_streamlit_app_loads_without_runtime_exceptions():
    root = pathlib.Path(__file__).resolve().parents[1]
    app = AppTest.from_file(root / "app.py").run()
    assert len(app.exception) == 0
