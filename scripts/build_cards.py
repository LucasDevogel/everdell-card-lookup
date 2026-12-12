"""Build data/cards.csv: the 48 Everdell base-game cards with Dutch name, English text and image link.

Sources:
- Dutch names: Everdell_kaartenNL_v06.pdf (fan translation by Karel Titeca), lines like
  "Architect (Architect): ..." = English name, Dutch name between brackets.
- English rules text and card image: the official Dized rules pages for Everdell.

Run once from the project folder:
    python scripts/build_cards.py
"""
import json
import re
import sys
import time
import unicodedata
from pathlib import Path

import pandas as pd
import requests
from bs4 import BeautifulSoup
from pypdf import PdfReader

PROJECT = Path(__file__).resolve().parent.parent
PDF_PATH = PROJECT / "Everdell_kaartenNL_v06.pdf"
OUT_PATH = PROJECT / "data" / "cards.csv"

DIZED = "https://rules.dized.com"
CATEGORIES = {
    "Critter": "/game/0GI6_zUiQh2U27DV_13LJw/-T8DyIemRQmEIOEd1eJbAw/critter-cards",
    "Construction": "/game/0GI6_zUiQh2U27DV_13LJw/TJE_BoQvRh6ekQB5l32szQ/construction-cards",
}
HEADERS = {"User-Agent": "Mozilla/5.0 (everdell card lookup, personal use)"}


def normalize(name: str) -> str:
    """Make names comparable: lowercase, letters only ('Clock Tower' == 'Clocktower')."""
    return re.sub(r"[^a-z]", "", name.lower())


def read_dutch_names(pdf_path: Path) -> dict[str, tuple[str, str]]:
    """Return {normalized English name: (English name, Dutch name)} from the PDF.

    Only the first section of the PDF (critters and constructions) is used;
    the Special Events section starts at the heading 'Speciale gebeurtenissen'.
    """
    text = "\n".join(page.extract_text() for page in PdfReader(pdf_path).pages)
    # NFKC turns typographic ligatures (e.g. 'ﬃ' in 'Oﬃce') back into normal letters.
    text = unicodedata.normalize("NFKC", text)
    text = text.split("Speciale gebeurtenissen")[0]
    pairs = {}
    # An entry starts at the beginning of a line: "English Name (Dutch Name):"
    for english, dutch in re.findall(r"^([A-Z][^()\n:]+?) \(([^()\n]+)\):", text, flags=re.M):
        pairs[normalize(english)] = (english.strip(), dutch.strip())
    return pairs


def get_page_data(path: str) -> dict:
    """Download a Dized page and return its embedded page data (Next.js JSON)."""
    response = requests.get(DIZED + path, headers=HEADERS, timeout=30)
    response.raise_for_status()
    match = re.search(
        r'<script id="__NEXT_DATA__" type="application/json">(.*?)</script>', response.text, re.S
    )
    return json.loads(match.group(1))["props"]["pageProps"]["pageData"]


def find_open_links(menus: list) -> list[dict]:
    """Find the links of the currently open category in Dized's navigation menu."""
    for menu in menus:
        if menu.get("isOpen"):
            deeper = find_open_links(menu.get("subMenus", []))
            return deeper or menu.get("links", [])
    return []


def read_card(path: str) -> dict:
    """Return the English name, rules text and image URL of one card page."""
    page = get_page_data(path)
    soup = BeautifulSoup(page["html"], "html.parser")
    image = soup.find("img")
    return {
        "english_name": page["ruleTitle"],
        "text_en": soup.get_text(" ", strip=True),
        "image_url": "https:" + image["src"] if image and image["src"].startswith("//") else None,
        "dized_url": DIZED + path,
    }


def main() -> None:
    dutch = read_dutch_names(PDF_PATH)
    print(f"PDF: {len(dutch)} name pairs found")

    rows = []
    for kind, category_path in CATEGORIES.items():
        links = find_open_links(get_page_data(category_path)["menu"])
        print(f"Dized: {len(links)} {kind} cards")
        for link in links:
            card = read_card(link["url"])
            card["kind"] = kind
            english, dutch_name = dutch.get(normalize(card["english_name"]), (None, None))
            card["dutch_name"] = dutch_name
            rows.append(card)
            time.sleep(0.5)  # be polite to the Dized server

    cards = pd.DataFrame(rows)[
        ["dutch_name", "english_name", "kind", "text_en", "image_url", "dized_url"]
    ]

    # Checks: every card must have a Dutch name, text and image.
    problems = cards[cards[["dutch_name", "text_en", "image_url"]].isna().any(axis=1)]
    if not problems.empty:
        print("WARNING - incomplete cards:\n", problems[["english_name", "dutch_name"]])

    OUT_PATH.parent.mkdir(exist_ok=True)
    cards.sort_values("dutch_name").to_csv(OUT_PATH, index=False, encoding="utf-8")
    print(f"Saved {len(cards)} cards to {OUT_PATH}")


if __name__ == "__main__":
    sys.exit(main())
