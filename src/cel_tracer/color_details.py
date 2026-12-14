"""Color details: spots the finished trace got the color wrong, drawn again in the picture's color.

The color layer loses small spots of their own color: vtracer folds clusters below its speck size
into a neighbor, so red lips beside a gray-green stripe come out gray-green, and its shrunken input
blurs pale lines one or two pixels wide into the ground. The ink layer paints small dark features
such as beads in one of its four inks. These spots are found by comparing the trace, as pixels,
with the picture, and the ones that buy the most color per character are traced again on top, in
the room the trace leaves. Spots of nearly one color share a path.
"""
from __future__ import annotations

from typing import NamedTuple

import cv2
import numpy as np
import potrace

from .svgpath import hexc, potrace_pieces, potrace_text

MISS = 15.0       # CIE76 color difference that counts as a wrong color
REACH = 1.0       # px at a 1200 px working size: how far off an outline may sit and still count as right
SAME = 4.0        # CIE76: spots whose colors are this close are drawn in one color, as one path
POOL = 1024       # the most spots traced and ranked
PATH = len('<path fill="#000000" d=""/>')


def lab(rgb: np.ndarray) -> np.ndarray:
    """RGB (any shape ending in 3, 0-255) -> L*a*b* in real units."""
    a = np.clip(np.asarray(rgb, np.float32), 0, 255).reshape(-1, 1, 3) / 255
    return cv2.cvtColor(a, cv2.COLOR_RGB2LAB).reshape(np.shape(rgb))


def outline(mask: np.ndarray):
    """potrace curves around a local binary mask, padded by 1 px, holes included.

    potrace follows pixel edges, so a spot keeps its full area and position (contours through
    pixel centres would lose half a pixel all round, and a 1 px wide line entirely).
    """
    return potrace.Bitmap(~np.pad(mask, 1)).trace(turdsize=2, alphamax=1.0, opticurve=True, opttolerance=0.4)


class Details(NamedTuple):
    text: str     # the SVG paths
    n: int        # how many spots they draw
    left: float   # the color error left over the figure, summed CIE76 against the picture
    spots: list   # (mask, x, y, rgb) for each spot drawn, to paint into the trace as pixels


def paint(traced: np.ndarray, spots: list) -> np.ndarray:
    """The trace as pixels with the drawn spots painted on top."""
    out = traced.copy()
    for mask, x, y, rgb in spots:
        out[y:y + mask.shape[0], x:x + mask.shape[1]][mask] = rgb
    return out


def detail_paths(picture: np.ndarray, traced: np.ndarray, figure: np.ndarray, room: int) -> Details:
    """Paths for the spots where `traced` is furthest from `picture`, in at most `room` characters.

    picture, traced  HxWx3 RGB at the working size: the (smoothed) picture, and the trace as pixels
    figure           where it counts (the background is drawn separately)
    """
    scale = max(picture.shape[:2]) / 1200
    lab_pic, lab_out = lab(picture), lab(traced)
    # A pixel is wrong only if no traced pixel within `reach` has its color: outlines a pixel or two
    # off are not color errors, and redrawing them would paint strips along every edge.
    reach = max(1, round(REACH * scale))
    H, W = err_shape = picture.shape[:2]
    padded = np.pad(lab_out, ((reach, reach), (reach, reach), (0, 0)), mode='edge')
    err = np.full(err_shape, np.inf, np.float32)
    for dy in range(2 * reach + 1):
        for dx in range(2 * reach + 1):
            np.minimum(err, np.linalg.norm(lab_pic - padded[dy:dy + H, dx:dx + W], axis=2), out=err)
    total = float(err[figure].sum())
    if room <= 0:
        return Details('', 0, total, [])
    # Spots are found in two passes: blobs, with fringes and specks opened away, then what the opening
    # took, which holds lines one or two pixels wide (a pale pattern the color layer blurred away).
    # Apart, a line running out of a blob does not drag the blob's color toward its own.
    wrong = ((err > MISS) & figure).astype(np.uint8)
    blobs = cv2.morphologyEx(wrong, cv2.MORPH_OPEN, np.ones((3, 3), np.uint8))
    min_area = max(4, round(6 * scale ** 2))
    spots = []  # (color error removed, local mask, x, y, fill)
    for mask in (blobs, wrong & (1 - blobs)):
        n, cc, st, _ = cv2.connectedComponentsWithStats(mask, connectivity=8)
        for i in np.nonzero(st[:, 4] >= min_area)[0]:
            if i == 0:
                continue
            x, y, w, h, _ = st[i]
            box = np.s_[y:y + h, x:x + w]
            inside = cc[box] == i
            fill = picture[box][inside].mean(axis=0)
            after = np.linalg.norm(lab_pic[box][inside] - lab(fill), axis=1)
            gain = float((err[box][inside] - after).sum())
            if gain > 0:
                spots.append((gain, inside, x, y, fill))
    # Trace the spots that remove the most error until they would fill the room four times over, then
    # take the ones that buy the most color per character.
    spots.sort(key=lambda s: s[0], reverse=True)
    ranked, pool = [], 0
    for gain, inside, x, y, fill in spots[:POOL]:
        if pool > 4 * room:
            break
        curves = outline(inside)
        if curves:
            cost = len(potrace_text(curves, x - 1, y - 1))
            ranked.append((gain / cost, cost, (curves, x - 1, y - 1), fill, gain, (inside, x, y)))
            pool += cost
    ranked.sort(key=lambda s: s[0], reverse=True)
    colors = []  # [lab, rgb, pieces]: spots of nearly one color share one path
    taken, used = [], 0
    for _, cost, piece, fill, gain, where in ranked:
        f = lab(fill)
        near = next((c for c in colors if np.linalg.norm(c[0] - f) <= SAME), None)
        extra = cost + (0 if near else PATH)
        if used + extra > room:
            continue
        if near is None:
            near = [f, fill, []]
            colors.append(near)
        near[2].append(piece)
        taken.append((near, gain, where))
        used += extra

    def text():
        return ''.join(f'<path fill="{hexc(rgb)}" d="{potrace_pieces(pieces)}"/>' for _, rgb, pieces in colors if pieces)

    out = text()
    while len(out) > room:  # moves between spots of one path can run a few characters over
        taken.pop()[0][2].pop()
        out = text()
    return Details(out, len(taken), total - sum(g for _, g, _ in taken),
                   [(mask, x, y, near[1]) for near, _, (mask, x, y) in taken])
