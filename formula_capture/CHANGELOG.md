# 0.2.1

- Read calendar response to EOF with a 2 MiB limit instead of a single partial read.
- Detect incomplete calendar responses and improve diagnostics.
- Add fragmented response, size limit and truncation tests.
- Keep existing fallback schedule and capture behavior unchanged.
