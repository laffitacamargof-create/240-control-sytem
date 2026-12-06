# 240 Control System — Desktop Bridge (Windows)

This is the local Windows agent for operations that must reach the original LAN-connected POS terminals. It does not replace the Access data.CAB or rewrite the original POS program. It reads the local `data.CAB`, resolves the selected records from `RedCajas`, then uses the original `HalaVenta`/ `qdriver.exe` exchange for `Tipo=Optima` and the original `pos.cab` tables for other compatible POS installations.

## Requirements

- Windows 10/11 x64.
- .NET 8 Desktop Runtime.
- Microsoft Access Database Engine 2016 (ACE OLE DB 12.0), same architecture as the app.
- The original `qdriver.exe` beside the published bridge executable when Optima network boxes are used.
- A Windows account with read access to the business `data.CAB`, the configured POS shares, and permission to run the original qdriver exchange.
- HTTPS access to the deployed 240 Control System Space.

## Publish

From a Windows machine with .NET 8 SDK:

```powershell
dotnet publish .\240ControlSystem.DesktopBridge.csproj -c Release -r win-x64 --self-contained false
```

Copy the original, licensed `qdriver.exe` beside `240ControlSystem.DesktopBridge.exe` if the business uses Optima boxes. The repository intentionally does not redistribute that proprietary executable.

## Pairing

1. Sign in to the business in 240 Control System and select the correct business.
2. In the existing desktop synchronization settings, issue a business-scoped desktop sync token. Do not share or commit the token.
3. Run the bridge, enter the HTTPS Space URL, token and the local `data.CAB` path.
4. Start the bridge. It validates the token against the server and polls only the queue belonging to that business.
5. Keep the computer running and connected to the POS network while a pull request is pending.

The token is stored with Windows DPAPI under the current Windows user profile. Revoke it from the platform when the workstation is retired or compromised.

## Current command

`pull_pos_sales` receives department and selected `RedCajas.IdCaja` values. The bridge validates the department/caja relationship from the local CAB, reads each selected POS, merges item quantities by code, and returns cash/transfer totals and per-caja diagnostics. The web app keeps the result as a reviewable operation; importing it creates a **draft** sale only after all codes map to active Cartas Técnicas. It never posts inventory automatically.

## Safety / limitations

- The bridge does not run arbitrary SQL or arbitrary commands received from the server.
- The command type is allow-listed. The only current command is `pull_pos_sales`.
- A failed or unreachable POS is reported; the bridge does not fabricate a zero sale.
- The bridge needs the real Access engine and the real data.CAB/POS network to be validated end-to-end. Synthetic CI tests do not prove compatibility with a particular CAB version or qdriver installation.

## Offline consultation and last-read cache

A successful `pull_pos_sales` result is saved in the selected business database and published as a versioned, compressed snapshot in the private business dataset. The server exposes the latest completed read at `GET /api/desktop/bridge/latest?department_id=<id>`. The web sales form offers **Usar última lectura guardada**: it loads that cached read even if every Windows workstation and POS terminal is powered off. The response includes `snapshot_at`, `age_seconds` and `is_stale`; after 15 minutes it is explicitly marked old. The UI must not present this as live POS data.

When a business is selected after a server restart, the platform restores the latest verified database snapshot first. It falls back to the raw `data.CAB` import only when no usable database snapshot exists. This preserves the cached POS read and web-side business records instead of resetting them to the raw CAB on each login.

A durable cache requires the private Hugging Face dataset settings (`CS240_HF_DATA_TOKEN` and `CS240_DATA_REPO_ID`) to be configured on the server. The bridge reports whether the server confirmed the snapshot upload. If it reports that the snapshot was not saved, the read may still exist in the running server's local database, but it is not guaranteed to survive an ephemeral server restart.

- The server queue is tenant-scoped. Use one token per trusted workstation and revoke tokens that are no longer needed.
