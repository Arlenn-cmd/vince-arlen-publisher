from pathlib import Path
from PIL import Image, ImageDraw, ImageFont
import io, sys, qrcode

W, H = 1080, 1350
CREAM, NAVY, YELLOW = "#F4ECD8", "#1B3A9E", "#FFD93B"
INK, RUST = "#2B2B2B", "#B5472F"
FONT_DIR = Path("/usr/share/fonts/truetype/dejavu")

def font(size, bold=False):
    name = "DejaVuSans-Bold.ttf" if bold else "DejaVuSans.ttf"
    return ImageFont.truetype(str(FONT_DIR / name), size)

def make_promo_slide(cover_data, book_title, buy_link):
    cover = Image.open(io.BytesIO(cover_data)).convert("RGB")
    canvas = Image.new("RGB", (W, H), CREAM)
    draw = ImageDraw.Draw(canvas)
    draw.rounded_rectangle((58, 55, 1022, 155), radius=26, fill=CREAM, outline=INK, width=4)
    draw.text((540, 105), "A PRACTICAL GUIDE FOR EVERYDAY LIFE",
              font=font(29, True), fill=NAVY, anchor="mm")
    draw.rounded_rectangle((390, 185, 690, 202), radius=8, fill=YELLOW)
    draw.text((540, 245), "LEARN WITH VINCE ARLEN",
              font=font(35, True), fill=NAVY, anchor="mm")

    cover.thumbnail((500, 580), Image.Resampling.LANCZOS)
    x = (W - cover.width) // 2
    y = 285 + (600 - cover.height) // 2
    draw.rounded_rectangle((x-13, y-13, x+cover.width+13, y+cover.height+13),
                           radius=12, fill=CREAM, outline=INK, width=5)
    canvas.paste(cover, (x, y))
    draw = ImageDraw.Draw(canvas)

    title = (book_title or "Explore the book").strip()
    title_font = font(31, True)
    lines, line = [], ""
    for word in title.split():
        candidate = word if not line else line + " " + word
        if draw.textbbox((0, 0), candidate, font=title_font)[2] <= 900:
            line = candidate
        else:
            if line: lines.append(line)
            line = word
    if line: lines.append(line)
    if len(lines) > 2:
        raise ValueError("Book title is too long for the promotional slide.")
    title_y = max(945, y + cover.height + 55)
    for line in lines:
        draw.text((540, title_y), line, font=title_font, fill=NAVY, anchor="mm")
        title_y += 42
    draw.text((540, title_y + 50), "BY VINCE ARLEN",
              font=font(23, True), fill=RUST, anchor="mm")

    qr = qrcode.QRCode(box_size=5, border=2)
    qr.add_data(buy_link)
    qr.make(fit=True)
    qr_image = qr.make_image(fill_color=INK, back_color=CREAM).convert("RGB")
    qr_image = qr_image.resize((132, 132), Image.Resampling.NEAREST)
    qr_x, qr_y = 474, 1110
    draw.rounded_rectangle((qr_x-9, qr_y-9, qr_x+141, qr_y+141),
                           radius=12, fill=CREAM, outline=INK, width=3)
    canvas.paste(qr_image, (qr_x, qr_y))
    draw = ImageDraw.Draw(canvas)
    draw.text((540, 1280), "SCAN TO FIND IT ON AMAZON",
              font=font(22, True), fill=NAVY, anchor="mm")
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
