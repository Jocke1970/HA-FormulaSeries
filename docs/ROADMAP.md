# FormulaSeries roadmap

## Development roadmap — v2026.12.0b5

### Branding
- [x] Adopt the approved FormulaSeries wordmark with the red stylised F, open-wheel race car, timing line and checkered motif (design approved 2026-12-05).
- [ ] Prepare transparent light-theme and dark-theme variants.
- [x] Integrate the logo into the dashboard card header, preserving compact responsive layout.
- [x] Add the wordmark to the GitHub README.
- [ ] Prepare a square integration icon for HA/HACS/Marketplace; verify applicable brand asset requirements.
- [ ] Prepare capture app icon and logo in the required formats, without changing collector runtime behaviour.
- [x] Bundle frontend assets with the integration and verify automatic deployment/update.
- [ ] Verify logo legibility in both HA themes and at small sizes.

The approved wordmark is bundled as a cropped transparent WebP; a light backing plate maintains contrast in both themes. Dedicated dark variant, icon assets and HA theme verification remain pending.

### Race results and championship standings
- [x] Preserve timing data and separate FIA provisional and official Sprint classifications (documents 27 and 52).
- [x] Show post-race position/points changes and penalties with source links.
- [x] Add timing color presentation for explicit provider flags; unverified flags remain neutral.
- [x] Add event-scoped standings baseline and labelled Feature position-only projection. Automatic official document retrieval, valid-lap bonus and countback remain pending.
- [x] Add a podium view for P1–P3 after Sprint and Feature races, including driver flag and team.
- [ ] Add per-driver points allocation, using the applicable season-specific F2 scoring rules for Sprint, Feature, pole position, fastest lap and any shortened-race or eligibility exceptions; verify against official regulations.
- [ ] Add drivers' and teams' championship tables, with total points, positions, changes and points from the current race weekend.
- [ ] Obtain official results and championship standings as the authoritative baseline; distinguish provisional live calculations from confirmed results and reconcile penalties or later classification changes.
- [ ] Cache results and standings by season, round and session, avoiding duplicate points on replay/restart.
- [x] Show race points in a dedicated PTS column directly in the existing live timing table after race completion (Sprint and Feature). Hide the column during live running and non-race sessions. Mark provisional points until official classification is confirmed; reconcile subsequent penalties. Keep all existing timing columns. No separate points section is needed.
- [ ] Add compact expandable podium and championship sections to the dashboard card; keep live timing readable.
- [ ] Verify against the Yas Marina Sprint and Feature Race captures and official classifications before beta release.

### Post-finale dashboard layout (next beta)
- [x] Move the podium above the timing/results table, visible by default after race completion; follow selected provisional/official classification.
- [x] Use a responsive two-column desktop layout: timing/results table on the left, all auxiliary expanders (post-race changes, drivers championship, teams championship, race commentary and future auxiliary sections) in a right-hand sidebar.
- [x] Keep the timing table wide enough for all timing columns and PTS; stack the sidebar below the table at narrow widths based on card/container width, not just viewport width.
- [x] Preserve independent expander states, table scrolling, classification switching and theme compatibility.
- [ ] b5 development authorised during Feature Race; install only after the race. Keep deployed b4 and capture runtime unchanged.

### Session header and data freshness (next beta)
- [x] Track weather's last received/observed timestamp separately from timing, track status and session clock; initialise from the weather snapshot and update on weatherfeed events, resetting at session changes. Distinguish provider observation time from local reception time when both exist; never substitute a generic HA entity timestamp or fabricate an observation timestamp.
- [x] Show weather update time in local display time, optionally age while live; freeze the final session timestamp and do not mark archived weather as stale.
- [x] Show last timing update/connection freshness independently, with stale/disconnected/withheld states; avoid implying that a live connection means current weather.
- [x] Make the header visually session-aware: neutral waiting, green live/track clear, yellow SC/VSC/yellow flag, red suspended/red flag, neutral chequered finished/finalised. Use explicit text and icon alongside a restrained state-dependent border/gradient; preserve the FormulaSeries red brand independently.
- [x] Keep live indicator subtle and respect reduced-motion preferences. Distinguish connected/waiting from actual running; do not imply that green track status means a race has started.
- [ ] Verify timestamp handling and header state transitions against the Feature Race capture after the race.

### Live verification
- [ ] Evaluate b4 during the Yas Marina Feature Race on 6 December 2026.
- [ ] Verify automatic session transition, live timing, driver flags and team names.
- [ ] Review capture completeness after the race.

### b6 — TV sync
- [ ] Add adjustable presentation delay for synchronising live timing with delayed TV/stream broadcasts.
- [ ] Delay all race-derived visual information consistently (timing, positions, flags, commentary, podium, points and live championship projections); never leak undelayed results through the header.
- [ ] Keep raw capture and backend source timestamps undelayed; use a bounded timestamped playback buffer, with explicit buffering/insufficient-history status.
- [ ] Provide delay controls, live/reset mode, and persistent preference; decide range and increment during implementation.
- [ ] Test session changes, reconnects, restarts, changing delay, and end-of-session playback.

### Starting grid and tyres (next cycle)
- [ ] Dedicated staggered pre-race grid view using verified grid data, not qualifying order; handle penalties and pit-lane starts.
- [ ] Show each driver's best valid qualifying time on the starting grid, plus qualifying position and optionally gap to the fastest qualifier. Join by event/session and stable driver identity, not grid position; preserve grid penalties and Sprint reversed-grid order independently. Obtain times from the matching qualifying capture or official classification, cache them per round, and display unavailable times as a dash rather than using race lap times. Handle replacement drivers and deleted qualifying times; verify against official grid and qualifying results.
- [x] Inspect Feature Race capture for structured tyre compound, stint, age or pit-stop data. Sprint capture (3,097 records) and qualifying snapshot contain no structured tyre fields; do not infer compounds from pit visits or commentary.
- [ ] Investigate additional documented public feeds if tyre data remains absent.

### Shortened races and time limits (b6 scoring priority)
- [ ] Replace the event-specific 33-lap full-distance scoring guard with season- and series-specific rules and verified scheduled distance. FIA F2 2026 Sporting Regulations V3 (24 June 2026), arts. 5.3, 6.3, 6.5: https://www.fia.com/system/files/documents/2026_fia_f2_sporting_regulations_v3_24-06-2026.pdf
- [ ] Track scheduled laps separately from amended target, completed leader laps, remaining time and red-flag suspension; identify time-limited finish from explicit feed/official evidence, not inference alone.
- [ ] Implement Sprint and Feature scoring tiers: fewer than 2 laps or fewer than 2 leader laps without SC/VSC intervention = no points for shortened races; below 25%, 25–<50%, 50–<75%, and >=75% use applicable tables. Respect official rounded lap count and formation-lap rules.
- [ ] Feature tier arrays: [6,4,3,2,1], [13,10,8,6,5,4,3,2,1], [19,14,12,10,8,6,4,3,2,1], [25,18,15,12,10,8,6,4,2,1]. Sprint: [3,2,1], [5,4,3,2,1], [8,7,6,5,4,3,2,1], [10,8,6,5,4,3,2,1].
- [ ] Fastest valid lap bonus requires at least 50% scheduled distance and eligible top-10 classification; verify official award. Do not double-count pole points.
- [ ] Display shortened/time-limited race in header, original distance and actual completed distance, scoring tier, and conditional championship projection; pending evidence must remain unknown, not zero or official.
- [ ] Replay Yas Marina Feature capture, especially red flag, restart, clock/finish and classification. Test threshold boundaries, missing evidence, SC/VSC, and revised FIA classification. b5 currently projects full-distance position points during running and withholds final Feature points below 33 laps; do not treat that projection as confirmed.

### b6 — observed live UI issues
- [ ] Fix Safety Car state mapping: during the Yas Marina Feature restart (2026-12-06 11:03 Swedish time), provider Message "SCDeployed" was displayed as green "LIVE · SCDeployed". Normalise compact provider status names and explicitly map SCDeployed to yellow "SAFETY CAR"; inspect actual VSC, SC ending and restart values in capture before mapping. Test precedence over generic Started/Running status.
- [x] Verify timing BEST field semantics against raw Feature data: some displayed best times increased after red-flag restart (e.g. Dürksen); distinguish provider corrections/deleted laps from partial merge or session-reset issues, rather than blindly retaining the historical minimum.
- [x] Verify whether the provider's weather snapshot values are current observations; b5 timestamps refer to receipt, not observation.

### b6 — driver-specific race control and timing readability
- [ ] Investigate the 2026-12-06 Yas Marina Feature Race black-and-white warning for car #15 Alexander Dunne (track limits, reported around 11:26 Swedish time) in captured driver status, datafeed, commentary and any available official race-control feed. Determine whether structured driver-specific warning messages exist; if only commentary is available, label its source and do not invent infringement counts.
- [ ] Show a high-contrast black/white diagonal flag icon next to the affected driver's name with accessible text and details (reason, lap/time, source if provided). Treat warnings separately from track-wide flags and time penalties; never change classification or points merely because a warning is issued.
- [ ] Maintain timestamped, deduplicated driver-specific incident history per session; support explicit penalty notices, changes and corrections, reset at session transition, and replay consistently through the TV-sync buffer. Verify against raw Feature Race data before claiming support.
- [ ] Improve timing contrast and numeric readability in both HA themes: larger semibold tabular numbers, dark primary text in light theme, readable secondary text, subtle tinted timing-cell backgrounds with high-contrast purple/green/yellow values. Preserve status semantics and neutral missing values.
- [ ] Make the whole POS cell visibly green/red for gained/lost positions with a legible signed delta relative to start grid; neutral if unchanged or grid unknown. Apply the same design principle to MotoGP separately.
- [ ] Allow the timing panel more width (approximately 75/25 desktop or configurable); preserve sticky position/driver columns, responsive stacking and readable numeric columns.

### b6 — verified Feature Race capture findings (6 Dec 2026)
- [x] Inspect raw Feature archive: 3,187 records (3,096 inbound, 91 outbound), 90 full snapshots and 2,744 feed events; captured 09:05:00–10:34:53 UTC, no recorded connection errors. Archive ends before completion marker; no Finalised status observed (last state Finished).
- [x] Collector termination validated by complete Feature archive: Finished received 10:29:44 UTC, Finalised received 10:37:22.870 UTC (source 10:37:20.712), completed at 10:52:43.844 UTC. Existing 15-minute grace worked; retain current logic. Finished alone is not evidence that the grace period should start.
- [ ] Use raw feed timestamp independently of capture receipt timestamp for data/weather/track/time/session; validate timezone (feed stamps are naive but align with UTC in this capture). First Feature snapshot 09:11:06 UTC still carried Sprint weather timestamp 2026-12-05 13:17:03.698; first current weather delta received 09:11:10 UTC. Snapshot polling must not make old source values appear fresh.
- [ ] Map observed track values 0=clear, 1=AllClear, 2=Yellow, 4=SCDeployed, 5=Red. Aborted persisted through temporary suspension even as track went AllClear; only Started signalled resumption. VSC unobserved.
- [ ] Preserve provider BEST corrections (not monotonic historical minimum). Car 2 changed lap 6 1:40.849 to lap 5 2:26.968 at 09:53:56 UTC; car 9 changed 1:38.930 to 1:40.398 at 10:29:44 UTC, then 1:38.976. Track history corrections without inventing their cause. 18 sector updates over 300 s during restart: distinguish extended/interrupted sector time from comparable racing time, retain raw values.
- [ ] Use pre-start matching Feature grid (22 unique positions, snapshot 09:18:09 UTC before Started at 09:18:24); preserve through red-flag restart. Avoid previous Sprint data in first six snapshots.
- [x] No structured tyre compound, stint, age or per-driver race-control warnings in captured feeds. InPit, PitOut, Stopped, status.ts and pits.Value present. Pit count includes suspension/SC visits; not a tyre-change counter. All snapshot Retired flags were zero, including stopped non-finishers.
- [ ] Replay commentary for explicit timed race (10:05:02 UTC), Dunne black/white warning (10:26:25), noted track limits (10:27:44), five-second penalty (10:28:05). Preserve raw text and source; no duplicate events on snapshot/replay, no assumptions about official penalty application.
- [ ] Finished at 10:29:44 UTC; subsequent timing correction received through at least 10:30:46 source time. Latest captured classification has Ugochukwu P1, Dunne P2, Beganovic P3, 22 completed laps. Do not reapply commentary penalty automatically to already adjusted timing. Verify official classification and scoring rules separately, including distinction between a time-limited finish and a suspended race that cannot resume.

### b6 — complete Feature archive verification (6 Dec 2026)
- [x] FINAL archive has 3,347 records (3,239 inbound, 108 outbound), 107 periodic full snapshots and both completion files. Original 3,187 records are an exact prefix. Final snapshot equals snapshot.json byte-for-byte. The appended records contain 36 weather events, one track Yellow event and one Finalised event; no further timing, stats or commentary events. Timing, stats and commentary snapshots unchanged from earlier archive.
- [x] Dunne penalty reconciliation: commentary at 10:28:05.938 UTC reports five seconds; car 15 completes lap 22 at 10:29:44.286 received, car 22 completes lap 22 at 10:29:49.810 with gap +3.5, then at 10:29:50.321 datafeed explicitly makes car 22 P1 and car 15 P2 +1.4. Use provider ordering and show penalty as separate incident annotation; never apply it twice.
- [ ] Keep live Finished state distinct from provider Finalised and independently verified FIA official classification. Post-finish track Yellow event received 10:35:56 must not override finished/finalised header. Do not treat final provider status as FIA document verification. Preserve late classification deltas after Finished; freeze final timing only after provider updates cease, not on initial chequered flag.
- [ ] Regression fixture: final provider top ten cars 22,15,7,25,24,5,17,3,8,1; 22 completed laps each. Fastest recorded BEST car 9 Minì 1:38.976 P14; car 1 Slater 1:38.980 P10. Verify bonus eligibility and distance/time-limit scoring separately against applicable FIA rules and official classification.

### Capture retention — rolling race weekends
- [ ] Default retention: current and immediately preceding distinct race weekends per series, across season boundaries. Group all practice, qualifying, Sprint and Feature session directories by verified event identity (series/season/round), not by individual session dates or folder modification times.
- [ ] Run cleanup at a safe session lifecycle boundary (after successful capture completion and on idle startup). Never delete an active, incomplete, unrecognised or manually protected capture. Do not remove the previous weekend until the new weekend has been successfully identified and captured; when identity is ambiguous, skip cleanup and log why.
- [ ] Make retained weekend count configurable (default 2; optional unlimited), log proposed/actual deletion and reclaimed space, support dry-run, restrict deletion to validated child paths under the managed capture root, and never follow symlinks. Test season rollover, series independence, repeated startup, incomplete sessions, manual archives and concurrent capture.
- [ ] Preserve compact qualifying results, starting grids, race classifications, championship standings and their provenance independently of raw capture retention. Keep qualifying data available for both races after HA restart; only prune raw sessions when dependent summaries are safely persisted.
- [ ] Keep manually exported regression archives (including Yas Marina 2026 FINAL) outside automatic cleanup scope; no retroactive deletions before implementation and verification.

### Optional GitHub archive before local pruning
- [ ] Offer opt-in archive-before-prune to a user-configured dedicated private repository (proposed HA-FormulaSeries-Archive), using one GitHub Release per verified series/season/round and compressed archive assets, not raw logs in Git history. Check data redistribution/retention rights and inspect/sanitise sensitive headers, credentials and identifiers before enabling export.
- [ ] Use a narrowly scoped repository credential (fine-grained Contents write, limited to archive repo), securely configured in capture app, never in logs, manifests or commits. Verify target identity and private visibility before upload. No automatic external upload by default.
- [ ] Package completed weekend sessions with manifest, schema version, capture completeness, byte sizes and SHA-256. Verify uploaded asset state, size and digest (or download and hash if digest unavailable) and record durable archive receipt before any local deletion. Never delete on timeout, mismatch, missing credential, incomplete capture or ambiguous event identity. Use deterministic event/asset IDs and idempotent retry; handle changed archive content without silently overwriting.
- [ ] Provide local-only, archive-before-prune, and unlimited/disabled retention modes. Keep permanent summaries independently, and provide archive restore/replay validation. Test upload failure, expired credential, duplicate upload, checksum mismatch and season transition. Do not create repo, upload data or delete logs until explicitly configured and authorised.

### b6 — FIA official classification reconciliation
- [ ] Independent FIA document discovery/polling in the integration (not the capture app), keyed to series, season, round and session; start after race finish and resume pending checks after HA restart. Proposed cadence: 15 minutes until official classification; then hourly for 24 hours and daily for 7 days, configurable and with bounded backoff on errors. No request on each sensor update.
- [ ] Verify document type, event/session identity, revision and publication timestamp; distinguish provisional classification, steward decisions, final classification and later amended classifications. Use the actual FIA document as authority, not a title alone; preserve document number, URL, publication time and retrieval time. If parsing fails or a source is unreachable, keep last verified data and expose status, not invented results.
- [ ] Persist immutable provider timing result and versioned official classification separately, plus official driver/team standings. Atomically update classification, podium, race points and championship baseline from matching verified documents; avoid double-counting or automatically reapplying commentary penalties. Provide selectable timing vs official result views and clear revision/change indicators, including DSQ.
- [ ] Regression case: Yas Marina 2026 Feature provider Finalised Ugochukwu P1 vs later FIA classification reportedly Dunne P1, Beganovic P2, Bennett P3 following Ugochukwu DSQ. Re-fetch and verify actual FIA documents 55, 70, 72, 73, 74, 75 and publication times before embedding fixtures or claiming official facts. Verify scoring, fastest lap bonus and team standings against documents. Preserve raw capture and existing collector completion logic.
- [ ] Test delayed publication, amended final result, wrong session/season, missing or malformed document, partial standings, duplicate document, restart, source outage and replay spoiler prevention. Keep historical results available independently of raw-log retention.

- [x] First b6 implementation: manually verified Yas Marina Feature classification and championship standings from FIA docs 73–75, separate from provider timing. DSQ and NC distinct. Generic document discovery, automated extraction and revision persistence remain open; do not imply this fixture is automatic or use it for other rounds.

- [x] Initial persistent FIA index polling and revision discovery on dev: 15 min pending, 1 h first day, daily through day 8; separate timer, known Yas Marina 2026 event registry, candidate only (PDF content not automatically verified). Test parser against fixtures; live HTML layout and generalized event discovery still require verification. A newer candidate must be displayed as verification pending, not automatically replace verified results.

- [x] Add conservative two-page race PDF candidate parser: verify steward cover number, event/year and session, match all car numbers and driver names, preserve NC/DSQ and fastest-lap eligibility, store candidate and SHA-256 separately. No automatic application until PDF extraction on actual bytes and championship reconciliation are verified. Synthetic parser fixtures, live direct download blocked in development environment. The current registered event is still Yas Marina only.

### b6 release scope
- FIA result reconciliation, document discovery and experimental PDF candidate parser only. Remaining roadmap work moves to subsequent betas; no automatic application of downloaded results yet. Verify installed HA sensor/card, FIA index state and parser errors against real documents.

### b7 — result and championship readability
- [x] High-contrast full championship delta cells, stronger total points and signed points changes for drivers and teams.
- [x] Official result-row markers for known penalties, DSQ and official position changes; expand for reason/source, separate from starting-grid delta. Feature Dunne five-second penalty from recorded commentary is already applied in provider timing; annotation only.
- [x] Full color position cells and larger timing numbers; wider desktop timing panel. Browser/HA theme validation pending. Complete Race Control incident extraction and sector contrast remain open.

## Release rules
Keep the running collector unchanged; b5 may be installed from beta after CI and the Feature Race. Development on dev, CI before promotion to beta, install only from beta or main. Calendar-based versions (v2026.12.0b7). Keep the permanent dashboard resource URL without version query parameters. No stable release until verified.
