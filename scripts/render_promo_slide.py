from pathlib import Path
from PIL import Image, ImageDraw, ImageFont
import io, sys

W, H = 1080, 1350
CREAM, NAVY, YELLOW = "#F4ECD8", "#1B3A9E", "#FFD93B"
INK, RUST = "#2B2B2B", "#B5472F"
FONT_DIR = Path("/usr/share/fonts/truetype/dejavu")

def font(size, bold=False):
    name = "DejaVuSans-Bold.ttf" if bold else "DejaVuSans.ttf"
    return ImageFont.truetype(str(FONT_DIR / name), size)

def make_promo_slide(cover_data, book_title, buy_link=None):
    cover = Image.open(io.BytesIO(cover_data)).convert("RGB")
    canvas = Image.new("RGB", (W, H), CREAM)
    draw = ImageDraw.Draw(canvas)

    # One centered vertical composition: header, author brand, cover, CTA.
    draw.rounded_rectangle((58, 55, 1022, 155), radius=26,
                           fill=CREAM, outline=INK, width=4)
    draw.text((540, 105), "A PRACTICAL GUIDE FOR EVERYDAY LIFE",
              font=font(29, True), fill=NAVY, anchor="mm")
    draw.rounded_rectangle((390, 185, 690, 202), radius=8, fill=YELLOW)
    draw.text((540, 245), "LEARN WITH VINCE ARLEN",
              font=font(35, True), fill=NAVY, anchor="mm")

    # Keep the full cover visible, with equal visual breathing room.
    cover.thumbnail((560, 760), Image.Resampling.LANCZOS)
    x = (W - cover.width) // 2
    y = 315 + (760 - cover.height) // 2
    draw.rounded_rectangle((x-13, y-13, x+cover.width+13, y+cover.height+13),
                           radius=12, fill=CREAM, outline=INK, width=5)
    canvas.paste(cover, (x, y))

    draw = ImageDraw.Draw(canvas)
    draw.rounded_rectangle((260, 1170, 820, 1245), radius=22,
                           fill=YELLOW, outline=INK, width=3)
    draw.text((540, 1207), "AVAILABLE ON AMAZON",
              font=font(27, True), fill=NAVY, anchor="mm")

    output = io.BytesIO()
    canvas.save(output, format="PNG", optimize=True)
    return output.getvalue()

def main():
    if len(sys.argv) != 5:
        raise SystemExit("Usage: render_promo_slide.py cover-image book-title buy-link output.png")
    cover_path, title, link, output_path = sys.argv[1:]
    data = Path(cover_path).read_bytes()
    result = make_promo_slide(data, title, link)
    Path(output_path).parent.mkdir(parents=True, exist_ok=True)
    Path(output_path).write_bytes(result)
    with Image.open(output_path) as image:
        if image.size != (W, H):
            raise SystemExit(f"Unexpected dimensions: {image.size}")
    print(f"PASS: promotional slide rendered at {W}x{H}: {output_path}")

if __name__ == "__main__":
    main()
