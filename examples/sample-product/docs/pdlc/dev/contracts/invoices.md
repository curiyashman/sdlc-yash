---
pdlc_step: "D02"
scope: invoices
doc_version: 1.1.0
status: approved
depends_on: [dev/architecture.md@1.0.0]
change_requests: []
open_items: 0
blocking: []
updated: 2026-10-06
---
# Contracts: invoices

One definition per capability, written once and used by every client. A change bumps `version`; clients that are built against an older version are flagged by the lint script.

```yaml pdlc-contracts
- id: API-001
  title: List invoices, with a status filter
  kind: rest
  endpoint: GET /v1/invoices?status=draft
  version: 2
  status: approved
  owner: M01.S01.F02
  consumers: [web]
  serves: [M01.S02.F01-FR01]
- id: API-002
  title: Send selected invoices
  kind: rest
  endpoint: POST /v1/invoices/send
  version: 1
  status: approved
  owner: M01.S02.F01-US02
  consumers: [web, ios]
  serves: [M01.S02.F01-FR02, M01.S02.F01-BR01]
```

## API-001 List invoices
- Request: `status` (optional: `draft`, `sent`, `paid`), `cursor`, `limit` (1 to 100, default 25).
- Response 200: `items[]` (`id`, `number`, `customer_name`, `total`, `status`), `next_cursor`.
- Errors: 400 invalid filter; 401 not signed in.
- Auth: any signed-in account member.
- Change from v1: added the `status` filter (compatible; v1 callers are unaffected).

## API-002 Send selected invoices
- Request: `invoice_ids[]` (1 to 200 drafts).
- Response 202: `job_id`. The result per invoice (`sent` or `not_sent` with a `reason`) is read from `GET /v1/jobs/{job_id}`, because sending runs as a background job (DEC-001).
- Errors: 400 empty or over 200; 403 not allowed to send; 409 an invoice is no longer a draft.
- Auth: roles allowed to send invoices (M01.S02.F01-BR01 is enforced here, not in the client).
- Idempotency: the same `Idempotency-Key` returns the same `job_id`.

## Change log
| Version | Date | Change | CR / query / DEC |
|---|---|---|---|
| 1.1.0 | 2026-10-06 | API-001 v2 (status filter); API-002 added | |
| 1.0.0 | 2026-02-11 | API-001 v1 | |
