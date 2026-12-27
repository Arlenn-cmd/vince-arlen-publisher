from pathlib import Path
from PIL import Image, ImageDraw, ImageFont
import json, sys

W, H = 1080, 1350
CREAM = "#F4ECD8"
NAVY = "#1B3A9E"
YELLOW = "#FFD93B"
INK = "#2B2B2B"

FONT_DIR = Path("/usr/share/fonts/truetype/dejavu")

def font(size, bold=False):
    name = "DejaVuSans-Bold.ttf" if bold else "DejaVuSans.ttf"
    return ImageFont.truetype(str(FONT_DIR / name), size)

def wrap(draw, text, face, max_width):
    words = str(text).split()
    lines, line = [], ""
    for word in words:
        candidate = word if not line else line + " " + word
        if draw.textbbox((0, 0), candidate, font=face)[2] <= max_width:
            line = candidate
        else:
            if line:
                lines.append(line)
            if draw.textbbox((0, 0), word, font=face)[2] > max_width:
                raise ValueError(f"A word is too wide for the text panel: {word!r}")
            line = word
    if line:
        lines.append(line)
    return lines

def wrapped_height(draw, lines, face, line_gap):
    if not lines:
        return 0
    return sum(draw.textbbox((0, 0), line, font=face)[3] + line_gap for line in lines) - line_gap

def draw_lines(draw, lines, xy, face, fill, line_gap):
    x, y = xy
    for line in lines:
        draw.text((x, y), line, font=face, fill=fill)
        y += draw.textbbox((0, 0), line, font=face)[3] + line_gap
    return y

def fit_copy(draw, headline, body, max_width, available_height):
    # Choose the largest readable type combination that fits; never truncate approved copy.
    for headline_size in range(56, 33, -2):
        headline_font = font(headline_size, True)
        headline_lines = wrap(draw, headline, headline_font, max_width)
        headline_gap = max(5, headline_size // 7)
        headline_height = wrapped_height(draw, headline_lines, headline_font, headline_gap)
        for body_size in range(31, 21, -1):
            body_font = font(body_size)
            body_lines = wrap(draw, body, body_font, max_width)
            body_gap = max(5, body_size // 4)
            body_height = wrapped_height(draw, body_lines, body_font, body_gap)
            total = headline_height + 15 + body_height
            if total <= available_height:
                return headline_font, headline_lines, headline_gap, body_font, body_lines, body_gap
    raise ValueError("Approved text does not fit the safe panel even at the minimum readable font size. Shorten the copy; no text was removed.")

def crop_to_canvas(image):
    # Fill the canvas without stretching or distorting the generated illustration.
    source_ratio = image.width / image.height
    target_ratio = W / H
    if source_ratio > target_ratio:
        new_width = round(image.height * target_ratio)
        left = (image.width - new_width) // 2
        image = image.crop((left, 0, left + new_width, image.height))
    elif source_ratio < target_ratio:
        new_height = round(image.width / target_ratio)
        top = (image.height - new_height) // 2
        image = image.crop((0, top, image.width, top + new_height))
    return image.resize((W, H), Image.Resampling.LANCZOS)

def main():
    if len(sys.argv) != 4:
        raise SystemExit("Usage: render_carousel.py approved-copy.json raw-dir output-dir")
    data_path, raw_dir, out_dir = map(Path, sys.argv[1:4])
    post = json.loads(data_path.read_text(encoding="utf-8"))
    slides = post.get("slides", [])
    if len(slides) != 3:
        raise SystemExit("Expected exactly three approved slide text records.")
    out_dir.mkdir(parents=True, exist_ok=True)

    for i, slide in enumerate(slides, start=1):
        raw = raw_dir / f"slide-{i}.png"
        if not raw.is_file() or raw.stat().st_size == 0:
            raise SystemExit(f"Missing AI background: {raw}")
        try:
            with Image.open(raw) as source:
                image = crop_to_canvas(source.convert("RGB"))
        except Exception as exc:
            raise SystemExit(f"Slide {i} background is not a valid image: {exc}")

        headline = str(slide.get("headline", "")).strip()
        body = str(slide.get("body", "")).strip()
        if not headline or not body:
            raise SystemExit(f"Slide {i} is missing headline or body text.")

        # Cream panel and fixed brand elements; exact approved text is rendered below.
        card = Image.new("RGBA", (W, H), (0, 0, 0, 0))
        cd = ImageDraw.Draw(card)
        cd.rounded_rectangle((58, 65, 1022, 590), radius=34,
                             fill=(244, 236, 216, 242),
                             outline=(43, 43, 43, 220), width=4)
        image = Image.alpha_composite(image.convert("RGBA"), card)
        d = ImageDraw.Draw(image)
        d.rounded_rectangle((92, 100, 290, 124), radius=10, fill=YELLOW)
        d.text((94, 158), f"VINCE ARLEN  /  {i:02d}",
               font=font(22, True), fill=NAVY)

        available_height = 590 - 205 - 28
        try:
            hf, hl, hg, bf, bl, bg = fit_copy(d, headline, body, 860, available_height)
        except ValueError as exc:
            raise SystemExit(f"Slide {i}: {exc}")

        y = draw_lines(d, hl, (94, 215), hf, NAVY, hg) + 15
        draw_lines(d, bl, (96, y), bf, INK, bg)

        # Brand footer
        d.rounded_rectangle((58, 1245, 1022, 1300), radius=18,
                           fill=CREAM, outline=INK, width=2)
        d.text((540, 1272), "PRACTICAL KNOWLEDGE • CLEAR EXPLANATIONS",
               font=font(19, True), fill=NAVY, anchor="mm")
        dest = out_dir / f"slide-{i}.png"
        image.convert("RGB").save(dest, "PNG", optimize=True)
        with Image.open(dest) as check:
            if check.size != (W, H):
                raise SystemExit(f"Wrong dimensions for {dest}: {check.size}")
        print(f"Rendered slide {i}: {dest} ({W}x{H})")

if __name__ == "__main__":
    main()
