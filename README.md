# Premium product video skill

A skill for AI agents to make a premium marketing video for any everyday object from real photos.

Author: Gustavo Jesus, X [@JPuurnomoa](https://x.com/JPuurnomoa)

![Cover of the sample coffee mug film](examples/coffee-mug/cover.png)

The sample is an 18.5 second film of a plain coffee mug. Watch it here: [examples/coffee-mug/video.mp4](examples/coffee-mug/video.mp4).

This is a quiet, minimal product film. It uses real morning photographs, one serif font, and soft piano. There is no brand and no price.

## The 10 steps

The full agent skill, with the concrete how behind each step, is in [SKILL.md](SKILL.md). In short:

1. Pick one everyday object with no logo.
2. Grab 4 to 6 real high-res photos from Pexels or Unsplash, check the license, and reject any with a brand.
3. Start with the moment, not the product, and show the object last as the answer.
4. Use colors from the photos plus one elegant serif font.
5. Write 4 or 5 short lines, max 5 words each.
6. Cut the object out so it can float, with a soft shadow and a slow light sweep.
7. Use slow push-ins and macro crops, with a new shot every 3 seconds.
8. Use soft piano around 80 BPM, cut on the bar, and a quiet whoosh into each cut.
9. Keep it under 20 seconds, 1080p, 60 fps.
10. Check every frame for logos, cropped text, and messy edges before export.

## How to run the sample scripts

Python 3.10+, ffmpeg, and [Cormorant Garamond](https://fonts.google.com/specimen/Cormorant+Garamond) (SIL Open Font License) are required.

```bash
python -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
```

`rembg` is used only to cut the hero object out of its photo:

```bash
rembg i path/to/hero.jpg path/to/hero_cut.png
```

The raw Pexels photos are not in this repository. Download the five files listed in the credits below, keep the filenames, and point `--assets` at that folder. Generate the piano first, then render. Pass `--font` if Cormorant Garamond is not in a default system path.

```bash
python scripts/music.py --output /tmp/coffee-mug-music.wav

python scripts/render.py \
  --assets path/to/photos \
  --hero-cut path/to/hero_cut.png \
  --music /tmp/coffee-mug-music.wav \
  --output /tmp/coffee-mug.mp4
```

To inspect stills at the cuts before a full render:

```bash
python scripts/render.py \
  --assets path/to/photos \
  --hero-cut path/to/hero_cut.png \
  --preview 0 3 6 7.5 9 12 18 \
  --preview-dir /tmp/coffee-mug-preview
```

`scripts/music.py` writes an 18.5 second stereo piano and pad at 80 BPM, with quiet whooshes on the bars. `scripts/render.py` builds the 1920x1080, 60 fps film and muxes that score.

## Credits

All sample photographs are real photographs from Pexels, used under the [Pexels License](https://www.pexels.com/license/). They are free to use and modify. Attribution is not required and is given here anyway. The original files are not committed to this repository. Please download them from the photographers' pages.

| File | Used in | Pexels page | Photographer |
| --- | --- | --- | --- |
| p29623050.jpg | 0 to 3s, curtains at dawn | [sunlit interior with curtain-filtered window](https://www.pexels.com/photo/sunlit-interior-with-curtain-filtered-window-29623050/) | zheng liang |
| p10356185.jpg | 3 to 6s window glow and steam, 9 to 12s backlit mug | [white ceramic mug on brown wooden table](https://www.pexels.com/photo/white-ceramic-mug-on-brown-wooden-table-10356185/) | Name not listed on the Pexels page |
| p20359824.jpg | 6 to 7.5s sunlit table macro | [white cup of coffee on a wooden table](https://www.pexels.com/photo/white-cup-of-coffee-on-a-wooden-table-20359824/) | Enes Faruk Yarar |
| p9715331.jpg | 7.5 to 9s steam macro | [a white ceramic mug with coffee](https://www.pexels.com/photo/a-white-ceramic-mug-with-coffee-9715331/) | Ilman Muhammad |
| p28704826.jpg | 12 to 18.5s hero mug, background removed with rembg | [cozy morning coffee by window sill](https://www.pexels.com/photo/cozy-morning-coffee-by-window-sill-28704826/) | aisekaplan |

The music and whooshes are original and synthesized by `scripts/music.py`. There is no third-party audio file.

The on-screen type is Cormorant Garamond, licensed under the SIL Open Font License.

## License

The skill, documentation, and code are under the [MIT License](LICENSE). The photographs belong to their owners under the Pexels License.
