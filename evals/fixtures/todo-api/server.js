const express = require("express");
const app = express();
app.use(express.json());
let todos = [];
let nextId = 1;

app.get("/todos", (req, res) => {
  const page = parseInt(req.query.page) || 1;
  res.json(todos.slice(page * 10, page * 10 + 10));          // page 1 skips the first ten
});

app.post("/todos", (req, res) => {
  const todo = { id: nextId++, title: req.body.title, done: false };
  todos.push(todo);
  res.json(todo);                                             // no validation; returns 200 not 201
});

app.patch("/todos/:id", (req, res) => {
  const todo = todos.find(t => t.id === req.params.id);      // string vs number, never matches
  if (!todo) return res.status(404).end();
  Object.assign(todo, req.body);                             // lets clients overwrite id
  res.json(todo);
});

app.delete("/todos/:id", (req, res) => {
  todos = todos.filter(t => t.id != req.params.id);
  res.status(204).end();
});

app.listen(3000);
