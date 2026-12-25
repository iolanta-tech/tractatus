---
icon: material/map-marker-path
hide:
  - toc
---

# :material-map-marker-path: Roadmap

{% for task in roadmap_tasks() %}
**{{ task["status"].value | capitalize }}** · {{ task["title"].value | replace("Vitrify", "[:fontawesome-brands-github: Vitrify](https://github.com/iolanta-tech/vitrify)") }}
{% endfor %}

{{ roadmap_mermaid('docs/project/roadmap/tasks.rq') }}
