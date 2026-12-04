# 240 Control System — MCP Streamable HTTP

The MCP endpoint is `POST /mcp`. It currently supports protocol version `2025-03-26`.

## Authentication and business isolation

Every request must include:

- `x-cs240-business-id`: the exact business tenant identifier.
- `x-cs240-integration-key`: an active integration key created for that business.
- `Accept: application/json, text/event-stream`.

The `initialize` response returns `Mcp-Session-Id` and `MCP-Protocol-Version`. Every subsequent request must return both headers. Sessions are bound to the token hash and business ID, expire after one hour of inactivity, and are refreshed on valid requests. `DELETE /mcp` terminates the session. A revoked or expired integration key invalidates subsequent calls.

The server supports `initialize`, `notifications/initialized`, `ping`, `tools/list`, and `tools/call`. GET server-initiated event streams are not provided; GET returns HTTP 405. POST responses can be JSON or a one-message SSE response, depending on the Accept header.

## Tools and scopes

- `list_resources`: lists resource names.
- `read_resource`: reads a tenant-scoped resource with bounded pagination.

Resource scopes:

| Resource | Required scope |
|---|---|
| catalog | `read:catalog` |
| sales | `read:sales` |
| inventory | `read:inventory` |
| reports | `read:reports` |

The legacy `read:legacy` scope grants read access across the listed resources. MCP tools are read-only. There are no business-write tools in this release.

## Security and persistence

Integration token hashes, scopes, expiry, revocation state, and audit events are stored in the business database. MCP session rows are ephemeral and are excluded from business database snapshots. No raw integration key is stored or returned after creation.
