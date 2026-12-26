---
icon: material/file-document-multiple-outline
hide:
  - toc
---

# :material-file-document-multiple-outline: Sources

The files saved for this project, with their origins & reuse terms.

| Saved file | Origin | Reuse terms |
| --- | --- | --- |
{% for source in source_files() -%}
| [{{ source["$id"] }}](../sources/{{ source["$id"] }}) | [{{ source["source"].split("/")[2] }}]({{ source["source"] }}) | {% if source.license %}[{{ "CC BY-SA 4.0" if "/by-sa/" in source.license else "CC BY 4.0" }}]({{ source.license }}){% if source["dcterms:rights"] %}. {% endif %}{% endif %}{{ source["dcterms:rights"] or "" }} |
{% endfor %}
