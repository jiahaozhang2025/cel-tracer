"""Tests on generated pictures only, so they run anywhere without sample files."""
import re
import xml.etree.ElementTree as ET

import cv2
import numpy as np
import pytest

import cel_tracer
from cel_tracer.cli import main
from cel_tracer.core import GAIN, Tracer, find_background, settings
from cel_tracer.svgpath import join_commands, nums, vtracer_text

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
    assert [settings(d)['precision'] for d in (-0.5, 0.0, 0.2, 0.5, 1.0)] == [6, 6, 7, 8, 8]


def test_strict_color_matching_keeps_a_soft_fade_apart():
    # Pink skin fading into pale lavender hair, as a face meets its hair once the outline is painted out.
    pink, hair = np.array([226, 196, 190]), np.array([200, 200, 222])
    x = np.clip((np.arange(400) - 160) / 80, 0, 1)[None, :, None]
    img = np.broadcast_to(pink * (1 - x) + hair * x, (300, 400, 3)).astype(np.uint8).copy()
    img[:20] = img[-20:] = img[:, :20] = img[:, -20:] = 255
    t = Tracer(img, work=WORK, lines=False, smooth=0)
    s = t.W / 400

    def sides(d):
        px = t.pixels(d, d + 0.15)
        return px[round(150 * s), round(60 * s)], px[round(150 * s), round(340 * s)]

    left, right = sides(0.5)   # strict: each side keeps its own color
    assert np.abs(left - pink).max() < 6 and np.abs(right - hair).max() < 6
    left, right = sides(0.0)   # loose, as low detail uses to save room: the fade chains both into one blend
    assert np.allclose(left, right)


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
    t = cel_tracer.trace(cartoon(), budget, work=WORK)
    assert len(t.svg) <= budget
    root = ET.fromstring(t.svg)
    assert root.tag.endswith('svg') and root.get('viewBox') == f'0 0 {WORK} {WORK}'
    assert t.strokes > 0 and t.regions > 0 and t.has_background
    assert t.lines_svg is None


def test_more_budget_more_detail():
    small = cel_tracer.trace(cartoon(), 2_000, work=WORK)
    big = cel_tracer.trace(cartoon(), 10**9, work=WORK)
    assert big.detail == 1.0 > small.detail and len(big.svg) > len(small.svg)


def test_split_gives_two_layers_each_in_budget():
    t = cel_tracer.trace(cartoon(), 1_200, split=True, work=WORK)
    assert len(t.svg) <= 1_200 and len(t.lines_svg) <= 1_200 and t.strokes > 0
    ET.fromstring(t.svg)
    ET.fromstring(t.lines_svg)


def test_fixed_detail_and_no_lines():
    t = cel_tracer.trace(cartoon(), 10**9, work=WORK, detail=0.5, lines=False)
    assert t.detail == 0.5 and t.strokes == 0


def test_looks_like_the_picture():
    pytest.importorskip('resvg_py')
    from cel_tracer.score import render, score
    img = cartoon()
    t = cel_tracer.trace(img, 3_300, work=WORK)
    s = score(img, t.svg, work=WORK)
    assert s['dE'] < 6 and s['ssim'] > 0.8
    # The page is left out, so it renders as the background it is drawn on.
    out = render(t.svg, WORK, WORK)
    assert (out[2, 2] > 245).all()


def red_dot_cartoon():
    img = cartoon(size=WORK)
    cv2.circle(img, (193, 195), 3, (189, 40, 60), -1)
    return img, (193, 195), (189, 40, 60)


def pale_spot_cartoon():
    """A pale green spot on the cheek: as light as the skin, so it is no ink line, and small enough that
    a coarse color layer folds it into the skin."""
    img = cartoon(size=WORK)
    cv2.circle(img, (193, 195), 6, (170, 240, 160), -1)
    return img, (193, 195), (170, 240, 160)


@pytest.mark.parametrize('split', [False, True])
def test_color_details_bring_back_a_lost_spot_on_top_of_the_same_trace(split):
    pytest.importorskip('resvg_py')
    from cel_tracer.score import render

    img, (x, y), green = pale_spot_cartoon()
    budget, detail = 20_000, 0.0  # a fixed detail that loses the spot; the details get budget // 20
    plain = cel_tracer.trace(img, budget, work=WORK, split=split, detail=detail, color_details=False)
    spot = cel_tracer.trace(img, budget, work=WORK, split=split, detail=detail)  # on by default
    assert 0 < spot.color_details
    if split:
        assert spot.svg == plain.svg  # the details ride on the top (lines) SVG
        top_plain, top_spot = plain.lines_svg, spot.lines_svg
        # Overlay the top SVG's child paths on the color SVG at their shared viewBox.
        before = plain.svg.removesuffix('</svg>') + plain.lines_svg.split('>', 1)[1]
        after = spot.svg.removesuffix('</svg>') + spot.lines_svg.split('>', 1)[1]
    else:
        top_plain, top_spot = plain.svg, spot.svg
        before, after = plain.svg, spot.svg
    assert len(top_spot) - len(top_plain) <= budget // 20
    # The trace underneath is the plain one, unchanged: the details only add paths on top.
    assert top_spot.startswith(top_plain.removesuffix('</svg>'))
    miss_before = np.linalg.norm(render(before, WORK, WORK)[y, x] - green)
    miss_after = np.linalg.norm(render(after, WORK, WORK)[y, x] - green)
    assert miss_before > 40 and miss_after < 15


def test_color_details_ride_on_a_fitting_trace_within_budget():
    img, _, _ = red_dot_cartoon()
    for budget in (2_000, 3_000):
        spot = cel_tracer.trace(img, budget, work=WORK)
        assert len(spot.svg) <= budget
        # Underneath is the plain trace of the detail level the search kept, unchanged.
        under = cel_tracer.trace(img, 10**9, work=WORK, detail=spot.detail, smooth=spot.smooth, color_details=False)
        assert spot.svg.startswith(under.svg.removesuffix('</svg>'))


def pale_pattern_cartoon():
    """A dark panel with a pale square drawn on it in a line 1 px wide: lighter than the panel, so no
    ink line, and too thin for a coarse color layer."""
    img = cartoon(size=WORK)
    img[200:290, 20:110] = (70, 60, 90)
    cv2.rectangle(img, (40, 220), (90, 270), (110, 160, 140), 1)
    return img, (40, 245), (110, 160, 140)


def test_color_details_bring_back_a_thin_pale_line():
    pytest.importorskip('resvg_py')
    from cel_tracer.score import render

    img, (x, y), teal = pale_pattern_cartoon()
    plain = cel_tracer.trace(img, 20_000, work=WORK, detail=0.0, color_details=False)
    spot = cel_tracer.trace(img, 20_000, work=WORK, detail=0.0)
    out_plain, out_spot = render(plain.svg, WORK, WORK), render(spot.svg, WORK, WORK)
    # Along the left side of the square: lost in the plain trace, drawn by the details.
    side = np.s_[y - 15:y + 15, x - 1:x + 2]
    near = lambda out: np.linalg.norm(out[side].astype(float) - teal, axis=2).min(axis=1)
    assert np.median(near(out_plain)) > 30 and np.median(near(out_spot)) < 15


def dull_stripes():
    """Bands 8 px wide in two dull colors close enough for strong smoothing to pull them together."""
    img = np.full((WORK, WORK, 3), (110, 105, 100), np.uint8)
    for y in range(0, WORK, 16):
        img[y:y + 8] = (95, 105, 125)
    return img


def test_weaker_smoothing_kept_only_when_it_pays():
    pytest.importorskip('resvg_py')
    from cel_tracer.score import score

    stripes = dull_stripes()
    auto = cel_tracer.trace(stripes, 8_000, work=WORK)
    strong = cel_tracer.trace(stripes, 8_000, work=WORK, smooth=14)
    assert auto.smooth < 14 and strong.smooth == 14
    assert score(stripes, auto.svg, work=WORK)['dE'] < score(stripes, strong.svg, work=WORK)['dE']
    # On a clean cartoon either may win (with strict color matching the weaker one can edge ahead),
    # but a weaker smoothing is only kept when it comes GAIN closer in color.
    face = cartoon()
    auto, strong = (cel_tracer.trace(face, 8_000, work=WORK, smooth=s) for s in (None, 14))
    e_auto, e_strong = (score(face, t.svg, work=WORK)['dE'] for t in (auto, strong))
    assert auto.smooth == 14 or e_auto <= (1 - GAIN) * e_strong


def test_fixed_detail_or_smoothing_is_not_searched():
    img = dull_stripes()
    assert cel_tracer.trace(img, 8_000, work=WORK, detail=0.5).smooth == 14
    fixed = cel_tracer.trace(img, 8_000, work=WORK, smooth=3)
    assert fixed.smooth == 3 and len(fixed.svg) <= 8_000


def test_faster_path_search_finds_potracers_paths():
    from cel_tracer import _potrace_fast
    rng = np.random.default_rng(3)
    blobs = cv2.dilate((rng.random((120, 160)) < 0.02).astype(np.uint8), np.ones((5, 5), np.uint8)).astype(bool)
    blobs[40:80, 50:110] ^= True  # a block with holes where blobs were, and blobs inside those holes
    bm = np.pad(blobs, [(0, 1), (0, 1)])
    fast = _potrace_fast.bm_to_pathlist(bm.copy())
    slow = _potrace_fast._original_bm_to_pathlist(bm.copy())
    assert len(fast) == len(slow) > 20
    for a, b in zip(fast, slow):
        assert a.sign == b.sign and [(p.x, p.y) for p in a.pt] == [(p.x, p.y) for p in b.pt]


def test_potrace_pieces_place_each_piece_at_its_offset():
    import potrace
    from cel_tracer.svgpath import potrace_pieces, potrace_text
    a = potrace.Bitmap(~np.pad(np.ones((3, 4), bool), 1)).trace()
    b = potrace.Bitmap(~np.pad(np.ones((5, 2), bool), 1)).trace()
    both = parse_relative(potrace_pieces([(a, 10, 20), (b, 107, 3)]))
    assert both == parse_relative(potrace_text(a, 10, 20)) + parse_relative(potrace_text(b, 107, 3))


def test_color_details_ignore_rgb_behind_transparency(tmp_path):
    img = np.full((WORK, WORK, 4), (247, 234, 196, 0), np.uint8)
    img[40:280, 40:280, 3] = 255
    cv2.circle(img, (23, 84), 3, (189, 40, 60, 0), -1)
    src, out = tmp_path / 'transparent.png', tmp_path / 'trace.svg'
    cv2.imwrite(str(src), cv2.cvtColor(img, cv2.COLOR_RGBA2BGRA))
    assert main([str(src), str(out), '--work', str(WORK), '--no-lines', '-q']) == 0
    assert out.read_text() == cel_tracer.trace(img, work=WORK, lines=False, color_details=False).svg


def test_cli_can_leave_color_details_out(tmp_path):
    img, _, _ = pale_spot_cartoon()
    src, a, b = tmp_path / 'face.png', tmp_path / 'a.svg', tmp_path / 'b.svg'
    cv2.imwrite(str(src), cv2.cvtColor(img, cv2.COLOR_RGB2BGR))
    assert main([str(src), str(a), '--work', str(WORK), '--detail', '0', '-q']) == 0
    assert main([str(src), str(b), '--work', str(WORK), '--detail', '0', '--no-color-details', '-q']) == 0
    assert a.read_text().startswith(b.read_text().removesuffix('</svg>')) and len(a.read_text()) > len(b.read_text())


def test_cli_writes_files(tmp_path):
    src = tmp_path / 'face.png'
    cv2.imwrite(str(src), cv2.cvtColor(cartoon(), cv2.COLOR_RGB2BGR))
    out, lines = tmp_path / 'colors.svg', tmp_path / 'lines.svg'
    assert main([str(src), str(out), '--budget', '1500', '--work', str(WORK), '--lines-out', str(lines), '-q']) == 0
    assert 0 < len(out.read_text()) <= 1500 and 0 < len(lines.read_text()) <= 1500


def test_plain_background_drawn_back_unless_transparent():
    page = (236, 228, 210)  # cream paper
    img = cartoon(page=page)
    kept = cel_tracer.trace(img, 10**9, work=WORK, detail=0.3)
    gone = cel_tracer.trace(img, 10**9, work=WORK, detail=0.3, transparent=True)
    ground = f'<path fill="#ece4d2" d="M0 0H{WORK}V{WORK}H0z"/>'
    assert ground in kept.svg and ground not in gone.svg
    split = cel_tracer.trace(img, 10**9, work=WORK, detail=0.3, split=True)
    assert ground in split.svg and ground not in split.lines_svg


def test_transparent_pixels_never_get_a_ground():
    rgba = np.dstack([cartoon(), np.full((400, 400), 255, np.uint8)])
    rgba[:40] = 0
    t = cel_tracer.trace(rgba, 10**9, work=WORK, detail=0.3)
    assert 'M0 0H' not in t.svg


def test_tiny_budget_reaches_below_zero():
    t = cel_tracer.trace(cartoon(), 1_000, work=WORK)
    assert len(t.svg) <= 1_000 and t.detail < 0
    lo = settings(-1.0)
    assert 0.07 < lo['cs'] < 0.09 and lo['speckle'] > settings(0.0)['speckle']
