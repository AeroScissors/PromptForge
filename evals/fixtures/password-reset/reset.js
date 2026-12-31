const crypto = require("crypto");
const db = require("./db");
const mail = require("./mail");

exports.request = async (req, res) => {
  const user = await db.users.findByEmail(req.body.email);
  if (!user) return res.status(404).json({ error: "No account with that email" });
  const token = crypto.randomBytes(32).toString("hex");
  await db.resets.insert({ userId: user.id, tokenHash: crypto.createHash("sha256").update(token).digest("hex"),
    expires: Date.now() + 30 * 60 * 1000 });
  await mail.send(user.email, "Reset your password", "https://app.example.com/reset?token=" + token);
  res.json({ ok: true, message: "If that account exists, we sent a link." });
};

exports.confirm = async (req, res) => {
  const hash = crypto.createHash("sha256").update(req.body.token).digest("hex");
  const row = await db.resets.findByHash(hash);
  if (!row || row.expires < Date.now()) return res.status(400).json({ error: "Link expired" });
  if (req.body.password.length < 8) return res.status(400).json({ error: "Password too short" });
  await db.users.setPassword(row.userId, req.body.password);
  res.json({ ok: true });
};
