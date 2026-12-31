const KEY = "notes.v1";
const notes = JSON.parse(localStorage.getItem(KEY) || "[]");
const list = document.getElementById("list");
function render() {
  list.replaceChildren(...notes.map((t) => Object.assign(document.createElement("div"), { className: "card", textContent: t })));
}
document.getElementById("add").onclick = () => {
  const t = prompt("Note");
  if (t) { notes.push(t); localStorage.setItem(KEY, JSON.stringify(notes)); render(); }
};
render();
