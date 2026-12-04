"""F2 calendar-based capture scheduler. All scheduling uses aware UTC times."""
import asyncio
import json
import re
from datetime import datetime, timedelta, timezone
from pathlib import Path
import aiohttp
from icalendar import Calendar

UTC = timezone.utc
URL = "https://www.greenflagtv.com/calendars/f2.ics"
FALLBACK = [
    {"start":"2026-12-05T12:15:00+00:00","kind":"sprint_race","venue":"yas_marina","round":"14"},
    {"start":"2026-12-06T09:15:00+00:00","kind":"feature_race","venue":"yas_marina","round":"14"},
]
def kind(value):
    s = str(value).lower().replace("_"," ")
    if "sprint" in s:
        return "sprint_race"
    if "feature" in s:
        return "feature_race"
    if "qualif" in s:
        return "qualifying"
    if "practice" in s:
        return "practice"
    return None

def slug(s):
    return re.sub(r"[^a-z0-9]+","_",str(s).lower()).strip("_")[:80] or "unknown"

def start(event):
    return datetime.fromisoformat(event["start"]).astimezone(UTC)

def key(event):
    return (start(event).date().isoformat(),event["kind"])

def merge(events):
    # The verified weekend fallback fills gaps, not overwrites updated feed times.
    result = {key(e):e for e in FALLBACK}
    for e in events:
        result[key(e)] = e
    for e in result.values():
        for f in FALLBACK:
            if key(e)==key(f):
                e = e.copy()
                e["venue"] = f["venue"]
                e["round"] = f["round"]
                result[key(e)] = e
    return sorted(result.values(),key=start)

def parse_ics(raw):
    result = []
    for c in Calendar.from_ical(raw).walk("VEVENT"):
        if str(c.get("STATUS","")).upper()=="CANCELLED":
            continue
        k = kind(c.get("SUMMARY",""))
        d = c.decoded("DTSTART")
        if not k or not isinstance(d,datetime) or d.tzinfo is None:
            continue
        result.append({"start":d.astimezone(UTC).isoformat(),"kind":k,"venue":slug(c.get("LOCATION","unknown"))})
    if not result:
        raise ValueError("No supported timed F2 events")
    return result

def matches_session(snapshot,event):
    try:
        details = snapshot["racedetailsfeed"][1]
        data = snapshot["data"][1]
        actual_kind = kind(details.get("Session","")) or kind(data.get("Session",""))
        # Explicit date and type prevent an old finalised session ending a new capture.
        return (str(data.get("Series","")).upper()=="F2"
                and str(details.get("Date",""))[:10]==start(event).date().isoformat()
                and actual_kind==event["kind"])
    except (KeyError,IndexError,TypeError,AttributeError,ValueError):
        return False

def event_path(root,event):
    d = start(event)
    # Date + type remains stable for same-day schedule changes.
    return root/"F2"/str(d.year)/(d.date().isoformat()+"_"+event["kind"])

async def read_calendar_body(content, limit=2*1024*1024):
    """Read to EOF, rejecting an oversized decompressed response."""
    body = bytearray()
    async for chunk in content.iter_chunked(65536):
        if len(body)+len(chunk)>limit:
            raise ValueError("Calendar too large")
        body.extend(chunk)
    if not body.strip().endswith(b"END:VCALENDAR"):
        raise ValueError("Calendar response missing END:VCALENDAR")
    return bytes(body)

async def fetch_calendar():
    async with aiohttp.ClientSession(timeout=aiohttp.ClientTimeout(total=20)) as client:
        async with client.get(URL) as r:
            r.raise_for_status()
            raw = await read_calendar_body(r.content)
            print("Calendar response:",len(raw),"bytes")
            return parse_ics(raw)

async def sleep(stop,seconds):
    try:
        await asyncio.wait_for(stop.wait(),timeout=seconds)
    except asyncio.TimeoutError:
        pass

async def automatic(root,stop,run_capture,write_json):
    root.mkdir(parents=True,exist_ok=True)
    cache = root/"calendar_cache.json"
    try:
        events = merge(json.loads(cache.read_text()))
    except (OSError,ValueError,TypeError,KeyError):
        events = merge([])
    refresh = datetime.min.replace(tzinfo=UTC)
    print("Automatic F2 capture enabled")
    while not stop.is_set():
        now = datetime.now(UTC)
        if now>=refresh:
            try:
                fetched = await fetch_calendar()
                events = merge(fetched)
                write_json(cache,events)
                print("Calendar updated:",len(events),"sessions")
                refresh = now+timedelta(hours=1)
            except (aiohttp.ClientError,asyncio.TimeoutError,ValueError,KeyError,TypeError,OSError) as exc:
                print("Calendar refresh failed; retaining local schedule:",type(exc).__name__,
                      str(exc).replace("\n"," ")[:250] if isinstance(exc, ValueError) else "")
                refresh = now+timedelta(minutes=15)
        now = datetime.now(UTC)
        active = []
        upcoming = []
        for e in events:
            begin = start(e)-timedelta(minutes=10)
            end = start(e)+timedelta(hours=4)
            out = event_path(root,e)
            if (out/"completed.json").exists():
                continue
            if begin<=now<end:
                active.append((e,end,out))
            elif now<begin:
                upcoming.append(begin)
        if active:
            e,end,out = active[-1]
            out.mkdir(parents=True,exist_ok=True)
            write_json(out/"session.json",e)
            print("Scheduled capture:",e["kind"],e["start"])
            complete = await run_capture(out,max(1,(end-datetime.now(UTC)).total_seconds()),stop,e)
            if complete:
                write_json(out/"completed.json",{"finished":datetime.now(UTC).isoformat()})
            if not stop.is_set() and not complete:
                await sleep(stop,15)
            continue
        await sleep(stop,max(1,min(30,(min(upcoming)-now).total_seconds() if upcoming else 30)))
