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

### Live verification
- [ ] Evaluate b3 during the Yas Marina Feature Race on 6 December 2026.
- [ ] Verify automatic session transition, live timing, driver flags and team names.
- [ ] Review capture completeness after the race.

## Release rules
Keep b3 and the running collector unchanged before the live test. Development on dev, CI before promotion to beta, install only from beta or main. Calendar-based versions (v2026.12.0b4 proposed). Keep the permanent dashboard resource URL without version query parameters. No stable release until verified.
