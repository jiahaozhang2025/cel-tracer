"""The baseline: plain vtracer, its settings bisected to fit the same size budget.

It gets the same compact path packing as cel-tracer, so the comparison is about the shapes,
not about how numbers are written.
"""
from __future__ import annotations

import re

import numpy as np
import vtracer
from PIL import Image

from cel_tracer.core import ImageLike, fit, load_rgba
from cel_tracer.svgpath import vtracer_text


def vtracer_fit(image: ImageLike, budget: int, work: int = 1200) -> str:
    src = Image.fromarray(load_rgba(image))
    s0 = work / max(src.size)

    def run(d):
        # More detail: a larger picture to trace and smaller specks kept.
        scale = s0 * (0.25 + 0.75 * d)
        img = src.resize((max(8, round(src.width * scale)), max(8, round(src.height * scale))), Image.LANCZOS)
        cfg = vtracer.Config(hierarchical='stacked', mode='spline', filter_speckle=round(32 - 28 * d),
                             color_precision=6, layer_difference=24, corner_threshold=60, length_threshold=4.0,
                             max_iterations=10, splice_threshold=45, path_precision=2)
        raw = vtracer.convert_pixels(np.asarray(img).tobytes(), img.width, img.height, cfg)
        body = []
        for m in re.finditer(r'<path\b([^>]*)/?>', raw):
            attrs = m.group(1)
            path = re.search(r'\bd="([^"]+)"', attrs).group(1)
            fill = re.search(r'fill="(#[0-9A-Fa-f]{3,6})"', attrs).group(1).lower()
            tr = re.search(r'translate\(([-\d.]+)[ ,]+([-\d.]+)\)', attrs)
            tx, ty = (float(tr.group(1)), float(tr.group(2))) if tr else (0.0, 0.0)
            body.append(f'<path fill="{fill}" d="{vtracer_text(path, tx, ty)}"/>')
        return (f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {img.width} {img.height}">'
                + ''.join(body) + '</svg>',)

    return fit(run, budget)[1][0]
