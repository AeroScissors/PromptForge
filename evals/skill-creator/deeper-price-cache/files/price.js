const db = require("./db");

// ctx is set per request by the auth middleware.
async function getPrice(sku, currency, ctx) {
  const row = await db.one("SELECT base FROM prices WHERE sku = $1 AND currency = $2", [sku, currency]);
  const discount = await db.one("SELECT pct FROM tier_discounts WHERE tier = $1", [ctx.customer.tier]);
  return Math.round(row.base * (1 - discount.pct / 100));
}

async function setPrice(sku, currency, base) {
  await db.none("UPDATE prices SET base = $3 WHERE sku = $1 AND currency = $2", [sku, currency, base]);
}

module.exports = { getPrice, setPrice };
