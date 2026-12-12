"""Cut the screenshot of all 16 Special Event cards into one image per event.

Input:  data/special_events.png  (3 rows of cards on a white background: 6, 5 and 5 cards)
Output: images/events/<slug>.png, in reading order (left to right, top to bottom), named after
        the slugs in data/special_events.csv.

The cards are found automatically: a card is a block of non-white pixels. First the rows are
found (horizontal bands with non-white pixels), then the cards within each row.

Run once from the project folder:
    python scripts/crop_events.py
"""
from pathlib import Path

import numpy as np
import pandas as pd
from PIL import Image

PROJECT = Path(__file__).resolve().parent.parent
SOURCE = PROJECT / "data" / "special_events.png"
EVENTS_CSV = PROJECT / "data" / "special_events.csv"
OUT_DIR = PROJECT / "images" / "events"

WHITE_THRESHOLD = 235  # a pixel counts as background if R, G and B are all above this
MIN_SIZE = 40          # ignore bands narrower than this (noise, thin gaps between cards)


def find_runs(filled: np.ndarray, min_size: int = MIN_SIZE) -> list[tuple[int, int]]:
    """Return (start, end) of every run of True values that is at least min_size long."""
    runs, start = [], None
    for i, value in enumerate(np.append(filled, False)):
        if value and start is None:
            start = i
        elif not value and start is not None:
            if i - start >= min_size:
                runs.append((start, i))
            start = None
    return runs


def split_wide_runs(runs: list[tuple[int, int]]) -> list[tuple[int, int]]:
    """Split runs that are about n times as wide as a normal card into n equal parts.

    Needed when two cards almost touch and there is no white gap between them.
    """
    typical = float(np.median([end - start for start, end in runs]))
    result = []
    for start, end in runs:
        parts = max(1, round((end - start) / typical))
        edges = np.linspace(start, end, parts + 1).astype(int)
        result.extend(zip(edges[:-1], edges[1:]))
    return result


def trim(not_white: np.ndarray, box: tuple[int, int, int, int]) -> tuple[int, int, int, int]:
    """Shrink a box to the non-white pixels inside it (removes white margins)."""
    left, top, right, bottom = box
    area = not_white[top:bottom, left:right]
    rows = np.where(area.mean(axis=1) > 0.3)[0]
    cols = np.where(area.mean(axis=0) > 0.3)[0]
    return left + cols[0], top + rows[0], left + cols[-1] + 1, top + rows[-1] + 1


def find_cards(image: Image.Image) -> list[tuple[int, int, int, int]]:
    """Return the bounding box (left, top, right, bottom) of every card, in reading order."""
    pixels = np.asarray(image.convert("RGB")).astype(int)
    not_white = (pixels < WHITE_THRESHOLD).any(axis=2)
    boxes = []
    # A row of cards: horizontal lines where a good share of the pixels are not white.
    for top, bottom in find_runs(not_white.mean(axis=1) > 0.05):
        band = not_white[top:bottom]
        # Within a row, a card: columns where most pixels are not white.
        for left, right in split_wide_runs(find_runs(band.mean(axis=0) > 0.6)):
            boxes.append(trim(not_white, (left, top, right, bottom)))
    return boxes


def main() -> None:
    image = Image.open(SOURCE)
    boxes = find_cards(image)
    slugs = pd.read_csv(EVENTS_CSV)["slug"].tolist()
    if len(boxes) != len(slugs):
        raise SystemExit(f"Found {len(boxes)} cards in the screenshot, expected {len(slugs)}.")

    OUT_DIR.mkdir(parents=True, exist_ok=True)
    for slug, box in zip(slugs, boxes):
        image.crop(box).save(OUT_DIR / f"{slug}.png")
        print(f"{slug:<32} {box}")
    print(f"Saved {len(boxes)} event images to {OUT_DIR}")


if __name__ == "__main__":
    main()
