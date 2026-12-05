# Roadmap model

Roadmap items are YAML-LD documents under `docs/project/roadmap/`. The
registered context `urn:tractatus:roadmap` uses Process Model `pm:Task` and
`pm:Goal`, `rdfs:label` titles, and `pm:status` IBIS states. Task identifiers
use `urn:tractatus:task:`. The `blockedBy` alias expresses the inverse of
`urn:tractatus:vocabulary:blocks`, from each blocker to the blocked item.
The `pm:` prefix expands to `https://vocab.methodandstructure.com/process-model#`;
`ibis:` expands to `https://vocab.methodandstructure.com/ibis#`.
Statuses are `urn:roadmap:status:open`, `urn:roadmap:status:closed`, and
`urn:roadmap:status:cancelled`.

Use the sparqld MCP configured by `sparqld.toml` to check catalog load errors.
Run `docs/project/roadmap/audit.rq` and resolve every reported cycle or
conflicting status before selecting work. Run `docs/project/roadmap/next.rq`
to find tasks with no status or an open status. Each recorded blocker must
have a closed status and no conflicting status. Inspect task records and
dependencies before recommending work.

The roadmap page renders `docs/project/roadmap/tasks.rq` with
`roadmap_mermaid`. No external refresh is configured.
