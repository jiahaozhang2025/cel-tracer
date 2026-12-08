"""Tests on generated pictures only, so they run anywhere without sample files."""
import re
import xml.etree.ElementTree as ET

import cv2
import numpy as np
import pytest

import celtrace
from celtrace.cli import main
from celtrace.core import find_background, settings
from celtrace.svgpath import join_commands, nums, vtracer_text

WORK = 320  # small working size keeps the tests quick


def cartoon(size=400, page=(255, 255, 255)):
    """A cel-shaded face on a plain page: flat fills, dark outlines, a few hatching strokes."""
    img = np.full((size, size, 3), page, np.uint8)
    c = size // 2
    cv2.ellipse(img, (c, c), (int(size * .33), int(size * .4)), 0, 0, 360, (250, 214, 180), -1, cv2.LINE_AA)
    cv2.ellipse(img, (c, c), (int(size * .33), int(size * .4)), 0, 0, 360, (40, 25, 20), 4, cv2.LINE_AA)
    cv2.ellipse(img, (c, int(size * .2)), (int(size * .36), int(size * .16)), 0, 180, 360, (214, 98, 43), -1,
                cv2.LINE_AA)
    for dx in (-1, 1):
        eye = (c + dx * int(size * .13), int(size * .48))
        cv2.circle(img, eye, int(size * .05), (60, 110, 190), -1, cv2.LINE_AA)
        cv2.circle(img, eye, int(size * .05), (30, 20, 20), 3, cv2.LINE_AA)
    cv2.ellipse(img, (c, int(size * .66)), (int(size * .09), int(size * .04)), 0, 0, 180, (60, 30, 30), 3,
                cv2.LINE_AA)
    for k in range(6):
        x = c - int(size * .2) + k * int(size * .06)
        cv2.line(img, (x, int(size * .12)), (x + 12, int(size * .26)), (120, 50, 20), 2, cv2.LINE_AA)
    return img


def parse_relative(d):
    """A compact relative path -> its absolute end points, in order (to check the packing)."""
    toks = re.findall(r'[mlcz]|-?\d+', d)
    pts, cur, start, cmd, i = [], (0, 0), (0, 0), None, 0
    while i < len(toks):
        t = toks[i]
        if t in 'mlcz':
            cmd = t
            i += 1
            if t == 'z':
                cur = start
            continue
        if cmd == 'm':
            cur = start = (cur[0] + int(toks[i]), cur[1] + int(toks[i + 1]))
            i += 2
            cmd = 'l'
        elif cmd == 'l':
            cur = (cur[0] + int(toks[i]), cur[1] + int(toks[i + 1]))
            i += 2
        elif cmd == 'c':
            cur = (cur[0] + int(toks[i + 4]), cur[1] + int(toks[i + 5]))
            i += 6
        pts.append(cur)
    return pts


def test_nums_and_join():
    assert nums([(3.4, -2.6)], (0, 0)) == '3-3'
    assert nums([(10, 10), (4, 12)], (10, 10)) == '0 0-6 2'
    assert join_commands(['m1 2', 'l3 4', 'l-5 6', 'z', 'm7 8']) == 'm1 2l3 4-5 6zm7 8'


def test_vtracer_text_round_trips():
    d = 'M10.4,20.6 C15,25 30,35 40.2,41 L50,60 Z M100,100 l10,0 l0,10.4 Z'
    got = parse_relative(vtracer_text(d, 5, -3))
    want = [(15, 18), (45, 38), (55, 57), (105, 97), (115, 97), (115, 107)]
    assert got == want


def test_settings_span_the_range():
    lo, hi = settings(0.0), settings(1.0)
    assert lo['t_lo'] > hi['t_lo'] and lo['stroke_worth'] > hi['stroke_worth']
    assert lo['cs'] < hi['cs'] and lo['speckle'] > hi['speckle']


def test_background_found_on_plain_page():
    img = cartoon()
    bg = find_background(img, np.full(img.shape[:2], 255, np.uint8))
    assert bg[0, 0] and bg[-1, -1] and not bg[200, 200]


def test_no_background_on_busy_frame():
    rng = np.random.default_rng(1)
    img = rng.integers(0, 255, (100, 100, 3), dtype=np.uint8)
    assert not find_background(img, np.full((100, 100), 255, np.uint8)).any()


def test_transparency_is_background():
    rgba = np.dstack([cartoon(), np.full((400, 400), 255, np.uint8)])
    rgba[:40] = 0
    bg = find_background(rgba[..., :3], rgba[..., 3])
    assert bg[:40].all() and not bg[200, 200]


@pytest.mark.parametrize('budget', [2_000, 3_300])  # full detail needs about 3,700
def test_trace_fits_budget(budget):
    t = celtrace.trace(cartoon(), budget, work=WORK)
    assert len(t.svg) <= budget
    root = ET.fromstring(t.svg)
    assert root.tag.endswith('svg') and root.get('viewBox') == f'0 0 {WORK} {WORK}'
    assert t.strokes > 0 and t.regions > 0 and t.has_background
    assert t.lines_svg is None


def test_more_budget_more_detail():
    small = celtrace.trace(cartoon(), 2_000, work=WORK)
    big = celtrace.trace(cartoon(), 10**9, work=WORK)
    assert big.detail == 1.0 > small.detail and len(big.svg) > len(small.svg)


def test_split_gives_two_layers_each_in_budget():
    t = celtrace.trace(cartoon(), 1_200, split=True, work=WORK)
    assert len(t.svg) <= 1_200 and len(t.lines_svg) <= 1_200 and t.strokes > 0
    ET.fromstring(t.svg)
    ET.fromstring(t.lines_svg)


def test_fixed_detail_and_no_lines():
    t = celtrace.trace(cartoon(), 10**9, work=WORK, detail=0.5, lines=False)
    assert t.detail == 0.5 and t.strokes == 0


def test_looks_like_the_picture():
    pytest.importorskip('resvg_py')
    from celtrace.score import render, score
    img = cartoon()
    t = celtrace.trace(img, 3_300, work=WORK)
    s = score(img, t.svg, work=WORK)
    assert s['dE'] < 6 and s['ssim'] > 0.8
    # The page is left out, so it renders as the background it is drawn on.
    out = render(t.svg, WORK, WORK)
    assert (out[2, 2] > 245).all()


def test_cli_writes_files(tmp_path):
    src = tmp_path / 'face.png'
    cv2.imwrite(str(src), cv2.cvtColor(cartoon(), cv2.COLOR_RGB2BGR))
    out, lines = tmp_path / 'colors.svg', tmp_path / 'lines.svg'
    assert main([str(src), str(out), '--budget', '1500', '--work', str(WORK), '--lines-out', str(lines), '-q']) == 0
    assert 0 < len(out.read_text()) <= 1500 and 0 < len(lines.read_text()) <= 1500


def test_plain_background_drawn_back_unless_transparent():
    page = (236, 228, 210)  # cream paper
    img = cartoon(page=page)
    kept = celtrace.trace(img, 10**9, work=WORK, detail=0.3)
    gone = celtrace.trace(img, 10**9, work=WORK, detail=0.3, transparent=True)
    ground = f'<path fill="#ece4d2" d="M0 0H{WORK}V{WORK}H0z"/>'
    assert ground in kept.svg and ground not in gone.svg
    split = celtrace.trace(img, 10**9, work=WORK, detail=0.3, split=True)
    assert ground in split.svg and ground not in split.lines_svg


def test_transparent_pixels_never_get_a_ground():
    rgba = np.dstack([cartoon(), np.full((400, 400), 255, np.uint8)])
    rgba[:40] = 0
    t = celtrace.trace(rgba, 10**9, work=WORK, detail=0.3)
    assert 'M0 0H' not in t.svg


def test_tiny_budget_reaches_below_zero():
    t = celtrace.trace(cartoon(), 1_000, work=WORK)
    assert len(t.svg) <= 1_000 and t.detail < 0
    lo = settings(-1.0)
    assert 0.07 < lo['cs'] < 0.09 and lo['speckle'] > settings(0.0)['speckle']
