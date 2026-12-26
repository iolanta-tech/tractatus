---
icon: material/database-search-outline
hide: [toc]
---

# :material-database-search-outline: Reuse

This site is built from a [knowledge graph](https://www.w3.org/TR/rdf11-concepts/) that you can download & query. It holds each edition of the book, remark by remark, & an index of German terms with their translations. [Sources](decisions/use-published-editions.md) lists the origin & reuse terms of each edition.

You need [:simple-claude: Claude Code](https://code.claude.com/docs/en/setup), [:simple-git: Git](https://git-scm.com/) & [:simple-nodedotjs: Node.js](https://nodejs.org/). Claude installs [`sparqld`](https://sparqld.iolanta.tech/), the program that answers the queries, & asks first if it must also install [:simple-rust: Rust](https://rustup.rs/).

## :material-chat-outline: A recorded conversation

Start `claude` in the folder where you keep projects, & send this message:

{{ agent_turn("query-the-book", "1-set-up") }}

Leave Claude with `/exit`, & start it in the new folder. Only a new session finds the query tool.

```sh
cd tractatus && claude
```

You can skip the check that Claude suggests. Ask your question:

{{ agent_turn("query-the-book", "2-ask") }}

Claude wrote the answers. Compare them with the text: [5.5561](../index.md?edition=german&compare=ogden-ramsey#5.5561), [5.64](../index.md?edition=german&compare=ogden-ramsey#5.64).

You can also [use another coding agent](https://sparqld.iolanta.tech/reference/agents/) or [query without an agent](https://sparqld.iolanta.tech/quickstart/cli/).
