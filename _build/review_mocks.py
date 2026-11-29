"""Contact sheet of all mockups for visual QA."""
from PIL import Image, ImageDraw, ImageFont
from config import ART, MOCK, BUILD

CW, CH, COLS = 400, 300, 7
font = ImageFont.truetype("/System/Library/Fonts/Helvetica.ttc", 18)
rows = (len(ART) + COLS - 1) // COLS
sheet = Image.new("RGB", (COLS * CW, rows * (CH + 26)), (50, 50, 50))
d = ImageDraw.Draw(sheet)
for i, a in enumerate(ART):
    im = Image.open(MOCK / f"mock_{a['no']:02d}.jpg").resize((CW - 6, CH - 6))
    r, c = divmod(i, COLS)
    sheet.paste(im, (c * CW + 3, r * (CH + 26) + 3))
    d.text((c * CW + CW // 2, r * (CH + 26) + CH + 3), f"{a['no']:02d} {a['scene']}", fill="white", font=font, anchor="mt")
sheet.save(BUILD / "review_mocks.jpg", quality=88)
