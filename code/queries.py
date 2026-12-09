"""SPARQL over the seven diagram graphs, one named graph per diagram.

Usage: python queries.py rdf/
"""
import glob, sys
from rdflib import Dataset, Graph, URIRef

rdfdir = sys.argv[1]
ds = Dataset()
for path in sorted(glob.glob(f"{rdfdir}/d*.ttl")):
    name = path.split("/")[-1][:-4].upper()
    g = ds.graph(URIRef(f"https://github.com/mrinaalr/sociotechnical-diagrams/data/{name}"))
    g.parse(path)
    g.parse(f"{rdfdir}/vocabulary.ttl")

PRE = """PREFIX uco-action: <https://ontology.unifiedcyberontology.org/uco/action/>
PREFIX uco-core: <https://ontology.unifiedcyberontology.org/uco/core/>
PREFIX fd: <https://github.com/mrinaalr/sociotechnical-diagrams/vocabulary#>
PREFIX cacontology-platforms: <https://cacontology.projectvic.org/platforms#>
"""
QUERIES = {
    # The structural signature of misuse: a capability class that carries
    # contact in one interaction and control in a later one.
    "capability that carries contact, then control": """
SELECT ?g ?capClass WHERE { GRAPH ?g {
  ?e1 fd:propagatorKind "contact" ; uco-action:instrument ?c ; uco-action:startTime ?t1 .
  ?e2 fd:propagatorKind "control" ; uco-action:instrument ?c ; uco-action:startTime ?t2 .
  ?c a ?capClass .
  FILTER NOT EXISTS { ?c uco-core:name ?regionName }   # capabilities, not regions
  FILTER (?t2 > ?t1)
} } ORDER BY ?g""",
    # Migration followed by a transfer on the far side of the boundary.
    "transfer after migration": """
SELECT DISTINCT ?g ?toName WHERE { GRAPH ?g {
  ?m cacontology-platforms:toPlatform ?to . ?to uco-core:name ?toName .
  ?e fd:propagatorKind "transfer" ; uco-action:instrument ?to .
} } ORDER BY ?g""",
    # Interactions performed by a system line.
    "system line acting": """
SELECT DISTINCT ?g WHERE { GRAPH ?g {
  { ?e uco-core:source ?s } UNION { ?e uco-action:performer ?s }
  ?s a <https://ontology.unifiedcyberontology.org/uco/observable/Application> .
} } ORDER BY ?g""",
}
for title, q in QUERIES.items():
    print(f"== {title}")
    for row in ds.query("PREFIX rdfs: <http://www.w3.org/2000/01/rdf-schema#>\n" + PRE + q):
        print("  ", *[str(x).split("/")[-1].split("#")[-1] for x in row])
