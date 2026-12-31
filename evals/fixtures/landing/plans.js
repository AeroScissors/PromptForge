// Choose buttons post the plan to the checkout API; do not change the endpoint or plan ids
document.querySelectorAll(".plan button").forEach((b, i) => {
  b.onclick = () => fetch("/api/checkout", { method: "POST", headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ plan: ["starter", "regular", "office"][i] }) }).then(r => r.json()).then(d => location = d.url);
});
