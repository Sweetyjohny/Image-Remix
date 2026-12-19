import io
import os
from flask import Flask, request, send_file, jsonify
from flask_cors import CORS
from PIL import Image, UnidentifiedImageError

from image_processor import EFFECTS, apply_effect
from animations import ANIMATIONS, render_animation

ALLOWED_EXTENSIONS = {"jpg", "jpeg", "png", "webp"}
MAX_UPLOAD_MB = 10

app = Flask(__name__)
app.config["MAX_CONTENT_LENGTH"] = MAX_UPLOAD_MB * 1024 * 1024
# Only your website may call the API when it's online. Locally it defaults to "*".
CORS(app, origins=[os.environ.get("FRONTEND_ORIGIN", "*")])


def error(message, status=400):
    return jsonify(error=message), status


def read_settings(form):
    """Read sliders from the request. Missing or bad values fall back to defaults."""
    def number(name, default):
        try:
            return float(form.get(name, default))
        except (TypeError, ValueError):
            return default

    return {
        "pixel_size": int(number("pixel_size", 10)),
        "brightness": number("brightness", 1.0),
        "contrast": number("contrast", 1.0),
        "saturation": number("saturation", 1.0),
        "strength": number("strength", 1.0),
    }


@app.get("/api/effects")
def list_effects():
    return jsonify(effects=list(EFFECTS.keys()))


@app.post("/api/convert")
def convert():
    file = request.files.get("image")
    effect = request.form.get("effect", "")

    if file is None or file.filename == "":
        return error("No image was uploaded.")

    extension = file.filename.rsplit(".", 1)[-1].lower() if "." in file.filename else ""
    if extension not in ALLOWED_EXTENSIONS:
        return error("Unsupported file type. Please upload a JPG, PNG or WebP image.")

    if effect not in EFFECTS:
        return error(f"Unknown effect '{effect}'.")

    try:
        img = Image.open(file.stream).convert("RGB")
    except UnidentifiedImageError:
        return error("This file looks damaged or is not a real image.")

    result = apply_effect(img, effect, read_settings(request.form))

    buffer = io.BytesIO()
    result.save(buffer, format="PNG")
    buffer.seek(0)
    base_name = file.filename.rsplit(".", 1)[0]
    return send_file(buffer, mimetype="image/png",
                     as_attachment=True,
                     download_name=f"{base_name}_{effect}.png")

@app.post("/api/animate")
def animate():
    file = request.files.get("image")
    name = request.form.get("animation", "")

    if file is None or file.filename == "":
        return error("No image was uploaded.")

    extension = file.filename.rsplit(".", 1)[-1].lower() if "." in file.filename else ""
    if extension not in ALLOWED_EXTENSIONS:
        return error("Unsupported file type. Please upload a JPG, PNG or WebP image.")

    if name not in ANIMATIONS:
        return error(f"Unknown animation '{name}'.")

    try:
        img = Image.open(file.stream).convert("RGB")
    except UnidentifiedImageError:
        return error("This file looks damaged or is not a real image.")

    try:
        frame_count = max(5, min(40, int(request.form.get("frames", 20))))
        speed_ms = max(30, min(500, int(request.form.get("speed", 100))))
    except (TypeError, ValueError):
        return error("Frames and speed must be whole numbers.")

    frames = render_animation(img, name, frame_count, read_settings(request.form))

    buffer = io.BytesIO()
    frames[0].save(buffer, format="GIF", save_all=True,
                   append_images=frames[1:], duration=speed_ms, loop=0)
    buffer.seek(0)
    base_name = file.filename.rsplit(".", 1)[0]
    return send_file(buffer, mimetype="image/gif",
                     as_attachment=True,
                     download_name=f"{base_name}_{name}.gif")
def too_large(_):
    return error(f"File is too large. The limit is {MAX_UPLOAD_MB} MB.", 413)


if __name__ == "__main__":
    # Hosts such as Render set PORT. Locally it falls back to 5000.
    app.run(debug=True, port=int(os.environ.get("PORT", 5000)))