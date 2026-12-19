import cv2
import numpy as np
from PIL import Image, ImageDraw, ImageEnhance, ImageFilter, ImageFont, ImageOps

MAX_SIDE = 1200  # larger photos are shrunk first to protect your 4 GB of RAM

NEAREST = Image.Resampling.NEAREST
BOX = Image.Resampling.BOX
LANCZOS = Image.Resampling.LANCZOS


def _cell(pixel_size, minimum=4):
    """Turn the pixel_size slider into a block size with a sensible minimum."""
    return max(minimum, int(pixel_size))


def _gray(img):
    return cv2.cvtColor(np.array(img), cv2.COLOR_RGB2GRAY)


def _from_np(arr):
    return Image.fromarray(np.clip(arr, 0, 255).astype(np.uint8))


def adjust(img, brightness=1.0, contrast=1.0, saturation=1.0, **_):
    """Apply the global sliders. Values of 1.0 mean no change."""
    img = ImageEnhance.Brightness(img).enhance(brightness)
    img = ImageEnhance.Contrast(img).enhance(contrast)
    img = ImageEnhance.Color(img).enhance(saturation)
    return img


# ---------- Original 4 effects ----------

def pixel_art(img, pixel_size=10, **_):
    w, h = img.size
    size = _cell(pixel_size, 2)
    small = img.resize((max(1, w // size), max(1, h // size)), NEAREST)
    return small.resize((w, h), NEAREST)


def black_and_white(img, **_):
    return ImageOps.grayscale(img).convert("RGB")


def pencil_sketch(img, **_):
    """Dodge-and-blend: invert, blur, then divide the gray image by the blur."""
    gray = _gray(img)
    blurred = cv2.GaussianBlur(255 - gray, (21, 21), 0)
    sketch = cv2.divide(gray, 255 - blurred, scale=256)
    return Image.fromarray(cv2.cvtColor(sketch, cv2.COLOR_GRAY2RGB))


def vintage(img, **_):
    """Sepia tone using a standard colour-transform matrix."""
    arr = np.array(img).astype(np.float32)
    matrix = np.array([
        [0.393, 0.769, 0.189],
        [0.349, 0.686, 0.168],
        [0.272, 0.534, 0.131],
    ], dtype=np.float32)
    return _from_np(arr @ matrix.T)


# ---------- Artistic effects ----------

def ascii_art(img, pixel_size=10, **_):
    """Each block of the photo becomes a character: dark blocks get dense characters."""
    w, h = img.size
    cell = _cell(pixel_size, 8)
    gray = np.array(ImageOps.grayscale(img).resize((max(1, w // cell), max(1, h // cell)), BOX))
    ramp = "@%#*+=-:. "
    out = Image.new("RGB", (gray.shape[1] * cell, gray.shape[0] * cell), "white")
    draw = ImageDraw.Draw(out)
    font = ImageFont.load_default()
    for r in range(gray.shape[0]):
        for c in range(gray.shape[1]):
            index = int((1 - gray[r, c] / 255) * (len(ramp) - 1))
            if ramp[index] != " ":
                draw.text((c * cell, r * cell), ramp[index], fill="black", font=font)
    return out


def watercolor(img, **_):
    """OpenCV's built-in stylization filter, which smooths colours into washes."""
    return _from_np(cv2.stylization(np.array(img), sigma_s=60, sigma_r=0.45))


def oil_painting(img, **_):
    """Approximation: smooth the texture, then reduce the colours into flat patches.
    A true oil-paint filter needs opencv-contrib, which this setup does not install."""
    arr = cv2.medianBlur(np.array(img), 7)
    arr = cv2.bilateralFilter(arr, 9, 75, 75)
    arr = (arr // 32) * 32 + 16
    return _from_np(arr)


def cartoon(img, **_):
    """Thick black outlines from edge detection, with flattened colours inside."""
    arr = np.array(img)
    gray = cv2.medianBlur(_gray(img), 7)
    edges = cv2.adaptiveThreshold(gray, 255, cv2.ADAPTIVE_THRESH_MEAN_C,
                                  cv2.THRESH_BINARY, 9, 9)
    color = cv2.bilateralFilter(arr, 9, 250, 250)
    return _from_np(cv2.bitwise_and(color, color, mask=edges))


def pop_art(img, **_):
    """Reduce each colour channel to 4 levels, then boost saturation."""
    poster = ImageOps.posterize(img, 2)
    return ImageEnhance.Color(poster).enhance(2.0)


def halftone(img, pixel_size=10, **_):
    """Print-style dots: darker areas get bigger black dots on white."""
    w, h = img.size
    cell = _cell(pixel_size, 4)
    small = np.array(ImageOps.grayscale(img).resize((max(1, w // cell), max(1, h // cell)), BOX))
    out = Image.new("L", (small.shape[1] * cell, small.shape[0] * cell), 255)
    draw = ImageDraw.Draw(out)
    for r in range(small.shape[0]):
        for c in range(small.shape[1]):
            radius = (1 - small[r, c] / 255) * cell * 0.7
            if radius < 0.5:
                continue
            cx, cy = c * cell + cell / 2, r * cell + cell / 2
            draw.ellipse((cx - radius, cy - radius, cx + radius, cy + radius), fill=0)
    return out


# ---------- Special effects ----------

def glitch(img, **_):
    """Shift the red and blue channels apart, then slide random horizontal bands."""
    arr = np.array(img)
    h, w = arr.shape[:2]
    out = arr.copy()
    shift = max(2, w // 100)
    out[..., 0] = np.roll(arr[..., 0], shift, axis=1)
    out[..., 2] = np.roll(arr[..., 2], -shift, axis=1)
    rng = np.random.default_rng()
    for _ in range(12):
        y = int(rng.integers(0, h))
        band = int(rng.integers(3, max(4, h // 25)))
        dx = int(rng.integers(-(w // 12), w // 12 + 1))
        out[y:y + band] = np.roll(out[y:y + band], dx, axis=1)
    return _from_np(out)


def neon(img, **_):
    """Bright cyan outlines with a pink glow, on black."""
    edges = cv2.Canny(_gray(img), 80, 160).astype(np.float32) / 255.0
    glow = cv2.GaussianBlur(edges, (0, 0), 6)
    glow_rgb = np.stack([glow * 2, np.zeros_like(glow), glow * 2], axis=-1) * 255
    core_rgb = np.stack([np.zeros_like(edges), edges, edges], axis=-1) * 255
    return _from_np(glow_rgb + core_rgb)


def thermal(img, **_):
    """Map brightness to a heat-camera colour scale."""
    colored = cv2.applyColorMap(_gray(img), cv2.COLORMAP_JET)
    return Image.fromarray(cv2.cvtColor(colored, cv2.COLOR_BGR2RGB))


def double_exposure(img, **_):
    """Screen-blend the photo with a blurred, mirrored and shifted copy of itself."""
    arr = np.array(img).astype(np.float32)
    second = ImageOps.mirror(img).filter(ImageFilter.GaussianBlur(4))
    arr2 = np.roll(np.array(second).astype(np.float32), arr.shape[1] // 8, axis=1)
    return _from_np(255 - (255 - arr) * (255 - arr2) / 255)


# ---------- Creative effects ----------

def mosaic(img, pixel_size=10, **_):
    """Square tiles with the average colour of each block, separated by grout lines."""
    w, h = img.size
    cell = _cell(pixel_size, 6)
    small = img.resize((max(1, w // cell), max(1, h // cell)), BOX)
    arr = np.array(small.resize((small.width * cell, small.height * cell), NEAREST))
    arr[::cell, :] = (arr[::cell, :] * 0.6).astype(np.uint8)
    arr[:, ::cell] = (arr[:, ::cell] * 0.6).astype(np.uint8)
    return _from_np(arr)


def cross_stitch(img, pixel_size=10, **_):
    """Limited thread palette in square stitches with a light grid."""
    w, h = img.size
    cell = _cell(pixel_size, 6)
    small = img.resize((max(1, w // cell), max(1, h // cell)), BOX)
    small = small.quantize(colors=12).convert("RGB")
    arr = np.array(small.resize((small.width * cell, small.height * cell), NEAREST))
    arr[::cell, :] = 200
    arr[:, ::cell] = 200
    return _from_np(arr)


def low_poly(img, pixel_size=10, **_):
    """Split the photo into jittered triangles, each filled with one colour."""
    arr = np.array(img)
    h, w = arr.shape[:2]
    step = max(12, _cell(pixel_size, 2) * 2)
    rng = np.random.default_rng(7)  # fixed seed so the shape stays the same when sliders move
    grid = []
    for y in range(0, h + step, step):
        row = []
        for x in range(0, w + step, step):
            jx = int(rng.integers(-(step // 3), step // 3 + 1))
            jy = int(rng.integers(-(step // 3), step // 3 + 1))
            row.append((x + jx, y + jy))
        grid.append(row)
    out = np.zeros_like(arr)
    for r in range(len(grid) - 1):
        for c in range(len(grid[0]) - 1):
            tl, tr = grid[r][c], grid[r][c + 1]
            bl, br = grid[r + 1][c], grid[r + 1][c + 1]
            for tri in ((tl, tr, bl), (tr, br, bl)):
                cx = min(max(int(sum(p[0] for p in tri) / 3), 0), w - 1)
                cy = min(max(int(sum(p[1] for p in tri) / 3), 0), h - 1)
                color = [int(v) for v in arr[cy, cx]]
                cv2.fillConvexPoly(out, np.array(tri, np.int32), color)
    return _from_np(out)


def line_art(img, **_):
    """Thin black lines on white, traced from the edges."""
    gray = cv2.GaussianBlur(_gray(img), (5, 5), 0)
    edges = cv2.Canny(gray, 60, 140)
    return _from_np(255 - edges)


def stencil(img, **_):
    """Three-tone cut-out: black, grey and white areas."""
    gray = _gray(img)
    return _from_np(np.select([gray < 85, gray < 170], [0, 128], default=255))


def silhouette(img, **_):
    """Dark subject on white. Works best when the subject is darker than the background."""
    gray = cv2.GaussianBlur(_gray(img), (5, 5), 0)
    _, mask = cv2.threshold(gray, 0, 255, cv2.THRESH_BINARY + cv2.THRESH_OTSU)
    return _from_np(mask)


def lego(img, pixel_size=10, **_):
    """Round studs in each block, with a darker rim."""
    w, h = img.size
    cell = _cell(pixel_size, 10)
    small = img.resize((max(1, w // cell), max(1, h // cell)), BOX)
    out = Image.new("RGB", (small.width * cell, small.height * cell), (235, 235, 235))
    draw = ImageDraw.Draw(out)
    pixels = small.load()
    pad = cell * 0.12
    for r in range(small.height):
        for c in range(small.width):
            color = pixels[c, r]
            rim = tuple(int(v * 0.6) for v in color)
            draw.ellipse((c * cell + pad, r * cell + pad,
                          (c + 1) * cell - pad, (r + 1) * cell - pad),
                         fill=color, outline=rim)
    return out


def braille_art(img, pixel_size=10, **_):
    """Dot-matrix art: a dot is drawn wherever the photo is dark enough."""
    w, h = img.size
    spacing = _cell(pixel_size, 4)
    small = np.array(ImageOps.grayscale(img).resize((max(1, w // spacing), max(1, h // spacing)), BOX))
    out = Image.new("L", (small.shape[1] * spacing, small.shape[0] * spacing), 255)
    draw = ImageDraw.Draw(out)
    radius = spacing * 0.4
    for r in range(small.shape[0]):
        for c in range(small.shape[1]):
            if small[r, c] < 140:
                cx, cy = c * spacing + spacing / 2, r * spacing + spacing / 2
                draw.ellipse((cx - radius, cy - radius, cx + radius, cy + radius), fill=0)
    return out


def crosshatch(img, **_):
    """Diagonal pen lines, with more layers added as the area gets darker."""
    gray = _gray(img).astype(np.float32)
    darkness = 1 - gray / 255
    h, w = gray.shape
    y, x = np.indices((h, w))
    spacing = max(6, min(h, w) // 120)
    out = np.full((h, w), 255, np.uint8)
    out[(darkness > 0.25) & ((x + y) % spacing < 2)] = 0
    out[(darkness > 0.45) & ((x - y) % spacing < 2)] = 0
    out[(darkness > 0.70) & ((x - y) % (spacing * 2) < 2)] = 0
    return _from_np(out)


def blueprint(img, **_):
    """White edges on blue paper with a grid."""
    h, w = img.size[1], img.size[0]
    edges = cv2.Canny(cv2.GaussianBlur(_gray(img), (3, 3), 0), 60, 150)
    out = np.zeros((h, w, 3), np.uint8)
    out[:] = (30, 58, 138)
    grid = max(20, min(w, h) // 25)
    out[::grid, :] = (70, 110, 190)
    out[:, ::grid] = (70, 110, 190)
    out[edges > 0] = (235, 245, 255)
    return _from_np(out)


# Registry: the web app uses these keys. Add a new effect by writing a function
# above and adding one line here.
EFFECTS = {
    "pixel_art": pixel_art,
    "black_and_white": black_and_white,
    "pencil_sketch": pencil_sketch,
    "vintage": vintage,
    "ascii_art": ascii_art,
    "watercolor": watercolor,
    "oil_painting": oil_painting,
    "cartoon": cartoon,
    "pop_art": pop_art,
    "halftone": halftone,
    "glitch": glitch,
    "neon": neon,
    "thermal": thermal,
    "double_exposure": double_exposure,
    "mosaic": mosaic,
    "cross_stitch": cross_stitch,
    "low_poly": low_poly,
    "line_art": line_art,
    "stencil": stencil,
    "silhouette": silhouette,
    "lego": lego,
    "braille_art": braille_art,
    "crosshatch": crosshatch,
    "blueprint": blueprint,
}


def _limit_size(img):
    """Shrink very large photos so the processing fits in memory."""
    w, h = img.size
    scale = MAX_SIDE / max(w, h)
    if scale >= 1:
        return img
    return img.resize((int(w * scale), int(h * scale)), LANCZOS)


def apply_effect(img, effect_name, settings):
    """Run an effect, blend it by strength, then apply the global adjustments."""
    img = _limit_size(img)
    result = EFFECTS[effect_name](img, **settings).convert("RGB")
    if result.size != img.size:
        result = result.resize(img.size, LANCZOS)
    strength = max(0.0, min(1.0, float(settings.get("strength", 1.0))))
    if strength < 1.0:
        result = Image.blend(img, result, strength)
    return adjust(result, **settings)