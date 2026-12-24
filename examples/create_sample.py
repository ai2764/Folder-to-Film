"""Create four sequential frames without external assets."""

from pathlib import Path
from PIL import Image, ImageDraw


def sample(folder):
    folder.mkdir(parents=True, exist_ok=True)
    for n, brief, positions in [
        (
            "01",
            "Red sailboat drifts right. Wide shot",
            (155, 302),
        ),
        (
            "03",
            "Sailboat crosses the sunset. Hold wide",
            (302, 480),
        ),
    ]:
        for index, x in enumerate(positions, int(n)):
            im = Image.new("RGB", (640, 352), "#F8CEAD")
            d = ImageDraw.Draw(im)
            d.ellipse((365, 42, 499, 176), fill="#fff5c8")
            d.polygon(
                [
                    (0, 137),
                    (74, 92),
                    (182, 164),
                    (246, 119),
                    (406, 189),
                    (548, 115),
                    (640, 165),
                    (640, 218),
                    (0, 218),
                ],
                fill="#8D7A85",
            )
            d.rectangle((0, 180, 639, 351), fill="#286479")
            for i in range(22):
                start = 430 - (i % 3 + 1) * 13
                d.line(
                    (start, 185 + 7 * i, 880 - start, 185 + 7 * i),
                    fill="#ebbe93",
                    width=3,
                )
            d.line((x, 121, x, 266), fill="#253142", width=3)
            d.polygon([(x - 4, 131), (x - 4, 242), (x - 76, 242)], fill="#FF5141")
            d.polygon([(x + 4, 163), (x + 4, 242), (x + 57, 242)], fill="#FFEDD2")
            d.polygon(
                [(x - 74, 252), (x + 75, 252), (x + 48, 276), (x - 52, 276)],
                fill="#19293D",
            )
            d.line((x - 106, 278, x + 49, 278), fill="#f4f3d9", width=3)
            im.save(folder / f"{index:02d}_{brief}.png")


if __name__ == "__main__":
    sample(Path(__file__).resolve().parent / "Sailboat")
