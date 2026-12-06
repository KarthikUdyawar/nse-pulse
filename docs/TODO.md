# TODO / Known Limitations (MVP)

- [ ] Replace example RSS URLs with verified official NSE endpoints after checking terms.
- [ ] Expand company seed list (currently ~20 major names).
- [ ] Add more robust entity matching (fuzzy / spaCy optional).
- [ ] Improve SQLite concurrent write handling for multi-worker (WAL mode).
- [ ] Dashboard: add date range filters and export.
- [ ] Integration tests with mocked HTTP.
- [ ] insight_service.py: trending_companies closure captures loop variable c (B023). Fix and add test.
- [ ] AI worker: claim not atomic on SQLite (`claim_pending` row lock ignored). Add a two-session test, then fix.
- [ ] AI worker: reset stale `processing` rows to `pending` on startup (PRD §8 recovery).
