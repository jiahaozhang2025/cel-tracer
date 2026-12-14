"""cel-tracer IN OUT.svg: trace an illustration into an SVG that fits a size budget."""
from __future__ import annotations

import argparse
import sys
import time
from pathlib import Path

from . import __version__
from .core import DEFAULT_BUDGET, trace


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(
        prog='cel-tracer',
        description='Trace an illustration into SVG: ink lines on top, flat color regions under them, '
                    'at the most detail that fits a size budget.')
    ap.add_argument('src', help='picture to trace (PNG, JPEG, ...; transparency is kept as background)')
    ap.add_argument('out', help='SVG to write (the colors alone when --lines-out is given)')
    ap.add_argument('--budget', type=int, default=DEFAULT_BUDGET,
                    help=f'most characters the SVG may hold (default {DEFAULT_BUDGET:,})')
    ap.add_argument('--lines-out', metavar='LINES.svg',
                    help='write the line art as its own SVG, to stack over OUT; each file gets the whole budget')
    ap.add_argument('--work', type=int, default=1200,
                    help='long side, in pixels, the picture is traced at (default 1200)')
    ap.add_argument('--detail', type=float, help='use this detail level, 0 to 1 (down to -1 for very small files), instead of searching')
    ap.add_argument('--no-lines', action='store_true', help='colors only (vtracer, with the same packing and color matching)')
    ap.add_argument('--smooth', type=int,
                    help='mean-shift color radius before tracing colors; 0 turns it off (default: 14, then 7 '
                         'and 0 while each brings the trace 3%% or more closer in color to the picture)')
    ap.add_argument('--line-bias', type=float, default=0.15,
                    help='in one SVG, lines get this much more detail than colors (default 0.15)')
    ap.add_argument('--no-color-details', action='store_true',
                    help='leave out the spots drawn again on top where the trace got their color wrong '
                         '(lips, beads, pale line patterns), and fit the trace alone')
    ap.add_argument('--transparent', action='store_true',
                    help='leave a plain background out (transparent pixels always are), for a figure to lay '
                         'over something else')
    ap.add_argument('-q', '--quiet', action='store_true', help='print only the result line')
    ap.add_argument('--version', action='version', version=f'cel-tracer {__version__}')
    a = ap.parse_args(argv)

    if a.detail is not None and not -1 <= a.detail <= 1:
        ap.error('--detail must be between -1 and 1')
    started = time.time()
    log = None if a.quiet else (lambda line: print(line, file=sys.stderr))
    t = trace(a.src, a.budget, split=bool(a.lines_out), work=a.work, detail=a.detail, lines=not a.no_lines,
              smooth=a.smooth, line_bias=a.line_bias, transparent=a.transparent,
              color_details=not a.no_color_details, log=log)
    t.save(a.out, a.lines_out)

    over = ' (over budget: even the lowest detail does not fit)' if len(t.svg) > a.budget else ''
    accents = f', {t.color_details} color details' if t.color_details else ''
    if t.lines_svg is not None:
        print(f'{Path(a.out).name}: {len(t.svg):,} chars, {t.regions} regions (detail {t.detail:.3f}); '
              f'{Path(a.lines_out).name}: {len(t.lines_svg):,} chars, {t.strokes} strokes '
              f'(detail {t.line_detail:.3f}){accents}{over}')
    else:
        print(f'{Path(a.out).name}: {len(t.svg):,} chars, {t.regions} regions, {t.strokes} strokes, '
              f'detail {t.detail:.3f}{accents}{over}')
    if not a.quiet:
        ground = 'none found' if not t.has_background else ('left out' if a.transparent else 'found')
        print(f'  background {ground}; smoothing {t.smooth}; '
              f'{time.time() - started:.0f}s', file=sys.stderr)
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
