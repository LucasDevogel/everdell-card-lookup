# Everdell card lookup

A small Streamlit app for players of the Dutch edition of Everdell: look up a card by its Dutch
name, or browse the card images, and read the English card text.

Covers the 48 critters and constructions of the base game.

## Run locally

```powershell
conda activate .\env
streamlit run app.py
```

## Rebuild the card data

`data/cards.csv` is built by `scripts/build_cards.py`. It needs the PDF
`Everdell_kaartenNL_v06.pdf` in the project folder (not in git) plus `requests`,
`beautifulsoup4` and `pypdf`:

```powershell
python scripts/build_cards.py
```

## Tests

```powershell
python -m pytest tests
```

## Sources

- Card images and English rules text: [Dized Rules – Everdell](https://rules.dized.com/game/0GI6_zUiQh2U27DV_13LJw/everdell).
  Images are linked from Dized, not stored in this repository.
- Dutch card names: Dutch translation of the cards by Karel Titeca (v06).

Fan-made reference, not affiliated with Starling Games.
