# 240 Control System — Port status and release gates

This document distinguishes implemented code from release-ready behavior. Passing CI does not mean the Windows product has reached parity with the original Access/C# executable.

## Implemented and regression-tested in the feature branch

- Tenant-scoped SQLite operational database files, separate from the authentication/session store.
- Demo CAB import restricted to the configured demo business.
- Versioned, checksummed private Hugging Face Dataset snapshots and atomic restore.
- Original inventory balance calculation and movement ledger.
- Receipts, issues, transfers, losses, technical-card consumption, elaborations, sales, POS, and returns across the supported backend operations.
- Multi-line document handling, including repeated recipe lines without duplicate component deductions.
- Cash reconciliation, cash denominations, transfers, vouchers, refunds, and cash-close inventory using the original `CuadreCaja_Load` reconstruction of `TEMP` from positive POS history, without mutating a shared temporary table.
- Sale extractions, cumulative consignment payments, sale component availability check, and sale PDF output.
- Original period-report date, department, and product filters.
- Automatic daily expense generation, expense edit/delete, associated technical-card codes, and Access classifier import for units and families.
- Per-business safe UI manifest rendering and editing for theme, module visibility, order, and visible labels.
- MCP Streamable HTTP session lifecycle and scoped read-only tools.
- Windows executable and Inno Setup installer build pipelines.

## Not yet release-complete

1. **Standalone Windows runtime:** the current desktop shell still depends on the hosted backend. It is not yet a fully local, offline-capable replacement for the original executable.
2. **Access write-back:** business operations currently write to the tenant SQLite database. The original CAB is imported and archived, but SQLite changes are not yet written back into the Access CAB using a verified Windows Jet/ACE writer.
3. **Full C# parity:** not every original form, saved query, print workflow, and device integration has been ported and compared against the original executable.
4. **Physical POS and printer integration:** remote cash-register clearing and hardware/printer workflows are not implemented. The destructive remote “Borrar caja” operation remains intentionally unavailable.
5. **Global administration:** complete chain/business provisioning, owner management, role assignment, and business deletion workflow still require implementation and verification.
6. **UI manifest custom fields:** theme, labels, module visibility, and ordering are supported; arbitrary custom form fields and their validation/storage/rendering are not yet complete.
7. **MCP write tools:** MCP currently exposes scoped read-only tools. Business-write tools require a separate owner-approval and audit design.
8. **Supabase security:** all eight `cs240_private` tables currently have RLS disabled and no policies. A review-only script now enables RLS without FORCE; inspection confirmed anon/authenticated have no schema USAGE and the referencing RPCs are postgres-owned SECURITY DEFINER functions. The SQL has not been applied; it requires explicit approval and post-change RPC regression tests.
9. **Credential rotation:** rotate the previously exposed application authentication key and update deployment secrets through a secure process.
10. **Release verification:** install, upgrade, rollback, offline operation, multi-business isolation, and synchronization must be tested on a real Windows machine before declaring 1.0.

## Release rule

Do not merge this feature branch into `main`, publish it as final, or describe the installer as a complete replacement until the release gates above are closed and the original business scenarios pass end-to-end parity tests.
