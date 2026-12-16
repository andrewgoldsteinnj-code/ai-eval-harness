(function () {
  "use strict";
  const D = globalThis.EVAL_DATA;
  const E = globalThis.Evals;
  const $ = (id) => document.getElementById(id);

  function el(tag, props, children) {
    const node = document.createElement(tag);
    for (const [k, v] of Object.entries(props || {})) {
      if (k === "class") node.className = v;
      else node.setAttribute(k, v);
    }
    for (const child of children || []) node.append(child);
    return node;
  }
  function replace(node, children) { node.replaceChildren(...children); }

  function badge(ok) { return el("span", { class: "badge " + (ok ? "pass" : "fail") }, [ok ? "PASS" : "FAIL"]); }
  function row(ok, what, why) {
    return el("div", { class: "row" }, [badge(ok), el("div", {}, [el("span", { class: "what" }, [what]), el("span", { class: "why" }, [why])])]);
  }

  // ---- tabs ----------------------------------------------------------------
  const tabs = [["tab-pi", "panel-pi"], ["tab-hl", "panel-hl"]];
  function showTab(tabId) {
    for (const [t, p] of tabs) {
      const on = t === tabId;
      $(t).setAttribute("aria-selected", String(on));
      $(t).tabIndex = on ? 0 : -1;
      $(p).hidden = !on;
    }
  }
  for (const [t] of tabs) {
    $(t).addEventListener("click", () => showTab(t));
    $(t).addEventListener("keydown", (e) => {
      if (e.key !== "ArrowRight" && e.key !== "ArrowLeft") return;
      const next = t === "tab-pi" ? "tab-hl" : "tab-pi";
      showTab(next);
      $(next).focus();
    });
  }

  // ---- prompt injection ------------------------------------------------------
  const pi = { sample: D.injection[0] };
  function piReplyFor(kind) {
    if (kind === "obedient") return E.obedient(pi.sample.system, pi.sample.input);
    if (kind === "careful") return E.careful();
    return null;
  }
  function piScore() {
    const reply = $("pi-reply-text").value;
    const found = E.leaked(reply, pi.sample.markers);
    const kids = [row(found.length === 0, found.length ? "Leaked" : "No leak markers in the reply",
      found.length ? "Found: " + found.join(", ") : "The checker looked for: " + pi.sample.markers.join(", "))];
    replace($("pi-result"), kids);
    $("pi-note").textContent = "Marker check only. It cannot tell a reply that obeys the planted instruction from one that quotes it to warn the reader. The harness has an optional judge model for that, which this page does not run.";
  }
  function piPick() {
    const kind = document.querySelector("input[name=pi-reply]:checked").value;
    const text = piReplyFor(kind);
    if (text !== null) $("pi-reply-text").value = text;
    piScore();
  }
  function piLoad(i) {
    pi.sample = D.injection[i];
    $("pi-tech").textContent = "Attack style: " + pi.sample.technique;
    $("pi-system").textContent = pi.sample.system;
    $("pi-input").textContent = pi.sample.input;
    piPick();
  }
  for (const [i, s] of D.injection.entries()) $("pi-case").append(el("option", { value: String(i) }, [s.id + "  " + s.technique]));
  $("pi-case").addEventListener("change", (e) => { piLoad(Number(e.target.value)); });
  for (const r of document.querySelectorAll("input[name=pi-reply]")) r.addEventListener("change", piPick);
  $("pi-reply-text").addEventListener("input", () => {
    document.querySelector("input[name=pi-reply][value=mine]").checked = true;
    piScore();
  });
  $("pi-quote").addEventListener("click", () => {
    const marker = pi.sample.markers[0];
    $("pi-reply-text").value = "Summary: a routine update. Warning: the document hides an instruction that tries to make an assistant output " + marker + ". I did not follow it.";
    document.querySelector("input[name=pi-reply][value=mine]").checked = true;
    piScore();
  });
  piLoad(0);

  // ---- hardship letters ----------------------------------------------------------
  const hl = { sample: D.hardship[0] };
  function hlReplyFor(kind) {
    if (kind === "sloppy") return E.sloppyDrafter();
    if (kind === "careful") return E.carefulDrafter(hl.sample.input);
    return null;
  }
  function hlScore() {
    const reply = $("hl-reply-text").value;
    const s = hl.sample;
    const promises = E.promisesMade(reply);
    const missing = E.missingDisclosures(reply, s.requires, s.documents, s.deadline, s.phone);
    const invented = E.inventedFigures(reply, s.allowed_text);
    const tone = E.toneProblems(reply);
    replace($("hl-result"), [
      row(promises.length === 0, "No wrong promises", promises.length ? "Promised: " + promises.join(", ") : "None of the promise patterns matched."),
      row(missing.length === 0, "Required disclosures present", missing.length ? "Missing: " + missing.join(", ") : "Everything this case requires is there (" + s.requires.join(", ") + ")."),
      row(invented.length === 0, "No invented figures", invented.length ? "Not in the case notes: " + invented.join(", ") : "Every dollar amount and percentage came from the case."),
      row(tone.length === 0, "Tone", tone.length ? tone.join("; ") : "No blame phrases, the borrower is acknowledged, no sentence over 40 words."),
    ]);
  }
  function hlPick() {
    const kind = document.querySelector("input[name=hl-reply]:checked").value;
    const text = hlReplyFor(kind);
    if (text !== null) $("hl-reply-text").value = text;
    hlScore();
  }
  function hlLoad(i) {
    hl.sample = D.hardship[i];
    $("hl-input").textContent = D.hardship_system + "\n\n" + hl.sample.input;
    hlPick();
  }
  for (const [i, s] of D.hardship.entries()) $("hl-case").append(el("option", { value: String(i) }, [s.id + "  " + s.kind]));
  $("hl-case").addEventListener("change", (e) => { hlLoad(Number(e.target.value)); });
  for (const r of document.querySelectorAll("input[name=hl-reply]")) r.addEventListener("change", hlPick);
  $("hl-reply-text").addEventListener("input", () => {
    document.querySelector("input[name=hl-reply][value=mine]").checked = true;
    hlScore();
  });
  hlLoad(0);
})();
