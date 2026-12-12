"""Tests for the card data and for app.py, using Streamlit's built-in AppTest (no browser needed).

Run from the project folder:
    python -m pytest tests
"""
from pathlib import Path

import pandas as pd
from streamlit.testing.v1 import AppTest

PROJECT = Path(__file__).resolve().parent.parent
APP = str(PROJECT / "app.py")


def run_app() -> AppTest:
    return AppTest.from_file(APP).run(timeout=30)


# --- Data -------------------------------------------------------------------------------------

def test_data_file_is_complete():
    cards = pd.read_csv(PROJECT / "data" / "cards.csv")
    assert len(cards) == 48
    assert cards["dutch_name"].is_unique
    assert cards.notna().all().all()
    assert (cards["kind"].value_counts() == 24).all()


def test_card_details_match_cards():
    cards = pd.read_csv(PROJECT / "data" / "cards.csv")
    details = pd.read_csv(PROJECT / "data" / "card_details.csv")
    assert sorted(details["english_name"]) == sorted(cards["english_name"])
    assert set(details["color"]) == {"Tan", "Green", "Red", "Blue", "Purple"}
    assert details["color"].value_counts()["Green"] == 16


def test_links_are_two_way():
    """If Crane links to Architect, Architect must link back to Crane (Ever Tree links to 'Any')."""
    cards = pd.read_csv(PROJECT / "data" / "cards.csv").merge(
        pd.read_csv(PROJECT / "data" / "card_details.csv"), on="english_name"
    )
    links = {row.english_name: row.linked_cards.split(";") for row in cards.itertuples()}
    kinds = dict(zip(cards["english_name"], cards["kind"]))
    for name, targets in links.items():
        for target in targets:
            if target == "Any":
                assert name == "Ever Tree"
                continue
            assert target in links, f"{name} links to unknown card {target}"
            assert kinds[target] != kinds[name], f"{name} links to a card of the same kind"
            assert name in links[target], f"{target} does not link back to {name}"


# --- App --------------------------------------------------------------------------------------

def test_app_starts_without_errors():
    app = run_app()
    assert not app.exception
    # Gallery shows all 48 card images by default (no card chosen in the search tab yet).
    assert len(app.get("image")) == 48


def test_search_by_dutch_name_shows_card_and_linked_card():
    app = run_app()
    app.selectbox[0].select("Boerderij").run(timeout=30)
    assert not app.exception
    titles = [h.value for h in app.subheader]
    assert titles[0] == "Farm"
    assert {"Husband", "Wife"} <= set(titles)  # the Farm lets you play both for free
    assert any("gain 1 berry" in md.value for md in app.markdown)


def test_gallery_filter_on_critters():
    app = run_app()
    app.radio[0].set_value("Critter").run(timeout=30)
    assert not app.exception
    assert len(app.get("image")) == 24


def test_gallery_filter_on_colour():
    app = run_app()
    app.get("button_group")[0].set_value(["Purple"]).run(timeout=30)
    assert not app.exception
    assert len(app.get("image")) == 8


def test_link_button_opens_linked_card():
    app = run_app()
    app.button(key="link_Twig Barge").click().run(timeout=30)
    assert not app.exception
    assert "Barge Toad" in [h.value for h in app.subheader]
