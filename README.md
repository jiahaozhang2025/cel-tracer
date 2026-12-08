# celtrace

Trace illustrations into compact SVG: ink lines on top, flat colors underneath, with as much detail as fits a size budget.

![A Pepper&Carrot illustration by David Revoy: the original, vtracer and celtrace, both traces at 128K characters](docs/pepper-bergen.jpg)

![Close-up of the face in each](docs/pepper-bergen-zoom.jpg)

<sub>Illustration: David Revoy, Pepper&Carrot, CC BY 4.0. Both traces get the same 131,072-character budget.</sub>

Most tracers turn a picture into color regions only. When the file has to stay small, the line art dissolves into blobs, and the line art is what the eye reads first in a drawing. celtrace traces lines and colors separately, the way an artist inks and then paints, and splits one size budget between them.

Nothing is tuned per picture: there is no face detector and there are no hand-picked regions. A single detail setting drives everything, and a search finds the highest detail whose SVG still fits.

## Install

```
pip install git+https://github.com/jiahaozhang2025/celtrace
```

This needs Python 3.10 or newer. Its dependencies are numpy, OpenCV, Pillow, [potracer](https://github.com/tatarize/potrace) and [vtracer](https://github.com/visioncortex/vtracer).

## Use

```
celtrace drawing.png drawing.svg                        # at most 131,072 characters
celtrace drawing.png drawing.svg --budget 30000
celtrace drawing.png colors.svg --lines-out lines.svg   # two layers to stack, each within the budget
```

```python
import celtrace

t = celtrace.trace('drawing.png', budget=50_000)   # a path, a PIL image or a uint8 array
t.save('drawing.svg')
print(len(t.svg), t.detail, t.strokes, t.regions)
```

| Option | Default | What it does |
|---|---|---|
| `--budget` | 131072 | Most characters the SVG may hold. |
| `--lines-out FILE` | | Writes the line art as a second SVG. Each file gets the whole budget, so you get about twice the detail at twice the size. |
| `--work` | 1200 | Long side, in pixels, the picture is traced at. It is also the SVG's viewBox. |
| `--detail` | search | Uses this detail level instead of searching for one. 0 to 1 is the normal range; below 0, down to -1, is for very small files. |
| `--no-lines` | | Colors only, which amounts to plain vtracer with the same packing. |
| `--smooth` | 14 | Color radius used to flatten texture before colors are traced. 0 turns it off. |
| `--line-bias` | 0.15 | In a single SVG, how much more detail the lines get than the colors. |
| `--transparent` | | Leaves a plain background out instead of drawing it as one flat shape, for a figure to lay over something else. Transparent pixels are always left out. |

To score a trace against its picture: `pip install "celtrace[bench]"`, then run `python -m celtrace.score drawing.png drawing.svg`.

## How it works

1. **Working size.** The picture is scaled to 1200 px on its long side.
2. **Background.** Transparent pixels count as background. Without transparency, if most of the border is one color, that color is flooded in from the edges, and large patches of it inside the figure count too. That background is drawn as one flat shape, costing a few dozen characters, or left out with `--transparent`. The figure is trimmed by one pixel so no pale halo traces around it. If the border is busy, the whole frame is traced.
3. **Lines.**
   - **Which pixels.** A pixel belongs to a line if it is darker than the brightest pixel within about 5 px. The bar rises where lines crowd, as in hair or lace, so texture doesn't eat the budget, and falls where they are sparse, as on a face, so fine strokes there survive.
   - **Which strokes.** Strokes grow from pixels twice as contrasty as the bar (hysteresis). A stroke is kept only if its total contrast is large enough.
   - **Ink colors.** Each stroke's ink is the color of its darkest core. The inks are grouped into 4 colors, and each group is traced with potrace.
4. **Colors.** The picture is flattened with mean-shift smoothing. The lines that will be drawn are painted out with inpainting. The result is shrunk and traced into stacked regions with vtracer. The lines sit on top and hide the regions' rough edges.
5. **One detail setting.** A level from 0 to 1 sets everything at once:
   - how much contrast a line needs, and how much a stroke must be worth to be kept;
   - potrace's curve tolerance;
   - the resolution of the color layer, the smallest region kept, and the color step between regions.

   Size grows with detail, so seven rounds of bisection find the highest level that fits the budget. Size isn't strictly monotonic, so the largest try that fits wins. If even level 0 is too big, the search continues down to -1, where the color layer drops to 8% resolution and only the strongest lines remain.
6. **Compact paths.** Every path is relative, with integer steps. Each step is measured between rounded points, so rounding never drifts along a long outline. Repeated command letters are dropped.

## Results

Both tracers get the same budget and the same path packing. For vtracer, its resolution and speck filter are searched to fit, the way people use it under a size limit. The scores are measured at 1200 px on white:

- **dE:** mean color difference (CIE76) after a 2 px blur. Lower is better.
- **SSIM:** structural similarity of lightness. Higher is better.

The better score in each pair is bold.

| Picture | Budget | vtracer dE | vtracer SSIM | celtrace dE | celtrace SSIM |
|---|---:|---:|---:|---:|---:|
| great-wave | 128K | **6.00** | 0.4868 | 6.02 | **0.5142** |
| great-wave | 32K | 9.92 | 0.4233 | **8.67** | **0.4329** |
| mucha | 128K | **4.04** | **0.5725** | 4.14 | 0.5680 |
| mucha | 32K | 5.36 | **0.5092** | **5.15** | 0.5069 |
| pepper-bergen | 128K | 6.48 | 0.7302 | **5.42** | **0.7540** |
| pepper-bergen | 32K | 9.22 | 0.6868 | **8.19** | **0.6870** |
| utamaro | 128K | 3.07 | 0.6292 | **2.79** | **0.6708** |
| utamaro | 32K | 4.22 | 0.5713 | **3.96** | **0.5865** |

celtrace scores better on color in 6 of the 8 cases and on structure in 6 of the 8, one of them by a hair (Pepper at 32K). On color it trails by 0.02 on the Great Wave at 128K. Mucha's poster is where plain vtracer stays slightly ahead: its outlines are mid-tone rather than dark, so the line layer finds less to draw. Where outlines are dark, as in faces, lettering and ink work, the difference is easiest to see in the close-ups:

![Utamaro close-up: original, vtracer, celtrace](docs/utamaro-zoom.jpg)

![The Great Wave: original, vtracer, celtrace](docs/great-wave.jpg)

The rest of the side-by-side images are in [docs/](docs), and every SVG is in [examples/out](examples/out). To run the comparison again: `pip install -e ".[bench]"`, then `python bench/compare.py`.

Some caveats:

- The defaults were chosen by scoring eight pictures, these four among them, so they may suit some styles better than others. In a single SVG, lines and colors share the budget, and leaning either way trades color accuracy for crisp lines.
- celtrace is made for drawn pictures with outlines: anime, comics, prints and posters. Photos and soft paintings gain little from the line layer.
- A trace takes roughly 10 to 30 seconds at the default size, about two to four times as long as the vtracer search. potracer is pure Python, and the search traces up to nine times.
- The scores are a check, not the goal. Look at the pictures.

## Related work

The ink-and-paint split is not new:

- Patents on vectorizing drawn animation into lines and color zones: US 6,173,075 and US 6,560,361, held by Toon Boom.
- S.-H. Zhang et al., "Vectorizing Cartoon Animations", *IEEE Transactions on Visualization and Computer Graphics*, 2009.
- Cartoon Vectorizer, a closed-source tool.

Fitting a trace to a size limit has been done before as well. In Kaggle's 2025 "Drawing with LLMs" competition, entrants bisected vtracer's settings to fit the byte limit.

What celtrace adds is the combination in an open package:

- lines and colors driven by one detail setting;
- a line threshold that adapts to crowding;
- one budget search over both layers.

It is built on [potrace](https://potrace.sourceforge.net/) by Peter Selinger, through tatarize's Python port [potracer](https://github.com/tatarize/potrace), and on [vtracer](https://github.com/visioncortex/vtracer) by Vision Cortex.

## License

celtrace is GPL-3.0-or-later, because potracer is GPL. See [LICENSE](LICENSE).

The sample pictures in `examples/` were resized to 1200 px, and they keep their own licenses:

- `great-wave.jpg`: *The Great Wave off Kanagawa* (c. 1831), after Katsushika Hokusai. Public domain, [via Wikimedia Commons](https://commons.wikimedia.org/wiki/File:Great_Wave_off_Kanagawa2.jpg).
- `utamaro.jpg`: *Three Beauties of the Present Time* (1793), Kitagawa Utamaro, Museum of Fine Arts, Boston. Public domain, [via Wikimedia Commons](https://commons.wikimedia.org/wiki/File:Utamaro_(1793)_Three_Beauties_of_the_Present_Time,_MFAB_21.6382.jpg).
- `mucha.jpg`: *Byzantine Head: The Blonde* (1897), Alphonse Mucha. Public domain, [via Wikimedia Commons](https://commons.wikimedia.org/wiki/File:Alfons_Mucha_-_Byzantine_Head_Blonde,_1897.jpg).
- `pepper-bergen.jpg`: *Pepper and Carrot in traditional clothing of Bergen* (2024), David Revoy, [www.peppercarrot.com](https://www.peppercarrot.com). [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/), [via Wikimedia Commons](https://commons.wikimedia.org/wiki/File:2024-09-01_Pepper_and_Carrot_in_traditional_clothing_of_Bergen_by_David_Revoy.jpg). Its traces in `examples/out/` and `docs/` are changed versions under the same license, credited to David Revoy.
