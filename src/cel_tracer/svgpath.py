"""Compact SVG path text.

Every path is written relative, with integer steps. Each step is measured between
rounded points, so rounding never drifts along a long outline. Repeated command
letters are dropped ('l1 2l3 4' becomes 'l1 2 3 4').
"""
from __future__ import annotations

import re

import numpy as np

NUM = r'-?\d*\.?\d+(?:e-?\d+)?'


def nums(pts, base) -> str:
    """Points as integer steps from base, with the fewest separators."""
    s = ''
    for (x, y) in pts:
        for v in (round(x) - base[0], round(y) - base[1]):
            s += str(v) if (v < 0 or not s) else ' ' + str(v)
    return s


def join_commands(parts) -> str:
    """Join 'l1 2', 'l3 4' as 'l1 2 3 4': a repeated l or c needs no letter of its own."""
    txt, last = '', None
    for p in parts:
        cmd, body = p[0], p[1:]
        txt += (body if body.startswith('-') else ' ' + body) if (cmd == last and cmd in 'lc') else p
        last = cmd if cmd != 'z' else None
    return txt


def potrace_text(curves, tx: float = 0.0, ty: float = 0.0) -> str:
    """Curves from potracer, offset by (tx, ty) -> one compact relative path."""
    return potrace_pieces([(curves, tx, ty)])


def potrace_pieces(pieces) -> str:
    """Several (curves, tx, ty) from potracer, each offset by its own (tx, ty) -> one compact relative path."""
    out, cur = [], (0, 0)
    for curves, tx, ty in pieces:
        def xy(p):
            return (p.x + tx, p.y + ty)

        for curve in curves:
            sp = xy(curve.start_point)
            out.append('m' + nums([sp], cur))
            cur = start = (round(sp[0]), round(sp[1]))
            for seg in curve.segments:
                if seg.is_corner:
                    for q in (xy(seg.c), xy(seg.end_point)):
                        out.append('l' + nums([q], cur))
                        cur = (round(q[0]), round(q[1]))
                else:
                    end = xy(seg.end_point)
                    out.append('c' + nums([xy(seg.c1), xy(seg.c2), end], cur))
                    cur = (round(end[0]), round(end[1]))
            out.append('z')
            cur = start
    return join_commands(out)


def vtracer_text(d: str, tx: float = 0.0, ty: float = 0.0) -> str:
    """A vtracer path (M, L, C, Z, absolute or relative), offset by (tx, ty) -> one compact relative path."""
    toks = re.findall(r'[MLCZmlcz]|' + NUM, d)
    out, i, cmd, isrel = [], 0, None, False
    cur = start = (0, 0)
    raw = raw_start = (0.0, 0.0)
    while i < len(toks):
        t = toks[i]
        if t in 'MLCZmlcz':
            cmd, isrel = t.upper(), t.islower()
            i += 1
            if cmd == 'Z':
                out.append('z')
                cur, raw = start, raw_start
            continue
        n = {'M': 2, 'L': 2, 'C': 6}[cmd]
        vals = [float(v) for v in toks[i:i + n]]
        i += n
        pts = [((raw[0] + vals[k], raw[1] + vals[k + 1]) if isrel else (vals[k] + tx, vals[k + 1] + ty))
               for k in range(0, n, 2)]
        raw = pts[-1]
        if cmd == 'M':
            raw_start = raw
            out.append('m' + nums(pts[:1], cur))
            cur = start = (round(pts[0][0]), round(pts[0][1]))
            cmd = 'L'  # more pairs after a moveto are linetos
            continue
        out.append(cmd.lower() + nums(pts, cur))
        cur = (round(pts[-1][0]), round(pts[-1][1]))
    return join_commands(out)


def vtracer_polygons(d: str, tx: float = 0.0, ty: float = 0.0, steps: int = 4) -> list:
    """A vtracer path, offset by (tx, ty) -> one float polygon (n x 2) per subpath, curves flattened."""
    toks = re.findall(r'[MLCZmlcz]|' + NUM, d)
    polys, cur, i, cmd, isrel = [], None, 0, None, False
    pos = start = (0.0, 0.0)
    ts = np.linspace(0, 1, steps + 1)[1:, None]
    while i < len(toks):
        t = toks[i]
        if t in 'MLCZmlcz':
            cmd, isrel = t.upper(), t.islower()
            i += 1
            if cmd == 'Z':
                if cur:
                    polys.append(cur)
                cur, pos = None, start
            continue
        n = {'M': 2, 'L': 2, 'C': 6}[cmd]
        vals = [float(v) for v in toks[i:i + n]]
        i += n
        pts = [((pos[0] + vals[k], pos[1] + vals[k + 1]) if isrel else (vals[k] + tx, vals[k + 1] + ty))
               for k in range(0, n, 2)]
        if cmd == 'M':
            if cur:
                polys.append(cur)
            cur, pos = [pts[0]], pts[0]
            start, cmd = pos, 'L'  # more pairs after a moveto are linetos
            continue
        if cur is None:
            cur = [pos]
        if cmd == 'L':
            cur.append(pts[0])
        else:
            p0, (p1, p2, p3) = np.array(pos), np.array(pts)
            cur.extend(map(tuple, (1 - ts) ** 3 * p0 + 3 * (1 - ts) ** 2 * ts * p1
                           + 3 * (1 - ts) * ts ** 2 * p2 + ts ** 3 * p3))
        pos = pts[-1]
    if cur:
        polys.append(cur)
    return [np.array(p, np.float64) for p in polys if len(p) >= 3]


def hexc(rgb) -> str:
    """RGB -> '#rrggbb', or '#rgb' when that says the same."""
    h = '#%02x%02x%02x' % tuple(int(round(v)) for v in np.clip(rgb, 0, 255))
    return '#' + h[1] + h[3] + h[5] if h[1] == h[2] and h[3] == h[4] and h[5] == h[6] else h
