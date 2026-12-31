const fs = require("fs");
const invoices = require("./invoices.json");
const month = process.argv[2];
const rows = invoices.filter(i => i.date.startsWith(month)).map(i => [i.id, i.customer, i.total].join(","));
fs.writeFileSync("out.csv", "id,customer,total\n" + rows.join("\n"));   // customer names with commas break columns
