# celtrace

Give celtrace a drawing and a size limit, and it hands back an SVG that still looks hand-inked.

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

![Close-up of the face and glowing ember in Snow Ember with the original, vtracer, and celtrace side by side](docs/snow-ember-zoom.jpg)

Snow Ember (2026), made with Krea 2. celtrace keeps the smile, the outlines of the eyes and the star earrings. The glowing amber eyes come out duller in both traces. [Full comparison](docs/snow-ember.jpg) · [Original](examples/snow-ember.jpg) · [celtrace SVG](examples/out/snow-ember.131072.celtrace.svg)

![Close-up of the faces in Utamaro's Three Beauties of the Present Time with the original, vtracer, and celtrace side by side](docs/utamaro-zoom.jpg)

*Three Beauties of the Present Time* (1793), Kitagawa Utamaro. [Full comparison](docs/utamaro.jpg) · [Original](examples/utamaro.jpg) · [celtrace SVG](examples/out/utamaro.131072.celtrace.svg)

![Close-up of the woman's face in Mucha's Job with the original, vtracer, and celtrace side by side](docs/mucha-job-zoom.jpg)

*Job* (1896), Alphonse Mucha. The flat colors and dark lines around the face make it easy to see what the ink layer contributes. [Full comparison](docs/mucha-job.jpg) · [Original](examples/mucha-job.jpg) · [celtrace SVG](examples/out/mucha-job.131072.celtrace.svg)

![Close-up of the face in Eclipse Cliff with the original, vtracer, and celtrace side by side](docs/eclipse-cliff-zoom.jpg)

Eclipse Cliff (2026), made with Krea 2. The face is a small part of a wide picture. celtrace keeps the eye and the beads in her hair, which vtracer leaves out. [Full comparison](docs/eclipse-cliff.jpg) · [Original](examples/eclipse-cliff.jpg) · [celtrace SVG](examples/out/eclipse-cliff.131072.celtrace.svg)

![Close-up of the face and hat in Toulouse-Lautrec's Ambassadeurs: Aristide Bruant with the original, vtracer, and celtrace side by side](docs/aristide-bruant-zoom.jpg)

*Ambassadeurs: Aristide Bruant* (1892), Henri de Toulouse-Lautrec. Here vtracer's structure score is a little higher at this budget (see [Results](#results)), while celtrace draws the outlines of the face and hat. [Full comparison](docs/aristide-bruant.jpg) · [Original](examples/aristide-bruant.jpg) · [celtrace SVG](examples/out/aristide-bruant.131072.celtrace.svg)

![Close-up of Pepper's face in David Revoy's Pepper and Carrot with the original, vtracer, and celtrace side by side](docs/pepper-bergen-zoom.jpg)

*Pepper and Carrot in traditional clothing of Bergen* (2024), David Revoy, CC BY 4.0. [Full comparison](docs/pepper-bergen.jpg) · [Original](examples/pepper-bergen.jpg) · [celtrace SVG](examples/out/pepper-bergen.131072.celtrace.svg)

![Close-up of the face in Snow Village with the original, vtracer, and celtrace side by side](docs/snow-village-zoom.jpg)

Snow Village (2026), made for this project with Krea 2. Its outlines are painted out before the colors are traced, and strict color matching (step 9) keeps the skin pink instead of letting it run into the pale hair. [Full comparison](docs/snow-village.jpg) · [Original](examples/snow-village.jpg) · [celtrace SVG](examples/out/snow-village.131072.celtrace.svg)

Comparisons for the other ten test pictures, among them *The Scream*, *The Birth of Venus* and Van Gogh's *Self-Portrait with a Straw Hat*, are in [docs/](docs).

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

An eyelid in *Job* on its way through: which pixels become a stroke, how the stroke is inked, and how the ink sits over the colors.

![Snow Village's face traced with loose and strict color matching, the pixel path along which the cheek fades into the hair, the cost of each matching level, and the detail level each test trace settled on](docs/color-matching.jpg)

Snow Village's face with loose and strict color matching (step 9), and where the budget search put each test trace.

1. **Prepare.** Scale the picture to 1,200 px and draw a plain background as one flat shape.
2. **Find the strokes.** Keep the dark marks that stand out from their surroundings, with a higher bar where marks crowd together.
3. **Ink.** Trace the strokes with potrace, in up to four inks.
4. **Clean the colors.** Smooth away texture and paint out the strokes.
5. **Fill.** Trace the colors with vtracer as stacked flat regions under the ink.
6. **Fit.** One detail level drives both layers, and a search finds the highest level whose SVG fits the budget.
7. **Color details.** Spots the trace got the wrong color are drawn again on top, in the room left.
8. **Smoothing.** Weaker smoothing is tried, and kept only if the trace comes clearly closer in color.
9. **Color matching.** Colors are matched more strictly as the detail level rises, so a soft fade from skin to hair stays two colors.

Every step in full, with the numbers behind both diagrams: [docs/how-it-works.md](docs/how-it-works.md).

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
| snow-ember | 128K | 9.82 | 0.6132 | **7.11** | **0.6688** |
| snow-ember | 32K | 15.64 | 0.5592 | **12.61** | **0.5658** |
| utamaro | 128K | 3.07 | 0.6292 | **2.64** | **0.6698** |
| utamaro | 32K | 4.22 | 0.5713 | **3.79** | **0.5909** |
| mucha-job | 128K | 4.82 | 0.6316 | **3.95** | **0.6575** |
| mucha-job | 32K | 6.29 | 0.5719 | **5.23** | **0.5872** |
| eclipse-cliff | 128K | 7.07 | 0.7015 | **5.49** | **0.7208** |
| eclipse-cliff | 32K | 11.50 | 0.6188 | **9.95** | **0.6331** |
| aristide-bruant | 128K | 3.51 | **0.8349** | **3.21** | 0.8319 |
| aristide-bruant | 32K | 7.73 | 0.7472 | **5.85** | **0.7645** |
| pepper-bergen | 128K | 6.48 | 0.7302 | **5.02** | **0.7533** |
| pepper-bergen | 32K | 9.22 | 0.6868 | **8.05** | **0.6881** |
| snow-village | 128K | 4.35 | 0.7405 | **3.63** | **0.7732** |
| snow-village | 32K | 7.52 | 0.6512 | **6.52** | **0.6718** |

Over all 20 test pictures at both budgets, 40 comparisons in [bench/results.md](bench/results.md), celtrace has lower color error in all 40 and higher structural similarity in 34. vtracer's structure is closer on the Vermeer and *The Scream* at both budgets, on *Aristide Bruant* at 128K and on Mucha's *Byzantine Head* at 32K.

The rest of the side-by-side images are in [docs/](docs), and every SVG is in [examples/out](examples/out). To run the comparison again: `pip install -e ".[bench]"`, then `python bench/compare.py`.

Some caveats:

- celtrace is made for drawn pictures with outlines: anime, comics, prints and posters. Photos and soft paintings gain little from the line layer.
- The settings were tuned on 18 of these pictures, so they may suit some styles better than others. Snow Ember and Eclipse Cliff came afterwards.
- Fine patterns cost many characters: at 128K, *Job* keeps only scraps of its pale background monograms.
- A trace takes about 7 to 26 seconds on a laptop, around 2.5 times as long as the vtracer search.
- celtrace picks its smoothing and color matching by the same color measure as the dE column, so that column leans its way. SSIM is the independent check.
- The scores are a check, not the goal. Look at the pictures.

More on how the settings were chosen and what they cost is in [docs/how-it-works.md](docs/how-it-works.md).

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
- `snow-ember.jpg`: Snow Ember (2026), a girl holding a glowing ember in the snow, made with the Krea 2 image model.
- `eclipse-cliff.jpg`: Eclipse Cliff (2026), a girl on a sea cliff under a solar eclipse, made with the Krea 2 image model.
