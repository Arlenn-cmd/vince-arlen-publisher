from pathlib import Path
from PIL import Image, ImageDraw, ImageFont
import json, sys

W, H = 1080, 1350
CREAM = "#F4ECD8"
NAVY = "#1B3A9E"
YELLOW = "#FFD93B"
INK = "#2B2B2B"

def font(size, bold=False):
    name = "DejaVuSans-Bold.ttf" if bold else "DejaVuSans.ttf"
    return ImageFont.truetype(f"/usr/share/fonts/truetype/dejavu/{name}", size)

def wrap(draw, text, face, max_width):
    words = str(text).split()
    lines, line = [], ""
    for word in words:
        candidate = word if not line else line + " " + word
        if draw.textbbox((0, 0), candidate, font=face)[2] <= max_width:
            line = candidate
        else:
            if line: lines.append(line)
            line = word
    if line: lines.append(line)
    return lines

def draw_wrapped(draw, text, xy, face, fill, max_width, line_gap=12):
    x, y = xy
    lines = wrap(draw, text, face, max_width)
    for line in lines:
        draw.text((x, y), line, font=face, fill=fill)
        y += draw.textbbox((0, 0), line, font=face)[3] + line_gap
    return y

def main():
    data_path, raw_dir, out_dir = map(Path, sys.argv[1:4])
    post = json.loads(data_path.read_text(encoding="utf-8"))
    slides = post.get("slides", [])
    if len(slides) < 3:
        raise SystemExit("Expected three approved slide text records.")
    out_dir.mkdir(parents=True, exist_ok=True)
    for i in range(1, 4):
        raw = raw_dir / f"slide-{i}.png"
        if not raw.is_file() or raw.stat().st_size == 0:
            raise SystemExit(f"Missing AI background: {raw}")
        image = Image.open(raw).convert("RGB").resize((W, H), Image.Resampling.LANCZOS)
        # Soft cream text card keeps copy readable without hiding the illustration.
        card = Image.new("RGBA", (W, H), (0, 0, 0, 0))
        cd = ImageDraw.Draw(card)
        cd.rounded_rectangle((58, 65, 1022, 565), radius=34, fill=(244, 236, 216, 239), outline=(43, 43, 43, 220), width=4)
        image = Image.alpha_composite(image.convert("RGBA"), card)
        d = ImageDraw.Draw(image)
        slide = slides[i-1]
        headline = str(slide.get("headline", "")).strip()
        body = str(slide.get("body", "")).strip()
        if not headline or not body:
            raise SystemExit(f"Slide {i} is missing headline or body text.")
        d.rounded_rectangle((92, 100, 290, 124), radius=10, fill=YELLOW)
        d.text((94, 158), f"VINCE ARLEN  /  {i:02d}", font=font(22, True), fill=NAVY)
        y = draw_wrapped(d, headline, (94, 215), font(56, True), NAVY, 870, 8)
        y += 22
        y = draw_wrapped(d, body, (96, y), font(31), INK, 860, 12)
        if y > 520:
            raise SystemExit(f"Slide {i} text exceeds the safe text panel; shorten the copy.")
        # Brand footer
        d.rounded_rectangle((58, 1245, 1022, 1300), radius=18, fill=CREAM, outline=INK, width=2)
        d.text((540, 1272), "PRACTICAL KNOWLEDGE • CLEAR EXPLANATIONS", font=font(19, True), fill=NAVY, anchor="mm")
        dest = out_dir / f"slide-{i}.png"
        image.convert("RGB").save(dest, "PNG", optimize=True)
        check = Image.open(dest)
        if check.size != (W, H):
            raise SystemExit(f"Wrong dimensions for {dest}: {check.size}")
        print(f"Rendered slide {i}: {dest} ({check.size[0]}x{check.size[1]})")

if __name__ == "__main__":
    main()
