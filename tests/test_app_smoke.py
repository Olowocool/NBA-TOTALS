import pathlib

from streamlit.testing.v1 import AppTest


def test_streamlit_app_loads_without_runtime_exceptions():
    root = pathlib.Path(__file__).resolve().parents[1]
    app = AppTest.from_file(root / "app.py").run()
    assert len(app.exception) == 0


def test_paid_provider_authorization_is_unchecked_by_default():
    root = pathlib.Path(__file__).resolve().parents[1]
    app = AppTest.from_file(root / "app.py").run()
    authorization = [
        item for item in app.checkbox
        if "explicitly authorize paid provider requests" in item.label
    ]
    assert len(authorization) == 1
    assert authorization[0].value is False
