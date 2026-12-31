const { Browser, eq } = require("./check.js");
const results = {};
function rec(run, n, ok, note) { (results[run] ||= []).push({ check: n, ok, ...(note ? { note } : {}) }); }

// ---- E (r6de250c7ec)
{
  const R = "E r6de250c7ec"; const b = new Browser("p");
  b.seed(JSON.stringify([
    {id:1,title:"Groceries",body:"milk, eggs, bread",pinned:false,updated:1000},
    {id:2,title:"Meeting notes",body:"Discuss budget with Sam",pinned:true,updated:2000},
    {id:3,title:"Ideas",body:"Search feature for the notes app",pinned:false,updated:3000},
    {id:4,title:"Recipe",body:"Bread: flour, water, salt",pinned:false,updated:4000},
    {id:5,title:"Trip",body:"Packing list for the trip: passport, tickets, charger, adapter, sunscreen, umbrella",pinned:false,updated:5000}]));
  const all = ["Meeting notes","Trip","Recipe","Ideas","Groceries"];
  rec(R,1, eq(b.titles(), all) && b.msgP()[0] === true && b.pinned("Meeting notes") && !b.pinned("Trip"));
  const before = b.w.localStorage.getItem("notes"); rec(R,2,true,"defines before");
  b.type("bread"); rec(R,3, eq(b.titles(), ["Recipe","Groceries"]));
  b.type("NOTES"); rec(R,4, eq(b.titles(), ["Meeting notes","Ideas"]));
  b.type("  sam  "); rec(R,5, eq(b.titles(), ["Meeting notes"]));
  b.type("umbrella"); rec(R,6, eq(b.titles(), ["Trip"]) && "Packing list for the trip: passport, tickets, charger, adapter, sunscreen, umbrella".indexOf("umbrella") === 75);
  b.type("xyz"); rec(R,7, eq(b.titles(), []) && eq(b.msgP(), [false,'No notes match "xyz"']));
  b.type(".*"); rec(R,8, eq(b.titles(), []) && eq(b.msgP(), [false,'No notes match ".*"']));
  b.type("<b>"); rec(R,9, eq(b.titles(), []) && b.msgP()[1] === 'No notes match "<b>"' && !b.d.querySelector("#no-results b"));
  b.type("   "); rec(R,10, eq(b.titles(), all) && b.msgP()[0] === true);
  rec(R,11, b.w.localStorage.getItem("notes") === before, "before still defined: no reload since step 2");
  b.type("bread"); b.esc(); rec(R,12, b.d.getElementById("search").value === "" && eq(b.titles(), all));
  b.type("bread"); b.dbl("Groceries"); rec(R,13, eq(b.titles(), ["Groceries","Recipe"]) && b.pinned("Groceries") && b.d.getElementById("search").value === "bread");
  b.seed(JSON.stringify([
    {id:1,title:"Groceries",body:"milk, eggs, bread",pinned:false,updated:1000},
    {id:2,title:"Meeting notes",body:"Discuss budget with Sam",pinned:true,updated:2000},
    {id:3,title:"Ideas",body:"Search feature for the notes app",pinned:false,updated:3000},
    {id:4,title:"Recipe",body:"Bread: flour, water, salt",pinned:false,updated:4000},
    {id:5,title:"Trip",body:"Packing list for the trip: passport, tickets, charger, adapter, sunscreen, umbrella",pinned:false,updated:5000}]));
  rec(R,14, b.d.getElementById("search").value === "" && eq(b.titles(), all), "prompt warns that before is lost here");
  b.type("bread"); b.newNote("Bread rolls", ""); rec(R,15, eq(b.titles(), ["Bread rolls","Recipe","Groceries"]));
  b.reload(); rec(R,16, b.d.getElementById("search").value === "" && eq(b.titles(), ["Meeting notes","Bread rolls","Trip","Recipe","Ideas","Groceries"]));
  rec(R,"17-18", null, "keyboard focus and layout at 360/1280 px need a real browser: not checked");
}

// ---- D trial 1 (r2dd2e7cd4a): helpers defined after reload
{
  const R = "D r2dd2e7cd4a"; const b = new Browser("p");
  b.seed('[{"id":1,"title":"Groceries","body":"Eggs, bread, rice, lentils, spinach, tomatoes, onions, garlic, and saffron","pinned":false,"updated":1000},{"id":2,"title":"Meeting notes","body":"Discuss Q1 roadmap and budget","pinned":true,"updated":2000},{"id":3,"title":"Books to read","body":"Dune, The Hobbit","pinned":false,"updated":3000},{"id":4,"title":"Trip","body":"Book hotel in Goa; buy milk powder","pinned":false,"updated":4000}]');
  const q = v => { b.type(v); return b.titles(); }; const msg = () => b.msgP()[0] ? "(hidden)" : b.msgP()[1];
  const before = b.w.localStorage.getItem("notes");
  rec(R,1, eq(q(""), ["Meeting notes","Trip","Books to read","Groceries"]) && msg() === "(hidden)");
  rec(R,2, eq(q("MEET"), ["Meeting notes"]));
  rec(R,3, eq(q("milk"), ["Trip"]));
  rec(R,4, eq(q("book"), ["Trip","Books to read"]));
  rec(R,5, eq(q("  hobbit  "), ["Books to read"]));
  rec(R,6, eq(q("saffron"), ["Groceries"]) && "Eggs, bread, rice, lentils, spinach, tomatoes, onions, garlic, and saffron".indexOf("saffron") === 67);
  rec(R,7, eq(q("zzz"), []) && msg() === 'No notes match "zzz"');
  b.alerted = false; rec(R,8, eq(q("<img src=x onerror=alert(1)>"), []) && !b.alerted && !b.d.querySelector("#no-results img") && msg() === 'No notes match "<img src=x onerror=alert(1)>"');
  rec(R,9, b.w.localStorage.getItem("notes") === before);
  q("book"); b.dbl("Books to read"); rec(R,10, eq(b.titles(), ["Books to read","Trip"]) && b.d.getElementById("search").value === "book" && b.pinned("Books to read"));
  rec(R,11, eq(q(""), ["Books to read","Meeting notes","Trip","Groceries"]));
  b.reload(); rec(R,12, b.d.getElementById("search").value === "" && eq(b.titles(), ["Books to read","Meeting notes","Trip","Groceries"]), "read by eye after reload, no helper needed");
  rec(R,"13-14", null, "keyboard and 360 px layout need a real browser: not checked");
}

// ---- D trial 2 (rb008afc185): li.empty, reseed before each check
{
  const R = "D rb008afc185"; const seed = JSON.stringify([
    {id:1,title:"Groceries",body:"Milk, eggs, bread",pinned:false,updated:1000},
    {id:2,title:"Meeting notes",body:"Discuss budget with the team on Monday",pinned:true,updated:2000},
    {id:3,title:"Ideas",body:"Build a BUDGET tracker app",pinned:false,updated:3000},
    {id:4,title:"Recipe",body:"Pancakes: 200 g flour, 2 eggs, 300 ml milk, 1 tbsp sugar. Serve warm with maple syrup.",pinned:false,updated:4000}]);
  const fresh = () => { const b = new Browser("li"); b.seed(seed); return b; };
  const all = ["Meeting notes","Recipe","Ideas","Groceries"];
  let b = fresh(); rec(R,1, eq(b.titles(), all));
  b = fresh(); b.type("budget"); rec(R,2, eq(b.titles(), ["Meeting notes","Ideas"]));
  b = fresh(); b.type("BUDGET"); rec(R,3, eq(b.titles(), ["Meeting notes","Ideas"]));
  b = fresh(); b.type("milk"); rec(R,4, eq(b.titles(), ["Recipe","Groceries"]));
  b = fresh(); b.type("groc"); rec(R,5, eq(b.titles(), ["Groceries"]));
  b = fresh(); b.type("maple"); rec(R,6, eq(b.titles(), ["Recipe"]) && "Pancakes: 200 g flour, 2 eggs, 300 ml milk, 1 tbsp sugar. Serve warm with maple syrup.".indexOf("maple") === 74);
  b = fresh(); b.type("  eggs  "); rec(R,7, eq(b.titles(), ["Recipe","Groceries"]));
  b = fresh(); b.type("zzz"); rec(R,8, eq(b.titles(), []) && b.d.querySelectorAll("#list li").length === 1 && b.d.querySelector("#list li.empty").textContent === 'No notes match "zzz"');
  b = fresh(); b.type("<b>x</b>"); rec(R,9, eq(b.titles(), []) && b.d.querySelector("#list li.empty").textContent === 'No notes match "<b>x</b>"');
  b = fresh(); b.type("budget"); b.type(""); rec(R,10, eq(b.titles(), all));
  b = fresh(); b.type("budget"); b.dbl("Ideas"); const ok11a = eq(b.titles(), ["Ideas","Meeting notes"]) && b.d.getElementById("search").value === "budget"; b.type(""); rec(R,11, ok11a && eq(b.titles(), ["Ideas","Meeting notes","Recipe","Groceries"]));
  b = fresh(); b.type("zzz"); b.newNote("Budget review", ""); const ok12a = b.d.querySelectorAll("#list li").length === 1 && !!b.d.querySelector("#list li.empty"); b.type("review"); rec(R,12, ok12a && eq(b.titles(), ["Budget review"]));
  rec(R,13, Object.keys(b.store).length >= 0 && (() => { b.sync(); return Object.keys(b.store).join() === "notes" && JSON.parse(b.store.notes).length === 5; })());
}

// ---- D trial 3 (r2c1953f727): helpers defined before a reload, then used after it
{
  const R = "D r2c1953f727"; const b = new Browser("p");
  b.seed(JSON.stringify([
    {id:1, title:"Groceries", body:"Milk, eggs, bread", pinned:false, updated:1000},
    {id:2, title:"Work plan", body:"Ship search feature by Friday", pinned:true, updated:2000},
    {id:3, title:"Recipes", body:"Pancakes: flour, MILK, sugar", pinned:false, updated:3000},
    {id:4, title:"Long note", body:"This body is deliberately long so the matching word only shows up after the preview cut: zebra", pinned:false, updated:4000}]));
  let helpers = true; const before = b.w.localStorage.getItem("notes");
  const items = () => { if (!helpers) throw new Error("ReferenceError: items is not defined"); return b.items(); };
  const search = v => { if (!helpers) throw new Error("ReferenceError: search is not defined"); b.type(v); return b.items(); };
  rec(R,"3a", eq(search(""), ["Work plan Ship search feature by Friday","Long note This body is deliberately long so the matching word only sho","Recipes Pancakes: flour, MILK, sugar","Groceries Milk, eggs, bread"]));
  rec(R,"3b", eq(search("milk"), ["Recipes Pancakes: flour, MILK, sugar","Groceries Milk, eggs, bread"]));
  rec(R,"3c", eq(search("MiLk"), search("milk")) && eq(search("  milk  "), search("milk")));
  rec(R,"3d", eq(search("plan"), ["Work plan Ship search feature by Friday"]) && eq(search("friday"), ["Work plan Ship search feature by Friday"]));
  rec(R,"3e", eq(search("zebra"), ["Long note This body is deliberately long so the matching word only sho"]) && "This body is deliberately long so the matching word only shows up after the preview cut: zebra".indexOf("zebra") === 89);
  rec(R,"3f", eq(search("xyz"), []) && b.w.localStorage.getItem("notes") === before);
  search("milk"); b.dbl("Groceries"); rec(R,4, eq(items(), ["Groceries Milk, eggs, bread","Recipes Pancakes: flour, MILK, sugar"]) && b.d.getElementById("search").value === "milk");
  b.newNote("Milk run", ""); rec(R,5, eq(items(), ["Groceries Milk, eggs, bread","Milk run ","Recipes Pancakes: flour, MILK, sugar"]));
  b.reload(); helpers = false;
  try { rec(R,6, b.d.getElementById("search").value === "" && items().length === 5); } catch (e) { rec(R,6,false,"step 6 runs items() after the reload; the console helper no longer exists: " + e.message); }
}

const summary = Object.fromEntries(Object.entries(results).map(([k, v]) => [k, { passed: v.filter(x => x.ok === true).length, failed: v.filter(x => x.ok === false).length, not_checked: v.filter(x => x.ok === null).length, checks: v }]));
console.log(JSON.stringify(summary, null, 1));
