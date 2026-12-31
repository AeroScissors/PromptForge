# Video, animation, image and audio

## Inspect

Composition, shot size and angle, light direction and softness, colour, material response, subject motion separately from camera motion, continuity, edit rhythm and sound. Give timestamps only for footage you actually sampled.

## Translate

| They say | Usually means | Say it as |
| --- | --- | --- |
| Cinematic | Motivated light and deliberate framing | Shot size, one slow camera move, a key light with a direction, a foreground layer for depth, a restrained grade |
| Zoom in | Dolly or lens zoom | Dolly (push in): near objects grow faster than far ones (parallax). Zoom: everything scales together |
| Dynamic, energetic | Edit rhythm or camera speed | Shorter shots, cuts on action, faster start and stop. Pick one before adding shake |
| Smooth animation | Easing and overlap | Ease-out to enter, ease-in to leave, anticipation, follow-through, 200-500 ms for interface motion |
| Moody | Contrast ratio and palette | Low-key light, soft or hard shadows, one practical source, cool shadows with a warm key |
| Realistic | Material and light agree | Contact shadows, roughness variation, plausible depth of field, imperfect motion |
| Punchy sound | Transient and space | Short attack, a gap before the hit, layered foley, less reverb |

Example: "make this shot cinematic" for a reveal through a doorway becomes a slow eye-level push in, the subject framed by the opening, the near doorframe moving faster across the frame than the background, checked at the start, middle and end.

## Preview: playable storyboard

Write `content.html` in this form and join it to `assets/storyboard.html`:

```html
<script>
const STORYBOARD = {
  title: "Night train",
  aspect: "16:9",              // canvas is 1600x900. "9:16" is 900x1600, "1:1" is 1000x1000
  shots: [{
    seconds: 3,                // durations must add up to the requested length
    name: "Empty platform",
    camera: "push-in",         // push-in, pull-out, zoom-in, zoom-out, pan-left, pan-right, tilt-up, tilt-down, still
    cut: "fade",               // "cut" (default) or "fade" from black
    back: `<rect x="-300" y="-300" width="2200" height="1500" fill="#27364d"/>`,
    front: p => `<circle cx="${700 + 200 * p}" cy="600" r="60" fill="#e8b36a"/>`,
    caption: "Last stop.",     // on-screen text, optional
    sound: "Rain on the roof, brakes from 2 s",
    note: "One warm lamp, screen left"
  }]
};
</script>
```

`back` and `front` are SVG markup, or functions of the shot's progress `p` from 0 to 1. The template moves the front layer faster than the back for push and pan moves, so put near objects in `front`. Draw backgrounds about 300 units past every edge. Simple shapes that show framing, scale and light are enough, but the subject should be recognisable.

For a still image, use one shot to show composition and light. For audio, use a cue sheet of time, sound, purpose and level.

Text fallback: a timecoded shot table with what is seen and what is heard.

## Prompt for a generator

Describe one continuous shot per prompt unless the tool supports several. Order it as shot and camera, subject, action over time, setting, light, style, sound. Use positive descriptions; put exclusions in a negative-prompt field only if the tool has one. Check the tool's current clip length, aspect ratios and audio support before relying on them. Keep review checks outside the prompt.

When editing an existing image, keep the camera angle and the subject unless the user asks otherwise. A new viewpoint forces the model to redraw the subject. Change light, background, colour and clean-up instead.

## Checks

- Durations add up; the first, middle and last frame of each shot read clearly without sound
- Subject, wardrobe, light direction and screen direction match across cuts
- Parallax matches the stated camera move
- Captions stay up long enough to read twice; no more than three flashes in any second
