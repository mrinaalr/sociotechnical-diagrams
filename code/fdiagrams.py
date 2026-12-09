"""Feynman diagrams for sociotechnical systems: checker, cuts, and RDF export.

A diagram is a set of events e = (t, a, b, kind, capability, region) over typed
lines and platform regions. Each line carries its own ordered sequence of
regions. `check` tests rules R1-R5, `downstream` and `cut` implement R6, and
`to_rdf` serializes a diagram through a binding (CASE/UCO/CAC by default).

    python code/fdiagrams.py rdf    # check all seven diagrams, write RDF
"""
from __future__ import annotations

import sys
from dataclasses import dataclass, field
from pathlib import Path

KINDS = {"contact", "transfer", "data", "control"}
FD = "https://github.com/mrinaalr/sociotechnical-diagrams/vocabulary#"
DATA = "https://github.com/mrinaalr/sociotechnical-diagrams/data/"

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
    regions: dict          # line -> [(region, t_start, t_end), ...], in time order
    events: list
    ends: dict = field(default_factory=dict)   # line -> time the line stops
    loops: list = field(default_factory=list)  # (event times, "*" or int)
    cuts: list = field(default_factory=list)   # ("event", t) | ("line", name, t), with "internal"/"external"
    misuse: list = field(default_factory=list) # event times typed as AffordanceMisuse


def region_at(d: Diagram, line: str, t: float):
    for r, s, e in d.regions.get(line, []):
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
        ra, rb = region_at(d, e.a, e.t), region_at(d, e.b, e.t)  # R4 both endpoints
        if ra != e.region or rb != e.region:
            errs.append(f"R4 {tag}: event in {e.region}, {e.a} occupies {ra}, {e.b} occupies {rb}")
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


def to_rdf(d: Diagram, binding=None) -> str:
    """Serialize diagram through a binding; default is CASE/UCO/CAC."""
    if binding is None:
        from bindings.case_uco_cac import to_rdf as binding
    return binding(d)


E = Event
_CH = [("code host", 0.3, 6.9)]
_MKT = [("marketplace", 0.3, 2.9), ("payments", 3.3, 5.0), ("marketplace", 5.4, 6.9)]
_PLAT = [("platform", 0.3, 6.9)]
_FEED = [("feed", 0.3, 6.9)]
_SOC = [("social", 0.3, 2.5), ("messaging", 2.9, 6.9)]
_DATING = [("dating", 0.3, 2.0), ("messaging", 2.4, 4.1), ("fake exchange", 4.5, 6.9)]
_FAKE = [("fake exchange", 4.5, 6.9)]
_EMAIL = [("email", 0.3, 2.9), ("account platform", 3.3, 6.9)]
_ACCT = [("account platform", 3.3, 6.9)]

DIAGRAMS = [
    Diagram("D1", {"contributor": "actor", "maintainer": "actor", "CI": "system"},
            {"contributor": _CH, "maintainer": _CH, "CI": _CH},
            [E(1.0, "contributor", "maintainer", "transfer", "PR", "code host"),
             E(2.3, "CI", "maintainer", "data", "checks", "code host"),
             E(3.6, "maintainer", "contributor", "contact", "review", "code host"),
             E(5.7, "contributor", "maintainer", "transfer", "merge", "code host")],
            loops=[([3.6], "*")]),
    Diagram("D2", {"seller": "actor", "buyer": "actor"},
            {"seller": _MKT, "buyer": _MKT},
            [E(0.8, "seller", "buyer", "contact", "listing", "marketplace"),
             E(2.3, "buyer", "seller", "contact", "message", "marketplace"),
             E(4.1, "buyer", "seller", "transfer", "payment", "payments"),
             E(6.1, "buyer", "seller", "data", "rating", "marketplace")]),
    Diagram("D3", {"account": "actor", "user": "actor", "operator": "actor"},
            {"account": _PLAT, "user": _PLAT, "operator": _PLAT},
            [E(1.0, "account", "user", "contact", "post", "platform"),
             E(2.3, "user", "operator", "data", "report", "platform"),
             E(3.6, "operator", "account", "control", "moderation", "platform")],
            ends={"account": 4.6}, cuts=[(("line", "account", 4.6), "internal")]),
    Diagram("D4", {"recommender": "system", "user": "actor"},
            {"recommender": _FEED, "user": _FEED},
            [E(1.0, "user", "recommender", "data", "history", "feed"),
             E(2.2, "recommender", "user", "contact", "feed", "feed"),
             E(4.8, "recommender", "user", "contact", "push", "feed"),
             E(6.0, "user", "recommender", "data", "like", "feed")],
            loops=[([1.0, 2.2], "*")]),
    Diagram("D5", {"actor": "actor", "target": "actor"},
            {"actor": _SOC, "target": _SOC},
            [E(1.3, "actor", "target", "contact", "message", "social"),
             E(3.2, "target", "actor", "transfer", "image", "messaging"),
             E(4.3, "actor", "target", "control", "message", "messaging"),
             E(5.8, "target", "actor", "transfer", "payment", "messaging")],
            loops=[([5.8], "*")], cuts=[(("event", 3.2), "external")], misuse=[4.3]),
    Diagram("D6", {"actor": "actor", "target": "actor", "app": "system"},
            {"actor": _DATING, "target": _DATING, "app": _FAKE},
            [E(1.1, "actor", "target", "contact", "match", "dating"),
             E(2.7, "actor", "target", "contact", "message", "messaging"),
             E(5.1, "app", "target", "data", "dashboard", "fake exchange"),
             E(6.2, "target", "actor", "transfer", "deposit", "fake exchange")],
            loops=[([2.7], "*")], misuse=[6.2]),
    Diagram("D7", {"actor": "actor", "target": "actor", "contacts": "actor"},
            {"actor": _EMAIL, "target": _EMAIL, "contacts": _ACCT},
            [E(1.0, "actor", "target", "contact", "email", "email"),
             E(2.1, "target", "actor", "transfer", "form", "email"),
             E(3.9, "actor", "target", "control", "recovery", "account platform"),
             E(5.6, "actor", "contacts", "contact", "message", "account platform")],
            loops=[([5.6], "*")], cuts=[(("event", 2.1), "external")], misuse=[2.1]),
]


if __name__ == "__main__":
    from bindings.case_uco_cac import vocabulary_ttl, to_rdf as case_uco_cac
    from bindings.prov import GAPS, to_rdf as prov

    outdir = Path(sys.argv[1] if len(sys.argv) > 1 else "rdf")
    outdir.mkdir(exist_ok=True)
    (outdir / "prov").mkdir(exist_ok=True)
    (outdir / "vocabulary.ttl").write_text(vocabulary_ttl())
    ok = True
    for d in DIAGRAMS:
        errs = check(d)
        ok &= not errs
        removed = [sorted(cut(d, spec)) for spec, _ in d.cuts]
        msg = f"{d.name}: {'well formed' if not errs else errs}"
        if d.cuts:
            if any(removed):
                msg += f"; cut removes events at t={removed}"
            else:
                msg += "; cut removes no events"
        print(msg)
        (outdir / f"{d.name.lower()}.ttl").write_text(to_rdf(d, binding=case_uco_cac))
        (outdir / "prov" / f"{d.name.lower()}.ttl").write_text(to_rdf(d, binding=prov))
    print(f"PROV gaps (no class): {GAPS}")
    sys.exit(0 if ok else 1)
