"""PROV-O binding for sociotechnical diagrams.

Symbols with no PROV class are listed in GAPS; they are not invented here.
"""
from __future__ import annotations

import uuid

from fdiagrams import DATA, Diagram, FD

GAPS = ["loop", "cut", "migration"]

PREFIXES = f"""@prefix rdf: <http://www.w3.org/1999/02/22-rdf-syntax-ns#> .
@prefix rdfs: <http://www.w3.org/2000/01/rdf-schema#> .
@prefix xsd: <http://www.w3.org/2001/XMLSchema#> .
@prefix prov: <http://www.w3.org/ns/prov#> .
@prefix fd: <{FD}> .
"""


def _slug(s: str) -> str:
    return s.replace(" ", "-")


def to_rdf(d: Diagram) -> str:
    k = f"{DATA}{d.name.lower()}/"
    n = lambda s: f"<{k}{_slug(str(s))}-{uuid.uuid5(uuid.NAMESPACE_URL, k + str(s))}>"
    out = [PREFIXES, f"# {d.name} (PROV-O). Times are ordinal: the diagram fixes order, not dates.\n"]
    out += [
        f'{n("role-source")} a prov:Role ; rdfs:label "source" .',
        f'{n("role-target")} a prov:Role ; rdfs:label "target" .',
        f'{n("role-platform")} a prov:Role ; rdfs:label "platform" .',
    ]
    line_class = {"actor": "prov:Person", "organization": "prov:Organization", "system": "prov:SoftwareAgent"}
    for ln, typ in d.lines.items():
        out.append(f"{n(ln)} a {line_class[typ]} .")
    regions = dict.fromkeys(r for seq in d.regions.values() for r, _, _ in seq)
    for r in regions:
        out.append(f"{n('region-' + r)} a prov:SoftwareAgent ;\n"
                   f'    rdfs:label "{r}" .')
    order = {e.t: i + 1 for i, e in enumerate(sorted(d.events, key=lambda x: x.t))}
    stamp = lambda t: f'"2026-01-01T00:00:{order[t]:02d}Z"^^xsd:dateTime'
    for cap in dict.fromkeys(e.cap for e in d.events):
        out.append(f"{n('cap-' + cap)} a prov:Entity ;\n"
                   f'    rdfs:label "{cap}" .')
    for e in d.events:
        ev = n(f"e{e.t}")
        assoc_a = n(f"assoc-{e.t}-a")
        assoc_b = n(f"assoc-{e.t}-b")
        assoc_r = n(f"assoc-{e.t}-region")
        lines = [
            f"{ev} a prov:Activity ;",
            f"    prov:startedAtTime {stamp(e.t)} ;",
            f"    prov:used {n('cap-' + e.cap)} ;",
            f"    prov:qualifiedAssociation {assoc_a}, {assoc_b}, {assoc_r} .",
            f"{assoc_a} a prov:Association ;",
            f"    prov:agent {n(e.a)} ;",
            f"    prov:hadRole {n('role-source')} .",
            f"{assoc_b} a prov:Association ;",
            f"    prov:agent {n(e.b)} ;",
            f"    prov:hadRole {n('role-target')} .",
            f"{assoc_r} a prov:Association ;",
            f"    prov:agent {n('region-' + e.region)} ;",
            f"    prov:hadRole {n('role-platform')} .",
        ]
        if e.kind == "transfer":
            content = n(f"content-{e.t}")
            lines[2] = f"    prov:used {n('cap-' + e.cap)}, {content} ;"
            lines.append(f"{content} a prov:Entity .")
        out.append("\n".join(lines))
    return "\n".join(dict.fromkeys(out)) + "\n"
