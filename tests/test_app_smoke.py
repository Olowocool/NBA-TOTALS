from streamlit.testing.v1 import AppTest


def test_streamlit_app_loads_without_runtime_exceptions():
    app = AppTest.from_file("app.py").run()
    assert len(app.exception) == 0
