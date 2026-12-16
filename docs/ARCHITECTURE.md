# Architecture

Streaming CSV parser → validated YAML/JSON contract → per-field typed rule evaluation → bounded diagnostic aggregation → JSON/HTML report and exit code.

Validation reads records once without retaining full rows, preserving counts, bounded record examples, and uniqueness sets only when needed. Profiles also stream records but retain distinct non-null values for each column; cardinality can still consume memory. Contracts support required columns, types, allowed values, null limits, required/unique values, numeric ranges, trusted regular expressions and dataset row-count gates.

Only data-free diagnostics are written. Record references are CSV record numbers, not physical line numbers for multiline fields. Regular expressions are supplied by a trusted operator; untrusted regexes may be computationally expensive. Inferred type drift is advisory; distributed processing, statistically calibrated drift and Parquet/SQL connectors require additional work.
