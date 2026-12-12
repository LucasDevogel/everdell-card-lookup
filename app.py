"""Everdell card lookup: find a card by its Dutch name, or browse the card images.

Shows the English card image and rules text for the 48 base-game cards.
Data is built by scripts/build_cards.py and stored in data/cards.csv.

Run locally:
    streamlit run app.py
"""
from pathlib import Path

import pandas as pd
import streamlit as st

DATA_PATH = Path(__file__).parent / "data" / "cards.csv"
GALLERY_COLUMNS = 4

st.set_page_config(page_title="Everdell card lookup", page_icon="🌳", layout="wide")


@st.cache_data
def load_cards() -> pd.DataFrame:
    """Load the card table once and keep it in memory (cached between reruns)."""
    return pd.read_csv(DATA_PATH).sort_values("dutch_name").reset_index(drop=True)


def show_card_details(card: pd.Series) -> None:
    """Show one card: image on the left, names and English text on the right."""
    left, right = st.columns([1, 2])
    with left:
        st.image(card["image_url"], width="stretch")
    with right:
        st.subheader(card["english_name"])
        st.caption(f"Dutch: **{card['dutch_name']}** · {card['kind']}")
        st.write(card["text_en"])
        st.markdown(f"[Rules page on Dized]({card['dized_url']})")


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
        show_card_details(cards[cards["dutch_name"] == dutch_name].iloc[0])

with gallery_tab:
    kind = st.radio(
        "Show", ["All", "Critter", "Construction"], horizontal=True, label_visibility="collapsed"
    )
    shown = cards if kind == "All" else cards[cards["kind"] == kind]

    # Lay the cards out in rows of GALLERY_COLUMNS columns.
    for start in range(0, len(shown), GALLERY_COLUMNS):
        row = shown.iloc[start : start + GALLERY_COLUMNS]
        for column, (_, card) in zip(st.columns(GALLERY_COLUMNS), row.iterrows()):
            with column:
                st.image(card["image_url"], width="stretch")
                st.markdown(f"**{card['dutch_name']}** · {card['english_name']}")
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
