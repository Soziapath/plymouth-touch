"""Generate coverage masks only. Key colors and geometry are chosen at boot."""
import sys
from PIL import Image, ImageDraw, ImageFont

# Numeric IDs above printable ASCII are the five action icons.
def icon(index, size):
    im = Image.new("L", (128, 128))
    d = ImageDraw.Draw(im)

    def line(*points):
        d.line(points, fill=255, width=9, joint="curve")

    if index == 127:  # Shift
        line((25, 58), (64, 19), (103, 58))
        line((64, 20), (64, 107))
    elif index == 128:  # Backspace
        line((8, 64), (39, 27), (117, 27), (117, 101), (39, 101), (8, 64))
        line((58, 46), (94, 82))
        line((58, 82), (94, 46))
    elif index == 129:  # Return
        line((107, 22), (107, 74), (20, 74))
        line((48, 44), (18, 74), (48, 104))
    elif index == 130:  # Hide
        d.rounded_rectangle((7, 12, 121, 78), 12, outline=255, width=8)
        for x in range(24, 112, 20):
            for y in (28, 48):
                d.rounded_rectangle((x, y, x + 9, y + 9), 2, fill=255)
        line((39, 92), (64, 114), (89, 92))
    else:  # Space
        line((9, 47), (9, 78), (119, 78), (119, 47))
    return im.resize((size, size), Image.Resampling.LANCZOS)


def glyph(font, index, size):
    if index > 126:
        return icon(index, size), 0
    im = Image.new("L", (size, size * 2))
    ImageDraw.Draw(im).text((size / 2, size), chr(index), fill=255, font=font, anchor="mm")
    box = im.getbbox()
    # Align mixed-case word labels on the same baseline.
    _, top, _, bottom = font.getbbox("A", anchor="mm")
    offset = (box[1] + box[3] - top - bottom) // 2 - size
    return im.crop(box), offset


sizes = (10, 12, 14, 16, 18, 21, 24, 28, 32, 36, 42, 48, 56, 64, 76, 90, 108)
data = bytearray()
print("static const struct { unsigned size; struct { unsigned offset, w, h; int dy; } glyphs[132]; } atlas[] = {")
for size in sizes:
    font = ImageFont.truetype(sys.argv[1], size)
    print("  { %d, {" % size)
    for code in range(33, 132):
        mask, offset = glyph(font, code, size)
        print("    [%d] = { %d, %d, %d, %d }," % (code, len(data), *mask.size, offset))
        data.extend(mask.tobytes())
    print("  } },")
print("};\nstatic const unsigned char coverage[] = {")
for start in range(0, len(data), 32):
    print(",".join(map(str, data[start:start + 32])) + ",")
print("};")
