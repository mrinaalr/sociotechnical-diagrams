# Feynman Diagrams for Sociotechnical Systems

<p align="center"><img src="assets/cover.png" alt="Two actor lines crossing two platform regions, joined by a contact, a transfer, and a control propagator" width="560"></p>

Mrinaal Ramachandran, Research Fellow, Project VIC International

[![DOI](https://img.shields.io/badge/DOI-10.5281%2Fzenodo.24975364-B22222)](https://doi.org/10.5281/zenodo.24975364)

A diagrammatic language for processes that run through technology. Actors and software are lines, platforms are regions, and every interaction is a propagator labeled with the platform capability that carried it. Six rules govern the drawings, with five deciding which are well formed and the sixth drawing interventions as cuts.

The grammar can express code review, a marketplace sale, a content takedown, a recommendation feed, and three forms of misuse, and rejects any malformed drawings. Every symbol maps onto CASE/UCO and the Crimes Against Children (CAC) ontology, and that mapping is one binding among others, with a PROV-O binding alongside.

**Paper:** [Feynman Diagrams for Sociotechnical Systems (PDF)](paper/feynman-diagrams-for-sociotechnical-systems.pdf)

## Contents

- `paper/`: LaTeX source and PDF
- `code/fdiagrams.py`: the seven diagrams as data, a checker for rules R1 to R5, the cut operation (R6), and export to RDF
- `code/bindings/case_uco_cac.py`, `code/bindings/prov.py`: CASE/UCO/CAC and PROV-O bindings
- `code/validate.py`: SHACL validation against UCO 1.5.0, CASE 1.5.0, and CAC 3.1.0
- `code/queries.py`: SPARQL queries over the seven graphs
- `rdf/`: one Turtle file per diagram (CASE/UCO/CAC), `rdf/prov/` for the PROV-O binding, plus `vocabulary.ttl`, which adds the capabilities CAC does not name as subclasses of `cacontology-platforms:PlatformAffordance`

## Run

```bash
pip install -r requirements.txt
python code/fdiagrams.py rdf
python code/validate.py path/to/ontology/vendor rdf
python code/queries.py rdf
```

`validate.py` takes a directory holding `uco-1.5.0/`, `case-1.5.0/`, and `cac-3.1.0/`, such as `ontology/vendor` in [CaseLinker](https://github.com/mrinaalr/CaseLinker). Bindings live in `code/bindings/`: `case_uco_cac.py` (default) and `prov.py`. PROV-O has no class for loop, cut, or migration and reports them as gaps.

## Results

| Diagram                          | Checker     | UCO + CASE | CAC 3.1.0 |
| -------------------------------- | ----------- | ---------- | --------- |
| D1 code collaboration            | well formed | conforms   | conforms  |
| D2 peer-to-peer sale             | well formed | conforms   | fails     |
| D3 report and takedown           | well formed | conforms   | conforms  |
| D4 recommendation loop           | well formed | conforms   | conforms  |
| D5 financial sextortion          | well formed | conforms   | fails     |
| D6 relationship investment fraud | well formed | conforms   | fails     |
| D7 account takeover              | well formed | conforms   | fails     |

Each failure asks for content the grammar does not draw: offense phases around a misuse or migration, a migration rationale, or the components of a payment service. The remaining messages come from CAC shapes that fire on every event regardless of the data. 307 CAC SPARQL constraints do not parse and are set aside before validation, as in CaseLinker.

- **Cuts.** In D5, cutting the image transfer removes the threat and the payment loop. In D7, cutting the credential transfer removes the account recovery and the messages to contacts.
- **Queries.** A capability that carries contact and later control returns D5. A transfer after a migration returns D2, D5, and D6. A system line acting returns D1, D4, and D6.

Times in the RDF are ordinal placeholders: a diagram fixes the order of interactions, not their dates.

## Examples

![D1 code collaboration diagram](assets/d1.png)

**D1. Code collaboration.** A change is proposed, checked by software, reviewed and revised in a loop, and merged.

![D4 recommendation loop diagram](assets/d4.png)

**D4. Recommendation loop.** Software acts on the user with no human acting line, and engagement feeds the next recommendation.

![D6 relationship investment fraud diagram](assets/d6.png)

**D6. Relationship investment fraud.** Trust built in a loop across two platforms, then software controlled by the actor displays false gains that draw deposits.

## Cheat sheet

![Figure 1: The vocabulary](assets/vocabulary.png)

| Symbol | Drawn as | Means |
|---|---|---|
| Actor line | thin line | a person or organization over time |
| System line | thick crimson line | software acting on its own |
| Contact | arrow | one line reaches another |
| Transfer | wave | money, content, code, or credentials change hands |
| Data | dashed arrow | information about one line flows to another |
| Control | double line | one line constrains what another can do |
| Region | shaded box | a platform; crossing a boundary is migration |
| Loop | loop with a count or * | a repeated exchange |
| Cut | crimson slash | an intervention; removes everything downstream |

- **R1. Time.** Time runs left to right, and no line runs backwards.
- **R2. Interaction.** Every propagator joins two distinct lines at a single moment.
- **R3. Capability.** Every propagator carries exactly one capability from *C* and lies inside exactly one region.
- **R4. Migration.** Both lines of a propagator occupy its region at that moment, and a line enters a new region only by crossing its boundary.
- **R5. Loop.** A repeated exchange is drawn once and closed with a loop, labeled with a count or * for open-ended repetition.
- **R6. Cut.** An intervention is a cut across a propagator, or across a line at a moment. The vertices downstream of the cut, along every line that passes through it, are removed from the drawing.

An event in code is `E(t, source, target, kind, capability, region)`. The deposit in D6 is:

```python
E(6.2, "target", "actor", "transfer", "deposit", "fake exchange")
```

Capabilities currently in *C*:

- Typed under CAC affordances: message, email (UnmonitoredCommunication); listing, match (ContactDiscovery); post, image (DistributionInfrastructure).
- New subclasses of PlatformAffordance: PR, checks, review, merge, payment, rating, report, moderation, history, feed, push, like, dashboard, deposit, form, recovery.

## Encoding a diagram

Diagrams can be drawn by hand from the cheat sheet. To check a diagram against the grammar and export it as data, encode it in Python. The example below encodes a newsletter, in which a publisher emails a subscriber and the subscriber sends data back through a form.

```python
import sys
from pathlib import Path
sys.path.insert(0, "code")
from fdiagrams import Diagram, Event, check, to_rdf
from bindings.case_uco_cac import to_rdf as case_uco_cac
from bindings.prov import to_rdf as prov, GAPS

E = Event
d = Diagram(
    "newsletter",
    {"publisher": "actor", "subscriber": "actor"},
    {"publisher": [("email", 0.0, 3.0)], "subscriber": [("email", 0.0, 3.0)]},
    [E(1.0, "publisher", "subscriber", "contact", "email", "email"),
     E(2.0, "subscriber", "publisher", "data", "form", "email")],
)
print("check:", "well formed" if not check(d) else check(d))
out = Path("out"); out.mkdir(exist_ok=True)
(out / "newsletter.ttl").write_text(to_rdf(d, binding=case_uco_cac))
(out / "prov").mkdir(exist_ok=True)
(out / "prov" / "newsletter.ttl").write_text(to_rdf(d, binding=prov))
print(f"wrote {out / 'newsletter.ttl'}")
print(f"wrote {out / 'prov' / 'newsletter.ttl'}")
print("PROV gaps:", GAPS)
```

```
check: well formed
wrote out/newsletter.ttl
wrote out/prov/newsletter.ttl
PROV gaps: ['loop', 'cut', 'migration']
```

To add a capability, give it an entry in `CAPABILITIES` with its parent class (for example `"link": "fd:Link"`). `check()` rejects any capability outside that set.

## Checker

`check()` returns the list of rule violations, and an empty list means the drawing is a well-formed diagram.

```
>>> check(d6)
[]
>>> check(d6_bad)  # deposit event moved into messaging
['R4 D6 t=6.2: event in messaging, target occupies fake exchange, actor occupies fake exchange']
>>> sorted(cut(d6, ("event", 2.7)))  # cut on the message event
[2.7, 5.1, 6.2]
```

## Cite

```bibtex
@misc{ramachandran2026feynman,
  author = {Ramachandran, Mrinaal},
  title = {Feynman Diagrams for Sociotechnical Systems},
  year = {2026},
  publisher = {Zenodo},
  doi = {10.5281/zenodo.24975364}
}
```

See also `CITATION.cff`.

## License

Code under the MIT License. Paper and RDF under CC BY 4.0.

The views expressed are the author's own and do not necessarily reflect those of Project VIC International or its partners.
