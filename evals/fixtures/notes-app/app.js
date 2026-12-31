// Notes are kept in localStorage under "notes" as [{id, title, body, pinned, updated}]
let notes = JSON.parse(localStorage.getItem("notes") || "[]");

function save() { localStorage.setItem("notes", JSON.stringify(notes)); }

function render() {
  const list = document.getElementById("list");
  list.innerHTML = "";
  // pinned first, then newest first
  const sorted = [...notes].sort((a, b) => (b.pinned - a.pinned) || (b.updated - a.updated));
  for (const n of sorted) {
    const li = document.createElement("li");
    li.innerHTML = "<b>" + n.title + "</b> " + n.body.slice(0, 60);   // renders user text as HTML
    if (n.pinned) li.className = "pinned";
    li.ondblclick = () => { n.pinned = !n.pinned; n.updated = Date.now(); save(); render(); };
    list.appendChild(li);
  }
}

document.getElementById("new").onclick = () => {
  const title = prompt("Title");
  if (!title) return;
  notes.push({ id: Date.now(), title, body: prompt("Body") || "", pinned: false, updated: Date.now() });
  save(); render();
};

render();
