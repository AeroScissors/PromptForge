# Video, animation, image and audio

## Inspect

Composition, shot size and angle, light direction and softness, colour, material response, subject motion separately from camera motion, continuity, edit rhythm and sound. Give timestamps only for footage you actually sampled.

**A photo or screenshot:** open it, note its size in pixels, and compare that with where it will be used (a printed cover needs about 300 pixels per inch). Say where the light comes from by looking at the shadows.

**A video file:** if ffmpeg is installed, these two plain commands show nearly everything. Then open the sheet as an image.

`ffmpeg -i clip.mp4 -vf "fps=2,scale=320:-1,tile=5x4" -frames:v 1 "FOLDER/sheet.png"`
`ffmpeg -i clip.mp4 -vf "select='gt(scene,0.25)',showinfo" -an -f null -`

The first samples two frames a second for ten seconds (lower fps for longer clips). The second prints `pts_time` for each likely cut; a dissolve or a slow cut can be missed, so check it against the sheet. Average shot length explains pace better than any adjective. To separate camera from subject motion, follow a fixed point in the background: if it moves, the camera moved, and if near and far points move by different amounts, it is a dolly or truck rather than a zoom or pan. Learn the pace, framing and light from a reference, then design original shots.

## Translate

| They say | Usually means | Say it as |
| --- | --- | --- |
| Cinematic | Motivated light and deliberate framing | Shot size, one slow camera move, a key light with a direction, a foreground layer for depth, a restrained grade |
| Zoom in | Dolly or lens zoom | Dolly (push in): near objects grow faster than far ones (parallax). Zoom: everything scales together |
| Camera goes sideways, up, around | Four different moves | Pan and tilt turn on the spot. Truck and pedestal move the camera. Orbit (arc) circles the subject and keeps it centred |
| Dynamic, energetic | Edit rhythm or camera speed | Shorter shots, cuts on action, faster start and stop. Pick one before adding shake |
| Smooth animation | Easing and overlap | Ease-out to enter, ease-in to leave, anticipation, follow-through, 200-500 ms for interface motion |
| Blurry background | Shallow depth of field | A long lens or wide aperture (85 mm, f/2). Rack focus moves sharpness from one distance to another |
| Moody | Contrast ratio and palette | Low-key light, soft or hard shadows, one practical source, cool shadows with a warm key |
| Dreamy | Diffused highlights | Backlight, haze, halation, low contrast, slower motion |
| Realistic | Material and light agree | Contact shadows, roughness variation, plausible depth of field, imperfect motion |
| Punchy sound | Transient and space | Short attack, a gap before the hit, layered foley, less reverb |

Example: "make this shot cinematic" for a reveal through a doorway becomes a slow eye-level push in, the subject framed by the opening, the near doorframe moving faster across the frame than the background, checked at the start, middle and end.

## Write or refine a prompt for a generator

Start from what the user has. Keep their subject, their idea and their parameters.

1. Say briefly what each part of the current prompt does. Filler (4k, masterpiece, ultra detailed, trending on ArtStation, epic) decides nothing visible, so replace it with the thing it was meant to achieve.
2. Settle contradictions. When the user corrects a word, remove the old one; naming it as an exclusion can bring it back.
3. Fill only the gaps that change the picture: subject and what it is doing, viewpoint and shot size, light (source, direction, softness), setting, palette, medium or lens. Show a mood through things: "lonely" is a small subject, a lot of empty space and one light.
4. Give one recommended prompt. For Step by step, change one visual decision at a time and suggest a fixed seed where the tool has one, so the effect can be seen.

| Destination | Shape | Watch for |
| --- | --- | --- |
| Midjourney | One compact description, most important thing first, parameters at the very end (`--ar 16:9 --stylize 100 --raw`) | Exclusions go in `--no`, which reads every word separately. Parameters change between versions |
| FLUX, GPT Image, Gemini, Imagen | Plain sentences that explain relationships; wanted text in quotation marks | No weights or parameter flags. FLUX takes no negative prompt: "an empty street", not "no people" |
| Stable Diffusion family | Short phrases, weights such as `(rust:1.2)` where the interface supports them, separate negative prompt | The checkpoint decides the style vocabulary |
| Veo, Sora, Kling, Runway | Shot and camera, subject, one action over time, setting, light, style, then sound | One clear camera move and one main action per shot. Runway wants positive wording only. Kling may add subtitles or music unless told not to |
| Any editor with a source picture | What changes, then what must stay the same | Do not describe the whole picture again |

Write one continuous shot per prompt unless the tool supports several. Check the tool's current page for clip length, aspect ratios, audio and parameters before relying on them. Keep review checks outside the prompt.

When editing an existing image, keep the camera angle and the subject unless the user asks otherwise. A new viewpoint forces the model to redraw the subject. Change light, background, colour and clean-up instead.

## Preview: playable storyboard

Write `content.html` in this form and join it to `assets/storyboard.html`:

```html
<script>
const STORYBOARD = {
  title: "Night train",
  aspect: "16:9",              // canvas is 1600x900. "9:16" is 900x1600, "1:1" is 1000x1000
  look: { grade: "cool", vignette: 0.4, grain: 0.15 },   // optional; also per shot. grade: warm, cool, mono, teal-orange, faded. letterbox: 2.39
  shots: [{
    seconds: 3,                // durations must add up to the requested length
    name: "Empty platform",
    camera: "push-in",         // see the list below
    cut: "fade",               // how the shot starts: cut (default), fade, dissolve, wipe-left, wipe-right
    back: `<rect x="-300" y="-300" width="2200" height="1500" fill="#27364d"/>`,
    mid: `<rect x="-300" y="640" width="2200" height="40" fill="#1b2433"/>`,                  // optional
    front: p => `<circle cx="${700 + 200 * p}" cy="600" r="60" fill="#e8b36a"/>`,
    caption: "Last stop.",     // on-screen text, optional
    sound: "Rain on the roof, brakes from 2 s",
    light: "One warm lamp, screen left", lens: "35 mm",                                       // optional
    note: "The platform stays empty"
  }]
};
</script>
```

Camera: still, push-in, pull-out, zoom-in, zoom-out, pan-, truck-, roll-, orbit- and whip-pan-left or -right, tilt- and pedestal-up or -down, handheld, rack-focus-near, rack-focus-far. `ease` ("linear", "in", "out", "in-out") and `amount` (1 is normal) adjust a move.

`back`, `mid` and `front` are SVG markup, or functions of the shot's progress `p` from 0 to 1. Near layers move faster, so put near objects in `front`. Draw backgrounds about 300 units past every edge. When the user supplied a picture, use it: `image: "C:/full/path/photo.jpg"` replaces `back`, and `focus: [0.4, 0.5]` is the point the camera favours. Otherwise draw recognisable subjects with gradients for light and a contact shadow, not plain blocks. The page adds speed, loop, frame stepping, a thirds grid and a contact sheet of every shot; tell the user about the one that helps them decide.

For a still image, use one shot to show composition and light. For audio, use a cue sheet of time, sound, purpose and level. Text fallback: a timecoded shot table with what is seen and what is heard.

## Checks

- Durations add up; the first, middle and last frame of each shot read clearly without sound
- Subject, wardrobe, light direction and screen direction match across cuts
- Parallax matches the stated camera move
- Captions stay up long enough to read twice; no more than three flashes in any second
