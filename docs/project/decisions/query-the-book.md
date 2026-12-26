---
title: Let readers query the book with a coding agent
status: decided
date: 2026-12-26
author: Anatoly Scherbakov
tags: [decision]
hide: [toc]
---

# Let readers query the book with a coding agent

{{ adr_metadata(date, status) }}

## :material-text-box-outline: Context

The site is built from a [knowledge graph](https://www.w3.org/TR/rdf11-concepts/): each edition links every passage to a numbered remark, & a term index links German words to their translations. We want to announce the site to a linked-data audience as a book they can query with [:simple-semanticweb: SPARQL](https://www.w3.org/TR/sparql11-query/), & then to readers of Wittgenstein.

Before this decision, no page explained the data or how to query it. The repository had no README, & its instructions for agents assumed a configured server. The site already served the data & query files, for example the [German text](../../editions/gutenberg-1922/de.yamlld) & [`remark.rq`](../../queries/remark.rq), but no page presented them for querying.

Three limits apply to every option:

- **The Pears–McGuinness text.** [Its reuse terms are open](use-published-editions.md). Its file is already public on the site & in the repository, but new downloads & examples should use the German & Ogden–Ramsey texts of 1922. The term index is an exception: it contains single words & phrases from Pears–McGuinness.
- **The file format.** The data is in [:simple-yaml: YAML-LD](https://www.w3.org/TR/yaml-ld-10/), with a context that [`sparqld`](https://sparqld.iolanta.tech/) finds in the served folder. Other engines need a converted copy.
- **The 1922 texts.** [Our source record](../../sources/sources.yamlld) says that they are in the public domain in the United States. It says nothing about other countries, so a new download needs a check.

### The example to show

**Where does Ogden–Ramsey say “reality” when Wittgenstein does not say *Wirklichkeit*?**

A text search finds “reality” in 27 remarks of the translation & *Wirklichkeit* in 26 remarks of the German. The reader must then compare the two lists by hand. One query compares them, because both passages link to the same remark:

```sparql
PREFIX t: <urn:tractatus:>
PREFIX term: <urn:tractatus:term:>
PREFIX schema: <https://schema.org/>

SELECT ?number ?german ?english WHERE {
  GRAPH <sparqld:terms/concordance.yamlld> {
    term:Wirklichkeit t:german ?wort ; t:ogden ?word .
  }
  GRAPH <sparqld:editions/gutenberg-1922/en.yamlld> {
    ?translation t:remark ?remark ; t:number ?number ; schema:text ?english .
  }
  GRAPH <sparqld:editions/gutenberg-1922/de.yamlld> {
    ?original t:remark ?remark ; schema:text ?german .
  }
  FILTER(CONTAINS(LCASE(?english), ?word))
  FILTER(!CONTAINS(?german, ?wort))
}
ORDER BY ?number
```

| `number` | `german` | `english` |
| --- | --- | --- |
| [5.5561](../../index.md#5.5561) | Die empirische Realität ist begrenzt durch die Gesamtheit der Gegenstände. Die Grenze zeigt sich wieder in der Gesamtheit der Elementarsätze. Die Hierarchien sind, und müssen unabhängig von der Realität sein. | Empirical reality is limited by the totality of objects. The boundary appears again in the totality of elementary propositions. The hierarchies are and must be independent of reality. |
| [5.64](../../index.md#5.64) | Hier sieht man, dass der Solipsismus, streng durchgeführt, mit dem reinen Realismus zusammenfällt. Das Ich des Solipsismus schrumpft zum ausdehnungslosen Punkt zusammen, und es bleibt die ihm koordinierte Realität. | Here we see that solipsism strictly carried out coincides with pure realism. The I in solipsism shrinks to an extensionless point and there remains the reality co-ordinated with it. |

In both remarks, the German word is *Realität*. The counts differ by one, not two, because 6.3611 has *Wirklichkeit* in German but no “reality” in Ogden–Ramsey.

`sparqld`, [Oxigraph](https://oxigraph.org/) in [:material-web: Chromium](https://www.chromium.org/) & [RDFLib](https://rdflib.readthedocs.io/) returned the same two remarks on 2026-12-26.

**A second example: which English phrase stands for different German words in the two translations?**

```sparql
PREFIX t: <urn:tractatus:>

SELECT ?phrase ?inOgden ?inPears WHERE {
  GRAPH <sparqld:terms/concordance.yamlld> {
    ?inOgden t:ogden ?phrase .
    ?inPears t:pears ?phrase .
  }
  FILTER(?inOgden != ?inPears)
}
ORDER BY ?phrase
```

| `phrase` | `inOgden` | `inPears` |
| --- | --- | --- |
| state of affairs | `urn:tractatus:term:Sachlage` | `urn:tractatus:term:Sachverhalt` |
| states of affairs | `urn:tractatus:term:Sachlage` | `urn:tractatus:term:Sachverhalt` |

This one covers only the terms of our index. It uses phrases that we indexed from Pears–McGuinness, but none of its passages.

## :material-arrow-decision-outline: Decision

Each option needs a page that shows the example with its result. The options differ in how a reader asks the next question.

<table data-adr-comparison markdown="1">
  <tr markdown="span">
    <th>Alternative</th>
    <th>Reader installs</th>
    <th>Works on a phone</th>
    <th>We build</th>
    <th>We maintain</th>
    <th>Decision</th>
  </tr>
  <tr markdown="span">
    <th class="chosen">[Coding agent with `sparqld`](https://sparqld.iolanta.tech/quickstart/agents/)</th>
    <td class="chosen">[:simple-git: Git](https://git-scm.com/), [:simple-nodedotjs: Node.js](https://nodejs.org/), [:simple-rust: Rust](https://rustup.rs/), `sparqld`, an agent</td>
    <td class="chosen">[:x:](https://sparqld.iolanta.tech/quickstart/agents/ "Needs Git, Node.js, Rust, sparqld & an agent on a computer")</td>
    <td class="chosen">Instructions, recording</td>
    <td class="chosen">Instructions, recording</td>
    <td class="chosen">:white_check_mark: Chosen</td>
  </tr>
  <tr markdown="span">
    <th class="not-selected">[:fontawesome-brands-github: `oxigraph/oxigraph`](https://github.com/oxigraph/oxigraph/tree/main/js) in the browser</th>
    <td class="not-selected">Nothing</td>
    <td class="not-selected">Expected, not tested</td>
    <td class="not-selected">Data export, query form</td>
    <td class="not-selected">Library version, export, query form</td>
    <td class="not-selected">:material-minus-circle-outline: Not selected</td>
  </tr>
  <tr markdown="span">
    <th class="not-selected">[`sparqld`](https://sparqld.iolanta.tech/quickstart/cli/) on a clone</th>
    <td class="not-selected">[:simple-git: Git](https://git-scm.com/), [:simple-rust: Rust](https://rustup.rs/), `sparqld`</td>
    <td class="not-selected">[:x:](https://sparqld.iolanta.tech/quickstart/cli/ "Needs Git, Rust & sparqld on a computer")</td>
    <td class="not-selected">Instructions</td>
    <td class="not-selected">Instructions</td>
    <td class="not-selected">:material-minus-circle-outline: Not selected</td>
  </tr>
  <tr markdown="span">
    <th class="not-selected">RDF file to download</th>
    <td class="not-selected">A SPARQL tool</td>
    <td class="not-selected">[:x:](#rdf-file-to-download "Needs a SPARQL tool")</td>
    <td class="not-selected">Data export</td>
    <td class="not-selected">Export</td>
    <td class="not-selected">:material-minus-circle-outline: Not selected</td>
  </tr>
  <tr markdown="span">
    <th class="not-selected">Hosted SPARQL endpoint</th>
    <td class="not-selected">Nothing</td>
    <td class="not-selected">With a query form</td>
    <td class="not-selected">Server, query form</td>
    <td class="not-selected">Server, cost, abuse limits</td>
    <td class="not-selected">:material-minus-circle-outline: Not selected</td>
  </tr>
</table>

### Coding agent with `sparqld`

The reader asks [:simple-claude: Claude Code](https://code.claude.com/docs/) to clone the repository, install the `sparqld` skill & set up the book as a knowledge base. The reader then starts a new session in that folder & asks questions. In [the recorded conversation](../reuse.md), Claude found both remarks & *Realität* with its own query.

- :material-plus: The reader needs no SPARQL.
- :material-plus: The agent offers to install `sparqld` & Rust ([:fontawesome-brands-github: `SKILL.md`](https://github.com/iolanta-tech/sparqld/blob/main/skills/sparqld/SKILL.md)).
- :material-plus: The reader has the data & the tool on their computer afterwards.
- :material-minus: The [skill installation](https://sparqld.iolanta.tech/quickstart/agents/) needs [:simple-nodedotjs: Node.js](https://nodejs.org/).
- :material-minus: The answer is the agent’s own, so the reader must check it against the text.
- :material-minus: The clone includes the Pears–McGuinness text, which is already public in the repository.

### Oxigraph in the browser

The page has the example in an editable box & a Run button. We tested a minimal page in Chromium: it loaded 7,516 statements (the German & Ogden–Ramsey texts & the term index) in under a second, & ran both examples.

- :material-plus: A visitor from the announcement gets an answer with one click, & can change the query.
- :material-plus: It needs only static files, so it fits [:simple-netlify: Netlify](https://www.netlify.com/) & the `gh-pages` branch.
- :material-plus: The export contains only the editions that we choose.
- :material-minus: The page downloads [a 4.4 MB library, ≈1 MB compressed](https://cdn.jsdelivr.net/npm/oxigraph@0.5.14/web_bg.wasm), & 1.5 MB of data, 0.17 MB compressed.
- :material-minus: Oxigraph does not read YAML-LD ([:fontawesome-brands-github: `README.md`](https://github.com/oxigraph/oxigraph/blob/main/js/README.md)), so the build must export the data.
- :material-minus: A slow query can freeze the page unless it runs in a [web worker](https://developer.mozilla.org/en-US/docs/Web/API/Web_Workers_API).
- :material-minus: Other programs cannot query it.
- :material-minus: A reader who does not know SPARQL can only change words in the example.

### `sparqld` on a clone

The reader clones the repository, runs `cargo install sparqld` & `sparqld http`, & sends a query file with [:simple-curl: `curl`](https://curl.se/) from a second terminal. We tested this from a new clone: all 24 source files loaded.

- :material-plus: It covers every edition & the bundled queries, & the reader can edit the data.
- :material-plus: It shows `sparqld` at work.
- :material-minus: `cargo install` compiles the program, which took 3 min 37 s on three processor cores.
- :material-minus: Few readers of Wittgenstein will do it.
- :material-minus: The clone includes the Pears–McGuinness text.

[The :simple-python: Python package `sparqld`](https://pypi.org/project/sparqld/) avoids the compilation on common systems & ran the first example 5 seconds after we started the download. It is a library without a command, so the reader needs a short script.

### RDF file to download

- :material-plus: Linked-data readers use the tools they know; RDFLib ran both examples on our export.
- :material-minus: It gives nothing to a visitor without a SPARQL tool.
- :material-minus: The file must keep the graph names, as [N-Quads](https://www.w3.org/TR/n-quads/) does, or the examples return nothing.

### Hosted SPARQL endpoint

- :material-plus: Other programs can query it, also in [federated queries](https://www.w3.org/TR/sparql11-federated-query/).
- :material-minus: A static site cannot answer queries, so we would run a second service, from [≈$2](https://docs.fly.io/about/pricing) to [$7 a month](https://render.com/pricing). Render also has [a free server](https://render.com/docs/free), but it sleeps after 15 minutes without use & takes about a minute to wake.
- :material-minus: Anyone can send an expensive query, & `sparqld` has no authentication or TLS ([:fontawesome-brands-github: `iolanta-tech/sparqld`](https://github.com/iolanta-tech/sparqld#security)).
- :material-minus: If the server stops, the announcement leads to an error.

### Not compared in detail

- [Comunica](https://comunica.dev/) also runs SPARQL in the browser & has a [public query page](https://query.comunica.dev/) that accepts a link with a query. Our test on that page gave no result within 25 seconds, probably because it could not reach a file on our computer.

### Why a coding agent

A query form on the page is only a demonstration. With the agent, a reader can reuse the data for other questions.

## :material-arrow-right-bold-outline: Consequences

- [Reuse](../reuse.md), a page under Project, shows the recorded conversation & the step between its two messages.
- The conversation is recorded from a clean start, with real answers. We record it again when `sparqld` or its skill changes.
- The guide for the reading page ([:fontawesome-brands-github: `AGENTS.md`](https://github.com/iolanta-tech/tractatus/blob/main/docs/AGENTS.md)) makes Reuse an exception, because its reader clones the repository.
- The page says where words occur & does not interpret them.
