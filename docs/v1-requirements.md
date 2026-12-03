# DKMS v1.0 — implementation notes

Based on Chapter 2, Table 2.14–2.16, and legacy v0.3 scope. This release extends, rather than replaces, the existing project/use-case webapp.

| Requirement | Implementation |
|---|---|
| FR-01–06 | Knowledge Repository: create/edit, five categories, metadata, keyword search, filters, details and HTTP(S) source references |
| FR-07 | Existing project/use-case detail and timeline, project PIC/team |
| FR-08 | Item PIC; existing People directory and project/domain/technology filters; domain ranking |
| FR-09 | Five knowledge lifecycle statuses, last reviewed date; PIC/admin publishing |
| FR-10 | Restricted knowledge overview; request and PIC/admin approval/rejection |
| FR-11 | ADR, SRS/BRD, post-mortem, REV–PMO handoff templates |
| FR-12 | Explicit reuse records and feedback; separate from PIC ranking |
| FR-13 | Category/status counts, reuse/feedback counts, existing usage dashboard |
| FR-14 | Deferred; no AI generated answers |

Ranking: per domain, count distinct project IDs linked to a PIC; descending project count, then published knowledge items owned in that domain, then name. Status is displayed but not a ranking weight. Reuse is not a ranking input. The ranking does not establish actual competency or performance.

Limitations: legacy job-role accounts remain; the knowledge module uses creator/PIC/admin authorization rather than a separately configurable viewer/contributor/approver role matrix. Categories and project types are enumerated in `server/knowledge.py`; industries and technologies use existing taxonomy. No production SSO, deployment, real source permissions integration or ISO compliance certification. Source links are references; external platforms enforce their own permissions. Synthetic content only. No new evaluation results are claimed.

For existing databases, the new tables are added without overwriting old data. New example items are only inserted during a new seeded database initialization. Back up the database before upgrading. `--reset` destroys local data.
