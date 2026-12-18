"""Tests for the card data and for app.py, using Streamlit's built-in AppTest (no browser needed).

Run from the project folder:
    python -m pytest tests
"""
import re
import shutil
from pathlib import Path

import pandas as pd
from streamlit.testing.v1 import AppTest

PROJECT = Path(__file__).resolve().parent.parent
DATA = PROJECT / "data"
APP = str(PROJECT / "app.py")


def run_app(app_path: str = APP) -> AppTest:
    return AppTest.from_file(app_path).run(timeout=30)


def subheaders(app: AppTest) -> list[str]:
    return [h.value for h in app.subheader]


# --- Data: cards ------------------------------------------------------------------------------

def test_data_file_is_complete():
    cards = pd.read_csv(DATA / "cards.csv")
    assert len(cards) == 48
    assert cards["dutch_name"].is_unique
    assert cards.notna().all().all()
    assert (cards["kind"].value_counts() == 24).all()


def test_card_details_match_cards():
    cards = pd.read_csv(DATA / "cards.csv")
    details = pd.read_csv(DATA / "card_details.csv")
    assert sorted(details["english_name"]) == sorted(cards["english_name"])
    assert set(details["color"]) == {"Tan", "Green", "Red", "Blue", "Purple"}
    assert details["color"].value_counts()["Green"] == 16


def test_links_are_two_way():
    """If Crane links to Architect, Architect must link back to Crane (Ever Tree links to 'Any')."""
    cards = pd.read_csv(DATA / "cards.csv").merge(pd.read_csv(DATA / "card_details.csv"), on="english_name")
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


# --- Data: Special Events and overrides -------------------------------------------------------

def test_special_events_are_complete():
    events = pd.read_csv(DATA / "special_events.csv")
    card_names = set(pd.read_csv(DATA / "cards.csv")["english_name"])
    assert len(events) == 16
    assert events["slug"].is_unique and events["dutch_name"].is_unique
    for event in events.itertuples():
        assert (PROJECT / "images" / "events" / f"{event.slug}.png").exists(), event.slug
        required = [] if pd.isna(event.requires) else event.requires.split(";")
        assert set(required) <= card_names, f"{event.english_name}: unknown card in {required}"
        # Every event needs exactly 2 specific cards, except The Everdell Games (2 of each colour).
        assert len(required) == (0 if event.slug == "the_everdell_games" else 2)
        placeholders = set(re.findall(r"\{(\w[\w ]*)\}", event.text_nl))
        assert placeholders <= card_names, f"{event.english_name}: unknown placeholder {placeholders}"


def test_overrides_only_use_known_names():
    overrides = pd.read_csv(DATA / "dutch_name_overrides.csv")
    known = set(pd.read_csv(DATA / "cards.csv")["english_name"]) | set(
        pd.read_csv(DATA / "special_events.csv")["english_name"]
    )
    assert set(overrides["english_name"]) <= known


def test_override_changes_card_and_event_texts(tmp_path):
    """A Dutch name in the overrides file replaces the PDF name everywhere, also inside event texts."""
    for item in ("app.py", "data", "images"):
        source = PROJECT / item
        (shutil.copytree if source.is_dir() else shutil.copy)(source, tmp_path / item)
    (tmp_path / "data" / "dutch_name_overrides.csv").write_text(
        "english_name,dutch_name\nMonastery,Abdij\nPath of the Pilgrims,Pelgrimstocht\n", encoding="utf-8"
    )
    app = run_app(str(tmp_path / "app.py"))
    app.selectbox[0].select("Abdij").run(timeout=30)
    assert not app.exception
    assert subheaders(app)[0] == "Monastery"
    texts = [md.value for md in app.markdown]
    assert any("Pelgrimstocht" in t for t in [c.value for c in app.caption])
    assert any("elke werker in je Abdij" in t for t in texts)


# --- App --------------------------------------------------------------------------------------

def test_app_starts_without_errors():
    app = run_app()
    assert not app.exception
    # 48 card images in the gallery + 16 event images in the Special Events tab.
    assert len(app.get("image")) == 48 + 16


def test_search_by_dutch_name_shows_card_and_linked_card():
    app = run_app()
    app.selectbox[0].select("Boerderij").run(timeout=30)
    assert not app.exception
    titles = subheaders(app)
    assert titles[0] == "Farm"
    assert {"Husband", "Wife"} <= set(titles)  # the Farm lets you play both for free
    assert any("gain 1 berry" in md.value for md in app.markdown)


def test_search_shows_special_events_for_card():
    app = run_app()
    app.selectbox[0].select("Kapel").run(timeout=30)
    assert not app.exception
    assert "Pristine Chapel Ceiling" in subheaders(app)


def test_own_dutch_names_for_husband_and_wife():
    """Our edition calls Husband/Wife 'Man'/'Vrouw' (set in data/dutch_name_overrides.csv)."""
    app = run_app()
    options = app.selectbox[0].options
    assert {"Man", "Vrouw"} <= set(options)
    assert not {"Boer", "Boerin"} & set(options)
    # The Farm's link button and the Flying Doctor Service text use the new names too.
    assert app.button(key="link_Farm").label == "🔗 Man / Vrouw"
    app.button(key="required_flying_doctor_service").click().run(timeout=30)
    assert any("Man/Vrouw-paar" in md.value for md in app.markdown)


def test_own_dutch_names_for_bard_and_clocktower():
    """Our edition calls the Bard 'Zanger' and the Clocktower 'Klokkentoren'."""
    app = run_app()
    options = app.selectbox[0].options
    assert {"Zanger", "Klokkentoren"} <= set(options)
    assert not {"Bard", "Kloktoren"} & set(options)


def test_search_finds_special_event_and_its_cards():
    app = run_app()
    options = app.selectbox[0].options
    assert len(options) == 48 + 16
    app.selectbox[0].select("Een avond vuurwerk (Special Event)").run(timeout=30)
    assert not app.exception
    titles = subheaders(app)
    assert titles[0] == "An Evening of Fireworks"
    assert "Lookout" in titles  # one of the cards this event needs


def test_gallery_filter_on_critters():
    app = run_app()
    app.radio[0].set_value("Critter").run(timeout=30)
    assert not app.exception
    assert len(app.get("image")) == 24 + 16


def test_gallery_filter_on_colour():
    app = run_app()
    app.get("button_group")[0].set_value(["Purple"]).run(timeout=30)
    assert not app.exception
    assert len(app.get("image")) == 8 + 16


def test_link_button_opens_linked_card():
    app = run_app()
    app.button(key="link_Twig Barge").click().run(timeout=30)
    assert not app.exception
    assert "Barge Toad" in subheaders(app)


def test_event_button_under_card_opens_event():
    app = run_app()
    app.button(key="events_Chapel").click().run(timeout=30)
    assert not app.exception
    assert "Pristine Chapel Ceiling" in subheaders(app)


def test_cards_without_event_have_no_event_button():
    app = run_app()
    keys = {b.key for b in app.button}
    assert "events_Farm" not in keys  # the Farm is not required by any Special Event
    assert "events_Lookout" in keys   # An Evening of Fireworks ('Tower' on the card)


def test_required_button_under_event_opens_cards():
    app = run_app()
    app.button(key="required_croak_wart_cure").click().run(timeout=30)
    assert not app.exception
    assert {"Undertaker", "Barge Toad"} <= set(subheaders(app))
