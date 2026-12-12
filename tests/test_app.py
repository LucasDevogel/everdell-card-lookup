"""Smoke tests for app.py using Streamlit's built-in AppTest (no browser needed).

Run from the project folder:
    python -m pytest tests
"""
from pathlib import Path

import pandas as pd
from streamlit.testing.v1 import AppTest

PROJECT = Path(__file__).resolve().parent.parent
APP = str(PROJECT / "app.py")


def test_data_file_is_complete():
    cards = pd.read_csv(PROJECT / "data" / "cards.csv")
    assert len(cards) == 48
    assert cards["dutch_name"].is_unique
    assert cards.notna().all().all()
    assert (cards["kind"].value_counts() == 24).all()


def test_app_starts_without_errors():
    app = AppTest.from_file(APP).run(timeout=30)
    assert not app.exception
    # Gallery shows all 48 card images by default (no card chosen in the search tab yet).
    assert len(app.get("image")) == 48


def test_search_by_dutch_name_shows_english_card():
    app = AppTest.from_file(APP).run(timeout=30)
    app.selectbox[0].select("Boerderij").run(timeout=30)
    assert not app.exception
    assert app.subheader[0].value == "Farm"
    assert any("gain 1 berry" in md.value for md in app.markdown)


def test_gallery_filter_on_critters():
    app = AppTest.from_file(APP).run(timeout=30)
    app.radio[0].set_value("Critter").run(timeout=30)
    assert not app.exception
    assert len(app.get("image")) == 24
