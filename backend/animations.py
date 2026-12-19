import numpy as np
from PIL import Image

from image_processor import adjust

ANIMATION_MAX_SIDE = 360  # GIFs are kept small so they save quickly on your laptop
BILINEAR = Image.Resampling.BILINEAR
BOX = Image.Resampling.BOX
NEAREST = Image.Resampling.NEAREST
LANCZOS = Image.Resampling.LANCZOS


def _prepare(img):
    """Shrink the photo before animating it, to keep memory and file size low."""
    w, h = img.size
    scale = ANIMATION_MAX_SIDE / max(w, h)
    if scale < 1:
        img = img.resize((int(w * scale), int(h * scale)), LANCZOS)
    return img


def _progress(i, frames):
    """Return a value from 0.0 to 1.0 for frame i (0 at the start, 1 at the end)."""
    return i / (frames - 1) if frames > 1 else 0.0


def zoom(img, frames=20, **_):
    """Zoom in, then zoom back out. The loop is smooth."""
    w, h = img.size
    out = []
    for i in range(frames):
        t = _progress(i, frames)
        z = 1 + 0.3 * (1 - abs(2 * t - 1))  # goes from 1.0 up to 1.3 and back
        cw, ch = int(w / z), int(h / z)
        left, top = (w - cw) // 2, (h - ch) // 2
        crop = img.crop((left, top, left + cw, top + ch))
        out.append(crop.resize((w, h), BILINEAR))
    return out


def rotate(img, frames=20, **_):
    """Turn the photo one full circle. The last frame joins the first smoothly."""
    out = []
    for i in range(frames):
        angle = 360 * i / frames
        out.append(img.rotate(angle, resample=BILINEAR))
    return out


def glitch_anim(img, frames=20, **_):
    """Each frame has a new random glitch: colour shift and sliding bands."""
    base = np.array(img)
    h, w = base.shape[:2]
    out = []
    for i in range(frames):
        rng = np.random.default_rng(i)  # a different pattern for each frame
        arr = base.copy()
        shift = int(rng.integers(2, max(3, w // 40)))
        arr[..., 0] = np.roll(arr[..., 0], shift, axis=1)
        arr[..., 2] = np.roll(arr[..., 2], -shift, axis=1)
        for _band in range(6):
            y = int(rng.integers(0, h))
            band = int(rng.integers(2, max(3, h // 15)))
            dx = int(rng.integers(-(w // 10), w // 10 + 1))
            arr[y:y + band] = np.roll(arr[y:y + band], dx, axis=1)
        out.append(Image.fromarray(arr))
    return out


def fade(img, frames=20, **_):
    """Fade in from black, then fade back out."""
    black = Image.new("RGB", img.size, (0, 0, 0))
    out = []
    for i in range(frames):
        t = _progress(i, frames)
        alpha = 1 - abs(2 * t - 1)  # 0 at the start, 1 in the middle, 0 at the end
        out.append(Image.blend(black, img, alpha))
    return out


def pixel_transition(img, frames=20, pixel_size=10, **_):
    """Sharp photo, becomes blocky, then sharp again."""
    w, h = img.size
    max_block = max(2, int(pixel_size))
    out = []
    for i in range(frames):
        t = _progress(i, frames)
        block = 1 + round(abs(2 * t - 1) * (max_block - 1))
        if block <= 1:
            out.append(img.copy())
            continue
        small = img.resize((max(1, w // block), max(1, h // block)), BOX)
        out.append(small.resize((w, h), NEAREST))
    return out


ANIMATIONS = {
    "zoom": zoom,
    "rotate": rotate,
    "glitch": glitch_anim,
    "fade": fade,
    "pixel_transition": pixel_transition,
}


def render_animation(img, name, frames, settings):
    """Make the list of frames, then apply the same brightness/contrast sliders as the effects."""
    img = _prepare(img)
    result = ANIMATIONS[name](img, frames=frames, **settings)
    return [adjust(frame, **settings) for frame in result]