# Reading the Tractatus

Use the tractatus sparqld MCP server with the project’s `sparqld.toml`.
Run the files in `docs/queries/` as read-only SPARQL.

1. Start with `remark.rq`. Change the quoted number in VALUES to the requested
   remark. Preserve zeros. Identify the language and edition from the passage
   IRI. For missing Pears–McGuinness text, identify the Ogden–Ramsey fallback.
2. Use `hierarchy.rq` for the numbered outline. Its result gives the closest
   existing parent by prefix. Numbering alone does not imply logical entailment.
3. Use `occurrences.rq` for word matches. To focus on a German term, insert
   `VALUES ?term { <urn:tractatus:term:Tatsache> }` inside WHERE. Compare
   the German and both translations. English “atomic fact” also matches
   “fact”. For words outside the index, search the edition graphs directly.
4. Cite the edition and remark number for each passage. Use the words of
   the selected edition. Keep explanations and interpretations out of the
   published text and graph.

Keep personal reading history and private conversations out of the site.

## Mathematical notation

Typeset every inline and displayed formula in every edition with TeX.
Preserve each edition's symbols, grouping, and line order. Keep saved sources
intact. If notation is missing, record the gap in the reader graph and link
to the source. Never supply a formula from another edition.

## Worktrees

Keep every worktree at `.worktrees/<name>` under the main checkout, on the
branch `<name>`. A `/` in the branch name becomes `-` in the directory name.
Do not use `claude` in the name. The `WorktreeCreate` hook in
`.claude/settings.json` does this for `EnterWorktree` and `claude --worktree`.
It reuses an existing branch at its current commit. For a worktree made by
hand, run this from the main checkout:

    git worktree add --no-track -b <name> .worktrees/<name> origin/main
