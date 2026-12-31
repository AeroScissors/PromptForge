const http = require("http");
const { Pool } = require("pg");

const pool = new Pool({ max: 5, connectionTimeoutMillis: 2000 });

// Provider contract: answer within 5 s. Any non-2xx is retried with the same
// event.id for up to 24 h.
async function saveEvent(event) {
  await pool.query(
    "INSERT INTO events (event_id, type, payload) VALUES ($1, $2, $3)",
    [event.id, event.type, event]
  );
}

http.createServer((req, res) => {
  let body = "";
  req.on("data", (chunk) => (body += chunk));
  req.on("end", async () => {
    const event = JSON.parse(body);
    res.writeHead(200).end("ok");
    try {
      await saveEvent(event);
    } catch (err) {
      console.log("save failed", err.message);
    }
  });
}).listen(process.env.PORT || 3000);
