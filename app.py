"""Everdell card lookup: find a card by its Dutch name, or browse the card images.

Shows the English card image and rules text for the 48 base-game cards, their card colour,
and the linked card: a Construction lets you play its linked Critter for free.

Data:
- data/cards.csv         built by scripts/build_cards.py (names, English text, image links)
- data/card_details.csv  read by hand from the card images (colour, linked cards)

Run locally:
    streamlit run app.py
"""
from pathlib import Path

import pandas as pd
import streamlit as st

DATA_DIR = Path(__file__).parent / "data"
GALLERY_COLUMNS = 4

# Card colours and the card class (with its effect timing) each colour stands for.
COLORS = {
    "Tan": ("🟤", "Traveler", "activates once, when played"),
    "Green": ("🟢", "Production", "when played and at Prepare for Season in spring and autumn"),
    "Red": ("🔴", "Destination", "activates when you place a worker on it"),
    "Blue": ("🔵", "Governance", "ongoing discount or bonus"),
    "Purple": ("🟣", "Prosperity", "bonus points at game end"),
}

st.set_page_config(page_title="Everdell card lookup", page_icon="🌳", layout="wide")


@st.cache_data
def load_cards() -> pd.DataFrame:
    """Load and combine both card tables once (cached between reruns)."""
    cards = pd.read_csv(DATA_DIR / "cards.csv")
    details = pd.read_csv(DATA_DIR / "card_details.csv")
    cards = cards.merge(details, on="english_name", how="left", validate="one_to_one")
    return cards.sort_values("dutch_name").set_index("english_name", drop=False)


def color_label(color: str) -> str:
    """Short label for a card colour, e.g. '🟢 Production'."""
    icon, card_class, _ = COLORS[color]
    return f"{icon} {card_class}"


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


def show_card(card: pd.Series, image_ratio: tuple[int, int] = (1, 2)) -> None:
    """Show one card: image on the left, names, colour and English text on the right."""
    left, right = st.columns(image_ratio)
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


cards = load_cards()

st.title("🌳 Everdell card lookup")
st.write(
    "Find a card from the Dutch edition and read its English text. "
    f"Covers the {len(cards)} critters and constructions of the base game."
)

search_tab, gallery_tab = st.tabs(["🔎 Search by Dutch name", "🖼️ Card gallery"])

with search_tab:
    dutch_name = st.selectbox(
        "Dutch card name",
        options=cards["dutch_name"],
        index=None,
        placeholder="Start typing, e.g. 'boer' or 'kerk'…",
    )
    if dutch_name:
        card = cards[cards["dutch_name"] == dutch_name].iloc[0]
        show_card(card)
        st.markdown("#### 🔗 Linked card")
        show_linked_cards(card)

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
    st.write(f"{len(shown)} cards · click the 🔗 button under a card to see its linked card.")

    # Lay the cards out in rows of GALLERY_COLUMNS columns.
    for start in range(0, len(shown), GALLERY_COLUMNS):
        row = shown.iloc[start : start + GALLERY_COLUMNS]
        for column, (_, card) in zip(st.columns(GALLERY_COLUMNS), row.iterrows()):
            with column:
                st.image(card["image_url"], width="stretch")
                st.markdown(f"**{card['dutch_name']}** · {card['english_name']}")
                if st.button(link_label(card), key=f"link_{card['english_name']}", width="stretch"):
                    linked_dialog(card["english_name"])
                with st.expander("Card text"):
                    st.write(card["text_en"])

st.divider()
st.caption(
    "Everdell is designed by James A. Wilson and published by Starling Games; "
    "card art, names and text © Starling Games and their artists. "
    "Card images and English rules text: [Dized Rules](https://rules.dized.com/game/0GI6_zUiQh2U27DV_13LJw/everdell). "
    "Dutch card names: Dutch translation of the cards by Karel Titeca (v06). "
    "Non-commercial fan-made reference, not affiliated with or endorsed by Starling Games or Dized."
)
