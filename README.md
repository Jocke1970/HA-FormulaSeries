# HA-FormulaSeries
Experimental Home Assistant project for Formula 2 timing, with potential F3 and F1 Academy support later.

## Discovery collector
On Home Assistant OS, add https://github.com/Jocke1970/HA-FormulaSeries#dev as an app repository, install FormulaSeries Capture and configure seconds=60. Start manually and check logs. For race capture, use seconds=7200. Output: /share/HA-FormulaSeries/captures/. Not a HACS integration yet.

The F2 SignalR methods were observed in the public browser client. Live standalone connection, reconnect and HA container build still require verification. Data captures stay local. No live delta merging, official classification or championship data yet. Public visibility is not an open-data license.

Release flow: dev -> beta -> main.
