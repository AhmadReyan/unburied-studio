"""heads_red.png for s06: the lit heads with a warning-red slit instead of the cyan one. Run from this folder with the studio Python (needs heads_on.png in public/aether/plates)."""
from pathlib import Path
import numpy as np
from PIL import Image
D = Path(__file__).resolve().parents[3] / "public/aether/plates"
a = np.asarray(Image.open(D / "heads_on.png").convert("RGB")).astype(np.float32); r, g, b = a[..., 0], a[..., 1], a[..., 2]
e = np.clip((g + b) / 2 - r - 2, 0, None); n = np.minimum(r, np.minimum(g, b))                 # e = how cyan a pixel is, n = its grey part
hot = np.clip(e / 22, 0, 1); k = np.stack([n + e * 2.1, n * (.80 - .56 * hot) + e * .30, n * (.72 - .62 * hot) + e * .08], -1)
Image.fromarray(np.clip(k, 0, 255).astype("uint8")).save(D / "heads_red.png"); print("heads_red.png")
