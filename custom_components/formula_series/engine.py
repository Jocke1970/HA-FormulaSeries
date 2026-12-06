"""Replay and incremental state reconstruction for captured F2 SignalR messages."""
from __future__ import annotations

import copy
import json
from pathlib import Path
from datetime import datetime, timezone

# FIA Yas Marina 2026, document 8: https://www.fia.com/system/files/decision-document/2026_yas_marina_event_-_f2_entry_list_-_yas_marina_2026.pdf
ROSTER = {
    "1": ("SLA", "GB", "Invicta Racing"),
    "2": ("DUR", "PY", "Invicta Racing"),
    "3": ("MIY", "JP", "Hitech"),
    "4": ("BIL", "PL", "Hitech"),
    "5": ("LEO", "MX", "Campos Racing"),
    "6": ("TSO", "BG", "Campos Racing"),
    "7": ("BEG", "SE", "DAMS Lucas Oil"),
    "8": ("MON", "CO", "DAMS Lucas Oil"),
    "9": ("MIN", "IT", "MP Motorsport"),
    "10": ("GOE", "DE", "MP Motorsport"),
    "11": ("LAC", "IT", "PREMA Racing"),
    "12": ("BOY", "ES", "PREMA Racing"),
    "14": ("STE", "NO", "Rodin Motorsport"),
    "15": ("DUN", "IE", "Rodin Motorsport"),
    "16": ("TAP", "FI", "ART Grand Prix"),
    "17": ("INT", "TH", "ART Grand Prix"),
    "20": ("FIT", "BR", "AIX Racing"),
    "21": ("PIN", "GB", "AIX Racing"),
    "22": ("UGO", "US", "Van Amersfoort Racing"),
    "23": ("VIL", "MX", "Van Amersfoort Racing"),
    "24": ("VAN", "NL", "TRIDENT"),
    "25": ("BEN", "GB", "TRIDENT"),
}

def driver_metadata(details, number, tla):
    """Match event and driver identity; return no data for other events."""
    if (str(details.get("Season", "")) != "Formula 2 2026"
            or str(details.get("Round", "")) != "Round 14"
            or str(details.get("Date", ""))[:10] not in
            {"2026-12-04", "2026-12-05", "2026-12-06"}):
        return {}
    row = ROSTER.get(str(number))
    if not row or str(tla).upper() != row[0]:
        return {}
    return {"nationality": row[1], "team": row[2]}


def merge(old, patch):
    """Null in a delta means no update; arrays of identified entries merge by ID."""
    if patch is None:
        return copy.deepcopy(old)
    if isinstance(patch, dict):
        result = copy.deepcopy(old) if isinstance(old, dict) else {}
        for k, v in patch.items():
            if v is not None:
                result[k] = merge(result.get(k), v)
        return result
    if isinstance(patch, list) and patch and all(isinstance(v,dict) and "Id" in v for v in patch):
        result = {str(v["Id"]):copy.deepcopy(v) for v in (old or []) if isinstance(v,dict) and "Id" in v}
        for v in patch:
            k = str(v["Id"])
            result[k] = merge(result.get(k),v)
        return list(result.values())
    return copy.deepcopy(patch)

def field(row, name, default=""):
    value = row.get(name)
    return value.get("Value",default) if isinstance(value,dict) else default

def as_int(value, default=0):
    try:
        return int(value)
    except (ValueError,TypeError):
        return default

def session_kind(value):
    s = str(value).lower().replace("_"," ")
    for token,k in [("sprint","sprint_race"),("feature","feature_race"),("qualif","qualifying"),("practice","practice")]:
        if token in s:
            return k
    return ""

def identity(details):
    return tuple(str(details.get(k,"")) for k in ("Season","Round","Race","Date","Session"))

def time_ms(value):
    try:
        parts = str(value).split(":")
        return round(sum(float(p)*60**i for i,p in enumerate(reversed(parts)))*1000)
    except (ValueError,TypeError):
        return 0


# Event-scoped source data, verified 2026-12-05 against FIA documents 27/52
# and the official F2 standings following the Sprint. No Feature result yet.
FIA_PREFIX = "https://www.fia.com/system/files/decision-document/2026_yas_marina_event_-_f2_race_1_sprint_-_"
PROVISIONAL_URL = FIA_PREFIX + "provisional_classification.pdf"
OFFICIAL_URL = FIA_PREFIX + "final_classification.pdf"
# number, gap, interval, race points (including fastest-lap bonus)
SPRINT_PROVISIONAL = [
    ("7","–","–",10),("9","+1.439","+1.439",8),("5","+2.174","+0.735",6),
    ("6","+2.657","+0.483",6),("2","+3.287","+0.630",4),("15","+6.363","+3.076",3),
    ("1","+8.740","+2.377",2),("10","+8.754","+0.014",1),("24","+9.408","+0.654",0),
    ("12","+13.082","+3.674",0),("3","+13.656","+0.574",0),("4","+18.745","+5.089",0),
    ("8","+19.069","+0.324",0),("14","+19.606","+0.537",0),("16","+22.014","+2.408",0),
    ("17","+22.618","+0.604",0),("20","+22.734","+0.116",0),("11","+23.196","+0.462",0),
    ("25","+27.125","+3.929",0),("23","+55.551","+28.426",0),("21","1 LAP","1 LAP",0),("22","DNF","–",0),
]
SPRINT_OFFICIAL = [
    ("7","–","–",10),("9","+1.439","+1.439",8),("6","+2.657","+1.218",7),
    ("2","+3.287","+0.630",5),("15","+6.363","+3.076",4),("5","+7.174","+0.811",3),
    ("1","+8.740","+1.566",2),("10","+8.754","+0.014",1),("24","+9.408","+0.654",0),
    ("12","+13.082","+3.674",0),("3","+13.656","+0.574",0),("4","+18.745","+5.089",0),
    ("14","+19.606","+0.861",0),("16","+22.014","+2.408",0),("20","+22.734","+0.720",0),
    ("11","+23.196","+0.462",0),("8","+24.069","+0.873",0),("17","+27.618","+3.549",0),
    ("25","+37.125","+9.507",0),("23","+60.551","+23.426",0),("21","1 LAP","1 LAP",0),("22","DNF","–",0),
]
# Additional penalties between documents 27 and 52, not penalties already applied.
PENALTIES = {"5":(5,"Track limits", "47"),"8":(5,"False start","36"),
             "17":(5,"Track limits","46"),"25":(10,"Track limits (2 × 5 s)","48, 49"),
             "23":(5,"Track limits","43")}
DRIVER_BASELINE = [
    ("DUN","A. Dunne",223),("TSO","N. Tsolov",220),("CAM","R. Camara",207),
    ("MIN","G. Mini",183),("LEO","N. Leon",160),("BEG","D. Beganovic",147),
    ("STE","M. Stenshorne",118),("DUR","J. Dürksen",105),("VAN","L. van Hoepen",96),
    ("MAI","K. Maini",94),("MIY","R. Miyata",82),("INT","T. Inthraphuvasak",71),
    ("GOE","O. Goethe",56),("VIL","R. Villagomez",43),("BEN","J. Bennett",38),
    ("BIL","R. Bilinski",36),("MON","S. Montoya",31),("FIT","E. Fittipaldi",28),
    ("HER","C. Herta",26),("BOY","M. Boya",21),("VAR","N. Varrone",15),
    ("SHI","C. Shields",10),("SLA","F. Slater",2),("YAM","H. Yamakoshi",2),
    ("UGO","U. Ugochukwu",2),("LAC","N. Lacorte",0),("TAP","T. Taponen",0),("PIN","N. Pino",0),
]
TEAM_BASELINE = [("Campos Racing",380),("Rodin Motorsport",341),("Invicta Racing",314),
    ("MP Motorsport",239),("DAMS Lucas Oil",184),("ART Grand Prix",165),("TRIDENT",134),
    ("Hitech",108),("Van Amersfoort Racing",62),("PREMA Racing",51),("AIX Racing",38)]

def timing_color(value, flags):
    if time_ms(value)<=0:
        return "missing"
    if flags.get("OverallFastest") in (True,1,"1"):
        return "purple"
    if flags.get("PersonalFastest") in (True,1,"1"):
        return "green"
    if flags.get("OverallFastest") in (False,0,"0") and flags.get("PersonalFastest") in (False,0,"0"):
        return "yellow"
    return ""

def feature_points(rows, final=False):
    """Estimate full-distance position points; fastest valid lap needs FIA confirmation."""
    if len(rows)!=22 or {r["position"] for r in rows}!=set(range(1,23)):
        return None
    leader=next(r for r in rows if r["position"]==1)
    if final and leader["laps"]<33:
        return None
    if not final and leader["laps"]<1:
        return None
    scale=(25,18,15,12,10,8,6,4,2,1)
    return {r["number"]:(scale[r["position"]-1] if r["position"]<=10 and
        (not final or r["laps"]>=int(leader["laps"]*.9)) else 0) for r in rows}

def standings_view(rows, extra=None):
    """Post-Sprint baseline; derive projections without mutating or accumulating it."""
    drivers={}; teams={}
    for r in rows:
        pts=(extra or {}).get(r["number"],0)
        if r.get("tla"):
            drivers[r["tla"]]=pts
        if r.get("team"):
            teams[r["team"]]=teams.get(r["team"],0)+pts
    def table(base, additions):
        data=[{"name":name,"points":pts+additions.get(key,0),"added":additions.get(key,0),
               "base_position":i,"position":i,"change":0} for i,(key,name,pts) in enumerate(base,1)]
        if extra is not None:
            data.sort(key=lambda r:(-r["points"],r["base_position"]))
            counts={}
            for r in data: counts[r["points"]]=counts.get(r["points"],0)+1
            for i,r in enumerate(data):
                r["position"]=next(j+1 for j,t in enumerate(data) if t["points"]==r["points"])
                r["change"]=None if counts[r["points"]]>1 else r["base_position"]-i-1
        return data
    return {"drivers":table(DRIVER_BASELINE,drivers),"teams":table([(n,n,p) for n,p in TEAM_BASELINE],teams),
            "projected":extra is not None,
            "note":"Projection: full-distance position points only; fastest lap, penalties and countback pending." if extra is not None else "Official F2 standings after Sprint, 5 Dec 2026.",
            "driver_source":"https://www.fiaformula2.com/en/standings/2026/drivers",
            "team_source":"https://www.fiaformula2.com/en/standings/2026/teams"}

# Verified against FIA docs 73–75, published 2026-12-06 16:42–16:45 CET.
FEATURE_OFFICIAL_URL = "https://www.fia.com/system/files/decision-document/2026_yas_marina_event_-_f2_race_2_feature_-_final_classification.pdf"
FEATURE_DRIVER_URL = "https://www.fia.com/system/files/decision-document/2026_yas_marina_event_-_f2_driver_championship_-_yas_marina_2026.pdf"
FEATURE_TEAM_URL = "https://www.fia.com/system/files/decision-document/2026_yas_marina_event_-_f2_team_championship_-_yas_marina_2026.pdf"
# Number, gap, interval, best time, best lap, points.
FEATURE_OFFICIAL = [
    ("15","–","–","1:39.957",12,19), ("7","+0.570","+0.570","1:39.629",14,14),
    ("25","+1.688","+1.118","1:40.434",12,12), ("24","+5.306","+3.618","1:39.962",13,10),
    ("5","+6.550","+1.244","1:40.125",12,8), ("17","+11.265","+4.715","1:40.518",14,6),
    ("3","+14.641","+3.376","1:40.327",12,4), ("8","+16.707","+2.066","1:40.168",14,3),
    ("1","+17.273","+0.566","1:38.980",15,3), ("23","+17.800","+0.527","1:39.934",12,1),
    ("14","+21.119","+3.319","1:39.828",12,0), ("2","+25.382","+4.263","1:39.428",14,0),
    ("9","+27.061","+1.679","1:38.976",22,0), ("11","+35.602","+8.541","1:40.712",18,0),
    ("20","+40.952","+5.350","1:40.524",13,0), ("21","+42.244","+1.292","1:41.207",12,0),
    ("4","+59.905","+17.661","1:40.541",20,0),
]
FEATURE_NC = [("16",6,"2:25.154",5),("10",3,"",0),("6",0,"",0),("12",0,"",0)]
FEATURE_DRIVER_TOTALS = [
    ("DUN",242),("TSO",220),("CAM",207),("MIN",183),("LEO",168),("BEG",161),
    ("STE",118),("VAN",106),("DUR",105),("MAI",94),("MIY",86),("INT",77),
    ("GOE",56),("BEN",50),("VIL",44),("BIL",36),("MON",34),("FIT",28),
    ("HER",26),("BOY",21),("VAR",15),("SHI",10),("SLA",7),("YAM",2),
    ("UGO",2),("LAC",0),("TAP",0),("PIN",0),
]
FEATURE_TEAM_TOTALS = [("Campos Racing",388),("Rodin Motorsport",360),("Invicta Racing",319),
    ("MP Motorsport",239),("DAMS Lucas Oil",201),("ART Grand Prix",171),("TRIDENT",156),
    ("Hitech",112),("Van Amersfoort Racing",63),("PREMA Racing",51),("AIX Racing",38)]


def feature_official(rows):
    """Manually verified event fixture; never calculate or reapply steward penalties."""
    by_number = {r["number"]:r for r in rows}
    if set(by_number)!=set(ROSTER) or any(
            str(r.get("tla","")).upper()!=ROSTER[n][0] for n,r in by_number.items()):
        return None
    if max((r.get("laps",0) for r in rows), default=0)!=22:
        return None
    items=[]
    for pos,(n,gap,interval,best,lap,pts) in enumerate(FEATURE_OFFICIAL,1):
        r=copy.deepcopy(by_number[n])
        r.update(position=pos, gap=gap, interval=interval, best=best, best_lap=lap,
                 laps=22, points=pts, bonus=n=="1", classified=True,
                 classification_status="classified")
        items.append(r)
    for n,laps,best,lap in FEATURE_NC:
        r=copy.deepcopy(by_number[n])
        r.update(position=999, gap="DNF", interval="", best=best, best_lap=lap,
                 laps=laps, points=0, bonus=False, classified=False, classification_status="NC")
        items.append(r)
    r=copy.deepcopy(by_number["22"])
    r.update(position=999,gap="DSQ",interval="",best="",best_lap=0,last="",last_color="",
             laps=None,sectors=[],best_sectors=[],speeds=[],points=0,bonus=False,
             classified=False,classification_status="DSQ")
    items.append(r)
    return {"rows":items,"source":FEATURE_OFFICIAL_URL,"label":"Official · FIA doc 73",
            "published_at":"2026-12-06T15:42:00Z","document":73}


def feature_official_standings():
    def table(base, totals):
        previous={k:(i,n,p) for i,(k,n,p) in enumerate(base,1)}
        return [{"name":previous[k][1],"position":i,"base_position":previous[k][0],
                 "points":p,"added":p-previous[k][2],"change":previous[k][0]-i}
                for i,(k,p) in enumerate(totals,1)]
    return {"drivers":table(DRIVER_BASELINE,FEATURE_DRIVER_TOTALS),
            "teams":table([(n,n,p) for n,p in TEAM_BASELINE],FEATURE_TEAM_TOTALS),
            "projected":False,"note":"Official FIA championship standings · docs 74/75; changes since post-Sprint baseline include pole points.",
            "driver_source":FEATURE_DRIVER_URL,"team_source":FEATURE_TEAM_URL}


def classifications(rows, details, status):
    """Keep original timing rows intact; expose separately labelled classifications."""
    result={"provisional":None,"official":None,"changes":[],"standings":None}
    kind=session_kind(details.get("Session"))
    final=status.lower() in ("finished","finalised")
    if (str(details.get("Season"))!="Formula 2 2026" or str(details.get("Round"))!="Round 14"
            or str(details.get("Date",""))[:10] not in ("2026-12-05","2026-12-06")):
        return result
    by_number={r["number"]:r for r in rows}
    if kind=="sprint_race" and final and str(details.get("Date"))[:10]=="2026-12-05":
        if set(by_number)!={x[0] for x in SPRINT_OFFICIAL}:
            return result
        # Only join official records to matching driver identities.
        if any(str(by_number[n].get("tla","")).upper()!=ROSTER[n][0] for n in by_number):
            return result
        def classification(entries, source, label):
            items=[]
            for pos,(n,gap,interval,pts) in enumerate(entries,1):
                r=copy.deepcopy(by_number[n])
                r.update(position=pos, gap=gap, interval=interval, points=pts,
                         bonus=n=="6", classified=n!="22")
                items.append(r)
            return {"rows":items,"source":source,"label":label}
        result["provisional"]=classification(SPRINT_PROVISIONAL,PROVISIONAL_URL,"Provisional · FIA doc 27")
        result["official"]=classification(SPRINT_OFFICIAL,OFFICIAL_URL,"Official · FIA doc 52")
        before={r["number"]:r for r in result["provisional"]["rows"]}
        for r in result["official"]["rows"]:
            old=before[r["number"]]
            penalty=PENALTIES.get(r["number"])
            if penalty or r["position"]!=old["position"] or r["points"]!=old["points"]:
                result["changes"].append({"number":r["number"],"name":r["name"],
                    "before":old["position"],"after":r["position"],"points_delta":r["points"]-old["points"],
                    "seconds":penalty[0] if penalty else 0,"reason":penalty[1] if penalty else "Reclassification",
                    "document":penalty[2] if penalty else ""})
        result["standings"]=standings_view(rows)
    elif kind=="feature_race" and str(details.get("Date"))[:10]=="2026-12-06":
        points=feature_points(rows,final) if status.lower() in ("started","finished","finalised") else None
        result["standings"]=standings_view(rows,points)
        if final and rows:
            items=copy.deepcopy(rows)
            for r in items:
                r["points"]=points.get(r["number"]) if points is not None else None
                r["classified"]=None
            result["provisional"]={"rows":items,"source":None,
                "label":"Provisional timing · position points estimate; bonus pending" if points is not None else "Provisional timing · scoring pending"}
            official=feature_official(rows)
            if official is not None:
                result["official"]=official
                result["standings"]=feature_official_standings()
                for r in official["rows"]:
                    old=by_number[r["number"]]
                    if r["number"] in ("15","22") or (r["classified"] and r["position"]!=old["position"]):
                        result["changes"].append({"number":r["number"],"name":r["name"],
                            "before":old["position"],"after":r["position"] if r["classified"] else "DSQ",
                            "points_delta":None,"seconds":0,
                            "reason":"Technical non conformity" if r["number"]=="22" else "Reclassification",
                            "document":"72" if r["number"]=="22" else "73",
                            **({"penalty_seconds":5,"penalty_reason":"Track limits · already applied in timing","penalty_source":"Timing commentary"} if r["number"]=="15" else {})})
    return result


class State:
    def __init__(self):
        self.drivers = {}
        self.stats = {}
        self.history = {}
        self.grid = {}
        self.details = {}
        self.weather = {}
        self.received = {}
        self.session = ""
        self.track = {}
        self.clock = ""
        self.clock_running = False
        self.comments = []
        self.meta = {}
        self.last_frame = ""
        self.last_update = ""
        self.frames = 0
        self.errors = 0
        self.data_withheld = False
        self.unknown = {}

    def set_details(self, details):
        if not isinstance(details,dict) or not details:
            return
        if self.details and identity(details)!=identity(self.details):
            self.drivers.clear()
            self.stats.clear()
            self.history.clear()
            self.grid.clear()
            self.weather.clear()
            self.received.clear()
            self.comments.clear()
            self.meta.clear()
            self.track.clear()
            self.session = ""
            self.clock = ""
            self.clock_running = False
            self.data_withheld = False
        self.details = copy.deepcopy(details)

    def update_status(self, value):
        if not isinstance(value,dict):
            return
        status = str(value.get("Value",""))
        if status.lower()=="started" and not self.grid:
            self.grid = {k:as_int(field(v,"position")) for k,v in self.drivers.items()}
        self.session = status

    def rows(self, rows, stats=False, replace=False):
        if not isinstance(rows,(list,dict)):
            return
        dest = self.stats if stats else self.drivers
        if replace:
            dest.clear()
        for row in (rows.values() if isinstance(rows,dict) else rows):
            if not isinstance(row,dict):
                continue
            number = str((row.get("driver") or {}).get("RacingNumber") or "")
            if not number:
                continue
            previous = dest.get(number,{})
            dest[number] = copy.deepcopy(row) if replace else merge(previous,row)
            if stats:
                best = row.get("PersonalBestLapTime")
                if isinstance(best,dict):
                    self.lap(number,best.get("Lap"),best.get("Value"),"best")
            else:
                lap = field(dest[number],"laps")
                # Only associate explicit last times with a lap counter in the same delta,
                # or with a full snapshot. Never fabricate a missing lap.
                if isinstance(row.get("last"),dict) and (replace or isinstance(row.get("laps"),dict)):
                    self.lap(number,lap,field(row,"last"),"last")
                best = row.get("best")
                if isinstance(best,dict):
                    self.lap(number,best.get("Lap"),best.get("Value"),"best")

    def lap(self, number, lap, value, source):
        n = as_int(lap)
        if n<1 or time_ms(value)<=0:
            return
        self.history.setdefault(number,{})[n] = {"lap":n,"time":value,"source":source}

    def snapshot(self, data):
        def at(name,index,default=None):
            value=data.get(name,[])
            return value[index] if isinstance(value,list) and len(value)>index else default
        self.set_details(at("racedetailsfeed",1,{}))
        meta=at("data",1,{})
        if isinstance(meta,dict):
            self.meta=copy.deepcopy(meta)
            self.data_withheld=bool(meta.get("DataWithheld"))
        self.rows(at("data",2,{}),replace=True)
        self.rows(at("statsfeed",1,{}),stats=True,replace=True)
        self.update_status(at("sessionfeed",1,{}))
        self.weather=at("weatherfeed",1,{}) or {}
        self.track=at("trackfeed",1,{}) or {}
        self.clock=str(at("timefeed",2,"") or "")
        self.clock_running=bool(at("timefeed",1,False))
        for key, present in (("weather",bool(self.weather)),("track",bool(self.track)),
                             ("clock",at("timefeed",2) is not None),("timing",bool(at("data",2,{})))):
            if present:
                self.received[key]=self.last_frame
            else:
                self.received.pop(key,None)
        comments=at("commentaryfeed",0,[])
        if isinstance(comments,list):
            self.comments=[str(c) for c in comments][-30:]

    def event(self, event):
        name=str(event.get("M","")).lower()
        a=event.get("A")
        if name=="comment":
            if isinstance(a,list) and a and a[0]:
                self.comments.append(str(a[0]))
                self.comments=self.comments[-30:]
            elif a is None:
                self.comments=[]
            return
        if not isinstance(a,list) or not a:
            return
        if name=="racedetailsfeed" and len(a)>1:
            self.set_details(a[1])
        elif name=="datafeed" and len(a)>2 and isinstance(a[2],dict):
            d=a[2]
            self.data_withheld=bool(d.get("DataWithheld",self.data_withheld))
            self.rows(d.get("lines",[]),replace=False)
            if d.get("lines"):
                self.received["timing"]=self.last_frame
        elif name=="statsfeed" and len(a)>1 and isinstance(a[1],dict):
            self.rows(a[1].get("lines",[]),stats=True)
        elif name=="sessionfeed" and len(a)>1:
            self.update_status(a[1])
        elif name=="trackfeed" and len(a)>1 and isinstance(a[1],dict):
            self.track=merge(self.track,a[1])
            if a[1]:
                self.received["track"]=self.last_frame
        elif name=="weatherfeed" and len(a)>2 and a[1] and a[2] is not None:
            self.weather[str(a[1])]=a[2]
            self.received["weather"]=self.last_frame
        elif name=="timefeed" and len(a)>2:
            self.clock_running=bool(a[1])
            self.clock=str(a[2])
            self.received["clock"]=self.last_frame
        else:
            self.unknown[name]=self.unknown.get(name,0)+1

    def apply(self, record):
        if record.get("event")=="connection_error":
            self.errors+=1
        if record.get("direction")!="in":
            return
        self.frames+=1
        self.last_frame=record.get("at",self.last_frame)
        payload=record.get("payload")
        if not isinstance(payload,dict):
            return
        if isinstance(payload.get("R"),dict) and isinstance(payload["R"].get("data"),list):
            self.snapshot(payload["R"])
            self.last_update=self.last_frame
        for event in payload.get("M") or []:
            if isinstance(event,dict):
                self.event(event)
                self.last_update=self.last_frame

    def view(self, expected=None):
        expected=expected or {}
        matching=not expected or (session_kind(self.details.get("Session"))==expected.get("kind") and str(self.details.get("Date",""))[:10]==str(expected.get("start",""))[:10])
        rows=[]
        for number,r in self.drivers.items():
            driver=r.get("driver") or {}
            stats=self.stats.get(number,{})
            sectors=sorted(r.get("sectors") or [],key=lambda s:as_int(s.get("Id")))
            rows.append({
                **driver_metadata(self.details, number, driver.get("TLA")),
                "number":number,"name":driver.get("BroadcastName") or driver.get("FullName") or number,
                "full_name":driver.get("FullName",""),"tla":driver.get("TLA",""),
                "position":as_int(field(r,"position"),999),"grid":self.grid.get(number),
                "gap":field(r,"gap",field(r,"gapP")),"interval":field(r,"interval",field(r,"intervalP")),
                "laps":as_int(field(r,"laps")),"pits":field(r,"pits"),
                "last":field(r,"last"),"last_color":timing_color(field(r,"last"),r.get("last") or {}),"best":field(r,"best"),"best_lap":as_int((r.get("best") or {}).get("Lap")),
                "sectors":[{**s,"color":timing_color(s.get("Value"),s)} for s in sectors],"status":r.get("status") or {},
                "best_sectors":stats.get("BestSectors") or [],"speeds":stats.get("BestSpeeds") or [],
                "history_count":len(self.history.get(number,{})),
            })
        rows.sort(key=lambda r:r["position"])
        valid=[r for r in rows if time_ms(r["best"])>0]
        fastest=min(valid,key=lambda r:time_ms(r["best"])) if valid else None
        results=classifications(rows,self.details,self.session) if matching else {}
        return {"results":results,"session":self.session if matching else "Waiting",
                "details":self.details,"expected":expected,"matching":matching,
                "drivers":rows if matching else [],"weather":self.weather if matching else {},
                "received_at":dict(self.received) if matching else {},
                "track":self.track if matching else {},"clock":self.clock if matching else "",
                "clock_running":self.clock_running if matching else False,
                "comments":self.comments[-12:] if matching else [],
                "lap":max((r["laps"] for r in rows),default=0) if matching else 0,
                "fastest":({"name":fastest["name"],"time":fastest["best"],"lap":fastest["best_lap"]} if fastest and matching else None),
                "last_frame":self.last_frame,"last_update":self.last_update,"frames":self.frames,
                "connection_errors":self.errors,"data_withheld":self.data_withheld if matching else False}

class Reader:
    """Tail latest scheduled capture without modifying any collector files."""
    def __init__(self,root):
        self.root=Path(root)
        self.path=None
        self.offset=0
        self.inode=None
        self.state=State()
        self.bad_lines=0
        self.expected={}

    def latest(self):
        candidates=[]
        for path in (self.root/"F2").glob("*/*/session.json"):
            try:
                meta=json.loads(path.read_text(encoding="utf-8"))
                dt=datetime.fromisoformat(meta["start"])
                if dt.tzinfo is None:
                    continue
                frames=path.parent/"frames.jsonl"
                if frames.is_file():
                    candidates.append((dt,frames,meta))
            except (OSError,ValueError,KeyError,TypeError):
                continue
        return max(candidates,key=lambda v:v[0]) if candidates else None

    def read(self):
        selected=self.latest()
        if selected is None:
            return {"session":"Waiting","drivers":[],"matching":False,"frames":0}
        _,path,expected=selected
        stat=path.stat()
        if self.path!=path or self.inode!=stat.st_ino or stat.st_size<self.offset:
            self.path=path
            self.inode=stat.st_ino
            self.offset=0
            self.state=State()
            self.bad_lines=0
        self.expected=expected
        with path.open("rb") as f:
            f.seek(self.offset)
            while True:
                line=f.readline()
                if not line or not line.endswith(b"\n"):
                    break
                self.offset=f.tell()
                try:
                    record=json.loads(line)
                    if isinstance(record,dict):
                        self.state.apply(record)
                except (ValueError,TypeError,AttributeError,KeyError,IndexError):
                    self.bad_lines+=1
        view=self.state.view(expected)
        view["bad_lines"]=self.bad_lines
        view["capture_complete"]=(path.parent/"completed.json").exists()
        view["capture_path"]=str(path.parent)
        return view
