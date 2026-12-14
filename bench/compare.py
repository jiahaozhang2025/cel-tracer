"""Trace every picture in examples/ with cel-tracer and with budget-fitted vtracer, score both, and draw comparisons.

Writes examples/out/<name>.<budget>.{cel-tracer,vtracer}.svg, docs/<name>.jpg and <name>-zoom.jpg (at the first
budget) and bench/results.md.

usage: python bench/compare.py [--budgets 131072 32768] [--only NAME ...] [--jobs N]

--jobs runs that many traces at once; the times it prints are then slower than a lone run's.
"""
from __future__ import annotations

import argparse
import sys
import time
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageFont

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(Path(__file__).resolve().parent))

from cel_tracer import trace  # noqa: E402
from cel_tracer.score import reference, render, score  # noqa: E402
from vtracer_fit import vtracer_fit  # noqa: E402

PANEL_H = 720
# Close-ups for the README, as fractions of the picture (x0, y0, x1, y1). Display only: the
# tracer never sees these.
ZOOM = {
    'pepper-bergen': (0.33, 0.06, 0.63, 0.36),
    'utamaro': (0.22, 0.12, 0.62, 0.40),
    'great-wave': (0.18, 0.12, 0.52, 0.47),
    'mucha': (0.36, 0.30, 0.66, 0.52),
    'mucha-job': (0.311, 0.25, 0.790, 0.45),
    'van-gogh-self-portrait': (0.253, 0.32, 0.804, 0.698),
    'vermeer-pearl-earring': (0.25, 0.18, 0.78, 0.62),
    'hokusai-red-fuji': (0.55, 0.14, 0.85, 0.54),
    'schiele-self-portrait': (0.45, 0.05, 0.83, 0.48),
    'aristide-bruant': (0.12, 0.12, 0.62, 0.42),
    'sharaku': (0.40, 0.10, 0.95, 0.48),
    'snow-village': (0.30, 0.25, 0.78, 0.55),
    'glacier-bells': (0.44, 0.10, 0.86, 0.42),
    'tideglass-cathedral': (0.28, 0.13, 0.80, 0.44),
}


def panel(rgb: np.ndarray, label: str) -> Image.Image:
    im = Image.fromarray(rgb)
    im = im.resize((round(im.width * PANEL_H / im.height), PANEL_H), Image.LANCZOS)
    out = Image.new('RGB', (im.width, PANEL_H + 56), 'white')
    out.paste(im, (0, 56))
    d = ImageDraw.Draw(out)
    d.text((12, 12), label, fill='#222', font=ImageFont.load_default(size=30))
    return out


def side_by_side(panels) -> Image.Image:
    gap = 16
    w = sum(p.width for p in panels) + gap * (len(panels) - 1)
    out = Image.new('RGB', (w, panels[0].height), 'white')
    x = 0
    for p in panels:
        out.paste(p, (x, 0))
        x += p.width + gap
    return out


def run(job):
    """Trace one picture at one budget both ways, and score both."""
    pic, budget = job
    started = time.time()
    t = trace(pic, budget)
    t_ours = time.time() - started
    started = time.time()
    base = vtracer_fit(pic, budget)
    t_base = time.time() - started
    return t.svg, base, score(pic, t.svg), score(pic, base), t_base, t_ours, t.smooth, t.detail


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument('--budgets', type=int, nargs='+', default=[131072, 32768])
    ap.add_argument('--only', nargs='*')
    ap.add_argument('--jobs', type=int, default=1)
    a = ap.parse_args()

    out_dir, docs = ROOT / 'examples' / 'out', ROOT / 'docs'
    out_dir.mkdir(parents=True, exist_ok=True)
    docs.mkdir(exist_ok=True)
    pictures = sorted(p for p in (ROOT / 'examples').iterdir() if p.suffix.lower() in ('.jpg', '.jpeg', '.png'))
    if a.only:
        pictures = [p for p in pictures if p.stem in a.only]

    rows = []
    jobs = [(pic, budget) for pic in pictures for budget in a.budgets]
    if a.jobs > 1:
        with ProcessPoolExecutor(a.jobs) as ex:
            done = dict(zip(jobs, ex.map(run, jobs)))
    else:
        done = None
    for pic in pictures:
        ref = reference(pic)
        H, W = ref.shape[:2]
        for i, budget in enumerate(a.budgets):
            got = done[pic, budget] if done else run((pic, budget))
            ours, base, so, sb, t_base, t_ours, smooth, detail = got
            (out_dir / f'{pic.stem}.{budget}.cel-tracer.svg').write_text(ours, encoding='utf-8')
            (out_dir / f'{pic.stem}.{budget}.vtracer.svg').write_text(base, encoding='utf-8')
            rows.append((pic.stem, budget, len(base), sb, len(ours), so, t_base, t_ours))
            print(f'{pic.stem} @ {budget:,}: vtracer {len(base):,} chars dE {sb["dE"]:.2f} SSIM {sb["ssim"]:.4f} '
                  f'({t_base:.0f}s) | cel-tracer {len(ours):,} chars dE {so["dE"]:.2f} SSIM {so["ssim"]:.4f} '
                  f'({t_ours:.0f}s, smoothing {smooth}, detail {detail:.3f})', flush=True)
            if i == 0:
                k = f'{budget // 1024}K'
                side_by_side([panel(ref, 'original'), panel(render(base, W, H), f'vtracer, {k} chars'),
                              panel(render(ours, W, H), f'cel-tracer, {k} chars')]).save(docs / f'{pic.stem}.jpg', quality=88)
                if pic.stem in ZOOM:
                    # Close-up: the traces drawn at twice the size, as a vector would be.
                    x0, y0, x1, y1 = ZOOM[pic.stem]
                    box = (round(x0 * 2 * W), round(y0 * 2 * H), round(x1 * 2 * W), round(y1 * 2 * H))
                    big = reference(pic, 2 * max(W, H))
                    crop = lambda a: a[box[1]:box[3], box[0]:box[2]]
                    side_by_side([panel(crop(big), 'original'),
                                  panel(crop(render(base, 2 * W, 2 * H)), 'vtracer'),
                                  panel(crop(render(ours, 2 * W, 2 * H)), 'cel-tracer')]
                                 ).save(docs / f'{pic.stem}-zoom.jpg', quality=88)

    lines = ['| Picture | Budget | vtracer dE | vtracer SSIM | cel-tracer dE | cel-tracer SSIM |',
             '|---|---:|---:|---:|---:|---:|']
    results = ROOT / 'bench' / 'results.md'
    table = {}
    if a.only and results.exists():  # a partial run keeps the other pictures' rows
        for row in results.read_text(encoding='utf-8').splitlines()[2:]:
            cells = [c.strip() for c in row.strip('|').split('|')]
            table[cells[0], int(cells[1].rstrip('K')) * 1024] = row
    for name, budget, _, sb, _, so, _, _ in rows:
        bd = lambda x, y, low: f'**{x:.2f}**' if (x < y if low else x > y) else f'{x:.2f}'
        bs = lambda x, y: f'**{x:.4f}**' if x > y else f'{x:.4f}'
        table[name, budget] = (f'| {name} | {budget // 1024}K | {bd(sb["dE"], so["dE"], True)} | '
                               f'{bs(sb["ssim"], so["ssim"])} | {bd(so["dE"], sb["dE"], True)} | '
                               f'{bs(so["ssim"], sb["ssim"])} |')
    lines += [table[k] for k in sorted(table, key=lambda k: (k[0], -k[1]))]
    results.write_text('\n'.join(lines) + '\n', encoding='utf-8')
    print('\n'.join(lines))
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
