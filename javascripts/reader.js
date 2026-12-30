// The illustrated page has the reading edition only: no comparison, and no terms.
(() => {
  const primary = document.querySelector("#reading-edition");
  if (!primary) return;
  const header = document.querySelector(".md-header");
  const controls = header.querySelector(".reader-controls");
  const secondary = document.querySelector("#comparison-edition") ?? document.createElement("select");
  const termClear = document.querySelector("#term-clear");
  const termStatus = document.querySelector("#term-status");
  const copyStatus = document.querySelector("#copy-status");
  const termHint = document.querySelector("#term-hint");
  const copyLink = document.querySelector("#copy-link")?.content.firstElementChild;
  const article = document.querySelector("article");
  const remarks = Array.from(document.querySelectorAll("[data-remark]"));
  const credits = document.querySelector(".edition-metadata");
  const download = document.querySelector("#download-book");
  const available = new Set(Array.from(primary.options, option => option.value));
  const terms = JSON.parse(controls.dataset.terms ?? "{}");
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
  let active = "";

  function updateTerm() {
    if (!termClear) return;
    const { words: examples } = terms.wirklichkeit;
    const example = examples[primary.value] ?? examples[secondary.value];
    termHint.hidden = !example;
    if (example) termHint.querySelector("span").textContent = example.label;
    const term = terms[active];
    termClear.hidden = !term;
    if (term) {
      const { german, numbers, words } = term;
      const label = `${german} (${numbers.length})`;
      const word = words[primary.value]?.label ?? german;
      const spoken = word === german ? label : `${word} · ${label}`;
      termClear.firstElementChild.textContent = label;
      termClear.setAttribute("aria-label", `${spoken}: show all remarks`);
      termStatus.textContent = `Remarks with ${spoken}`;
    } else if (termStatus.textContent) {
      termStatus.textContent = "All remarks";
    }
  }

  function termPattern({ forms, exclude }) {
    // Consume longer terms first: "atomic fact" is not an occurrence of "fact".
    const either = words => words.join("|").replaceAll(" ", "\\s+");
    const longer = exclude.length ? `${either(exclude)}|` : "";
    return new RegExp(`(?<![\\p{L}\\p{N}])(?:${longer}(${either(forms)}))(?![\\p{L}\\p{N}])`, "giu");
  }

  function* termRanges(node, pattern) {
    for (const match of node.data.matchAll(pattern)) {
      if (!match[1]) continue;
      const range = new Range();
      range.setStart(node, match.index);
      range.setEnd(node, match.index + match[0].length);
      yield range;
    }
  }

  function highlight(passage, pattern, ranges) {
    const walker = document.createTreeWalker(passage, NodeFilter.SHOW_TEXT);
    for (let node; (node = walker.nextNode());) ranges.push(...termRanges(node, pattern));
  }

  const patterns = Object.fromEntries(Object.entries(terms).map(([slug, { words }]) =>
    [slug, Object.fromEntries(Object.entries(words).map(([edition, entry]) => [edition, termPattern(entry)]))]));

  // A word leads to a term only where the German remark has the term, so the
  // remark that the reader comes from is always among the results. The longest
  // term wins: "pictorial form" leads to its own remarks, not to those of "form".
  function termAt({ target, clientX: x, clientY: y }) {
    const passage = target.closest?.(".passage");
    if (!passage || target.closest("a, math")) return null;
    let node;
    if (document.caretPositionFromPoint) node = document.caretPositionFromPoint(x, y)?.offsetNode;
    else node = document.caretRangeFromPoint?.(x, y)?.startContainer;
    if (node?.nodeType !== Node.TEXT_NODE || !passage.contains(node)) return null;
    const remark = passage.closest("[data-remark]");
    let found = null;
    for (const [slug, { numbers }] of Object.entries(terms)) {
      const pattern = patterns[slug][passage.dataset.edition];
      if (!pattern || !numbers.includes(remark.id)) continue;
      for (const range of termRanges(node, pattern)) {
        const inside = Array.from(range.getClientRects()).some(box =>
          x >= box.left && x <= box.right && y >= box.top && y <= box.bottom);
        if (inside && !(found?.range.toString().length >= range.toString().length)) found = { slug, remark, range };
      }
    }
    return found?.slug === active ? null : found;
  }

  function markUnderPointer(range) {
    article.classList.toggle("over-term", !!range);
    if (!CSS.highlights) return;
    if (range) CSS.highlights.set("term-under-pointer", new Highlight(range));
    else CSS.highlights.delete("term-under-pointer");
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
    if (selected !== undefined) active = Object.hasOwn(terms, selected) ? selected : "";
    if (primary.value === secondary.value) secondary.value = "";
    for (const credit of credits.children) {
      credit.hidden = ![primary.value, secondary.value].includes(credit.dataset.edition);
    }
    const firstCredit = credits.querySelector(`[data-edition="${primary.value}"]`);
    if (firstCredit && firstCredit !== credits.firstElementChild) credits.prepend(firstCredit);
    if (download) download.href = new URL(`tractatus-${primary.value}.pdf`, download.href).href;
    for (const option of secondary.options) option.disabled = option.value === primary.value;
    const target = document.getElementById(location.hash.slice(1))?.closest("[data-remark]");
    if (selected && target && active && !terms[active].numbers.includes(target.id)) active = "";
    updateTerm();
    markUnderPointer(null);
    article.style.paddingBottom = "";
    const term = terms[active];
    const matches = term && new Set(term.numbers);
    const context = new URLSearchParams();
    setEditions(context);
    const contextPrefix = term ? "?" + context : "";
    const ranges = [];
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
      remark.style.paddingTop = "";
      const number = remark.querySelector(".remark-number");
      number.setAttribute("aria-label", term ? `Read ${remark.id} in context` : `Remark ${remark.id}`);
      number.href = contextPrefix + "#" + remark.id;
      // The results can leave out the remark that a passage refers to, so its link opens the full text.
      for (const link of remark.querySelectorAll(".remark-reference")) link.href = contextPrefix + "#" + link.textContent;
      if (term && !remark.hidden && !remark.querySelector(".copy-link")) {
        const button = copyLink.cloneNode(true);
        button.setAttribute("aria-label", `Copy link to ${remark.id} in these results`);
        number.after(button);
      }
      if (term && !remark.hidden && CSS.highlights) {
        for (const passage of [first, second]) {
          const pattern = patterns[active][passage?.dataset.edition];
          if (pattern) highlight(passage, pattern, ranges);
        }
      }
    }
    if (CSS.highlights) CSS.highlights.set("term", new Highlight(...ranges));
    document.querySelector(".md-main").classList.toggle("filtered", !!term);
    if (!term) updateOutline();
    article.classList.toggle("comparing", !!secondary.value);
  }

  // Measure from the header, which grows on a phone when a term is active.
  const offsetOf = remark => remark.querySelector(".remark-number").getBoundingClientRect().top -
    header.getBoundingClientRect().bottom;

  function currentPlace() {
    const edge = header.getBoundingClientRect().bottom;
    const origin = document.getElementById(history.state?.remark);
    if (origin && !origin.hidden) {
      const { top, bottom } = origin.getBoundingClientRect();
      if (bottom > edge && top < innerHeight) return { remark: origin.id, offset: offsetOf(origin) };
    }
    if (credits.getBoundingClientRect().bottom >= edge) return null;
    const remark = remarks.find(row => !row.hidden && row.getBoundingClientRect().bottom > edge);
    return remark ? { remark: remark.id, offset: offsetOf(remark) } : null;
  }

  function restorePlace({ remark: id, offset }) {
    const remark = document.getElementById(id);
    if (!remark || remark.hidden) return false;
    const first = remarks.find(row => !row.hidden);
    first.style.paddingTop = article.style.paddingBottom = "";
    const scroll = () => {
      window.scrollBy({ top: offsetOf(remark) - offset, behavior: "instant" });
      return offsetOf(remark) - offset;
    };
    // The filtered page can be too short to scroll that far; add the missing space.
    const missing = scroll();
    if (missing < -1) first.style.paddingTop = `${-missing}px`;
    else if (missing > 1) article.style.paddingBottom = `${missing}px`;
    if (Math.abs(missing) > 1) scroll();
    return true;
  }

  function follow(slug, place = currentPlace()) {
    history.replaceState(place, "");
    active = slug;
    render();
    save("term", place);
    if (place) restorePlace(place);
  }

  function save(changed, place = null) {
    const url = new URL(location.href);
    setEditions(url.searchParams);
    if (active) url.searchParams.set("term", active);
    else url.searchParams.delete("term");
    if (changed === "term" && place) url.hash = place.remark;
    if ((changed === "term" && !place) || document.getElementById(url.hash.slice(1))?.hidden) url.hash = "";
    if (changed === "term" || changed === secondary) history.pushState(place, "", url);
    else history.replaceState(history.state, "", url);
    try {
      localStorage.setItem(key, JSON.stringify([primary.value]));
    } catch { /* Keep the selection for this page only. */ }
  }

  function change(event) {
    const place = currentPlace();
    history.replaceState(place, "");
    render();
    save(event.target, place);
    if (place) restorePlace(place);
  }

  let pendingClick;
  article.addEventListener("click", event => {
    clearTimeout(pendingClick);
    if (event.button || event.ctrlKey || event.metaKey || event.shiftKey || event.altKey) return;
    if (event.detail > 1 || !getSelection().isCollapsed) return;
    const found = termAt(event);
    if (!found) return;
    // A double click selects the word, so wait for a possible second click.
    pendingClick = setTimeout(() => {
      if (getSelection().isCollapsed) {
        follow(found.slug, { remark: found.remark.id, offset: offsetOf(found.remark) });
      }
    }, event.pointerType === "touch" ? 0 : 250);
  });
  article.addEventListener("pointermove", event => {
    if (event.pointerType !== "touch") markUnderPointer(event.buttons ? null : termAt(event)?.range);
  });
  article.addEventListener("pointerleave", () => markUnderPointer(null));

  async function copyResultLink(remark) {
    const url = new URL(location.href);
    setEditions(url.searchParams);
    url.searchParams.set("term", active);
    url.hash = remark.id;
    let message = `Copied the link to ${remark.id}`;
    try {
      await navigator.clipboard.writeText(url.href);
    } catch {
      message = "The browser did not allow copying";
    }
    copyStatus.textContent = message;
    window.alert$?.next(message);
  }

  article.addEventListener("click", event => {
    if (!active) return;
    const remark = event.target.closest("[data-remark]");
    if (event.target.closest(".copy-link")) {
      copyResultLink(remark);
    } else if (event.target.closest(".remark-number")) {
      // A modified click opens the link in another tab or window.
      if (event.button || event.ctrlKey || event.metaKey || event.shiftKey || event.altKey) return;
      event.preventDefault();
      follow("", { remark: remark.id, offset: offsetOf(remark) });
    }
  });

  termClear?.addEventListener("click", () => {
    follow("");
    const remark = document.getElementById(history.state?.remark) ?? remarks[0];
    remark.querySelector(".remark-number").focus({ preventScroll: true });
  });

  // Links and Back leave an entry without notice, so keep its place up to date.
  let pendingScroll;
  window.addEventListener("scroll", () => {
    clearTimeout(pendingScroll);
    pendingScroll = setTimeout(() => history.replaceState(currentPlace(), ""), 150);
  }, { passive: true });

  window.addEventListener("popstate", event => {
    const params = new URL(location.href).searchParams;
    const term = params.get("term") || "";
    const edition = params.get("edition");
    let compare = params.get("compare") || "";
    // Back does not undo the choice of a reading edition; save() updates the entry.
    // If the reader now reads the entry's comparison, compare it with the entry's edition.
    if (compare === primary.value) compare = edition;
    if (edition !== primary.value || compare !== secondary.value || term !== active) {
      secondary.value = available.has(compare) ? compare : "";
      render(term);
      save();
      if (event.state?.remark) {
        restorePlace(event.state);
        // The browser restores its own scroll position after this event.
        requestAnimationFrame(() => restorePlace(event.state));
      }
    }
  });
  render(initial.get("term"));
  // The address always names the edition, so a copied link opens the same one.
  save();
  controls.addEventListener("change", change);
})();
