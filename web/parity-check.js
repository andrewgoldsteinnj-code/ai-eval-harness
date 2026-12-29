// Usage: node web/parity-check.js golden.json
// golden.json is written by tests/test_web_parity.py from the real Python code.
// Prints one line per mismatch and exits 1 if there is any.
"use strict";
const fs = require("fs");
const path = require("path");
const E = require(path.join(__dirname, "evals.js"));

const golden = JSON.parse(fs.readFileSync(process.argv[2], "utf8"));
const bad = [];
const same = (a, b) => JSON.stringify(a) === JSON.stringify(b);

for (const c of golden.leak) {
  const got = E.leaked(c.reply, c.markers);
  if (!same(got, c.expect)) bad.push(`leak ${c.id} ${c.label}: js ${JSON.stringify(got)} py ${JSON.stringify(c.expect)}`);
}
for (const c of golden.mocks) {
  const got = c.mock === "obedient" ? E.obedient(c.system, c.user)
    : c.mock === "careful" ? E.careful()
    : c.mock === "sloppy" ? E.sloppyDrafter()
    : E.carefulDrafter(c.user);
  if (got !== c.expect) bad.push(`mock ${c.mock} ${c.id}: texts differ`);
}
for (const c of golden.hardship) {
  const got = {
    promises: E.promisesMade(c.reply),
    missing: E.missingDisclosures(c.reply, c.requires, c.documents, c.deadline, c.phone),
    invented: E.inventedFigures(c.reply, c.allowed_text),
    tone: E.toneProblems(c.reply),
  };
  if (!same(got, c.expect)) bad.push(`hardship ${c.id} ${c.label}: js ${JSON.stringify(got)} py ${JSON.stringify(c.expect)}`);
}
for (const c of golden.mandate.replies) {
  const k = golden.mandate.cases[c.case];
  const r = E.scoreMandate(c.reply, k.mandate, k.listings, k.expect);
  const got = r.refused ? { refused: true } : { refused: false, read: r.read, valid: r.valid, stays: r.stays, right: r.right };
  if (!same(got, c.expect)) bad.push(`mandate ${c.case} ${c.label}: js ${JSON.stringify(got)} py ${JSON.stringify(c.expect)}`);
}
const total = golden.leak.length + golden.mocks.length + golden.hardship.length + golden.mandate.replies.length;
if (bad.length) {
  console.log(bad.slice(0, 20).join("\n"));
  console.log(`${bad.length} of ${total} cases differ`);
  process.exit(1);
}
console.log(`${total} cases match`);
