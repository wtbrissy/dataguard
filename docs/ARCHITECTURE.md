# Data contract architecture

CSV parser → validated YAML/JSON contract → per-column typed rules → bounded issue aggregation → JSON result and CLI exit status.

The profile command outputs counts, inferred types and null fractions, not raw values. Drift compares those profiles for added/removed columns, inferred type changes and null-fraction differences beyond a configurable threshold. String values are trimmed; empty cells are nulls. Unique checks ignore nulls. Record references are CSV data record numbers (header counts as one), not physical line numbers for multiline fields.

v0.1 loads CSV into memory and is designed for small/medium local datasets. Type drift is inference-based and may flag legitimate changes. Distributed execution, statistical distribution drift, DuckDB integration and richer relational contracts are future work.
