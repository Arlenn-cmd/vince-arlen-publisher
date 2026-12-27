from pathlib import Path
from PIL import Image, ImageDraw, ImageFont
import io, sys

W, H = 1080, 1350
CREAM, NAVY, YELLOW = "#F4ECD8", "#1B3A9E", "#FFD93B"
INK, RUST, COPPER, SKY = "#2B2B2B", "#B5472F", "#C69A4B", "#5BA8D8"
FONT_DIR = Path("/usr/share/fonts/truetype/dejavu")

def font(size, bold=False):
    name = "DejaVuSans-Bold.ttf" if bold else "DejaVuSans.ttf"
    return ImageFont.truetype(str(FONT_DIR / name), size)

def line(draw, points, fill=INK, width=4):
    draw.line(points, fill=fill, width=width, joint="curve")

def sparkle(draw, cx, cy, size, color=YELLOW):
    line(draw, [(cx, cy-size), (cx+2, cy-5), (cx+size, cy)], INK, 3)
    line(draw, [(cx+size, cy), (cx+4, cy+3), (cx, cy+size)], INK, 3)
    line(draw, [(cx, cy+size), (cx-3, cy+4), (cx-size, cy)], INK, 3)
    line(draw, [(cx-size, cy), (cx-4, cy-3), (cx, cy-size)], INK, 3)
    draw.ellipse((cx-5, cy-5, cx+5, cy+5), fill=color, outline=INK, width=2)

def pencil_doodle(draw, x, y, scale=1.0):
    pts = [(x, y+18*scale), (x+95*scale, y-18*scale),
           (x+106*scale, y+5*scale), (x+10*scale, y+42*scale)]
    draw.polygon(pts, fill=YELLOW, outline=INK)
    line(draw, [pts[0], pts[1]], INK, 3)
    line(draw, [pts[2], pts[3]], INK, 3)
    draw.polygon([pts[1], pts[2], (x+118*scale, y-25*scale)],
                 fill=CREAM, outline=INK)
    line(draw, [(x+118*scale, y-25*scale), (x+106*scale, y+5*scale)], INK, 3)
    line(draw, [(x+12*scale, y+19*scale), (x+104*scale, y-13*scale)], RUST, 3)

def book_doodle(draw, x, y, scale=1.0):
    line(draw, [(x, y+38*scale), (x, y+4*scale), (x+35*scale, y+14*scale),
                (x+66*scale, y+2*scale), (x+66*scale, y+39*scale)], INK, 4)
    line(draw, [(x, y+38*scale), (x+33*scale, y+49*scale),
                (x+66*scale, y+39*scale)], INK, 4)
    line(draw, [(x+33*scale, y+14*scale), (x+33*scale, y+49*scale)], COPPER, 4)
    line(draw, [(x+8*scale, y+14*scale), (x+25*scale, y+20*scale)], NAVY, 3)
    line(draw, [(x+42*scale, y+20*scale), (x+58*scale, y+14*scale)], NAVY, 3)

def make_promo_slide(cover_data, book_title, buy_link=None):
    cover = Image.open(io.BytesIO(cover_data)).convert("RGB")
    canvas = Image.new("RGB", (W, H), CREAM)
    draw = ImageDraw.Draw(canvas)

    draw.text((540, 82), "A PRACTICAL GUIDE FOR EVERYDAY LIFE",
              font=font(28, True), fill=NAVY, anchor="mm")
    line(draw, [(325, 112), (755, 109)], YELLOW, 9)
    draw.text((540, 174), "LEARN WITH VINCE ARLEN",
              font=font(35, True), fill=INK, anchor="mm")

    cover.thumbnail((580, 840), Image.Resampling.LANCZOS)
    x = (W - cover.width) // 2
    y = 225 + (840 - cover.height) // 2
    frame = (x-16, y-16, x+cover.width+16, y+cover.height+16)
    draw.rounded_rectangle((frame[0]+7, frame[1]+8, frame[2]+7, frame[3]+8),
                           radius=10, fill="#E8DDC5")
    draw.rounded_rectangle(frame, radius=12, fill=CREAM, outline=INK, width=5)
    draw.arc((frame[0]+5, frame[1]+5, frame[2]-5, frame[3]-5),
             start=185, end=350, fill=COPPER, width=2)
    canvas.paste(cover, (x, y))
    draw = ImageDraw.Draw(canvas)

    pencil_doodle(draw, 72, 440, 0.72)
    book_doodle(draw, 905, 610, 1.05)
    sparkle(draw, 145, 690, 17, YELLOW)
    sparkle(draw, 930, 390, 14, SKY)
    sparkle(draw, 865, 930, 12, RUST)

    draw.text((540, 1190), "DISCOVER THE SERIES",
              font=font(28, True), fill=NAVY, anchor="mm")
    line(draw, [(390, 1223), (690, 1220)], YELLOW, 8)
    draw.text((540, 1265), "AVAILABLE ON AMAZON",
              font=font(21, True), fill=RUST, anchor="mm")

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
