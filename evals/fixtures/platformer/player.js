// Player controller, called at 60 FPS with dt in seconds
export const tuning = { gravity: 900, jumpSpeed: 520, moveSpeed: 240, airControl: 1.0 };

export function updatePlayer(p, input, dt) {
  p.vx = (input.right - input.left) * tuning.moveSpeed * (p.onGround ? 1 : tuning.airControl);
  if (input.jumpPressed && p.onGround) { p.vy = -tuning.jumpSpeed; p.onGround = false; }
  p.vy += tuning.gravity * dt;                 // same gravity going up and down
  p.x += p.vx * dt;
  p.y += p.vy * dt;
  if (p.y >= p.groundY) { p.y = p.groundY; p.vy = 0; p.onGround = true; }
}
