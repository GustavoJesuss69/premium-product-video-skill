---
name: premium-product-video
description: Make a short premium marketing video for any everyday object from real photos. Use when the user wants a quiet, minimal product film under 20 seconds with no brand and no price.
---

# Premium product video

A skill for AI agents to make a short premium marketing video for any everyday object, built from real photographs.

The sample in this repo is an 18.5 second film of a plain coffee mug. Follow the same method for a notebook, a lamp, a glass, or any other unbranded object.

## Rules

- One object, no logo, no price, no slogan.
- Use real high-res photographs, not generated product shots, unless the user asks otherwise.
- Check every photo license before you use it. Reject watermarks, brands, and messy frames.
- Keep the film under 20 seconds, 1080p, 60 fps.
- Describe the result as a premium or minimal product film. Do not name another brand's video style.

## The 10 steps

### 1. Pick one everyday object with no logo

Choose a single object that can sit in a quiet everyday moment. A plain coffee mug, a notebook, a drinking glass. Reject anything with a visible logo, wordmark, or a shape that only one brand uses. The film is about the moment the object belongs to, not a product pitch.

### 2. Grab 4 to 6 real high-res photos

Download original large files from Pexels or Unsplash, not compressed social crops.

Check the license on each page (Pexels License or Unsplash License). Record the photographer, the page URL, and the filename in a sources list. Credit them even when the license does not require it.

Reject any frame with a watermark, a logo, brand packaging, readable UI, or a second product that will be hard to crop out.

You typically need:

- 2 or 3 environmental photos of the moment (light, a room, a window, a table) where the object is not yet the hero
- 1 or 2 macro photos of material, steam, or texture
- 1 clean, well-lit hero photo of the object that is easy to cut out

The coffee mug set used in the sample is listed in the README.

### 3. Start with the moment, not the product

Open on time of day, light, or a quiet room. Show the object last, as the answer.

At 80 BPM, one bar is 3 seconds. Hold most shots for one bar. A pair of macros can share a bar (1.5 seconds each). The hero can run longer as a landing.

Sample coffee mug timeline:

- 0 to 3s, dawn light through curtains. Line: 6.12 AM.
- 3 to 6s, window glow and steam. Line: Before the noise.
- 6 to 7.5s, sunlit table macro, no line
- 7.5 to 9s, steam macro. Line: Slow light.
- 9 to 12s, backlit mug still in its real scene. Line: One cup.
- 12 to 18.5s, cut-out hero on a warm field. Lines: Made for the / first quiet minute.

### 4. Use colors from the photos plus one elegant serif

Pull a light color and a dark accent from the photographs. The sample uses cream and espresso.

Grade every frame the same way so the shots feel like one film:

- A warm tint (sample multipliers: red 1.04, green 1.0, blue 0.93)
- A slight amber lift in the shadows (sample lift color: 1.0, 0.72, 0.55)
- A soft vignette
- A slow diagonal light sweep, a wide Gaussian band in a warm color moving left to right
- Very light film grain

Use one elegant serif only. The sample uses Cormorant Garamond (SIL Open Font License), weight around 500, with letter tracking. Cream type on photographs, dark espresso type on the light hero field. Add a soft drop shadow under type that sits on a photo. Do not mix fonts.

### 5. Write 4 or 5 short lines, max 5 words each

Write for the moment, not the product. No slogan, no price, no feature list, no brand name. A closing thought can split across two short lines.

Sample:

- 6.12 AM.
- Before the noise.
- Slow light.
- One cup.
- Made for the / first quiet minute.

Fade each line in over about 0.6 seconds and out over about 0.35 seconds, with a slight upward ease. Place type in open negative space, never over a busy edge, and never on the floating object.

### 6. Cut the object out so it can float

Use rembg, or a careful manual mask, on the cleanest hero photo:

```bash
rembg i hero.jpg hero_cut.png
```

Crop in on the object. Warm and slightly brighten the cutout so it matches the grade (the sample raises midtones, then tints toward cream).

Composite it on a soft gradient sampled from the photo colors (sample: cream to tan). If the source has window light, a very soft stripe on the field helps it feel like the same room.

Add a contact shadow under the base, a soft ellipse, plus a larger blurred shadow offset down and to the side. Add a slow light sweep that hits only the object by masking it with the cutout alpha.

Ease the hero with a slow scale-up (about 7 percent over the scene) and a little parallax on the background.

### 7. Slow push-ins and macro crops, a new shot every 3 seconds

Every shot is a slow Ken Burns move, not a static crop. Cover-fit the photo to 1080p, then zoom from about 1.02x to 1.16x while drifting the center by a few percent. Use cubic sampling and reflect the edges so you never flash a black border.

Put macro crops of table grain, steam, or a rim in the middle of the film. Change shot every 3 seconds, or every 1.5 seconds for a pair of macros. Render at 1920x1080, 60 fps. `scripts/render.py` is the sample implementation.

### 8. Soft piano around 80 BPM, cut on the bar

Write or generate a quiet piano with a soft pad at 80 BPM. Because one bar is 3 seconds, picture cuts at 3, 6, 9 and 12 land on the bar.

The sample score is synthesized by `scripts/music.py`: stereo piano over a pad, short reverb, voicings in Dmaj9, Bm11, Gmaj7 and Asus. No third-party music file is required.

Layer a quiet whoosh into each cut, a little louder into the hero. A soft tick can mark a half-bar macro. A low thump can land with the hero. Keep the music under the picture. Do not let a whoosh clip.

### 9. Keep it under 20 seconds, 1080p, 60 fps

The sample is 18.5 seconds, 1920x1080, 60 fps. Export H.264 high profile, yuv420p, CRF around 21, slow preset, with AAC audio at 192 kbps and `+faststart` so it streams. Fade the last 0.8 seconds to the cream from the grade, not to black.

### 10. Check every frame before export

Export preview stills at each cut (0, 3, 6, 7.5, 9, 12) and in the last second, or scrub the full 60 fps render. Reject the export if you see:

- A logo, wordmark, watermark, or readable brand
- Cropped or clipped text
- Messy cutout edges, halos, or a hard shadow
- A black or stretched edge from a bad crop
- Type colliding with the object
- An over-loud whoosh, or a picture cut that misses the bar

Only then write the final file. An optional owner watermark can fade in during the last scene.

## Running the sample scripts

See the README for requirements, photo credits, and command lines. Point `--assets` and `--hero-cut` at local files you downloaded yourself. This repository does not ship the raw photos.
