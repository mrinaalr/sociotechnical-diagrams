# Feynman Diagrams for Sociotechnical Systems

<p align="center"><img src="assets/cover.png" alt="Two actor lines crossing two platform regions, joined by a contact, a transfer, and a control propagator" width="560"></p>

Mrinaal Ramachandran, Research Fellow, Project VIC International

A diagrammatic language for processes that run through technology. Actors and software are lines, platforms are regions, and every interaction is a typed propagator labeled with the platform capability that carried it. Six rules fix which drawings are well formed, and interventions are cuts. The same grammar draws code review, a marketplace sale, a takedown, a recommendation loop, and three forms of misuse, and every symbol maps onto CASE/UCO and the Crimes Against Children (CAC) ontology.

**Paper:** PDF link to come

## Contents

- `paper/`: LaTeX source
- `code/fdiagrams.py`: the seven diagrams as data, a checker for rules R1 to R5, the cut operation (R6), and export to RDF
- `code/validate.py`: SHACL validation against UCO 1.5.0, CASE 1.5.0, and CAC 3.1.0
- `code/queries.py`: SPARQL queries over the seven graphs
- `rdf/`: one Turtle file per diagram, plus `vocabulary.ttl`, which adds the capabilities CAC does not name as subclasses of `cacontology-platforms:PlatformAffordance`

## Run

```bash
pip install rdflib pyshacl
python code/fdiagrams.py rdf
python code/validate.py path/to/ontology/vendor rdf
python code/queries.py rdf
```

`validate.py` takes a directory holding `uco-1.5.0/`, `case-1.5.0/`, and `cac-3.1.0/`, such as `ontology/vendor` in [CaseLinker](https://github.com/mrinaalr/CaseLinker).

## Results

| Diagram | Checker | UCO + CASE | CAC 3.1.0 |
|---|---|---|---|
| D1 code collaboration | well formed | conforms | conforms |
| D2 peer-to-peer sale | well formed | conforms | fails\* |
| D3 report and takedown | well formed | conforms | conforms |
| D4 recommendation loop | well formed | conforms | conforms |
| D5 financial sextortion | well formed | conforms | fails\* |
| D6 relationship investment fraud | well formed | conforms | fails\* |
| D7 account takeover | well formed | conforms | fails\* |

\* Each failure asks for content the grammar does not draw: offense phases around a misuse or migration, a migration rationale, or the components of a payment service. The remaining messages come from CAC shapes that fire on every event regardless of the data. CAC SPARQL constraints that cannot be prepared are removed before validation, as in CaseLinker.

- **Cuts.** In D5, cutting the image transfer removes the threat and the payment loop. In D7, cutting the credential transfer removes the account recovery and the messages to contacts.
- **Queries.** A capability that carries contact and later control returns D5. A transfer after a migration returns D2, D5, and D6. A system line acting returns D1, D4, and D6.

Times in the RDF are ordinal placeholders: a diagram fixes the order of interactions, not their dates.

## License

Code under the MIT License. Paper and RDF under CC BY 4.0.

The views expressed are the author's own and do not necessarily reflect those of Project VIC International or its partners.
