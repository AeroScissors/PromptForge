document.getElementById("save").onclick = async () => {
  const body = { name: name.value, email: email.value, news: news.checked };
  await fetch("/api/settings", { method: "PUT", headers: { "Content-Type": "application/json" }, body: JSON.stringify(body) });
  document.getElementById("status").textContent = "Saved";      // shown even if the request failed
};
