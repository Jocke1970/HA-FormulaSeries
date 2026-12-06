"""Conservative FIA document discovery, independent of the timing collector.

Discovery is not classification verification. The registered event index is
explicit; never infer FIA season IDs or apply a PDF solely from its title.
"""
from __future__ import annotations

import copy
import json
import logging
import re
import threading
from datetime import datetime, timezone, timedelta
from html.parser import HTMLParser
from pathlib import Path
from urllib.parse import urljoin, urlsplit
from urllib.request import Request, urlopen

_LOGGER = logging.getLogger(__name__)
INDEX_URL = "https://www.fia.com/documents/season/season-2026-2072/championships/formula-2-championship-44/event/Yas%20Island"
# Explicit registered events. Extend from a verified calendar/source registry.
EVENTS = {("Formula 2 2026", "Round 14"): (INDEX_URL, {"2026-12-05": "sprint", "2026-12-06": "feature"})}
TITLE = re.compile(r"^Doc\s+(\d+)\s*[-–]\s*F2\s+Race\s+([12])\s*\((Sprint|Feature)\)\s*[-–]?\s*(?:(?:amended|revised)\s+)?final\s+classification\b", re.I)
PUBLISHED = re.compile(r"Published on\s+(\d{2}\.\d{2}\.\d{2}\s+\d{2}:\d{2})\s*(CEST|CET)\b", re.I)
MAX_BYTES = 4 * 1024 * 1024


class Links(HTMLParser):
    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.links = []
        self.href = None
        self.parts = []

    def handle_starttag(self, tag, attrs):
        if tag == "a":
            self.href = dict(attrs).get("href")
            self.parts = []

    def handle_data(self, data):
        if self.href:
            self.parts.append(data)

    def handle_endtag(self, tag):
        if tag == "a":
            if self.href:
                self.links.append((self.href, " ".join(" ".join(self.parts).split())))
            self.href = None


def discover(html, index_url, kind):
    """Return candidate metadata only; a matching title is not verified content."""
    parser = Links()
    parser.feed(html)
    found = []
    for href, title in parser.links:
        match = TITLE.match(title)
        if not match or match[3].lower() != kind or match[2] != ("1" if kind == "sprint" else "2"):
            continue
        if "recalled" in title.lower():
            continue
        url = urljoin(index_url, href)
        parts = urlsplit(url)
        if (parts.scheme != "https" or parts.netloc != "www.fia.com"
                or not parts.path.startswith("/system/files/decision-document/")
                or not parts.path.lower().endswith(".pdf") or parts.query or parts.fragment):
            continue
        published = PUBLISHED.search(title)
        if not published:
            # Unknown publication time is not a safe revision ordering.
            continue
        tz = timezone(timedelta(hours=2 if published[2].upper() == "CEST" else 1))
        try:
            stamp = datetime.strptime(published[1], "%d.%m.%y %H:%M").replace(tzinfo=tz).astimezone(timezone.utc)
        except ValueError:
            continue
        found.append({"document":int(match[1]), "source":url, "published_at":stamp.isoformat()})
    return max(found, key=lambda x:(x["published_at"], x["document"])) if found else None


def event_key(view, events=EVENTS):
    if not view.get("matching") or str(view.get("session","")).lower() not in ("finished","finalised"):
        return None
    d=view.get("details") or {}
    event=events.get((d.get("Season"),d.get("Round")))
    day=str(d.get("Date",""))[:10]
    kind=event[1].get(day) if event else None
    if not kind or kind not in str(d.get("Session","")).lower():
        return None
    return "|".join((d["Season"],d["Round"],day,kind))


def fetch_index(url):
    req=Request(url,headers={"User-Agent":"FormulaSeries/0.1 (FIA classification discovery)"})
    with urlopen(req, timeout=10) as response:
        if urlsplit(response.geturl()).netloc!="www.fia.com" or urlsplit(response.geturl()).scheme!="https":
            raise ValueError("Unexpected FIA redirect")
        data=response.read(MAX_BYTES+1)
        if len(data)>MAX_BYTES:
            raise ValueError("FIA index exceeds size limit")
        return data.decode("utf-8",errors="replace")


class FIAIndex:
    """Persist polling state; at most one due event per tick, never changes results."""
    def __init__(self,path,fetch=fetch_index,verify=None):
        self.path=Path(path)
        self.fetch=fetch
        self.verify=verify
        self.lock=threading.Lock()
        self.tick_lock=threading.Lock()
        try:
            self.records=json.loads(self.path.read_text(encoding="utf-8"))
            if not isinstance(self.records,dict):
                self.records={}
        except (OSError,ValueError):
            self.records={}

    def status(self,view):
        key=event_key(view)
        with self.lock:
            record=copy.deepcopy(self.records.get(key,{})) if key else {}
            record.pop("participants",None)
            parsed=record.pop("parsed_candidate",None)
            if parsed:
                record["parsed_document"]={k:parsed[k] for k in ("document","source","sha256","validation")}
            return record

    def _save(self):
        try:
            self.path.parent.mkdir(parents=True,exist_ok=True)
            tmp=self.path.with_suffix(".tmp")
            tmp.write_text(json.dumps(self.records,indent=2),encoding="utf-8")
            tmp.replace(self.path)
        except OSError:
            _LOGGER.warning("Unable to persist FIA polling state",exc_info=True)

    def tick(self,view,now=None):
        if not self.tick_lock.acquire(blocking=False):
            return
        try:
            self._tick(view,now or datetime.now(timezone.utc))
        finally:
            self.tick_lock.release()

    def _tick(self,view,now):
        key=event_key(view)
        stamp=now.timestamp()
        with self.lock:
            if key and key not in self.records:
                self.records[key]={"next_check":0,"state":"pending","candidate":None}
            if key and self.verify and not self.records[key].get("participants"):
                participants={str(r["number"]):r.get("full_name") for r in view.get("drivers",[]) if r.get("number") and r.get("full_name")}
                if len(participants)==len(view.get("drivers",[])) and len(participants)>=2:
                    self.records[key]["participants"]=participants
            due=[(k,v) for k,v in self.records.items() if isinstance(v,dict) and
                 isinstance(v.get("next_check"),(float,int)) and v["next_check"]<=stamp
                 and v.get("state")!="complete"]
            if not due:
                return
            k,rec=min(due,key=lambda item:item[1]["next_check"])
            rec=copy.deepcopy(rec)
        parts=k.split("|")
        if len(parts)!=4 or tuple(parts[:2]) not in EVENTS:
            return
        season,round_,day,kind=parts
        url,dates=EVENTS[(season,round_)]
        if dates.get(day)!=kind:
            return
        try:
            html=self.fetch(url)
            candidate=discover(html,url,kind)
            if candidate and (candidate["published_at"][:10]<day or
                              datetime.fromisoformat(candidate["published_at"])>now):
                candidate=None
            previous=rec.get("candidate")
            if candidate and (not previous or (candidate["published_at"],candidate["document"]) >=
                              (previous["published_at"],previous["document"])):
                rec["candidate"]=candidate
            if self.verify and candidate and rec.get("participants") and (rec.get("parsed_candidate") or {}).get("source")!=candidate["source"]:
                try:
                    rec["parsed_candidate"]=self.verify(candidate, {"kind":kind,"cover_event":"Yas Marina","year":int(season.split()[-1])}, rec["participants"])
                    rec["parse_error"]=None
                except Exception as err:
                    # PDF decoding is isolated; never replace the verified result.
                    rec["parse_error"]=type(err).__name__+": "+str(err)[:160]
            rec["last_checked"]=now.isoformat()
            rec["state"]="candidate_found" if candidate else "pending"
            rec["error"]=None
            if candidate:
                elapsed=now-datetime.fromisoformat(candidate["published_at"])
                if elapsed>=timedelta(days=8):
                    rec["state"]="complete"
                    rec["next_check"]=stamp
                else:
                    rec["next_check"]=stamp+(3600 if elapsed<timedelta(days=1) else 86400)
            else:
                rec["next_check"]=stamp+900
        except (OSError,ValueError):
            rec["state"]="error"
            rec["error"]="FIA index unavailable or invalid"
            rec["last_checked"]=now.isoformat()
            rec["next_check"]=stamp+900
        with self.lock:
            self.records[k]=rec
            self._save()
