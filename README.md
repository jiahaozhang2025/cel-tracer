# celtrace

Trace illustrations into compact SVG: ink lines on top, flat colors underneath, with as much detail as fits a size budget.

![Hokusai's Great Wave off Kanagawa with the original, vtracer, and celtrace side by side](docs/great-wave.jpg)

*The Great Wave off Kanagawa* (c. 1831), Katsushika Hokusai. Both tracers get 131,072 characters. [Original](examples/great-wave.jpg) · [celtrace SVG](examples/out/great-wave.131072.celtrace.svg) · [Close-up](docs/great-wave-zoom.jpg) · [More examples](#examples)

Most tracers turn a picture into color regions only. When the file has to stay small, the line art dissolves into blobs, and the line art is what the eye reads first in a drawing. celtrace traces lines and colors separately, the way an artist inks and then paints, and splits one size budget between them.

Nothing is tuned per picture: there is no face detector and there are no hand-picked regions. A single detail setting drives everything, and a search finds the highest detail whose SVG still fits.

## Examples

Close-ups, with the traces drawn at twice the working size the way a vector would be shown. Every trace here gets 131,072 characters, the same as vtracer's.

![Close-up of the face and pearl in Vermeer's Girl with a Pearl Earring with the original, vtracer, and celtrace side by side](docs/vermeer-pearl-earring-zoom.jpg)

*Girl with a Pearl Earring* (c. 1665), Johannes Vermeer. A soft painting with no outlines, so the ink layer has little to follow; vtracer keeps slightly more structure here (see [Results](#results)). [Full comparison](docs/vermeer-pearl-earring.jpg) · [Original](examples/vermeer-pearl-earring.jpg) · [celtrace SVG](examples/out/vermeer-pearl-earring.131072.celtrace.svg)

![Close-up of the snowy summit in Hokusai's Red Fuji with the original, vtracer, and celtrace side by side](docs/hokusai-red-fuji-zoom.jpg)

*Fine Wind, Clear Morning* ("Red Fuji", c. 1831), Katsushika Hokusai. [Full comparison](docs/hokusai-red-fuji.jpg) · [Original](examples/hokusai-red-fuji.jpg) · [celtrace SVG](examples/out/hokusai-red-fuji.131072.celtrace.svg)

![Close-up of the faces in Utamaro's Three Beauties of the Present Time with the original, vtracer, and celtrace side by side](docs/utamaro-zoom.jpg)

*Three Beauties of the Present Time* (1793), Kitagawa Utamaro. [Full comparison](docs/utamaro.jpg) · [Original](examples/utamaro.jpg) · [celtrace SVG](examples/out/utamaro.131072.celtrace.svg)

![Close-up of the face in Schiele's Self-Portrait with Physalis with the original, vtracer, and celtrace side by side](docs/schiele-self-portrait-zoom.jpg)

*Self-Portrait with Physalis* (1912), Egon Schiele. Loose brushwork in many colors gives the same settings a harder test. [Full comparison](docs/schiele-self-portrait.jpg) · [Original](examples/schiele-self-portrait.jpg) · [celtrace SVG](examples/out/schiele-self-portrait.131072.celtrace.svg)

![Close-up of the woman's face in Mucha's Job with the original, vtracer, and celtrace side by side](docs/mucha-job-zoom.jpg)

*Job* (1896), Alphonse Mucha. The flat colors and dark lines around the face make it easy to see what the ink layer contributes. [Full comparison](docs/mucha-job.jpg) · [Original](examples/mucha-job.jpg) · [celtrace SVG](examples/out/mucha-job.131072.celtrace.svg)

![Close-up of the face and hat in Toulouse-Lautrec's Ambassadeurs: Aristide Bruant with the original, vtracer, and celtrace side by side](docs/aristide-bruant-zoom.jpg)

*Ambassadeurs: Aristide Bruant* (1892), Henri de Toulouse-Lautrec. Here vtracer's structure score is a little higher at this budget (see [Results](#results)), while celtrace draws the outlines of the face and hat. [Full comparison](docs/aristide-bruant.jpg) · [Original](examples/aristide-bruant.jpg) · [celtrace SVG](examples/out/aristide-bruant.131072.celtrace.svg)

![Close-up of the face in Sharaku's Ōtani Oniji III as Yakko Edobei with the original, vtracer, and celtrace side by side](docs/sharaku-zoom.jpg)

*Ōtani Oniji III as Yakko Edobei* (1794), Tōshūsai Sharaku. [Full comparison](docs/sharaku.jpg) · [Original](examples/sharaku.jpg) · [celtrace SVG](examples/out/sharaku.131072.celtrace.svg)

![Close-up of Pepper's face in David Revoy's Pepper and Carrot with the original, vtracer, and celtrace side by side](docs/pepper-bergen-zoom.jpg)

*Pepper and Carrot in traditional clothing of Bergen* (2024), David Revoy, CC BY 4.0. [Full comparison](docs/pepper-bergen.jpg) · [Original](examples/pepper-bergen.jpg) · [celtrace SVG](examples/out/pepper-bergen.131072.celtrace.svg)

![Close-up of the face in Snow Village with the original, vtracer, and celtrace side by side](docs/snow-village-zoom.jpg)

Snow Village (2026), made for this project with Krea 2. Its outlines are painted out before the colors are traced, and strict color matching (step 9) keeps the skin pink instead of letting it run into the pale hair. [Full comparison](docs/snow-village.jpg) · [Original](examples/snow-village.jpg) · [celtrace SVG](examples/out/snow-village.131072.celtrace.svg)

Comparisons for the other eight test pictures, among them *The Scream*, *The Birth of Venus* and Van Gogh's *Self-Portrait with a Straw Hat*, are in [docs/](docs).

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
| `--no-lines` | | Colors only: vtracer's regions, with the same packing and color matching (see step 9). |
| `--smooth` | 14, 7 or 0 | Color radius used to flatten texture before colors are traced (see step 8). A number fixes it; 0 turns it off. |
| `--line-bias` | 0.15 | In a single SVG, how much more detail the lines get than the colors. |
| `--no-color-details` | | Leaves out the color details: spots drawn again on top where the trace got their color wrong (see step 7), and fits the trace alone. |
| `--transparent` | | Leaves a plain background out instead of drawing it as one flat shape, for a figure to lay over something else. Transparent pixels are always left out. |

To score a trace against its picture: `pip install "celtrace[bench]"`, then run `python -m celtrace.score drawing.png drawing.svg`.

## How it works

![An eyelid in Mucha's Job with a magnified 11-by-11 pixel neighborhood, layers showing which pixels form a stroke, and separate ink and color paths stacked in the final SVG](docs/mucha-job-pipeline.jpg)

The diagram follows an eyelid in a 262,144-character trace of *Job*. One eyelid pixel has a brightness of 21 and a nearby pixel reaches 138, giving a contrast of 117. That exceeds twice its local cutoff of about 43, so it can start a stroke. A weaker connected pixel with contrast 80 joins the same stroke. Potrace traces that stroke as ink, and the final SVG places it over vtracer's flat colors. vtracer merges the small red lips into a gray-green stripe, so the color details (step 7) draw them again on top.

1. **Prepare the image.** Resize the long side to 1,200 px by default. Transparent pixels count as background. For an opaque image with a mostly single-color border, identify matching areas that touch the edge and larger patches inside the figure. Fill that background with one flat shape or omit it with `--transparent`. Trim the figure's color mask by one pixel to avoid a pale rim. A busy border leaves the whole frame to trace.
2. **Select the strokes.** Compare each pixel with the brightest nearby pixel. Raise the threshold where dark marks crowd together and lower it in quieter areas. Grow connected strokes from pixels above twice the threshold and keep strokes with enough total contrast.
3. **Trace the ink.** Sample each stroke's color with more weight on its darkest pixels. Group the strokes into up to four inks, then run potrace on each group.
4. **Prepare the colors.** Smooth the image with mean-shift filtering (step 8), fill in the selected strokes using nearby colors, and downsample the result.
5. **Trace the fills.** Pass the prepared pixels to vtracer to make stacked, flat-color regions, matching colors as strictly as the detail level allows (step 9).
6. **Stack and fit.** Put the ink over the fills and pack the paths as relative integer steps, measured between rounded points. Omit repeated command letters. One detail level controls stroke selection, curve tolerance, color-layer resolution, region filtering and color matching. If full detail is too large, the search bisects the detail range and keeps the largest SVG it tried that fits. If level 0 is still too large, it searches down to -1.
7. **Color details.** Some spots of their own color get lost. vtracer folds clusters below its speck size into a neighbor, so red lips beside a gray-green stripe come out gray-green. Its shrunken input blurs pale lines one or two pixels wide into the ground. The ink layer paints small colored features such as beads in one of its four inks. So celtrace draws the trace as pixels and compares it with the picture. A pixel counts as wrong if no traced pixel within 1 px is within 15 (CIE76) of its color, so outlines that sit a pixel off are not counted. Wrong spots are found as blobs first, then as the thin lines left over, so a line running out of a blob keeps its own color. Each spot is traced with potrace in its mean color and ranked by how much color error it removes per character. As many as fit go on top, in the room the trace leaves, and spots of nearly one color share a path. A lower detail level leaves more room for them, so of the levels the search tried that fit and fill at least three quarters of the budget, celtrace keeps the one that leaves the least color error after its details. Details smaller than a few pixels at the working size, like the pearls in *Job*, stay lost.
8. **Choose the smoothing.** Strong smoothing flattens paper grain and brush texture, which gives cleaner regions, but it can pull a dull color toward its neighbor: in Munch's *The Scream*, with loose color matching, it turned the blue fjord gray. So the whole search runs with a color radius of 14, then again with 7 and with 0, each kept only while it brings the finished trace, details included, at least 3% closer in color to the picture (mean CIE76 after a 2 px blur, as in the scores below). Of the 18 test pictures, 11 keep 14 at both budgets, among them the Great Wave, Pepper and *The Scream*. *Aristide Bruant* and *Chat Noir* go down to 7 at 128K, and six pictures, among them *Red Fuji* and the Vermeer, at 32K. None goes down to 0 any more: with the color matching of step 9, *The Scream* keeps 14 and scores 4.16, where loose matching needed 0 to reach 4.40. A fixed `--detail` or `--smooth` skips this.
9. **Match colors as strictly as there is room for.** vtracer starts its regions by joining neighboring pixels whose colors nearly match, so a soft fade between two colors can chain them into one region of their mean. In Snow Village, once the outlines are painted out, the cheek runs into the pale hair through 367 neighboring pixels with no step bigger than 2 levels, and skin and hair come out one gray-mauve. vtracer's color precision (`color_precision`) sets how alike neighbors must be: at 6, colors a few levels apart join; at 8, only equal colors join at first. Strict matching keeps the skin pink but keeps more regions: Snow Village's color layer at detail 0.5 takes 66,205 characters at 6 and 102,029 at 8. So the matching follows the detail level: 6 below 0.1, 7 up to 0.3 and 8 from there. Small budgets land low, where matching stays loose and cheap, and large ones land high, where it is strict. Where strict matching takes room, the search settles on a lower detail, which also thins the lines: at 128K, *Job*'s closed eye loses its dark line.

![Snow Village's face traced with loose and strict color matching, the pixel path along which the cheek fades into the hair, the cost of each matching level, and the detail level each of the 36 test traces settled on](docs/color-matching.jpg)

The figure follows Snow Village's face through step 9, and shows where the budget search put each of the 36 test traces.

## Results

Both tracers get the same budget and the same path packing. For vtracer, its resolution and speck filter are searched to fit, the way people use it under a size limit. The scores are measured at 1200 px on white:

- **dE:** mean color difference (CIE76) after a 2 px blur. Lower is better.
- **SSIM:** structural similarity of lightness. Higher is better.

The better score in each pair is bold. The pictures shown above:

| Picture | Budget | vtracer dE | vtracer SSIM | celtrace dE | celtrace SSIM |
|---|---:|---:|---:|---:|---:|
| great-wave | 128K | 6.00 | 0.4868 | **5.85** | **0.5181** |
| great-wave | 32K | 9.92 | 0.4233 | **8.57** | **0.4340** |
| vermeer-pearl-earring | 128K | 3.94 | **0.4562** | **3.22** | 0.4542 |
| vermeer-pearl-earring | 32K | 5.08 | **0.4380** | **4.78** | 0.4274 |
| hokusai-red-fuji | 128K | 6.59 | 0.3638 | **5.27** | **0.3955** |
| hokusai-red-fuji | 32K | 9.20 | 0.3226 | **7.88** | **0.3400** |
| utamaro | 128K | 3.07 | 0.6292 | **2.64** | **0.6698** |
| utamaro | 32K | 4.22 | 0.5713 | **3.79** | **0.5909** |
| schiele-self-portrait | 128K | 4.44 | 0.2370 | **3.62** | **0.2421** |
| schiele-self-portrait | 32K | 6.00 | 0.2190 | **4.85** | **0.2208** |
| mucha-job | 128K | 4.82 | 0.6316 | **3.95** | **0.6575** |
| mucha-job | 32K | 6.29 | 0.5719 | **5.23** | **0.5872** |
| aristide-bruant | 128K | 3.51 | **0.8349** | **3.21** | 0.8319 |
| aristide-bruant | 32K | 7.73 | 0.7472 | **5.85** | **0.7645** |
| sharaku | 128K | 3.68 | 0.6547 | **2.60** | **0.6730** |
| sharaku | 32K | 4.98 | 0.5905 | **3.79** | **0.6063** |
| pepper-bergen | 128K | 6.48 | 0.7302 | **5.02** | **0.7533** |
| pepper-bergen | 32K | 9.22 | 0.6868 | **8.05** | **0.6881** |
| snow-village | 128K | 4.35 | 0.7405 | **3.63** | **0.7732** |
| snow-village | 32K | 7.52 | 0.6512 | **6.52** | **0.6718** |

Over all 18 test pictures at both budgets, 36 comparisons in [bench/results.md](bench/results.md), celtrace has lower color error in all 36 and higher structural similarity in 30. vtracer's structure is closer on the Vermeer and *The Scream* at both budgets, on *Aristide Bruant* at 128K and on Mucha's *Byzantine Head* at 32K.

The rest of the side-by-side images are in [docs/](docs), and every SVG is in [examples/out](examples/out). To run the comparison again: `pip install -e ".[bench]"`, then `python bench/compare.py`.

Some caveats:

- The defaults were chosen by scoring eight pictures, among them the Great Wave, Utamaro, Mucha's *Byzantine Head* and Pepper, so they may suit some styles better than others. *Job* and the Van Gogh were added afterwards. They played no part in the lines and colors, but the color details were worked out on all six, with *Job*'s lips and background pattern in view. The smoothing choice (step 8) was worked out on 17 pictures: these six, four posters and a Sharaku print, and six famous paintings. The color matching (step 9) was worked out on those 17 and Snow Village. Their scores are all in [bench/results.md](bench/results.md). In a single SVG, lines and colors share the budget, and leaning either way trades color accuracy for crisp lines.
- Fine patterns cost many characters. At 128K, *Job* keeps only scraps of its pale monograms and none of its zigzag border or mosaic. At 256K some of the monograms come back, broken in places, and the zigzag border is still a rough dark band.
- celtrace is made for drawn pictures with outlines: anime, comics, prints and posters. Photos and soft paintings gain little from the line layer.
- Strict color matching costs room, and the search pays for it with a lower detail level, so lines get thinner too. At 128K, *Job*'s closed eye loses its dark line and *Red Fuji*'s streaks come out blockier. At 32K most traces land where matching stays loose, and the scores barely move.
- On the 36 test traces, a trace took 7 to 26 seconds at the default size (median 17) on one laptop, a median of 2.5 times as long as the vtracer search (from 0.8 to 8.0 times). potracer is pure Python, and the search traces up to nine times for each smoothing it tries.
- celtrace chooses its smoothing with the same color measure as the dE column, and its color-matching rule was picked by that measure too, so that column leans its way. SSIM is the independent check.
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
- one budget search over both layers;
- color details: the spots the trace still gets the color wrong, drawn again on top, with the budget split between trace and details by the color error left.
- a smoothing strength chosen per picture, by how close the finished trace comes in color;
- color matching that gets stricter as the detail level rises, so where there is room a soft fade between two colors stays two colors.

It is built on [potrace](https://potrace.sourceforge.net/) by Peter Selinger, through tatarize's Python port [potracer](https://github.com/tatarize/potrace), and on [vtracer](https://github.com/visioncortex/vtracer) by Vision Cortex.

## License

celtrace is GPL-3.0-or-later, because potracer is GPL. See [LICENSE](LICENSE).

The sample pictures in `examples/` were resized to 1200 px, the posters and some paintings after cropping to the edge of the print or painting, and they keep their own licenses:

- `great-wave.jpg`: *The Great Wave off Kanagawa* (c. 1831), after Katsushika Hokusai. Public domain, [via Wikimedia Commons](https://commons.wikimedia.org/wiki/File:Great_Wave_off_Kanagawa2.jpg).
- `utamaro.jpg`: *Three Beauties of the Present Time* (1793), Kitagawa Utamaro, Museum of Fine Arts, Boston. Public domain, [via Wikimedia Commons](https://commons.wikimedia.org/wiki/File:Utamaro_(1793)_Three_Beauties_of_the_Present_Time,_MFAB_21.6382.jpg).
- `mucha-job.jpg`: *Job* (1896), Alphonse Mucha, Bibliothèque nationale de France. Public domain, [via Wikimedia Commons](https://commons.wikimedia.org/wiki/File:Alphonse_Mucha_-_Advertisment_for_Job_cigarettes,_1896.jpg).
- `van-gogh-self-portrait.jpg`: *Self-Portrait with a Straw Hat* (1887), Vincent van Gogh, The Metropolitan Museum of Art. Public domain, [via the Met's Open Access collection](https://www.metmuseum.org/art/collection/search/436532).
- `mucha.jpg`: *Byzantine Head: The Blonde* (1897), Alphonse Mucha. Public domain, [via Wikimedia Commons](https://commons.wikimedia.org/wiki/File:Alfons_Mucha_-_Byzantine_Head_Blonde,_1897.jpg).
- `pepper-bergen.jpg`: *Pepper and Carrot in traditional clothing of Bergen* (2024), David Revoy, [www.peppercarrot.com](https://www.peppercarrot.com). [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/), [via Wikimedia Commons](https://commons.wikimedia.org/wiki/File:2024-09-01_Pepper_and_Carrot_in_traditional_clothing_of_Bergen_by_David_Revoy.jpg). Its traces in `examples/out/` and `docs/` are changed versions under the same license, credited to David Revoy.
- `divan-japonais.jpg`: *Divan Japonais* (1893), Henri de Toulouse-Lautrec, The Metropolitan Museum of Art. Public domain (CC0), [via Wikimedia Commons](https://commons.wikimedia.org/wiki/File:Divan_Japonais_MET_DT224360.jpg).
- `la-goulue.jpg`: *Moulin Rouge: La Goulue* (1891), Henri de Toulouse-Lautrec, The Metropolitan Museum of Art. Public domain (CC0), [via Wikimedia Commons](https://commons.wikimedia.org/wiki/File:Moulin_Rouge-_La_Goulue_MET_DT11780.jpg).
- `aristide-bruant.jpg`: *Ambassadeurs: Aristide Bruant* (1892), Henri de Toulouse-Lautrec, Art Institute of Chicago. Public domain, [via Wikimedia Commons](https://commons.wikimedia.org/wiki/File:Toulouse-Lautrec_-_Ambassadeurs_Aristide_Bruant,_1948.450.jpg).
- `chat-noir.jpg`: *Tournée du Chat Noir de Rodolphe Salis* (1896), Théophile-Alexandre Steinlen, Google Art Project scan. Public domain, [via Wikimedia Commons](https://commons.wikimedia.org/wiki/File:Th%C3%A9ophile-Alexandre_Steinlen_-_Tourn%C3%A9e_du_Chat_Noir_de_Rodolphe_Salis_%28Tour_of_Rodolphe_Salis'_Chat_Noir%29_-_Google_Art_Project.jpg).
- `sharaku.jpg`: *Ōtani Oniji III as Yakko Edobei* (1794), Tōshūsai Sharaku, The Metropolitan Museum of Art. Public domain (CC0), [via Wikimedia Commons](https://commons.wikimedia.org/wiki/File:%E4%B8%89%E4%BB%A3%E7%9B%AE%E5%A4%A7%E8%B0%B7%E9%AC%BC%E6%AC%A1%E3%81%AE%E5%A5%B4%E6%B1%9F%E6%88%B8%E5%85%B5%E8%A1%9B-Kabuki_Actor_%C5%8Ctani_Oniji_III_as_Yakko_Edobei_in_the_Play_The_Colored_Reins_of_a_Loving_Wife_%28Koi_ny%C5%8Db%C5%8D_somewake_tazuna%29_MET_DP130228.jpg).
- `gauguin-sermon.jpg`: *Vision after the Sermon* (1888), Paul Gauguin, National Galleries of Scotland. Public domain, [via Wikimedia Commons](https://commons.wikimedia.org/wiki/File:La_vision_apr%C3%A8s_le_sermon_%28Paul_Gauguin%29.jpg).
- `munch-scream.jpg`: *The Scream* (1893), Edvard Munch, National Museum, Oslo. Public domain, [via Wikimedia Commons](https://commons.wikimedia.org/wiki/File:Edvard_Munch_-_The_Scream_-_NG.M.00939_-_National_Museum_of_Art,_Architecture_and_Design.jpg).
- `botticelli-venus.jpg`: *The Birth of Venus* (c. 1485), Sandro Botticelli, Uffizi, Google Art Project scan with adjusted levels. Public domain, [via Wikimedia Commons](https://commons.wikimedia.org/wiki/File:Sandro_Botticelli_-_La_nascita_di_Venere_-_Google_Art_Project_-_edited.jpg).
- `hokusai-red-fuji.jpg`: *Fine Wind, Clear Morning* ("Red Fuji", c. 1831), Katsushika Hokusai, Google Art Project scan. Public domain, [via Wikimedia Commons](https://commons.wikimedia.org/wiki/File:Katsushika_Hokusai_-_Fine_Wind,_Clear_Morning_%28Gaif%C5%AB_kaisei%29_-_Google_Art_Project.jpg).
- `schiele-self-portrait.jpg`: *Self-Portrait with Physalis* (1912), Egon Schiele, Leopold Museum, Vienna, Google Art Project scan. Public domain, [via Wikimedia Commons](https://commons.wikimedia.org/wiki/File:Egon_Schiele_-_Self-Portrait_with_Physalis_-_Google_Art_Project.jpg).
- `vermeer-pearl-earring.jpg`: *Girl with a Pearl Earring* (c. 1665), Johannes Vermeer, Mauritshuis. Public domain, [via Wikimedia Commons](https://commons.wikimedia.org/wiki/File:Johannes_Vermeer_-_Girl_with_a_Pearl_Earring_-_670_-_Mauritshuis.jpg).
- `snow-village.jpg`: Snow Village (2026), a girl in a snowy village made for this project with the Krea 2 image model.
