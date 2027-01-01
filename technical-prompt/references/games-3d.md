# Games, 3D and simulation

## Inspect

Input to response time, acceleration and deceleration, collision and contact, camera follow, feedback (visual, audio, haptic), failure and recovery, readability, frame pacing. In an existing build, find the engine, its version and the controller or physics code first.

## Translate

| They say | Usually means | Say it as |
| --- | --- | --- |
| Floaty | Too little gravity or a slow fall | Higher fall gravity than rise gravity, a clamped fall speed, variable jump height |
| Weighty | Slow to start and stop, strong contact | Lower acceleration, anticipation frames, hit-stop of 40-100 ms, camera kick, landing dust and sound |
| Responsive, tight | Low latency and forgiveness | Action within one frame of input, coyote time of 80-120 ms, jump buffer of 100-150 ms |
| Juicy | Layered feedback | Squash and stretch, particles, brief shake with decay, pitch-varied sound |
| Unfair | Unreadable threat or hitbox | Telegraphs, hurtboxes smaller than the sprite, a fast restart |
| Realistic 3D | Contact and material | Contact shadows, roughness maps, consistent texel density, correct scale |
| Slides instead of rolls | Spin and travel do not match | Angular speed = speed / radius, rolling friction, a visible mark that turns |
| Bouncy or dead | Energy kept at contact | Restitution (0 keeps none, 1 keeps all), separate from friction |
| Slippery | Too little grip or braking | Friction or ground deceleration, and a higher turn-around acceleration |
| Springy camera or rope | A spring with little damping | Stiffness and damping ratio (1 settles without overshoot) |
| Goes through walls | Tunnelling at speed | Continuous collision detection or smaller substeps |
| Stutters | Frame pacing | Fixed physics timestep with interpolation, pooled objects, frame-time percentiles instead of average FPS |

## Preview: playable mechanic

Prototype one original mechanic. Write `content.html` in this form and join it to `assets/game.html`:

```html
<script>
const GAME = {
  title: "Dash strike",
  controls: "A/D or arrows move, click or E dashes",
  params: { speed: [260, 100, 500, 10], dash: [700, 300, 1200, 20] },  // [start, min, max, step] become sliders
  presets: { Heavy: { speed: 200, dash: 500 }, Light: { speed: 400, dash: 1000 } },  // optional buttons that set sliders
  init(P) { return { x: 100, vx: 0, score: 0 }; },                    // fresh state; also runs on restart
  update(s, input, P, dt, fx) {                                       // fixed step of 1/120 s
    s.x += ((input.right ? 1 : 0) - (input.left ? 1 : 0)) * P.speed * dt;
    if (input.hit("action")) { s.x += P.dash * 0.1; fx.shake(6); fx.burst(s.x, 420, 12, "#e8b36a"); }   // hit() is true once per press
    if (s.x > 900) s.over = "win";                                    // set s.over to "win" or "lose" to end the round
  },
  draw(c, s, P) { c.fillStyle = "#e8b36a"; c.fillRect(s.x, 400, 40, 40); },  // 2D canvas, 960x540, cleared for you
  hud(s) { return "Score " + s.score; },
  touch: ["left", "right", "action"],                                // on-screen buttons for phones
  debug(s, P) { return { vectors: [{ x: s.x, y: 400, vx: s.vx, vy: 0, label: "speed" }], boxes: [{ x: s.x, y: 400, w: 40, h: 40 }] }; },  // optional "Show physics" view
  graph(s) { return { speed: Math.abs(s.vx) }; }                      // optional live chart
};
</script>
```

`input` has `left`, `right`, `up`, `down`, `jump` (Space), `action` (mouse button, touch or E), `x` and `y` (pointer) and `hit(name)`. `fx` has `shake(pixels)`, `stop(ms)` for hit-stop, `burst(x, y, count, colour)` and `sound(hertz, ms)`. `debug` may also return `circles: [{ x, y, r }]`. The template supplies the loop, pause (P), restart (R), slow motion, single step, the end screen and a button that copies the tuned slider values.

When the question is how something moves, add `debug` and `graph`: slow motion with visible velocity explains a feel better than a paragraph. For a phone game, design for touch first: drag or on-screen buttons, nothing important under a thumb. When the user contrasts two feels, such as weighty and floaty, give each a preset so they can switch and compare. Expose the three to six numbers that define the feel, and tell the user that the copied values can go straight into the prompt.

Include a goal, a way to fail and visible feedback on the key action. A 2D stand-in is fine for a 3D idea if you say what it does not show. Light it from one side, add a contact shadow, and turn rolling objects, so that weight can be read.

Text fallback: a sequence of states with player input, world response, camera or HUD feedback, and recovery.

## Checks

- Repeat the same action ten times on target hardware; the result is consistent
- No clipping or tunnelling at the highest speed; collision matches what is drawn
- The threat and the goal are readable in a still frame
- 95th and 99th percentile frame times stay inside the budget (16.7 ms at 60 FPS)
- Fail, then restart: control returns in under two seconds
- A tuning change: work out what it does to the distances and timings the levels depend on (jump height and distance, time to apex, swing reach) and keep them unless the user asked to change them; name the trade-off when they cannot all stay
- A distance, height or time you quote: measure it with targets, walls and other obstacles removed; a shot that a target stops has not flown its full range
- Use only fields and inputs the existing code really has; a new input (a held-jump flag) is a proposal the prompt must ask for

For an existing build, exercise or capture the real interaction instead of the prototype.
