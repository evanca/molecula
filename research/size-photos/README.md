# Size test photos

Seven fictional photos of a spot on skin next to a ruler, made on 18 November 2026 with Gemini's image model `gemini-3-pro-image` (Nano Banana Pro). They're inputs for testing whether Gemini Nano can read a spot's size from the ruler in a photo, the D question raised in the [UX audit](../ux-audit/README.md). They show no real person.

| Photo | Size asked for | Scene |
| --- | --- | --- |
| g1-hand-light | 4 mm | Back of a hand, light skin, clear ruler, window light |
| g2-forearm-brown | 6 mm | Inner forearm, medium-brown skin, white ruler |
| g3-shoulder-dark | 5 mm | Upper back, deep brown skin, yellow tape measure, lamp light |
| g4-calf-freckled | 3 mm | Calf, pale freckled skin, steel ruler, flash glare |
| g5-forearm-olive-angled | 8 mm | Outer forearm, olive skin, two-tone spot, photo taken at an angle |
| g6-back-sticker | 7 mm | Lower back, very pale skin, paper clinic measuring strip |
| g7-hand-dark-small | 2 mm | Back of a hand, dark skin, dim light, slight blur |

Each photo is a 2400 × 1792 JPEG. The sizes are what the prompt asked for, not measurements. Gemini drew the rulers too, so measure a photo's spot against its own ticks before using it as a reference size.

[prompts.json](prompts.json) holds each photo's details, which fill this prompt:

> Photorealistic close-up smartphone photo for a skin self-check guide. It shows {site}, {skin}. A single {mole} sits on the skin. A {ruler} lies flat on the skin directly below the mole, running left to right across the photo, with its millimetre edge about 2 mm from the mole. The scale has evenly spaced 1 mm tick marks, longer ticks every 5 mm, and centimetre numbers. Measured against those tick marks, the mole is {askedMm} mm across. {light}. Sharp focus on the mole and the scale, landscape framing, {view}. No faces, no text other than the scale's numbers, no watermark.

The request set `aspectRatio` to 4:3 and `imageSize` to 2K.
