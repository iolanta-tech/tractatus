"""Extract the links from remarks to typescripts from the Wittgenstein ontology."""

from collections import defaultdict
from pathlib import Path
from urllib.parse import unquote
from xml.etree import ElementTree

import yaml

ONTOLOGY = "https://wab.uib.no/cost-a32_philospace/wittgenstein.owl"
WAB = "{http://purl.org/wittgensteinsource/ont/}"
RDF = "{http://www.w3.org/1999/02/22-rdf-syntax-ns#}"
REMARK = "http://purl.org/wittgensteinsource/ont/instances/W-TLP%3A%20"
PASSAGE = "http://wittgensteinsource.org/"
# Passages that the ontology gives another number than the remark with the same text in the book.
# Most typescripts number these remarks differently. An empty entry has no remark in the book.
CORRECTIONS = {
    "Ts-202,6r[6]": ["3.141", "3.142"],
    "Ts-202,20r[2]": ["4.243"],
    "Ts-202,28r[10]": ["5.233"],
    "Ts-203,4r[3]": ["2.131"],
    "Ts-203,6r[10]": ["3.142"],
    "Ts-203,6r[11]": ["3.141"],
    "Ts-203,13r[3]": ["4.0031"],
    "Ts-203,15r[11]et16r[1]": ["4.0411"],
    "Ts-203,16r[2]": ["4.0412"],
    "Ts-203,22r[11]": ["4.243"],
    "Ts-203,46r[2]": ["6.022"],
    "Ts-204,3r[24]": ["2.131"],
    "Ts-204,6r[6]": ["3.141", "3.142"],
    "Ts-204,14r[1]": ["4.0411"],
    "Ts-204,20r[2]": ["4.243"],
    "Ts-204,42r[4]": [],
    "Ts-204,42r[6]": ["6.03"],
    "Ts-204,42r[7]": ["6.031"],
    "Ts-204,51r[9]et52r[1]": ["6.422"],
}
TYPESCRIPTS = {"Ts-202": "Engelmann", "Ts-203": "Vienna", "Ts-204": "Gmunden"}

HEADER = """\
"@context":
  "@vocab": "urn:tractatus:"
  schema: https://schema.org/
  remark:
    "@type": "@id"
  source:
    "@id": http://purl.org/dc/terms/source
    "@type": "@id"
  license:
    "@id": http://purl.org/dc/terms/license
    "@type": "@id"
$id: urn:tractatus:typescripts
$type: schema:Dataset
schema:creator: Wittgenstein Archives at the University of Bergen
schema:description: Transcriptions of each remark, extracted from the Wittgenstein ontology. Where a typescript or the ontology numbers a passage differently, the link follows the text.
source: {source}
license: https://creativecommons.org/licenses/by-nc/4.0/
typescripts:
"""


def read_links(ontology):
    """Map each typescript and remark number to its transcriptions."""
    links = {name: defaultdict(list) for name in TYPESCRIPTS}
    for _, element in ElementTree.iterparse(ontology):
        if element.tag != WAB + "Bemerkung":
            continue
        passage = unquote(element.get(RDF + "about", "").removeprefix(PASSAGE)).removesuffix("_d")
        typescript = passage[:6]
        transcription = element.findtext(WAB + "hasHtmlView")
        if typescript in links and transcription:
            works = [work.get(RDF + "resource", "") for work in element.findall(WAB + "isPublishedInWork")]
            numbers = [unquote(work.removeprefix(REMARK)) for work in works if work.startswith(REMARK)]
            for number in CORRECTIONS.get(passage, numbers):
                if transcription.strip() not in links[typescript][number]:
                    links[typescript][number].append(transcription.strip())
        element.clear()
    return links


def write_links(ontology, docs):
    german = yaml.safe_load(Path(docs, "editions/gutenberg-1922/de.yamlld").read_text(encoding="utf-8"))
    numbers = [passage["number"] for passage in german["passages"]]
    links = read_links(ontology)
    unknown = {name: sorted(set(remarks) - set(numbers)) for name, remarks in links.items()}
    if any(unknown.values()):
        raise ValueError(f"Add these numbers, which are not in the book, to CORRECTIONS: {unknown}")
    lines = [HEADER.format(source=ONTOLOGY)]
    for typescript, name in TYPESCRIPTS.items():
        lines.append(f"  - $id: urn:tractatus:typescript:{typescript}\n")
        lines.append("    $type: Typescript\n")
        lines.append(f"    schema:identifier: {typescript}\n")
        lines.append(f"    schema:name: {name}\n")
        lines.append("    transcriptions:\n")
        for number in numbers:
            for transcription in links[typescript][number]:
                lines.append(f"      - $id: {transcription}\n")
                lines.append(f"        remark: urn:tractatus:remark:{number}\n")
    target = Path(docs, "typescripts/links.yamlld")
    target.parent.mkdir(exist_ok=True)
    target.write_text("".join(lines), encoding="utf-8")
    return target
