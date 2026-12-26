(() => {
  const primary = document.querySelector("#reading-edition");
  if (!primary) return;
  const controls = document.querySelector(".reader-controls");
  const secondary = document.querySelector("#comparison-edition");
  const filter = document.querySelector("#term-filter");
  const remarks = Array.from(document.querySelectorAll("[data-remark]"));
  const credits = document.querySelector(".edition-metadata");
  const preferred = primary.options[0].value;
  const available = new Set(Array.from(primary.options, option => option.value));
  const terms = JSON.parse(controls.dataset.terms);
  const key = "tractatus.editions";
  try {
    const [first] = JSON.parse(localStorage.getItem(key) || "[]");
    if (available.has(first)) primary.value = first;
  } catch { /* Reading also works when storage is disabled. */ }
  const initial = new URL(location.href).searchParams;
  const requested = initial.get("edition");
  if (available.has(requested)) primary.value = requested;
  const comparison = initial.get("compare");
  secondary.value = available.has(comparison) ? comparison : "";
  controls.hidden = false;

  function updateTerms(selected) {
    const entries = Object.entries(terms).map(([slug, { german, numbers, words }]) => {
      const label = words[primary.value]?.label ?? german;
      return [slug, `${label === german ? german : `${label} · ${german}`} (${numbers.length})`];
    });
    entries.sort(([, a], [, b]) => a.localeCompare(b));
    filter.options.length = 1;
    for (const [slug, label] of entries) filter.add(new Option(label, slug));
    filter.value = Object.hasOwn(terms, selected) ? selected : "";
  }

  function termPattern({ forms, exclude }) {
    // Consume longer terms first: "atomic fact" is not an occurrence of "fact".
    const either = words => words.join("|").replaceAll(" ", "\\s+");
    const longer = exclude.length ? `${either(exclude)}|` : "";
    return new RegExp(`(?<![\\p{L}\\p{N}])(?:${longer}(${either(forms)}))(?![\\p{L}\\p{N}])`, "giu");
  }

  function highlight(passage, pattern, ranges) {
    const walker = document.createTreeWalker(passage, NodeFilter.SHOW_TEXT);
    for (let node; (node = walker.nextNode());) {
      for (const match of node.data.matchAll(pattern)) {
        if (!match[1]) continue;
        const range = new Range();
        range.setStart(node, match.index);
        range.setEnd(node, match.index + match[0].length);
        ranges.push(range);
      }
    }
  }

  function updateOutline() {
    for (const link of document.querySelectorAll(".md-nav--secondary a[href^='#']")) {
      const number = link.hash.slice(1);
      const passage = document.getElementById(number)?.querySelector(".passage:not([hidden]):not(.secondary)");
      const words = passage?.classList.contains("missing-passage") ? null : passage?.textContent.match(/[\p{L}\p{M}\p{N}’'-]+/gu);
      link.querySelector(".md-ellipsis").textContent =
        words ? number + " " + words.slice(0, 2).join(" ") + "…" : number;
    }
  }

  function setEditions(params) {
    params.set("edition", primary.value);
    if (secondary.value) params.set("compare", secondary.value);
    else params.delete("compare");
  }

  function render(selected) {
    updateTerms(selected ?? filter.value);
    if (primary.value === secondary.value) secondary.value = "";
    for (const credit of credits.children) {
      credit.hidden = ![primary.value, secondary.value].includes(credit.dataset.edition);
    }
    const firstCredit = credits.querySelector(`[data-edition="${primary.value}"]`);
    if (firstCredit && firstCredit !== credits.firstElementChild) credits.prepend(firstCredit);
    for (const option of secondary.options) option.disabled = option.value === primary.value;
    const target = document.getElementById(location.hash.slice(1))?.closest("[data-remark]");
    if (selected && target && filter.value &&
        !terms[filter.value].numbers.includes(target.id)) {
      filter.value = "";
    }
    const term = terms[filter.value];
    const matches = term && new Set(term.numbers);
    const context = new URLSearchParams();
    setEditions(context);
    const contextPrefix = term ? "?" + context : "";
    const ranges = [];
    const patterns = new Map(Object.entries(term?.words ?? {})
      .map(([edition, words]) => [edition, termPattern(words)]));
    for (const remark of remarks) {
      const passages = Array.from(remark.querySelectorAll(".passage"));
      const find = value => passages.find(passage => passage.dataset.edition === value);
      const first = find(primary.value);
      const second = find(secondary.value);
      if (second && (first.compareDocumentPosition(second) & Node.DOCUMENT_POSITION_PRECEDING)) {
        first.after(second);
      }
      for (const passage of passages) {
        passage.hidden = passage !== first && passage !== second;
        passage.classList.toggle("secondary", passage === second && passage !== first);
      }
      remark.hidden = !!matches && !matches.has(remark.id);
      const number = remark.querySelector(".remark-number");
      number.setAttribute("aria-label", term ? `Read ${remark.id} in context` : `Remark ${remark.id}`);
      number.href = contextPrefix + "#" + remark.id;
      if (term && !remark.hidden && CSS.highlights) {
        for (const passage of [first, second]) {
          const pattern = patterns.get(passage?.dataset.edition);
          if (pattern) highlight(passage, pattern, ranges);
        }
      }
    }
    if (CSS.highlights) CSS.highlights.set("term", new Highlight(...ranges));
    document.querySelector(".md-main").classList.toggle("filtered", !!term);
    if (!term) updateOutline();
    document.querySelector("article").classList.toggle("comparing", !!secondary.value);
  }

  function save(changed) {
    const url = new URL(location.href);
    setEditions(url.searchParams);
    if (filter.value) url.searchParams.set("term", filter.value);
    else url.searchParams.delete("term");
    if (changed === filter || document.getElementById(url.hash.slice(1))?.hidden) url.hash = "";
    if (changed === filter || changed === secondary) history.pushState(null, "", url);
    else history.replaceState(history.state, "", url);
    try {
      localStorage.setItem(key, JSON.stringify([primary.value]));
    } catch { /* Keep the selection for this page only. */ }
  }

  function change(event) {
    const edge = controls.getBoundingClientRect().bottom;
    const anchor = credits.getBoundingClientRect().bottom < edge
      ? remarks.find(row => !row.hidden && row.getBoundingClientRect().bottom > edge)
      : null;
    const offset = anchor?.getBoundingClientRect().top;
    const selecting = event.target === filter;
    render();
    save(event.target);
    if ((selecting && filter.value) || anchor?.hidden) {
      remarks.find(row => !row.hidden)?.scrollIntoView();
    } else if (anchor) {
      window.scrollBy(0, anchor.getBoundingClientRect().top - offset);
    }
  }

  window.addEventListener("popstate", () => {
    const params = new URL(location.href).searchParams;
    const edition = params.get("edition") || preferred;
    const term = params.get("term") || "";
    const compare = params.get("compare") || "";
    if (available.has(edition) && (edition !== primary.value ||
        compare !== (secondary.value || "") || term !== (filter.value || ""))) {
      primary.value = edition;
      secondary.value = available.has(compare) ? compare : "";
      render(term);
      save();
    }
  });
  render(initial.get("term"));
  if (initial.has("term") || initial.has("compare") || requested || primary.value !== preferred) save();
  controls.addEventListener("change", change);
})();
