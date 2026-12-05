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

class State:
    def __init__(self):
        self.drivers = {}
        self.stats = {}
        self.history = {}
        self.grid = {}
        self.details = {}
        self.weather = {}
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
        elif name=="statsfeed" and len(a)>1 and isinstance(a[1],dict):
            self.rows(a[1].get("lines",[]),stats=True)
        elif name=="sessionfeed" and len(a)>1:
            self.update_status(a[1])
        elif name=="trackfeed" and len(a)>1 and isinstance(a[1],dict):
            self.track=merge(self.track,a[1])
        elif name=="weatherfeed" and len(a)>2:
            self.weather[str(a[1])]=a[2]
        elif name=="timefeed" and len(a)>2:
            self.clock_running=bool(a[1])
            self.clock=str(a[2])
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
                "last":field(r,"last"),"best":field(r,"best"),"best_lap":as_int((r.get("best") or {}).get("Lap")),
                "sectors":sectors,"status":r.get("status") or {},
                "best_sectors":stats.get("BestSectors") or [],"speeds":stats.get("BestSpeeds") or [],
                "history_count":len(self.history.get(number,{})),
            })
        rows.sort(key=lambda r:r["position"])
        valid=[r for r in rows if time_ms(r["best"])>0]
        fastest=min(valid,key=lambda r:time_ms(r["best"])) if valid else None
        return {"session":self.session if matching else "Waiting",
                "details":self.details,"expected":expected,"matching":matching,
                "drivers":rows if matching else [],"weather":self.weather if matching else {},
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
