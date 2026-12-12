# Everdell card lookup

A small Streamlit app for players of the Dutch edition of Everdell: look up a card by its Dutch
name, or browse the card images, and read the English card text.

Covers the 48 critters and constructions and the 16 Special Events of the base game.

- **Search by Dutch name**: card image, English text, card colour, the linked card, and the
  Special Events that need the card.
- **Card gallery**: filter by Critter/Construction and by card colour; the 🔗 button under a
  card shows its linked card (a Construction lets you play its linked Critter for free), the 🎉
  button the Special Events that need the card.
- **Special Events**: all 16 events with English text and a Dutch translation; the 🃏 button
  shows the cards an event requires.

## Data

- `data/cards.csv`: Dutch and English names, English rules text and image links, built by
  `scripts/build_cards.py`.
- `data/card_details.csv`: card colour and linked cards, read by hand from the card images.
  `tests/test_app.py` checks that every link points both ways.
- `data/special_events.csv`: the 16 Special Events, read by hand from a photo of the cards
  (`data/special_events.png`): required cards, English text and a Dutch translation. In the
  Dutch text, `{Monastery}` etc. is filled in with the current Dutch card name.
- `images/events/`: one image per event, cut from the photo by `scripts/crop_events.py`.
- `data/dutch_name_overrides.csv`: your own Dutch names (see below).

## Change a Dutch name

The Dutch names come from the translation PDF. To use another name (for example the name
printed on your own cards), add a line to `data/dutch_name_overrides.csv`:

```csv
english_name,dutch_name
Monastery,Abdij
Path of the Pilgrims,Pelgrimstocht
```

Use the English name exactly as the app shows it (cards and Special Events both work). The new
name is used everywhere: search, gallery, buttons and inside the Dutch event texts. No script
needs to run; restart or refresh the app.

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

## Credits

- **Everdell** is designed by James A. Wilson and published by Starling Games. All card art,
  card names and card text are © Starling Games and their artists.
- **Card images and English rules text**: [Dized Rules – Everdell](https://rules.dized.com/game/0GI6_zUiQh2U27DV_13LJw/everdell),
  the official rules maintained with the publisher. Images are linked from Dized, not stored
  in this repository.
- **Special Event images**: cropped from a photo of the cards in a player's strategy guide on
  BoardGameGeek. The Dutch event texts are our own translation.
- **Dutch card names**: *Everdell – Nederlandstalige vertaling kaarten* (v06), a Dutch translation
  of the cards by Karel Titeca.

This is a non-commercial, fan-made reference for players. It is not affiliated with or endorsed
by Starling Games or Dized. If you are a rights holder and want something changed or removed,
please open an issue.
