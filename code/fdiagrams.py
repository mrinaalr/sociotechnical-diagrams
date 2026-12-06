"""Feynman diagrams for sociotechnical systems: checker, cuts, and RDF export.

A diagram is a set of events e = (t, a, b, kind, capability, region) over typed
lines and platform regions. `check` tests rules R1-R5, `downstream` and `cut`
implement R6, and `to_rdf` serializes a diagram onto UCO 1.5.0, CASE 1.5.0 and
CAC 3.1.0 classes (Table 1 of the paper).

    python code/fdiagrams.py rdf    # check all seven diagrams, write RDF
"""
from __future__ import annotations

import sys
import uuid
from dataclasses import dataclass, field
from pathlib import Path

KINDS = {"contact", "transfer", "data", "control"}

# --- Capability set C: each capability is typed under a CAC high-level affordance,
#     or enters as a new subclass of PlatformAffordance (prefix "fd:").
CAPABILITIES = {
    "message": "cacontology-platforms:UnmonitoredCommunication",
    "email": "cacontology-platforms:UnmonitoredCommunication",
    "listing": "cacontology-platforms:ContactDiscovery",
    "match": "cacontology-platforms:ContactDiscovery",
    "post": "cacontology-platforms:DistributionInfrastructure",
    "image": "cacontology-platforms:DistributionInfrastructure",
    "PR": "fd:PullRequest", "checks": "fd:StatusCheck", "review": "fd:Review",
    "merge": "fd:Merge", "payment": "fd:Payment", "rating": "fd:Rating",
    "report": "fd:Report", "moderation": "fd:Moderation", "history": "fd:History",
    "feed": "fd:Feed", "push": "fd:PushNotification", "like": "fd:Like",
    "dashboard": "fd:Dashboard", "deposit": "fd:Deposit", "form": "fd:WebForm",
    "recovery": "fd:AccountRecovery",
}
# Regions with a CAC platform class; all others fall back to UCO.
REGION_CLASS = {
    "dating": "cacontology-platforms:OnlineDatingPlatform",
    "social": "cacontology-platforms:SocialMediaPlatform",
    "feed": "cacontology-platforms:SocialMediaPlatform",
    "platform": "cacontology-platforms:SocialMediaPlatform",
}


@dataclass
class Event:
    t: float
    a: str
    b: str
    kind: str
    cap: str
    region: str


@dataclass
class Diagram:
    name: str
    lines: dict            # line -> "actor" | "system"
    regions: list          # (region, t_start, t_end), in time order
    events: list
    ends: dict = field(default_factory=dict)   # line -> time the line stops
    loops: list = field(default_factory=list)  # (event times, "*" or int)
    cuts: list = field(default_factory=list)   # ("event", t) | ("line", name, t), with "internal"/"external"
    misuse: list = field(default_factory=list) # event times typed as AffordanceMisuse


def region_at(d: Diagram, t: float):
    for r, s, e in d.regions:
        if s <= t <= e:
            return r
    return None


def check(d: Diagram) -> list[str]:
    """Return rule violations; an empty list means the drawing is a diagram."""
    errs = []
    for e in d.events:
        tag = f"{d.name} t={e.t}"
        if e.t < 0:                                   # R1 time
            errs.append(f"R1 {tag}: negative time")
        for ln in (e.a, e.b):
            if ln not in d.lines:
                errs.append(f"R2 {tag}: unknown line {ln}")
            elif e.t > d.ends.get(ln, float("inf")):
                errs.append(f"R1 {tag}: {ln} has ended")
        if e.a == e.b:                                # R2 interaction
            errs.append(f"R2 {tag}: propagator joins a line to itself")
        if e.kind not in KINDS:
            errs.append(f"R2 {tag}: unknown propagator kind {e.kind}")
        if e.cap not in CAPABILITIES:                 # R3 capability
            errs.append(f"R3 {tag}: capability {e.cap} not in C")
        if region_at(d, e.t) != e.region:             # R3/R4 region and migration
            errs.append(f"R4 {tag}: event in {e.region}, lines occupy {region_at(d, e.t)}")
    times = {e.t for e in d.events}
    for ts, count in d.loops:                         # R5 loop
        if not set(ts) <= times:
            errs.append(f"R5 {d.name}: loop over missing events {ts}")
        if not (count == "*" or (isinstance(count, int) and count > 1)):
            errs.append(f"R5 {d.name}: loop count must be * or an integer > 1")
    return errs


def downstream(d: Diagram, t0: float, start_lines: set) -> set[float]:
    """Events reachable within the drawn process after t0 along the given lines (R6)."""
    reached, frontier = set(), [(t0, ln) for ln in start_lines]
    while frontier:
        t, ln = frontier.pop()
        for e in d.events:
            if e.t > t and ln in (e.a, e.b) and e.t not in reached:
                reached.add(e.t)
                frontier += [(e.t, e.a), (e.t, e.b)]
    return reached


def cut(d: Diagram, spec) -> set[float]:
    """Times of the events a cut removes."""
    if spec[0] == "event":
        e = next(x for x in d.events if x.t == spec[1])
        return {e.t} | downstream(d, e.t, {e.a, e.b})
    _, ln, t = spec
    return downstream(d, t, {ln})


E = Event
DIAGRAMS = [
    Diagram("D1", {"contributor": "actor", "maintainer": "actor", "CI": "system"},
            [("code host", 0.3, 6.9)],
            [E(1.0, "contributor", "maintainer", "transfer", "PR", "code host"),
             E(2.3, "CI", "maintainer", "data", "checks", "code host"),
             E(3.6, "maintainer", "contributor", "contact", "review", "code host"),
             E(5.7, "contributor", "maintainer", "transfer", "merge", "code host")],
            loops=[([3.6], "*")]),
    Diagram("D2", {"seller": "actor", "buyer": "actor"},
            [("marketplace", 0.3, 2.9), ("payments", 3.3, 5.0), ("marketplace", 5.4, 6.9)],
            [E(0.8, "seller", "buyer", "contact", "listing", "marketplace"),
             E(2.3, "buyer", "seller", "contact", "message", "marketplace"),
             E(4.1, "buyer", "seller", "transfer", "payment", "payments"),
             E(6.1, "buyer", "seller", "data", "rating", "marketplace")]),
    Diagram("D3", {"account": "actor", "user": "actor", "operator": "actor"},
            [("platform", 0.3, 6.9)],
            [E(1.0, "account", "user", "contact", "post", "platform"),
             E(2.3, "user", "operator", "data", "report", "platform"),
             E(3.6, "operator", "account", "control", "moderation", "platform")],
            ends={"account": 4.6}, cuts=[(("line", "account", 4.6), "internal")]),
    Diagram("D4", {"recommender": "system", "user": "actor"},
            [("feed", 0.3, 6.9)],
            [E(1.0, "user", "recommender", "data", "history", "feed"),
             E(2.2, "recommender", "user", "contact", "feed", "feed"),
             E(4.8, "recommender", "user", "contact", "push", "feed"),
             E(6.0, "user", "recommender", "data", "like", "feed")],
            loops=[([1.0, 2.2], "*")]),
    Diagram("D5", {"actor": "actor", "target": "actor"},
            [("social", 0.3, 2.5), ("messaging", 2.9, 6.9)],
            [E(1.3, "actor", "target", "contact", "message", "social"),
             E(3.2, "target", "actor", "transfer", "image", "messaging"),
             E(4.3, "actor", "target", "control", "message", "messaging"),
             E(5.8, "target", "actor", "transfer", "payment", "messaging")],
            loops=[([5.8], "*")], cuts=[(("event", 3.2), "external")], misuse=[4.3]),
    Diagram("D6", {"actor": "actor", "target": "actor", "app": "system"},
            [("dating", 0.3, 2.0), ("messaging", 2.4, 4.1), ("fake exchange", 4.5, 6.9)],
            [E(1.1, "actor", "target", "contact", "match", "dating"),
             E(2.7, "actor", "target", "contact", "message", "messaging"),
             E(5.1, "app", "target", "data", "dashboard", "fake exchange"),
             E(6.2, "target", "actor", "transfer", "deposit", "fake exchange")],
            loops=[([2.7], "*")], misuse=[6.2]),
    Diagram("D7", {"actor": "actor", "target": "actor", "contacts": "actor"},
            [("email", 0.3, 2.9), ("account platform", 3.3, 6.9)],
            [E(1.0, "actor", "target", "contact", "email", "email"),
             E(2.1, "target", "actor", "transfer", "form", "email"),
             E(3.9, "actor", "target", "control", "recovery", "account platform"),
             E(5.6, "actor", "contacts", "contact", "message", "account platform")],
            loops=[([5.6], "*")], cuts=[(("event", 2.1), "external")], misuse=[2.1]),
]

# ------------------------------------------------------------------ RDF export
PREFIXES = """@prefix rdf: <http://www.w3.org/1999/02/22-rdf-syntax-ns#> .
@prefix rdfs: <http://www.w3.org/2000/01/rdf-schema#> .
@prefix xsd: <http://www.w3.org/2001/XMLSchema#> .
@prefix uco-core: <https://ontology.unifiedcyberontology.org/uco/core/> .
@prefix uco-action: <https://ontology.unifiedcyberontology.org/uco/action/> .
@prefix uco-identity: <https://ontology.unifiedcyberontology.org/uco/identity/> .
@prefix uco-observable: <https://ontology.unifiedcyberontology.org/uco/observable/> .
@prefix cacontology-platforms: <https://cacontology.projectvic.org/platforms#> .
@prefix cacontology-infrastructure: <https://cacontology.projectvic.org/infrastructure#> .
@prefix cacontology-synthesis: <https://cacontology.projectvic.org/synthesis#> .
@prefix fd: <https://example.org/feynman-diagrams/> .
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
    k = f"https://example.org/feynman-diagrams/{d.name.lower()}/"
    n = lambda s: f"<{k}{_slug(str(s))}-{uuid.uuid5(uuid.NAMESPACE_URL, k + str(s))}>"
    out = [PREFIXES, f"# {d.name}. Times are ordinal: the diagram fixes order, not dates.\n"]
    for ln, typ in d.lines.items():
        out.append(f"{n(ln)} a {'uco-observable:Application' if typ == 'system' else 'uco-identity:Person'} .")
    for r in dict.fromkeys(r for r, _, _ in d.regions):
        out.append(f"{n('region-' + r)} a {REGION_CLASS.get(r, 'uco-observable:ObservableObject')} ;\n"
                   f"    uco-core:name \"{r}\" .")
    order = {e.t: i + 1 for i, e in enumerate(sorted(d.events, key=lambda x: x.t))}
    stamp = lambda t: f"\"2026-01-01T00:00:{order[t]:02d}Z\"^^xsd:dateTime"
    for cap in dict.fromkeys(e.cap for e in d.events):
        out.append(f"{n('cap-' + cap)} a {CAPABILITIES[cap]} .")
    for i in range(len(d.regions) - 1):
        a, b = d.regions[i][0], d.regions[i + 1][0]
        out.append(f"{n(f'migration-{i}')} a cacontology-platforms:ChannelMigrationEvent ;\n"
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


if __name__ == "__main__":
    outdir = Path(sys.argv[1] if len(sys.argv) > 1 else "rdf")
    outdir.mkdir(exist_ok=True)
    (outdir / "vocabulary.ttl").write_text(vocabulary_ttl())
    ok = True
    for d in DIAGRAMS:
        errs = check(d)
        ok &= not errs
        removed = [sorted(cut(d, spec)) for spec, _ in d.cuts]
        print(f"{d.name}: {'well formed' if not errs else errs}" + (f"; cut removes events at t={removed}" if removed else ""))
        (outdir / f"{d.name.lower()}.ttl").write_text(to_rdf(d))
    sys.exit(0 if ok else 1)
