# DataGuard

**Small data contracts. Clear failures. Safer pipelines.**

[![CI](https://github.com/wtbrissy/dataguard/actions/workflows/ci.yml/badge.svg)](https://github.com/wtbrissy/dataguard/actions/workflows/ci.yml)

![Actual generated dashboard](docs/demo/screenshot.png)

**[Download the interactive or standalone demo and packages from Releases](https://github.com/wtbrissy/dataguard/releases/latest).**



A local CSV validation and schema-drift toolkit for data engineers who need a small, explainable preflight check.

## Quick start

```bash
pip install .
dataguard check examples/good.csv --contract examples/contract.yaml
dataguard check examples/bad.csv --contract examples/contract.yaml
dataguard profile examples/good.csv --output baseline.json
dataguard drift examples/bad.csv --baseline baseline.json
```

Exit codes: **0** passed, **1** contract/drift failure, **2** invalid input or execution error. Reports include rule names, issue counts and bounded record numbers, but omit raw values.

## Contracts

```yaml
allow_extra: false
columns:
  event_id:
    type: integer
    nullable: false
    unique: true
  temperature_c:
    type: number
    min: -50
    max: 60
    max_null_fraction: 0.1
```

Supported rules: required columns, extra columns, nullable, unique, string/integer/number/boolean/date, numeric range, allowed values, and null-fraction threshold. The profile/drift workflow detects added or removed columns, type changes and null-rate movement.

```mermaid
flowchart LR
  A[CSV] --> B[Contract validation]
  A --> C[Column profile]
  B --> D[JSON report and exit code]
  C --> E[Compare baseline]
  E --> D
```

## v0.2: Streaming checks and HTML reporting

Data validation and profiling process records in one pass instead of retaining every row. Uniqueness and exact profile cardinality still require sets proportional to distinct values. Add dataset row limits and trusted regular expressions to contracts.

```bash
dataguard check examples/bad.csv --contract examples/contract.yaml --html report.html
```

The example is intentionally invalid; exit 1 is expected. The offline demo renders the actual failing contract report without source values. Rebuild with `python docs/demo/build.py`.

## Development

```bash
python -m unittest discover -s tests -v
```

[Architecture and limitations](docs/ARCHITECTURE.md). v0.2 is a streaming CSV tool, not a distributed data platform. Examples are synthetic.

MIT licensed.
