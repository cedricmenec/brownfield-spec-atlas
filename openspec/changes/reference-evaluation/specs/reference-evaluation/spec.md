## ADDED Requirements

### Requirement: Reproducible evaluation (NFR06, G5)

An evaluation SHALL report fixture precision, recall and coverage with denominators and evidence for the analyzed revision. A prepared replay SHALL be distinguished from an independent host quality trial.

#### Scenario: An opaque model host

- **WHEN** a trial lacks reliable usage and cost data
- **THEN** the evaluation report SHALL mark monetary measurements as unknown

### Requirement: Finalize acceptance using adjudicated semantic precision

The official final evaluation SHALL require semantic precision of at least 90%, golden recall of at least 80%, OpenSpec validation, scope coverage and source integrity. Additional behaviors SHALL count only after independent evidence-backed adjudication. Golden precision SHALL remain available for historical comparison.

#### Scenario: An additional behavior is supported by the model but not adjudicated

- **WHEN** a measured run reports an additional observation supported by the evaluator alone
- **THEN** the official gate SHALL await independent adjudication before counting it
