# HA-FormulaSeries

![FormulaSeries](custom_components/formula_series/frontend/formulaseries-header.webp)

Experimental F2 collector for Home Assistant OS. Add https://github.com/Jocke1970/HA-FormulaSeries#beta to the app store repositories and install FormulaSeries Capture. Start once and enable Start on boot. Auto mode (default) checks the GreenFlag TV F2 ICS calendar hourly, with local cached data and verified Yas Marina 2026 fallback times. It wakes 10 minutes before each pass, captures for up to four hours after scheduled start, and ends 15 minutes after a matching Finalised snapshot. It uses UTC internally and requests a snapshot once per minute during capture. Session type/date must match before saving the canonical snapshot or ending early. Live deltas are recorded, not merged. Actual race session naming and final status are not live verified. Restart resumes incomplete sessions within their window. Manual mode captures for seconds then exits. Switch back to auto and start after manual testing.

Files: /share/HA-FormulaSeries/captures/F2/<year>/<date>_<session>/ (append-only frames.jsonl, session.json, latest matching snapshot.json, final_snapshot.json when observed, completed.json after grace). Raw snapshots may belong to previous sessions and are timestamped. No auto-delete; monitor disk usage. Calendar cache is local. No HA API access. Third-party feed availability and provider usage terms require review. Not a HACS integration yet.

Release flow: dev -> beta -> main.

Install only from beta (testing) or main (stable). The dev branch is exclusively for development and CI. UI installation: see [docs/UI.md](docs/UI.md).

Beta v2026.12.0b6 adds event-scoped FIA Feature results and championship reconciliation for Yas Marina 2026, persistent FIA document monitoring and experimental PDF candidate parsing. New PDF candidates do not replace verified results automatically. Other events, live PDF verification and further timing/UI features remain pending. The capture app is unchanged.

Beta v2026.12.0b7 improves standings contrast, grid movement cells and official result annotations (penalties, DSQ and position changes). Official corrections remain distinct from starting-grid movement; no scoring or collector changes.

Development plans: [Roadmap](docs/ROADMAP.md).
