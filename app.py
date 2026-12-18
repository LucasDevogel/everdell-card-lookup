"""Everdell card lookup: find a card by its Dutch name, browse the card images, and see which
Special Events each card counts towards.

Shows the English card image and rules text for the 48 base-game cards, their card colour,
the linked card (a Construction lets you play its linked Critter for free), and the 16 Special
Events with the cards they require.

Data:
- data/cards.csv                built by scripts/build_cards.py (names, English text, image links)
- data/card_details.csv         read by hand from the card images (colour, linked cards)
- data/special_events.csv       read by hand from the event cards (requirements, text, translation)
- data/dutch_name_overrides.csv optional: your own Dutch names, used instead of the PDF names
- images/events/*.png           made by scripts/crop_events.py

Run locally:
    streamlit run app.py
"""
from pathlib import Path

import pandas as pd
import streamlit as st

ROOT = Path(__file__).parent
DATA_DIR = ROOT / "data"
EVENT_IMAGE_DIR = ROOT / "images" / "events"
GALLERY_COLUMNS = 4
EVENT_COLUMNS = 5

# Card colours and the card class (with its effect timing) each colour stands for.
COLORS = {
    "Tan": ("🟤", "Traveler", "activates once, when played"),
    "Green": ("🟢", "Production", "when played and at Prepare for Season in spring and autumn"),
    "Red": ("🔴", "Destination", "activates when you place a worker on it"),
    "Blue": ("🔵", "Governance", "ongoing discount or bonus"),
    "Purple": ("🟣", "Prosperity", "bonus points at game end"),
}

st.set_page_config(page_title="Everdell card lookup", page_icon="🌳", layout="wide")


# --- Data -------------------------------------------------------------------------------------

def apply_overrides(table: pd.DataFrame, overrides: dict[str, str]) -> pd.DataFrame:
    """Replace Dutch names by the ones in data/dutch_name_overrides.csv, where given."""
    table = table.copy()
    table["dutch_name"] = table["english_name"].map(overrides).fillna(table["dutch_name"])
    return table


def data_version() -> tuple[float, ...]:
    """Last-modified times of the data files: when a file changes, the cache is refreshed."""
    return tuple(path.stat().st_mtime for path in sorted(DATA_DIR.glob("*.csv")))


@st.cache_data
def load_data(data_dir: str, version: tuple[float, ...]) -> tuple[pd.DataFrame, pd.DataFrame]:
    """Load cards and Special Events (cached until data_dir or a data file changes).

    'version' is not used inside the function; it is part of the cache key, so editing for example
    data/dutch_name_overrides.csv shows up after a browser refresh, without restarting the app.
    """
    folder = Path(data_dir)
    overrides_table = pd.read_csv(folder / "dutch_name_overrides.csv").dropna()
    overrides = dict(zip(overrides_table["english_name"], overrides_table["dutch_name"].str.strip()))

    cards = pd.read_csv(folder / "cards.csv").merge(
        pd.read_csv(folder / "card_details.csv"), on="english_name", validate="one_to_one"
    )
    cards = apply_overrides(cards, overrides)
    cards = cards.sort_values("dutch_name").set_index("english_name", drop=False)

    events = apply_overrides(pd.read_csv(folder / "special_events.csv"), overrides)
    events["requires"] = events["requires"].fillna("").str.split(";").map(lambda x: [n for n in x if n])
    # Fill the {English name} placeholders in the Dutch text with the current Dutch card names.
    dutch_names = dict(zip(cards["english_name"], cards["dutch_name"]))
    events["text_nl"] = events["text_nl"].map(lambda text: text.format_map(dutch_names))
    events["image_path"] = events["slug"].map(lambda slug: str(EVENT_IMAGE_DIR / f"{slug}.png"))
    events = events.sort_values("dutch_name").set_index("slug", drop=False)
    return cards, events


def events_for(card_name: str) -> pd.DataFrame:
    """The Special Events that require this card."""
    return events[events["requires"].map(lambda required: card_name in required)]


# --- Small helpers ----------------------------------------------------------------------------

def color_label(color: str) -> str:
    """Short label for a card colour, e.g. '🟢 Production'."""
    icon, card_class, _ = COLORS[color]
    return f"{icon} {card_class}"


def both_names(english_name: str) -> str:
    """'Dutch (English)' for a card."""
    return f"{cards.loc[english_name, 'dutch_name']} ({english_name})"


def linked_names(card: pd.Series) -> list[str]:
    """English names of the linked cards ('Any' for the Ever Tree)."""
    return card["linked_cards"].split(";")


def link_label(card: pd.Series) -> str:
    """Button text for the linked card(s), using the Dutch names."""
    names = linked_names(card)
    if names == ["Any"]:
        return "🔗 Any critter"
    return "🔗 " + " / ".join(cards.loc[name, "dutch_name"] for name in names)


def link_explanation(card: pd.Series) -> str:
    """One sentence that explains the free-play link from this card's point of view."""
    if card["linked_cards"] == "Any":
        return "The Ever Tree lets you play **any** Critter for free (once)."
    if card["kind"] == "Construction":
        return f"Having **{card['dutch_name']}** in your city lets you play this Critter for free:"
    return f"You can play **{card['dutch_name']}** for free if this Construction is in your city:"


def event_button_label(card_events: pd.DataFrame) -> str:
    """Button text for the Special Events a card counts towards."""
    if len(card_events) == 1:
        return f"🎉 {card_events.iloc[0]['dutch_name']}"
    return f"🎉 {len(card_events)} Special Events"


# --- Building blocks --------------------------------------------------------------------------

def show_card(card: pd.Series) -> None:
    """Show one card: image on the left, names, colour and English text on the right."""
    left, right = st.columns([1, 2])
    with left:
        st.image(card["image_url"], width="stretch")
    with right:
        st.subheader(card["english_name"])
        st.caption(
            f"Dutch: **{card['dutch_name']}** · {card['kind']} · "
            f"{color_label(card['color'])}: {COLORS[card['color']][2]}"
        )
        st.write(card["text_en"])
        st.markdown(f"[Rules page on Dized]({card['dized_url']})")


def show_event(event: pd.Series) -> None:
    """Show one Special Event: image, requirement, English text and Dutch translation."""
    left, right = st.columns([1, 2])
    with left:
        st.image(event["image_path"], width=230)
    with right:
        st.subheader(event["english_name"])
        st.caption(f"Dutch: **{event['dutch_name']}** · Special Event")
        if event["requires"]:
            st.markdown("**Requires:** " + ", ".join(both_names(n) for n in event["requires"]))
        else:
            st.markdown(f"**Requires:** {event['requirement_printed']}")
        st.write(event["text_en"])
        st.markdown(f"🇳🇱 *{event['text_nl']}*")
        if pd.notna(event["note"]):
            st.warning(event["note"])


def show_linked_cards(card: pd.Series) -> None:
    """Show the card(s) linked to this card."""
    st.info(link_explanation(card))
    for name in linked_names(card):
        if name != "Any":
            show_card(cards.loc[name])


@st.dialog("Linked card", width="large")
def linked_dialog(english_name: str) -> None:
    """Pop-up window with the cards linked to the chosen card."""
    show_linked_cards(cards.loc[english_name])


@st.dialog("Special Events for this card", width="large")
def events_dialog(english_name: str) -> None:
    """Pop-up window with the Special Events that require the chosen card."""
    st.info(f"**{both_names(english_name)}** is required for:")
    for _, event in events_for(english_name).iterrows():
        show_event(event)


def show_required_cards(event: pd.Series) -> None:
    """Show the cards a Special Event requires."""
    st.info(f"To achieve **{event['dutch_name']}** ({event['english_name']}) you need:")
    if not event["requires"]:
        st.write(event["text_en"])
    for name in event["requires"]:
        show_card(cards.loc[name])


@st.dialog("Cards required for this Special Event", width="large")
def required_dialog(slug: str) -> None:
    """Pop-up window with the cards a Special Event requires."""
    show_required_cards(events.loc[slug])


# --- Page -------------------------------------------------------------------------------------

cards, events = load_data(str(DATA_DIR), data_version())

st.title("🌳 Everdell card lookup")
st.write(
    "Find a card from the Dutch edition and read its English text. "
    f"Covers the {len(cards)} critters and constructions and the {len(events)} Special Events "
    "of the base game."
)

search_tab, gallery_tab, events_tab = st.tabs(
    ["🔎 Search by Dutch name", "🖼️ Card gallery", "🎉 Special Events"]
)

with search_tab:
    # One search box for cards and Special Events. Each option is the text shown in the list;
    # the dict says what it points to: ("card", English name) or ("event", slug).
    search_options = {name: ("card", english) for english, name in cards["dutch_name"].items()}
    search_options |= {
        f"{name} (Special Event)": ("event", slug) for slug, name in events["dutch_name"].items()
    }
    choice = st.selectbox(
        "Dutch card or Special Event name",
        options=sorted(search_options, key=str.lower),
        index=None,
        placeholder="Start typing, e.g. 'boer', 'kerk' or 'vuurwerk'…",
    )
    if choice and search_options[choice][0] == "event":
        event = events.loc[search_options[choice][1]]
        show_event(event)
        st.markdown("#### 🃏 Cards this event needs")
        show_required_cards(event)
    elif choice:
        card = cards.loc[search_options[choice][1]]
        show_card(card)
        st.markdown("#### 🔗 Linked card")
        show_linked_cards(card)
        card_events = events_for(card["english_name"])
        if not card_events.empty:
            st.markdown("#### 🎉 Special Events that need this card")
            for _, event in card_events.iterrows():
                show_event(event)

with gallery_tab:
    kind_column, color_column = st.columns([1, 3])
    with kind_column:
        kind = st.radio("Card type", ["All", "Critter", "Construction"], horizontal=True)
    with color_column:
        chosen_colors = st.pills(
            "Card colour (none selected = all)",
            options=list(COLORS),
            format_func=color_label,
            selection_mode="multi",
        )
    st.caption(" · ".join(f"{color_label(c)}: {COLORS[c][2]}" for c in COLORS))

    shown = cards
    if kind != "All":
        shown = shown[shown["kind"] == kind]
    if chosen_colors:
        shown = shown[shown["color"].isin(chosen_colors)]
    st.write(
        f"{len(shown)} cards · 🔗 shows the linked card, 🎉 the Special Events that need the card."
    )

    # Lay the cards out in rows of GALLERY_COLUMNS columns.
    for start in range(0, len(shown), GALLERY_COLUMNS):
        row = shown.iloc[start : start + GALLERY_COLUMNS]
        for column, (_, card) in zip(st.columns(GALLERY_COLUMNS), row.iterrows()):
            with column:
                name = card["english_name"]
                st.image(card["image_url"], width="stretch")
                st.markdown(f"**{card['dutch_name']}** · {name}")
                if st.button(link_label(card), key=f"link_{name}", width="stretch"):
                    linked_dialog(name)
                card_events = events_for(name)
                if not card_events.empty and st.button(
                    event_button_label(card_events), key=f"events_{name}", width="stretch"
                ):
                    events_dialog(name)
                with st.expander("Card text"):
                    st.write(card["text_en"])

with events_tab:
    st.write(
        "Each Special Event needs specific cards in your city. "
        "Click 🃏 under an event to see those cards."
    )
    for start in range(0, len(events), EVENT_COLUMNS):
        row = events.iloc[start : start + EVENT_COLUMNS]
        for column, (_, event) in zip(st.columns(EVENT_COLUMNS), row.iterrows()):
            with column:
                st.image(event["image_path"], width="stretch")
                st.markdown(f"**{event['dutch_name']}** · {event['english_name']}")
                if event["requires"]:
                    label = "🃏 " + " + ".join(cards.loc[n, "dutch_name"] for n in event["requires"])
                else:
                    label = "🃏 2 of each colour"
                if st.button(label, key=f"required_{event['slug']}", width="stretch"):
                    required_dialog(event["slug"])
                with st.expander("Text / tekst"):
                    st.write(event["text_en"])
                    st.markdown(f"🇳🇱 *{event['text_nl']}*")
                    if pd.notna(event["note"]):
                        st.caption(event["note"])

st.divider()
st.caption(
    "Everdell is designed by James A. Wilson and published by Starling Games; "
    "card art, names and text © Starling Games and their artists. "
    "Card images and English rules text: [Dized Rules](https://rules.dized.com/game/0GI6_zUiQh2U27DV_13LJw/everdell). "
    "Special Event images: cropped from a photo in a player's strategy guide on BoardGameGeek. "
    "Dutch card names: Dutch translation of the cards by Karel Titeca (v06). "
    "Non-commercial fan-made reference, not affiliated with or endorsed by Starling Games or Dized."
)
