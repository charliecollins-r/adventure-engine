"""Community-card covers: a collage of paintings cut on a slant, and the hero drawn into a painting at the size he is in
the game. Used by each scenario's scripts/build_cover.py."""
from PIL import Image, ImageDraw, ImageFilter

GOLD = (196, 160, 72)


def fit_height(img, h, nearest=False):
    """The painting scaled to `h` pixels tall (nearest for pixel art, so its pixels stay hard)."""
    if img.height == h:
        return img
    return img.resize((round(img.width * h / img.height), h), Image.NEAREST if nearest else Image.LANCZOS)


def hero(img, sheet, cols, rows, height, feet, row=0, col=0, nearest=False, shadow=(0.6, 0.15, 0.45)):
    """Draw one frame of a sprite sheet into `img` (RGB, changed in place) with its feet (bottom centre) at `feet`,
    scaled to `height` pixels tall. shadow = (width as a share of the frame's drawn width, height as a share of the
    shadow's width, opacity), a soft ellipse under the feet; None for none."""
    s = Image.open(sheet).convert('RGBA')
    fw, fh = s.width // cols, s.height // rows
    f = s.crop((col * fw, row * fh, (col + 1) * fw, (row + 1) * fh))
    w = round(fw * height / fh)
    f = f.resize((w, round(height)), Image.NEAREST if nearest else Image.LANCZOS)
    x, y = round(feet[0] - w / 2), round(feet[1] - height)
    if shadow:
        sw = w * shadow[0]; sh = sw * shadow[1]
        m = Image.new('L', img.size, 0)
        ImageDraw.Draw(m).ellipse([feet[0] - sw / 2, feet[1] - sh / 2, feet[0] + sw / 2, feet[1] + sh / 2], fill=round(255 * shadow[2]))
        m = m.filter(ImageFilter.GaussianBlur(sh / 3))
        img.paste(Image.new('RGB', img.size, (0, 0, 0)), (0, 0), m)
    img.paste(f, (x, y), f)
    return img


def collage(panels, out, size=(1920, 1080), slant=110, bg=(10, 9, 7), quality=92):
    """panels: [(RGB image already `size[1]` tall, the x in it that sits at the panel's centre)]. Cuts each onto
    `size` on a slant, divides them with a dark-gold line, saves `out`."""
    W, H = size
    canvas = Image.new('RGB', size, bg)
    n = len(panels)
    edges = [round(W * i / n) for i in range(n + 1)]
    for i, (room, cx) in enumerate(panels):
        mid = (edges[i] + edges[i + 1]) / 2
        shifted = Image.new('RGB', size, bg)
        shifted.paste(room, (-int(round(cx - mid)), 0))
        lx0 = edges[i] + (slant / 2 if i else -slant); lx1 = edges[i] - (slant / 2 if i else slant)
        rx0 = edges[i + 1] + (slant / 2 if i < n - 1 else slant); rx1 = edges[i + 1] - (slant / 2 if i < n - 1 else -slant)
        mask = Image.new('L', size, 0)
        ImageDraw.Draw(mask).polygon([(lx0, 0), (rx0, 0), (rx1, H), (lx1, H)], fill=255)
        canvas.paste(shifted, (0, 0), mask)
    d = ImageDraw.Draw(canvas)
    for x in edges[1:-1]:
        top, bot = (x + slant / 2, 0), (x - slant / 2, H)
        d.line([top, bot], fill=bg, width=14)
        d.line([top, bot], fill=GOLD, width=4)
    canvas.save(out, quality=quality)
    return canvas
