# FormulaSeries roadmap

## Next development cycle — v2026.12.0b4 (proposed)

### Branding
- [ ] Adopt the approved FormulaSeries wordmark with the red stylised F, open-wheel race car, timing line and checkered motif (design approved 2026-12-05).
- [ ] Prepare transparent light-theme and dark-theme variants.
- [ ] Integrate the logo into the dashboard card header, preserving compact responsive layout.
- [ ] Add the wordmark to the GitHub README.
- [ ] Prepare a square integration icon for HA/HACS/Marketplace; verify applicable brand asset requirements.
- [ ] Prepare capture app icon and logo in the required formats, without changing collector runtime behaviour.
- [ ] Bundle frontend assets with the integration and verify automatic deployment/update.
- [ ] Verify logo legibility in both HA themes and at small sizes.

The approved image is in the project conversation; asset import and processing remain to be done.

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
- [ ] Move the podium above the timing/results table, visible by default after race completion; follow selected provisional/official classification.
- [ ] Use a responsive two-column desktop layout: timing/results table on the left, all auxiliary expanders (post-race changes, drivers championship, teams championship, race commentary and future auxiliary sections) in a right-hand sidebar.
- [ ] Keep the timing table wide enough for all timing columns and PTS; stack the sidebar below the table at narrow widths based on card/container width, not just viewport width.
- [ ] Preserve independent expander states, table scrolling, classification switching and theme compatibility.
- [ ] Implement only after the 6 December Feature Race; leave b4 release, beta, main and capture runtime unchanged before the race.

### Live verification
- [ ] Evaluate b3 during the Yas Marina Feature Race on 6 December 2026.
- [ ] Verify automatic session transition, live timing, driver flags and team names.
- [ ] Review capture completeness after the race.

## Release rules
Keep the running collector unchanged; b4 may be installed from beta after CI. Development on dev, CI before promotion to beta, install only from beta or main. Calendar-based versions (v2026.12.0b4 proposed). Keep the permanent dashboard resource URL without version query parameters. No stable release until verified.
