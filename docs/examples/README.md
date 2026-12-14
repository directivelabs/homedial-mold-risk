# Examples (the only place a real site may appear)

This folder is labelled as an example. Nothing here is a product default, a test value
or generic advice (CLAUDE.md §2.7; spec HA §7.20).

## First validation site

- Climate group: mixed-humid.
- Described by climate group and building features only (open item O-19: the owner may
  add an approximate elevation; never a town, address or coordinates).

## `example_vectors.json`

EX01 to EX03 are self-consistency checks of the reference arithmetic against the
research team's own calculations on one reading from the first validation site
(INFERRED arithmetic). Every record carries `"scope": "docs_examples_only"`. They are
never consumed by the product tests, which use generic inputs only
(`tests/core/vectors.json`, ledger C-50).

| ID | What it checks | Research claims |
|---|---|---|
| EX01 | Site reading psychrometrics (vapor pressure, dew point, surface RH by surface temperature) | R7-40, R7-41 |
| EX02 | Site growth time scale | R2 (house section 4) |
| EX03 | Site critical surface temperature with the literal RHcrit | R7-42 |
