"""CASE / UCO / CAC binding for sociotechnical diagrams."""
from __future__ import annotations

import uuid

from fdiagrams import CAPABILITIES, DATA, Diagram, FD

# Regions with a CAC platform class; all others fall back to UCO.
REGION_CLASS = {
    "dating": "cacontology-platforms:OnlineDatingPlatform",
    "social": "cacontology-platforms:SocialMediaPlatform",
    "feed": "cacontology-platforms:SocialMediaPlatform",
    "platform": "cacontology-platforms:SocialMediaPlatform",
}

PREFIXES = f"""@prefix rdf: <http://www.w3.org/1999/02/22-rdf-syntax-ns#> .
@prefix rdfs: <http://www.w3.org/2000/01/rdf-schema#> .
@prefix xsd: <http://www.w3.org/2001/XMLSchema#> .
@prefix uco-core: <https://ontology.unifiedcyberontology.org/uco/core/> .
@prefix uco-action: <https://ontology.unifiedcyberontology.org/uco/action/> .
@prefix uco-identity: <https://ontology.unifiedcyberontology.org/uco/identity/> .
@prefix uco-observable: <https://ontology.unifiedcyberontology.org/uco/observable/> .
@prefix cacontology-platforms: <https://cacontology.projectvic.org/platforms#> .
@prefix cacontology-infrastructure: <https://cacontology.projectvic.org/infrastructure#> .
@prefix cacontology-synthesis: <https://cacontology.projectvic.org/synthesis#> .
@prefix fd: <{FD}> .
"""


def _slug(s: str) -> str:
    return s.replace(" ", "-")


def vocabulary_ttl() -> str:
    """New capabilities and the language's own annotation properties."""
    out = [PREFIXES]
    for cls in sorted({c for c in CAPABILITIES.values() if c.startswith("fd:")}):
        out.append(f"{cls} a rdfs:Class ; rdfs:subClassOf cacontology-platforms:PlatformAffordance .")
    out += ["fd:propagatorKind a rdf:Property ; rdfs:comment \"contact, transfer, data, or control\" .",
            "fd:repeats a rdf:Property .", "fd:cutOn a rdf:Property .", "fd:cutKind a rdf:Property ."]
    return "\n".join(out) + "\n"


def to_rdf(d: Diagram) -> str:
    k = f"{DATA}{d.name.lower()}/"
    n = lambda s: f"<{k}{_slug(str(s))}-{uuid.uuid5(uuid.NAMESPACE_URL, k + str(s))}>"
    out = [PREFIXES, f"# {d.name}. Times are ordinal: the diagram fixes order, not dates.\n"]
    for ln, typ in d.lines.items():
        out.append(f"{n(ln)} a {'uco-observable:Application' if typ == 'system' else 'uco-identity:Person'} .")
    regions = dict.fromkeys(r for seq in d.regions.values() for r, _, _ in seq)
    for r in regions:
        out.append(f"{n('region-' + r)} a {REGION_CLASS.get(r, 'uco-observable:ObservableObject')} ;\n"
                   f"    uco-core:name \"{r}\" .")
    order = {e.t: i + 1 for i, e in enumerate(sorted(d.events, key=lambda x: x.t))}
    stamp = lambda t: f"\"2026-01-01T00:00:{order[t]:02d}Z\"^^xsd:dateTime"
    for cap in dict.fromkeys(e.cap for e in d.events):
        out.append(f"{n('cap-' + cap)} a {CAPABILITIES[cap]} .")
    for ln, seq in d.regions.items():
        for i in range(len(seq) - 1):
            a, b = seq[i][0], seq[i + 1][0]
            out.append(f"{n(f'migration-{ln}-{i}')} a cacontology-platforms:ChannelMigrationEvent ;\n"
                       f"    rdfs:label \"migration from {a} to {b}\" ;\n"
                       f"    cacontology-platforms:fromPlatform {n('region-' + a)} ;\n"
                       f"    cacontology-platforms:toPlatform {n('region-' + b)} .")
    for e in d.events:
        ev = n(f"e{e.t}")
        if e.kind == "data":
            out.append(f"{ev} a uco-core:Relationship ;\n    uco-core:source {n(e.a)} ;\n"
                       f"    uco-core:target {n(e.b)} ;\n    uco-core:isDirectional true ;\n"
                       f"    uco-core:kindOfRelationship \"{e.cap}\" ;\n"
                       f"    fd:propagatorKind \"data\" .")
            continue
        obj = n(f"object-{e.t}")
        objtype = "uco-observable:Message" if e.kind in ("contact", "control") else "uco-observable:ObservableObject"
        instr = [n("region-" + e.region), n("cap-" + e.cap)]
        if e.cap in ("payment", "deposit"):
            instr.append(n("payment-service"))
            out.append(f"{n('payment-service')} a cacontology-infrastructure:PaymentProcessing .")
        out.append(f"{ev} a uco-action:Action ;\n    uco-action:performer {n(e.a)} ;\n"
                   f"    uco-action:participant {n(e.b)} ;\n"
                   f"    uco-action:object {obj} ;\n    uco-action:instrument {', '.join(instr)} ;\n"
                   f"    uco-action:startTime {stamp(e.t)} ;\n"
                   f"    fd:propagatorKind \"{e.kind}\" .\n{obj} a {objtype} .")
    for i, (ts, count) in enumerate(d.loops):
        first = next(x for x in d.events if x.t == min(ts))
        out.append(f"{n(f'loop-{i}')} a uco-action:ActionPattern ;\n"
                   f"    uco-action:performer {n(first.a)} ;\n"
                   f"    uco-action:object {', '.join(n(f'e{t}') for t in ts)} ;\n"
                   f"    uco-action:startTime {stamp(first.t)} ;\n"
                   f"    fd:repeats {', '.join(n(f'e{t}') for t in ts)} .")
    for t in d.misuse:
        e = next(x for x in d.events if x.t == t)
        out.append(f"{n(f'misuse-{t}')} a cacontology-platforms:AffordanceMisuse ;\n"
                   f"    uco-core:source {n('cap-' + e.cap)} ;\n    uco-core:target {n(f'e{t}')} ;\n"
                   f"    uco-core:isDirectional true ;\n    uco-core:kindOfRelationship \"affordance misuse\" ;\n"
                   f"    cacontology-platforms:affordanceClass {n('cap-' + e.cap)} ;\n"
                   f"    cacontology-platforms:platform {n('region-' + e.region)} ;\n"
                   f"    cacontology-platforms:misuseDescription \"{e.cap} capability carries a {e.kind} propagator from {e.a} to {e.b}\" .")
    for i, (spec, kind) in enumerate(d.cuts):
        target = n(f"e{spec[1]}") if spec[0] == "event" else n(spec[1])
        out.append(f"{n(f'cut-{i}')} a cacontology-synthesis:InterventionLocus ;\n"
                   f"    fd:cutOn {target} ;\n    fd:cutKind \"{kind}\" .")
    return "\n".join(dict.fromkeys(out)) + "\n"
