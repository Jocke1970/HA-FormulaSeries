# FormulaSeries UI preview 2026.12.0b4

The existing capture app stays running. The integration only tails the local JSONL file; it never contacts FIA and never writes to the capture directory.

## Marketplace (integration category)
Add Jocke1970/HA-FormulaSeries as a custom integration repository, select the beta release explicitly and restart Core. The dashboard JS file is bundled with the integration. On integration startup it is automatically installed or updated in /config/www/ha-formulaseries/. Register the permanent resource URL below once; no manual file copying on updates. The capture app is separate; do not replace it during a race weekend.

## Manual installation on HA OS (beta preview)
From Terminal & SSH (or Studio Code terminal):
~~~bash
git clone --branch beta --single-branch https://github.com/Jocke1970/HA-FormulaSeries.git /tmp/ha-formulaseries-ui
mkdir -p /config/custom_components
cp -r /tmp/ha-formulaseries-ui/custom_components/formula_series /config/custom_components/
ha core check
~~~
Restart Home Assistant Core if the check passes. Do not stop or update the collector. Add FormulaSeries via Settings > Devices & services > Add integration. Add a dashboard JavaScript module resource: /local/ha-formulaseries/formula-series-card.js (no version query parameter). Add a manual card:
~~~yaml
type: custom:formula-series-card
entity: sensor.formulaseries_f2_timing
~~~
Verify the exact sensor entity ID in Developer Tools > States. Enable Advanced Mode if Resources is hidden. Live state refreshes every two seconds; the latest scheduled capture is selected automatically. Historical raw data remains local. The UI shows the last available session until the next session is detected; waiting is displayed if a new capture still contains the previous session.
  
Offline: python tools/replay.py /path/to/frames.jsonl --history. Optional --limit N stops after N log lines. This is a state reconstruction CLI, not an interactive replay UI yet.

Limitations: no championship standings, tyre metadata, official classification or complete first-lap history; grid is derived from the Started transition and may be absent on late capture; clock is the last server value, not extrapolated. Timing state is provisional. No raw FIA captures included in this public repo. UI is experimental; HA runtime still requires installation testing. 

Install only from beta or main. Never install from dev.

Driver team and sporting nationality are bundled from FIA Yas Marina document 8 for round 14, 2026 only. Other events show unknown metadata until a verified roster is available. Automatic roster retrieval is not implemented yet.

## b4 results
FIA documents 27 and 52 are bundled as separate Sprint classifications for Yas Marina only. Original timing frames and driver rows are unchanged. The card defaults to official when available; the result switch, podium and changes section retain the provisional version. Official post-Sprint championship baseline (5 Dec 2026) is bundled. Feature projection uses only full-distance position points (no fastest-lap bonus or countback); official Feature classification, shortened-race rules and automatic source retrieval are pending. Missing provider timing color flags remain neutral. Branding assets remain on the roadmap.

## b5 dashboard
Podium above results, auxiliary sections on the right at card widths of 1000px or more; stacked at narrow widths. Header follows session and track status. Weather, timing, track and clock display independent capture receipt timestamps, not provider observation times. Logo deployed with the card; resource URL unchanged. TV sync, start grid, official Feature results and tyre discovery remain pending.
