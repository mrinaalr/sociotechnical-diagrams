"""Validate each diagram graph with pySHACL under RDFS inference.

UCO 1.5.0 + CASE 1.5.0 shapes, then all CAC 3.1.0 module shapes.
Usage: python validate.py VENDOR_DIR rdf/
VENDOR_DIR is CaseLinker's ontology/vendor (pinned UCO, CASE, CAC).
"""
import glob, sys
from collections import Counter
import pyshacl
from rdflib import Graph, Namespace

SH = Namespace("http://www.w3.org/ns/shacl#")
vendor, rdfdir = sys.argv[1], sys.argv[2]
uco_case = Graph()
for f in glob.glob(f"{vendor}/uco-1.5.0/**/*.ttl", recursive=True) + glob.glob(f"{vendor}/case-1.5.0/*.ttl"):
    uco_case.parse(f)
cac_shapes, ont = Graph(), Graph()
for f in glob.glob(f"{vendor}/cac-3.1.0/*.ttl"):
    (cac_shapes if f.endswith("-shapes.ttl") else ont).parse(f)
ont += uco_case
# drop SPARQL constraints that cannot be prepared (undeclared prefixes, syntax),
# as CaseLinker's ontology/pipeline/shacl_validation.py does
from rdflib.plugins.sparql import prepareQuery
removed = 0
for shape, c in list(cac_shapes.subject_objects(SH.sparql)):
    q = cac_shapes.value(c, SH.select) or cac_shapes.value(c, SH.ask)
    if q is None:
        continue
    pre = {str(cac_shapes.value(d, SH.prefix)): str(cac_shapes.value(d, SH.namespace))
           for pd in cac_shapes.objects(c, SH.prefixes) for d in cac_shapes.objects(pd, SH.declare)}
    try:
        prepareQuery("".join(f"PREFIX {k}: <{u}>\n" for k, u in pre.items()) + str(q).replace("$this", "?this"))
    except Exception:
        cac_shapes.remove((shape, SH.sparql, c)); removed += 1
print(f"CAC SPARQL constraints removed as unpreparable: {removed}")
vocab = Graph().parse(f"{rdfdir}/vocabulary.ttl")
for path in sorted(glob.glob(f"{rdfdir}/d*.ttl")):
    g = Graph().parse(path) + vocab
    ok1, rep1, _ = pyshacl.validate(g, shacl_graph=uco_case, ont_graph=ont + vocab, inference="rdfs")
    ok2, rep, _ = pyshacl.validate(g, shacl_graph=cac_shapes, ont_graph=ont + vocab, inference="rdfs")
    msgs = Counter(str(m) for m in rep.objects(None, SH.resultMessage))
    print(f"{path.split('/')[-1]}: {len(Graph().parse(path))} triples, UCO+CASE conforms={ok1}, CAC conforms={ok2}")
    for m in sorted(set(str(x) for x in rep1.objects(None, SH.resultMessage))):
        print(f"    UCO/CASE: {m}")
    for m, c in sorted(msgs.items()):
        print(f"    {c} x {m}")
