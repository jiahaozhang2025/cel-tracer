"""Trace an illustration into an SVG that fits a size budget: ink lines on top, color regions under them.

Nothing is tuned per picture. One detail level, from 0 to 1, drives every setting, and a
bisection finds the levels whose SVG still fits the budget.

  lines    pixels darker than the brightest pixel near them, with a higher bar where lines
           crowd; traced with potrace at the working size, in a few ink colors
  colors   the picture with the drawn lines painted out, smoothed and shrunk, then traced into
           stacked regions with vtracer; the lines on top hide the regions' rough edges
  details  the spots the trace still gets the color wrong, drawn again on top in the room left;
           of the levels that fit, the one that leaves the least color error after its details wins
  smoothing  strong at first, which flattens paper grain and brush texture; the whole search is run
           again with weaker smoothing while that brings the finished trace 3% or more closer in
           color to the picture (strong smoothing can pull a dull color toward its neighbor's)
"""
from __future__ import annotations

import math
import re
from dataclasses import dataclass
from pathlib import Path
from typing import Callable, Optional, Union

import cv2
import numpy as np
import potrace
import vtracer
from PIL import Image

from . import _potrace_fast  # noqa: F401  (same paths as potracer finds, found faster)
from .color_details import detail_paths, paint
from .svgpath import hexc, potrace_text, vtracer_polygons, vtracer_text

DEFAULT_BUDGET = 131_072  # 128 KiB of text
MIN_DETAIL = -1.0         # below 0: coarser still, searched only when detail 0 does not fit
INKS = 4                  # how many colors the line art is drawn in
SMOOTHING = (14, 7, 0)    # mean-shift color radii, tried in turn while each is closer in color by GAIN
GAIN = 0.03
K3 = np.ones((3, 3), np.uint8)

ImageLike = Union[str, Path, Image.Image, np.ndarray]
Log = Optional[Callable[[str], None]]


def settings(d: float) -> dict:
    """Every setting at detail level d: 1 is the finest; 0 is coarse; below 0, down to -1, is for small budgets."""
    def lerp_log(hi, lo):
        return math.exp(math.log(hi) + (math.log(lo) - math.log(hi)) * d)

    return dict(
        t_lo=64 - 42 * d,                     # line contrast needed, in gray levels (times crowding)
        stroke_worth=lerp_log(2000, 30),      # least worth a stroke needs to be kept
        line_opttol=0.9 - 0.65 * d,           # potrace curve-fitting tolerance for lines
        # color layer resolution, as a share of the working size: 0.65 down to 0.22, then 0.08 at -1
        cs=0.22 + 0.43 * d if d >= 0 else 0.22 * (0.08 / 0.22) ** -d,
        speckle=round(16 - 13 * d),           # vtracer: smallest region kept, in color-layer pixels
        layer_difference=round(24 - 12 * d),  # vtracer: color step between stacked layers
        # vtracer: how alike two neighboring pixels must be to start in one region. At 6 colors may differ
        # by a few levels, so a soft fade chains two colors into one region of their mean (pink skin into
        # pale hair: gray skin); at 8 only equal colors join at first, which costs more regions.
        precision=6 if d < 0.1 else 7 if d < 0.3 else 8,
    )


def load_rgba(image: ImageLike) -> np.ndarray:
    """A path, PIL image or array (gray, RGB or RGBA, 8-bit) -> an RGBA uint8 array."""
    if isinstance(image, (str, Path)):
        image = Image.open(image)
    if isinstance(image, Image.Image):
        return np.array(image.convert('RGBA'))
    a = np.asarray(image)
    if a.dtype != np.uint8:
        raise ValueError('array images must be 8-bit (uint8)')
    if a.ndim == 2:
        a = np.dstack([a, a, a])
    if a.ndim != 3 or a.shape[2] not in (3, 4):
        raise ValueError('array images must be HxW, HxWx3 or HxWx4')
    if a.shape[2] == 3:
        a = np.dstack([a, np.full(a.shape[:2], 255, np.uint8)])
    return np.ascontiguousarray(a)


def lab_of(rgb: np.ndarray) -> np.ndarray:
    """RGB pixels -> L*a*b* in real units, one row per pixel."""
    lab = cv2.cvtColor(rgb.reshape(-1, 1, 3).astype(np.uint8), cv2.COLOR_RGB2LAB).reshape(-1, 3).astype(np.float32)
    return lab * [100 / 255, 1, 1] - [0, 128, 128]


def find_background(img: np.ndarray, alpha: np.ndarray) -> np.ndarray:
    """Transparent pixels; else a plain border color flooded in from the edges, and big patches of it inside.

    A picture whose border is not mostly one color has no background: all of it is traced.
    """
    H, W = img.shape[:2]
    if (alpha < 250).mean() > 0.001:
        return alpha < 128
    lab = lab_of(img).reshape(H, W, 3)
    b = max(2, round(0.01 * min(W, H)))
    ring = np.concatenate([lab[:b].reshape(-1, 3), lab[-b:].reshape(-1, 3),
                           lab[:, :b].reshape(-1, 3), lab[:, -b:].reshape(-1, 3)])
    ground = np.median(ring, axis=0)
    if (np.linalg.norm(ring - ground, axis=1) < 6).mean() < 0.6:
        return np.zeros((H, W), bool)
    near = (np.linalg.norm(lab - ground, axis=2) < 6).astype(np.uint8)
    _, cc, st, _ = cv2.connectedComponentsWithStats(near, connectivity=4)
    keep = st[:, 4] >= 0.0002 * W * H  # page showing through gaps inside the figure
    keep[np.unique(np.concatenate([cc[0], cc[-1], cc[:, 0], cc[:, -1]]))] = True
    keep[0] = False
    return keep[cc]


def weighted_kmeans(x: np.ndarray, w: np.ndarray, k: int, iters: int = 30):
    """k-means where each point counts by its weight; seeded deterministically."""
    rng = np.random.default_rng(0)
    centers = [x[np.argmax(w)]]
    for _ in range(1, k):
        dist = np.min([((x - c) ** 2).sum(1) for c in centers], axis=0) * w
        centers.append(x[rng.choice(len(x), p=dist / dist.sum())] if dist.sum() > 0 else x[0])
    centers = np.array(centers, np.float64)
    for _ in range(iters):
        which = np.argmin(((x[:, None] - centers[None]) ** 2).sum(2), 1)
        for j in range(k):
            m = which == j
            if m.any():
                centers[j] = (x[m] * w[m, None]).sum(0) / w[m].sum()
    return centers, np.argmin(((x[:, None] - centers[None]) ** 2).sum(2), 1)


def vtracer_regions(rgba: np.ndarray, cfg) -> list:
    """vtracer's paths for an RGBA image, as (d, tx, ty, rgb) in stacking order."""
    h, w = rgba.shape[:2]
    raw = vtracer.convert_pixels(np.ascontiguousarray(rgba).tobytes(), w, h, cfg)
    out = []
    for m in re.finditer(r'<path\b([^>]*)/?>', raw):
        attrs = m.group(1)
        path = re.search(r'\bd="([^"]+)"', attrs).group(1)
        fill = re.search(r'fill="#([0-9A-Fa-f]{6})"', attrs).group(1)
        tr = re.search(r'translate\(([-\d.]+)[ ,]+([-\d.]+)\)', attrs)
        tx, ty = (float(tr.group(1)), float(tr.group(2))) if tr else (0.0, 0.0)
        out.append((path, tx, ty, np.array([int(fill[i:i + 2], 16) for i in (0, 2, 4)], np.float64)))
    return out


class Tracer:
    """One picture, with everything that does not depend on the detail level worked out once."""

    def __init__(self, image: ImageLike, *, work: int = 1200, smooth: int = SMOOTHING[0], lines: bool = True,
                 transparent: bool = False):
        rgba = load_rgba(image)
        H0, W0 = rgba.shape[:2]
        scale = work / max(W0, H0)
        self.W, self.H = W, H = max(1, round(W0 * scale)), max(1, round(H0 * scale))
        interp = cv2.INTER_AREA if scale < 1 else cv2.INTER_CUBIC
        self.img = img = np.clip(cv2.resize(rgba[..., :3], (W, H), interpolation=interp), 0, 255).astype(np.uint8)
        alpha = cv2.resize(rgba[..., 3], (W, H), interpolation=interp)
        self.lines = lines

        self.bg = bg = find_background(img, alpha)
        # A found background is drawn back as one flat shape of its color, unless it is left out:
        # always for transparent pixels, and on request (for a figure to lay over something else).
        see_through = (alpha < 250).mean() > 0.001
        self.bg_rgb = (np.median(img[bg], axis=0)
                       if bg.any() and not see_through and not transparent else None)
        self.bg_fill = hexc(self.bg_rgb) if self.bg_rgb is not None else None
        fig = ~bg
        # Drop the soft rim between figure and page, so no light halo traces around the figure.
        self.fig_colors = cv2.erode(fig.astype(np.uint8), K3).astype(bool) if bg.any() else fig

        # A line pixel is darker than the brightest pixel near it. Where lines crowd (hair, lace)
        # a line has to stand out more to count; where they are sparse (a face, a sleeve) less.
        gray = cv2.cvtColor(img, cv2.COLOR_RGB2GRAY).astype(np.int16)
        ksz = max(5, round(11 * work / 1200) | 1)
        bright = cv2.dilate(gray, cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (ksz, ksz)))
        self.resp = resp = np.where(fig, bright - gray, 0).astype(np.float32)
        win = max(15, round(0.05 * work) | 1)
        self.crowd = 1 + 2.5 * cv2.blur((resp > 24).astype(np.float32), (win, win))
        self.r2 = (resp.astype(np.float64) ** 2 / 255).ravel()
        self.r4 = self.r2 ** 2
        # Colors are smoothed once per strength; each detail level then paints out only the lines it draws.
        self.default_smooth = smooth
        self._smoothed: dict = {}
        self._strokes: dict = {}
        self._regions: dict = {}
        self._lines: dict = {}
        sigma = 2 * work / 1200
        self._blur = lambda rgb: cv2.GaussianBlur(np.asarray(rgb, np.float32), (0, 0), sigma)
        self._lab_blurred = lab_of(np.clip(self._blur(img), 0, 255))

    def smoothed(self, s: Optional[int] = None) -> np.ndarray:
        """The picture after mean-shift smoothing of color radius s (0: none), worked out once per s."""
        s = self.default_smooth if s is None else s
        if s not in self._smoothed:
            self._smoothed[s] = (cv2.pyrMeanShiftFiltering(self.img, max(4, round(10 * max(self.W, self.H) / 1200)), s)
                                 if s else self.img)
        return self._smoothed[s]

    @property
    def smooth(self) -> np.ndarray:
        return self.smoothed()

    def color_error(self, rgb: np.ndarray) -> float:
        """Mean CIE76 difference between the picture and `rgb` over the figure, both lightly blurred
        (2 px at a 1200 px working size), so it is about color, not about edges a pixel apart."""
        other = lab_of(np.clip(self._blur(rgb), 0, 255))
        return float(np.linalg.norm(self._lab_blurred - other, axis=1)[self.fig_colors.ravel()].mean())

    # ------------------------------------------------------------ line art
    def strokes(self, d: float):
        """The strokes drawn at one detail level: grown from pixels twice as contrasty, kept if worth enough.

        Returns (labels, stats, kept ids, ink per id, drawn mask).
        """
        if d in self._strokes:
            return self._strokes[d]
        s = settings(d)
        resp, crowd, img = self.resp, self.crowd, self.img
        weak = resp > s['t_lo'] * crowd
        n, lab, st, _ = cv2.connectedComponentsWithStats(weak.astype(np.uint8), connectivity=8)
        seeded = np.zeros(n, bool)
        seeded[np.unique(lab[resp > 2 * s['t_lo'] * crowd])] = True
        seeded[0] = False
        worth = np.bincount(lab.ravel(), weights=self.r2, minlength=n)
        keep = np.nonzero(seeded & (worth >= s['stroke_worth']))[0]
        if not self.lines:
            keep = keep[:0]
        # A stroke's ink: its pixels' color, weighted hard toward its darkest core.
        core = np.maximum(np.bincount(lab.ravel(), weights=self.r4, minlength=n), 1e-9)
        ink = np.stack([np.bincount(lab.ravel(), weights=self.r4 * img[..., ch].ravel(), minlength=n)
                        for ch in range(3)], 1) / core[:, None]
        on = np.zeros(n, bool)
        on[keep] = True
        self._strokes[d] = (lab, st, keep, ink, on[lab])
        return self._strokes[d]

    def inks(self, d: float):
        """The kept strokes at detail d grouped into at most INKS inks: (labels, stats, kept ids, inks, ink per kept id)."""
        lab, st, keep, ink, _ = self.strokes(d)
        if len(keep) == 0:
            return lab, st, keep, np.zeros((0, 3)), np.zeros(0, int)
        inks, which = weighted_kmeans(ink[keep], st[keep, 4].astype(np.float64), min(INKS, len(keep)))
        return lab, st, keep, inks, which

    def line_layer(self, d: float):
        """The line art at detail d, as SVG paths (one per ink), and how many strokes it holds."""
        if d not in self._lines:
            self._lines[d] = self._line_layer(d)
        return self._lines[d]

    def _line_layer(self, d: float):
        s = settings(d)
        lab, st, keep, inks, which = self.inks(d)
        if len(keep) == 0:
            return '', 0
        ink_of = np.full(len(st), -1)
        ink_of[keep] = which
        px_ink = ink_of[lab]
        parts = []
        for j in range(len(inks)):
            m = px_ink == j
            if m.any():
                curves = potrace.Bitmap(~m).trace(turdsize=2, alphamax=1.0, opticurve=True,
                                                  opttolerance=s['line_opttol'])
                txt = potrace_text(curves)
                if txt:
                    parts.append(f'<path fill="{hexc(inks[j])}" d="{txt}"/>')
        return ''.join(parts), len(keep)

    # ------------------------------------------------------------ color regions
    def color_layer(self, d: float, lines_d: float, smooth: Optional[int] = None):
        """vtracer's stacked regions at detail d, traced from the picture (smoothed by `smooth`) with the
        lines of lines_d painted out."""
        s = settings(d)
        smooth = self.default_smooth if smooth is None else smooth
        picture = self.smoothed(smooth)
        drawn = self.strokes(lines_d)[4]
        flat = (cv2.inpaint(picture, cv2.dilate(drawn.astype(np.uint8), K3), 3, cv2.INPAINT_TELEA)
                if drawn.any() else picture)
        cs = s['cs']
        cw, ch = max(8, round(self.W * cs)), max(8, round(self.H * cs))
        small = cv2.resize(flat, (cw, ch), interpolation=cv2.INTER_AREA)
        keep = cv2.resize(self.fig_colors.astype(np.float32), (cw, ch), interpolation=cv2.INTER_AREA) > 0.5
        cfg = vtracer.Config(hierarchical='stacked', mode='spline', filter_speckle=s['speckle'],
                             color_precision=s['precision'],
                             layer_difference=s['layer_difference'], corner_threshold=60, length_threshold=4.0,
                             max_iterations=10, splice_threshold=45, path_precision=2)
        regions = vtracer_regions(np.dstack([small, np.where(keep, 255, 0).astype(np.uint8)]), cfg)
        self._regions[smooth, d, lines_d] = regions, cs
        parts = [f'<path fill="{hexc(rgb)}" d="{vtracer_text(path, tx, ty)}"/>' for path, tx, ty, rgb in regions]
        return f'<g transform="scale({1 / cs:.6g})">' + ''.join(parts) + '</g>', len(parts)

    # ------------------------------------------------------------ the trace as pixels
    def pixels(self, d: Optional[float], lines_d: Optional[float], smooth: Optional[int] = None) -> np.ndarray:
        """Roughly what the SVG of color detail d with the lines of lines_d on top looks like, as RGB pixels.

        The color regions are filled into a label map in stacking order; the kept strokes are painted in
        their inks on top. None leaves that layer out. The figure's pixels are all that matter here.
        """
        out = np.zeros((self.H, self.W, 3), np.float64)
        if self.bg_rgb is not None:
            out[:] = self.bg_rgb
        if d is not None:
            smooth = self.default_smooth if smooth is None else smooth
            if (smooth, d, lines_d) not in self._regions:
                self.color_layer(d, lines_d, smooth)
            regions, cs = self._regions[smooth, d, lines_d]
            top = np.zeros((self.H, self.W), np.uint16)
            for i, (path, tx, ty, _) in enumerate(regions, 1):
                # Pixel centres sit at half-integers in SVG units; fillPoly puts them at integers.
                polys = [np.round((q / cs - 0.5) * 16).astype(np.int32) for q in vtracer_polygons(path, tx, ty)]
                if polys:
                    cv2.fillPoly(top, polys, i, shift=4)
            table = np.vstack([[0, 0, 0], [rgb for *_, rgb in regions]]) if regions else np.zeros((1, 3))
            out = np.where((top > 0)[..., None], table[top], out)
        if lines_d is not None:
            lab, st, keep, inks, which = self.inks(lines_d)
            if len(keep):
                color_of = np.full((len(st), 3), np.nan)
                color_of[keep] = inks[which]
                ink = color_of[lab]
                out = np.where(np.isnan(ink), out, ink)
        return out

    def wrap(self, body: str, ground: bool = True) -> str:
        if ground and self.bg_fill:
            body = f'<path fill="{self.bg_fill}" d="M0 0H{self.W}V{self.H}H0z"/>' + body
        return (f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {self.W} {self.H}" '
                f'fill-rule="evenodd">{body}</svg>')


def fit(build: Callable[[float], tuple], budget: int, detail: Optional[float] = None,
        log: Log = None, label: str = '', judge: Optional[Callable[[float, tuple], float]] = None) -> tuple:
    """The highest detail whose output fits the budget: a bisection over the one detail level.

    build(d) returns a tuple whose first item is the SVG text. With a judge, the fitting try it scores
    lowest wins instead, among those that use at least three quarters of the budget (judging is
    slow, and in testing a smaller one never won). Returns (d, build(d)).
    """
    if detail is not None:
        return detail, build(detail)
    tried: dict = {}

    def size_at(d):
        if d not in tried:
            tried[d] = build(d)
            if log:
                log(f'  {label} detail {d:.3f}: {len(tried[d][0]):,} chars')
        return len(tried[d][0])

    if size_at(1.0) > budget:
        lo, hi = 0.0, 1.0
        if size_at(0.0) > budget:
            if size_at(MIN_DETAIL) > budget:
                if log:
                    log(f'  {label}: even the lowest detail is over budget')
                return MIN_DETAIL, tried[MIN_DETAIL]
            lo, hi = MIN_DETAIL, 0.0
        for _ in range(7):
            mid = (lo + hi) / 2
            lo, hi = (mid, hi) if size_at(mid) <= budget else (lo, mid)
    # Size is not quite monotonic in detail: keep whichever fitting try used the budget best.
    fitting = [d for d in tried if size_at(d) <= budget]
    best = max(fitting, key=size_at)
    if judge is not None:
        best = min([d for d in fitting if size_at(d) >= 0.75 * budget] or [best], key=lambda d: judge(d, tried[d]))
    return best, tried[best]


@dataclass
class Trace:
    """What trace() made."""
    svg: str                  # the whole picture; the color regions alone when traced in two layers
    lines_svg: Optional[str]  # the top layer, when traced in two layers
    detail: float             # detail level of the color regions
    line_detail: float        # detail level of the line art
    strokes: int
    regions: int
    width: int                # viewBox size: the working size
    height: int
    has_background: bool      # whether a plain or transparent background was found
    color_details: int = 0    # spots drawn again on top in the picture's color
    smooth: int = SMOOTHING[0]  # mean-shift color radius the colors were traced from

    def save(self, path: Union[str, Path], lines_path: Union[str, Path, None] = None) -> None:
        Path(path).write_text(self.svg, encoding='utf-8')
        if self.lines_svg is not None:
            if lines_path is None:
                raise ValueError('this trace has a separate line layer: give lines_path too')
            Path(lines_path).write_text(self.lines_svg, encoding='utf-8')


def trace(image: ImageLike, budget: int = DEFAULT_BUDGET, *, split: bool = False, work: int = 1200,
          detail: Optional[float] = None, lines: bool = True, smooth: Optional[int] = None, line_bias: float = 0.15,
          transparent: bool = False, color_details: bool = True, log: Log = None) -> Trace:
    """Trace an illustration into SVG text of at most `budget` characters.

    image      a path, PIL image or uint8 array (gray, RGB or RGBA)
    budget     the most characters the SVG may hold (each file gets the whole budget when split)
    split      make two SVGs, colors and lines, to stack: about twice the detail for twice the size
    work       long side, in pixels, the picture is traced at; the SVG's viewBox has this size
    detail     use this detail level (-1 to 1; normally 0 to 1) instead of searching for the highest that fits
    lines      False traces colors only: vtracer's regions, with the same packing and color matching
    smooth     mean-shift color radius before the colors are traced; 0 turns it off. By default 14 first,
               then 7 and 0, each kept while it brings the finished trace 3% or more closer in color to
               the picture (with a fixed detail there is no search: 14)
    line_bias  in one SVG, the lines get this much more detail than the colors
    transparent  leave a plain background out instead of drawing it as one flat shape
                 (transparent pixels are always left out)
    color_details  redraw the spots the trace got the color most wrong (lips, beads, a pale pattern),
                 on top, in the room the trace leaves; the search then keeps the detail level whose
                 trace and details together leave the least color error (with a fixed detail, the
                 details get up to 5% of the budget and the trace underneath is the same either way)
    log        called with a line of progress text for each try, if given
    """
    t = Tracer(image, work=work, smooth=SMOOTHING[0] if smooth is None else smooth, lines=lines,
               transparent=transparent)
    found: dict = {}

    def details(svg: str, d: float, lines_d: float, sm: int):
        """The spots the trace (colors of detail d smoothed by sm, lines of lines_d) got the color most
        wrong, drawn again in what is left of the budget."""
        key = sm, d, lines_d
        if key not in found:
            room = budget // 20 if detail is not None else budget - len(svg)
            found[key] = got = detail_paths(t.smoothed(sm), t.pixels(d, lines_d, sm), t.fig_colors, room)
            if log:
                log(f'  color details at {d:.3f}: {got.n} spots, {len(got.text):,} chars, '
                    f'color error left {got.left:,.0f}')
        return found[key]

    def with_details(svg: str, d: float, lines_d: float, sm: int) -> tuple:
        """svg with its details on top of its topmost layer, and how many."""
        if not color_details:
            return svg, 0
        got = details(svg, d, lines_d, sm)
        return svg.removesuffix('</svg>') + got.text + '</svg>', got.n

    if split:
        def lines_only(d):
            txt, ns = t.line_layer(d)
            return t.wrap(txt, ground=False), ns

        dl, (lines_svg, nstrokes) = fit(lines_only, budget, detail, log, 'lines')

        def search(sm: int) -> dict:
            def colors_only(d):
                txt, nr = t.color_layer(d, dl, sm)
                return t.wrap(txt), nr

            dc, (colors_svg, nregions) = fit(colors_only, budget, detail, log, f'colors, smoothing {sm},')
            return dict(d=dc, ld=dl, svg=colors_svg, top=lines_svg if lines else colors_svg,
                        nstrokes=nstrokes, nregions=nregions)
    else:
        def search(sm: int) -> dict:
            def both(d):
                ld = min(1.0, max(MIN_DETAIL, d + line_bias))
                ltxt, ns = t.line_layer(ld)
                ctxt, nr = t.color_layer(d, ld, sm)
                return t.wrap(ctxt + ltxt), ns, nr, ld

            def error_left(d, out):
                """A lower detail leaves more room for details: what counts is the color error left after both."""
                return details(out[0], d, out[3], sm).left

            dd, (svg, ns, nr, ld) = fit(both, budget, detail, log, f'smoothing {sm}, detail',
                                       judge=error_left if color_details else None)
            return dict(d=dd, ld=ld, svg=svg, top=svg, nstrokes=ns, nregions=nr)

    def color_error(sm: int, got: dict) -> float:
        """How far the finished trace, details included, is from the picture in color."""
        px = t.pixels(got['d'], got['ld'], sm)
        if color_details:
            px = paint(px, details(got['top'], got['d'], got['ld'], sm).spots)
        return t.color_error(px)

    # Weaker smoothing is tried while it pays: it keeps dull colors apart, but strong smoothing keeps
    # paper grain and brush texture out of the regions, which in testing gave cleaner shapes.
    tries = SMOOTHING if smooth is None and detail is None else (t.default_smooth,)
    best = best_error = None
    for sm in tries:
        got = search(sm)
        if len(tries) == 1:
            best = sm, got
            break
        err = color_error(sm, got)
        if log:
            log(f'smoothing {sm}: color error {err:.3f}')
        if best is not None and err > (1 - GAIN) * best_error:
            break
        best, best_error = (sm, got), err
    sm, got = best

    if split:
        colors_svg, top_svg, nc = got['svg'], lines_svg, 0
        if lines:
            top_svg, nc = with_details(lines_svg, got['d'], dl, sm)
        else:
            colors_svg, nc = with_details(colors_svg, got['d'], dl, sm)
        return Trace(colors_svg, top_svg, got['d'], dl, nstrokes, got['nregions'], t.W, t.H, bool(t.bg.any()),
                     color_details=nc, smooth=sm)
    svg, nc = with_details(got['svg'], got['d'], got['ld'], sm)
    return Trace(svg, None, got['d'], got['ld'], got['nstrokes'], got['nregions'], t.W, t.H, bool(t.bg.any()),
                 color_details=nc, smooth=sm)
