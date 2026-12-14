"""How close a traced SVG looks to its picture: color error and structure.

  dE    mean CIE76 color difference after a light blur (sigma 2 px), so the score is about
        color, not about edges landing a pixel apart; lower is better
  SSIM  structural similarity of lightness; higher is better (1 is identical)

Both are measured at the tracer's working size, on white. Needs resvg-py:
pip install "cel-tracer[bench]".

usage: python -m cel_tracer.score ORIGINAL a.svg [b.svg ...]
"""
from __future__ import annotations

import io
import sys
from pathlib import Path

import cv2
import numpy as np
from PIL import Image

from .core import ImageLike, load_rgba


def render(svg: str, width: int, height: int) -> np.ndarray:
    """SVG text -> RGB array of the given size, on white."""
    try:
        import resvg_py
    except ImportError as e:  # pragma: no cover
        raise ImportError('scoring needs resvg-py: pip install "cel-tracer[bench]"') from e
    png = resvg_py.svg_to_bytes(svg_string=svg, background='#ffffff', width=width, height=height)
    img = Image.open(io.BytesIO(bytes(png))).convert('RGB')
    if img.size != (width, height):  # resvg may round the size by a pixel
        img = img.resize((width, height), Image.LANCZOS)
    return np.array(img)


def reference(image: ImageLike, work: int = 1200) -> np.ndarray:
    """The picture at the working size, on white, as RGB."""
    rgba = Image.fromarray(load_rgba(image))
    s = work / max(rgba.size)
    size = (max(1, round(rgba.width * s)), max(1, round(rgba.height * s)))
    on_white = Image.alpha_composite(Image.new('RGBA', rgba.size, 'white'), rgba).convert('RGB')
    return np.array(on_white.resize(size, Image.LANCZOS))


def _lab(x: np.ndarray) -> np.ndarray:
    return cv2.cvtColor(x, cv2.COLOR_RGB2LAB).astype(np.float32) * [100 / 255, 1, 1] - [0, 128, 128]


def _ssim(x: np.ndarray, y: np.ndarray) -> float:
    def g(z):
        return cv2.GaussianBlur(z, (0, 0), 1.5)
    mx, my = g(x), g(y)
    vx, vy, cxy = g(x * x) - mx * mx, g(y * y) - my * my, g(x * y) - mx * my
    c1, c2 = (0.01 * 100) ** 2, (0.03 * 100) ** 2
    return float((((2 * mx * my + c1) * (2 * cxy + c2)) / ((mx * mx + my * my + c1) * (vx + vy + c2))).mean())


def score(image: ImageLike, svg: str, work: int = 1200) -> dict:
    """{'dE': ..., 'ssim': ...} for SVG text against the picture it traces."""
    ref = reference(image, work)
    H, W = ref.shape[:2]
    ref_lab, out_lab = _lab(ref), _lab(render(svg, W, H))
    de = float(np.linalg.norm(cv2.GaussianBlur(out_lab, (0, 0), 2) - cv2.GaussianBlur(ref_lab, (0, 0), 2),
                              axis=2).mean())
    return {'dE': de, 'ssim': _ssim(out_lab[..., 0], ref_lab[..., 0])}


def main(argv=None) -> int:
    args = sys.argv[1:] if argv is None else argv
    if len(args) < 2:
        print(__doc__.strip().splitlines()[-1], file=sys.stderr)
        return 2
    for f in args[1:]:
        text = Path(f).read_text(encoding='utf-8')
        s = score(args[0], text)
        print(f'{f:32s} {len(text):>9,} chars   dE {s["dE"]:5.2f}   SSIM {s["ssim"]:.4f}')
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
