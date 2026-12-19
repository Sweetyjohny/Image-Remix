import { useEffect, useState } from "react";

const API = import.meta.env.VITE_API_URL || "http://127.0.0.1:5000";
const MAX_MB = 10;
const ACCEPTED_TYPES = ["image/jpeg", "image/png", "image/webp"];
const DEFAULTS = {
  pixel_size: 10,
  brightness: 1,
  contrast: 1,
  saturation: 1,
  strength: 1,
  frames: 20,
  speed: 100,
};

const ITEMS = [
  { id: "pixel_art", name: "Pixel Art", group: "Artistic", desc: "Chunky square pixels." },
  { id: "ascii_art", name: "ASCII Art", group: "Artistic", desc: "Built from text characters." },
  { id: "pencil_sketch", name: "Pencil Sketch", group: "Artistic", desc: "Hand-drawn pencil lines." },
  { id: "watercolor", name: "Watercolor", group: "Artistic", desc: "Soft, washed-out colours." },
  { id: "oil_painting", name: "Oil Painting", group: "Artistic", desc: "Flat, painterly patches." },
  { id: "cartoon", name: "Cartoon", group: "Artistic", desc: "Bold outlines, flat colours." },
  { id: "pop_art", name: "Pop Art", group: "Artistic", desc: "Bright, high-contrast colours." },
  { id: "halftone", name: "Halftone", group: "Artistic", desc: "Printed dot pattern." },
  { id: "glitch", name: "Glitch", group: "Special", desc: "Colour shift and sliced bands." },
  { id: "neon", name: "Neon", group: "Special", desc: "Glowing outlines on black." },
  { id: "thermal", name: "Thermal", group: "Special", desc: "Heat-camera colours." },
  { id: "vintage", name: "Vintage", group: "Special", desc: "Warm sepia tone." },
  { id: "black_and_white", name: "Black & White", group: "Special", desc: "Plain greyscale." },
  { id: "double_exposure", name: "Double Exposure", group: "Special", desc: "Two images blended." },
  { id: "mosaic", name: "Mosaic", group: "Creative", desc: "Tiles with grout lines." },
  { id: "cross_stitch", name: "Cross Stitch", group: "Creative", desc: "Limited thread palette." },
  { id: "low_poly", name: "Low Poly", group: "Creative", desc: "Coloured triangles." },
  { id: "line_art", name: "Line Art", group: "Creative", desc: "Thin lines on white." },
  { id: "stencil", name: "Stencil", group: "Creative", desc: "Three-tone cut-out." },
  { id: "silhouette", name: "Silhouette", group: "Creative", desc: "Dark shape on white." },
  { id: "lego", name: "LEGO", group: "Creative", desc: "Round studs on a grid." },
  { id: "braille_art", name: "Braille Dots", group: "Creative", desc: "Dot-matrix art." },
  { id: "crosshatch", name: "Crosshatch", group: "Creative", desc: "Pen hatching for shadows." },
  { id: "blueprint", name: "Blueprint", group: "Creative", desc: "White lines on blue." },
  { id: "zoom", name: "Zoom", group: "Animation", desc: "Zoom in and out.", animation: true },
  { id: "rotate", name: "Rotate", group: "Animation", desc: "One full turn.", animation: true },
  { id: "glitch_anim", name: "Glitch Animation", group: "Animation", desc: "Changing glitch frames.", animation: true },
  { id: "fade", name: "Fade", group: "Animation", desc: "Fade in and out.", animation: true },
  { id: "pixel_transition", name: "Pixel Transition", group: "Animation", desc: "Sharp, blocky, sharp.", animation: true },
];

function Slider({ label, name, min, max, step, value, onChange }) {
  return (
    <label className="slider">
      <span>
        {label} <strong>{value}</strong>
      </span>
      <input
        type="range"
        min={min}
        max={max}
        step={step}
        value={value}
        onChange={(e) => onChange(name, Number(e.target.value))}
      />
    </label>
  );
}

export default function App() {
  const [theme, setTheme] = useState("light");
  const [file, setFile] = useState(null);
  const [previewUrl, setPreviewUrl] = useState("");
  const [selectedId, setSelectedId] = useState("cartoon");
  const [settings, setSettings] = useState(DEFAULTS);
  const [resultUrl, setResultUrl] = useState("");
  const [resultExt, setResultExt] = useState("png");
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState("");
  const [dragging, setDragging] = useState(false);

  const selected = ITEMS.find((item) => item.id === selectedId);

  useEffect(() => {
    document.documentElement.dataset.theme = theme;
  }, [theme]);

  useEffect(() => {
    if (!file) return;
    const url = URL.createObjectURL(file);
    setPreviewUrl(url);
    return () => URL.revokeObjectURL(url);
  }, [file]);

  function chooseFile(newFile) {
    setError("");
    if (!newFile) return;
    if (!ACCEPTED_TYPES.includes(newFile.type)) {
      setError("Please choose a JPG, PNG or WebP image.");
      return;
    }
    if (newFile.size > MAX_MB * 1024 * 1024) {
      setError(`That file is larger than ${MAX_MB} MB.`);
      return;
    }
    setFile(newFile);
    setResultUrl("");
  }

  function changeSetting(name, value) {
    setSettings((prev) => ({ ...prev, [name]: value }));
  }

  async function runConversion() {
    if (!file || !selected) return;
    setLoading(true);
    setError("");

    const form = new FormData();
    form.append("image", file);
    for (const [key, value] of Object.entries(settings)) {
      form.append(key, value);
    }

    let url;
    if (selected.animation) {
      url = `${API}/api/animate`;
      form.append("animation", selected.id === "glitch_anim" ? "glitch" : selected.id);
    } else {
      url = `${API}/api/convert`;
      form.append("effect", selected.id);
    }

    try {
      const res = await fetch(url, { method: "POST", body: form });
      if (!res.ok) {
        const data = await res.json().catch(() => ({}));
        throw new Error(data.error || `Server error (${res.status})`);
      }
      const blob = await res.blob();
      setResultUrl((old) => {
        if (old) URL.revokeObjectURL(old);
        return URL.createObjectURL(blob);
      });
      setResultExt(selected.animation ? "gif" : "png");
    } catch (err) {
      const message = err.message.includes("Failed to fetch")
        ? "Cannot reach the server. The backend may be waking up (free hosting). Wait a minute and try again."
        : err.message;
      setError(message);
    } finally {
      setLoading(false);
    }
  }

  const baseName = file ? file.name.replace(/\.[^.]+$/, "") : "image";
  const downloadName = `${baseName}_${selected?.id ?? "result"}.${resultExt}`;

  const groups = ["Artistic", "Special", "Creative", "Animation"];

  return (
    <div className="app">
      <header className="topbar">
        <div className="logo">Pixelify Studio</div>
        <button
          className="theme-btn"
          onClick={() => setTheme(theme === "light" ? "dark" : "light")}
        >
          {theme === "light" ? "Dark mode" : "Light mode"}
        </button>
      </header>

      <main className="layout">
        <section className="panel">
          <h2>1. Upload</h2>
          <div
            className={`dropzone ${dragging ? "active" : ""}`}
            onDragOver={(e) => {
              e.preventDefault();
              setDragging(true);
            }}
            onDragLeave={() => setDragging(false)}
            onDrop={(e) => {
              e.preventDefault();
              setDragging(false);
              chooseFile(e.dataTransfer.files[0]);
            }}
          >
            <p>Drag a photo here</p>
            <label className="browse">
              or browse files
              <input
                type="file"
                accept="image/jpeg,image/png,image/webp"
                hidden
                onChange={(e) => chooseFile(e.target.files[0])}
              />
            </label>
            <small>JPG, PNG or WebP, up to {MAX_MB} MB</small>
          </div>
          {file && (
            <div className="file-row">
              <span>{file.name}</span>
              <button onClick={() => setFile(null)}>Remove</button>
            </div>
          )}
          {error && <div className="error">{error}</div>}

          <h2>2. Settings</h2>
          <Slider label="Pixel size" name="pixel_size" min={2} max={40} step={1} value={settings.pixel_size} onChange={changeSetting} />
          <Slider label="Brightness" name="brightness" min={0.5} max={1.5} step={0.05} value={settings.brightness} onChange={changeSetting} />
          <Slider label="Contrast" name="contrast" min={0.5} max={1.5} step={0.05} value={settings.contrast} onChange={changeSetting} />
          <Slider label="Saturation" name="saturation" min={0} max={2} step={0.05} value={settings.saturation} onChange={changeSetting} />
          {selected && !selected.animation && (
            <Slider label="Effect strength" name="strength" min={0} max={1} step={0.05} value={settings.strength} onChange={changeSetting} />
          )}
          {selected && selected.animation && (
            <>
              <Slider label="Frames" name="frames" min={5} max={40} step={1} value={settings.frames} onChange={changeSetting} />
              <Slider label="Speed (ms per frame)" name="speed" min={30} max={500} step={10} value={settings.speed} onChange={changeSetting} />
            </>
          )}
          <button className="reset" onClick={() => setSettings(DEFAULTS)}>
            Reset settings
          </button>
        </section>

        <section className="panel gallery-panel">
          <h2>3. Choose an effect</h2>
          {groups.map((group) => (
            <div key={group}>
              <h3>{group}</h3>
              <div className="gallery">
                {ITEMS.filter((item) => item.group === group).map((item) => (
                  <button
                    key={item.id}
                    className={`card ${selectedId === item.id ? "selected" : ""}`}
                    onClick={() => setSelectedId(item.id)}
                  >
                    <strong>{item.name}</strong>
                    <span>{item.desc}</span>
                  </button>
                ))}
              </div>
            </div>
          ))}
        </section>

        <section className="panel preview-panel">
          <h2>4. Result</h2>
          <button
            className="convert"
            disabled={!file || loading}
            onClick={runConversion}
          >
            {loading ? "Processing..." : `Apply ${selected?.name ?? ""}`}
          </button>
          {loading && <div className="spinner">Working. Large effects can take several seconds.</div>}

          <div className="compare">
            <div>
              <p>Original</p>
              {previewUrl ? <img src={previewUrl} alt="Original" /> : <div className="empty">No photo yet</div>}
            </div>
            <div>
              <p>Converted</p>
              {resultUrl ? <img src={resultUrl} alt="Converted" /> : <div className="empty">Apply an effect</div>}
            </div>
          </div>

          {resultUrl && (
            <a className="download" href={resultUrl} download={downloadName}>
              Download {resultExt.toUpperCase()}
            </a>
          )}
        </section>
      </main>
    </div>
  );
}
