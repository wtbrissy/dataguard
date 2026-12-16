# dataguard 0.2.0

## v0.2: Streaming checks and HTML reporting

Data validation and profiling process records in one pass instead of retaining every row. Uniqueness and exact profile cardinality still require sets proportional to distinct values. Add dataset row limits and trusted regular expressions to contracts.

```bash
dataguard check examples/bad.csv --contract examples/contract.yaml --html report.html
```

The example is intentionally invalid; exit 1 is expected. The offline demo renders the actual failing contract report without source values. Rebuild with `python docs/demo/build.py`.


Release scope: local, single-operator workflows. Browser demo checks, package builds and cross-version unit tests run in CI. Not a certification of enterprise deployments, security or production performance. See README and architecture documentation for limitations.
