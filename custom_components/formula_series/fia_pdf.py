"""Fail-closed extraction of FIA F2 final race classification PDFs.

Extracted candidates are NOT authoritative until the result and standings
reconciliation stage has been verified. No OCR or guessed missing values.
"""
from __future__ import annotations

import hashlib
import io
import re
import unicodedata
from datetime import datetime
from urllib.parse import urlsplit
from urllib.request import Request, urlopen

MAX_PDF_BYTES = 8 * 1024 * 1024
TIME = r"\d{1,2}(?::\d{2}){1,2}\.\d{3}"
GAP = r"(?:\d+\s+LAPS?|\d+(?:\.\d{3})?)"
RANKED = re.compile(
    rf"^(\d+)\s+(\d+)\s+(.+?)\s+(\d+)\s+({TIME})"
    rf"(?:\s+({GAP})\s+({GAP}))?\s+(\d{{1,3}}\.\d{{3}})\s+({TIME})\s+(\d+)(?:\s+(\d+))?$", re.I
)
NC = re.compile(r"^(\d+)\s+(.+?)\s+(\d+)(?:\s+.*)?\s+DNF(?:\s+.*)?$", re.I)


def words(text):
    return re.findall(r"[a-z0-9]+", unicodedata.normalize("NFKD", text).encode("ascii","ignore").decode().lower())


def name_matches(row, full_name):
    """Match first initial and complete surname; never use car number alone."""
    expected = words(full_name)
    actual = words(row)
    if len(expected)<2 or len(actual)<len(expected):
        return False
    return actual[0][0]==expected[0][0] and actual[1:len(expected)]==expected[1:]


def parse_classification(cover, body, *, document, kind, event, year, participants):
    if kind not in ("feature","sprint") or not participants:
        raise ValueError("Missing session identity")
    cover = " ".join(cover.split())
    body = body.replace("\xa0"," ")
    race = "2" if kind=="feature" else "1"
    if not re.search(rf"\bDocument\s+{int(document)}\b",cover,re.I):
        raise ValueError("Cover document mismatch")
    if not re.search(rf"\bF2\s+Race\s+{race}\s*\({kind}\)\s*[-–]?\s*(?:(?:amended|revised)\s+)?final\s+classification\b",cover,re.I):
        raise ValueError("Cover session mismatch")
    if not re.search(rf"\b{int(year)}\s+{re.escape(event)}\s+EVENT\b",cover,re.I):
        raise ValueError("Cover event mismatch")
    heading = re.search(rf"\b{kind}\s+Race\s+(?:(?:amended|revised)\s+)?Final\s+Classification\s+after\s+(\d+)\s+Laps\b",body,re.I)
    if not heading or not re.search(r"\bNO\s+DRIVER\s+NAT\s+TEAM\s+LAPS\s+TIME\s+GAP\s+INT\s+KM/H\s+FASTEST\s+ON\s+PTS\b"," ".join(body.split()),re.I):
        raise ValueError("Unrecognised classification table")
    distance = int(heading[1])
    rows = []
    section = "classified"
    started = False
    bonus = None
    fastest = None
    seen = set()
    for raw in body.splitlines():
        line = " ".join(raw.split())
        if re.search(r"\bNO DRIVER NAT TEAM LAPS TIME GAP INT KM/H FASTEST ON PTS\b",line,re.I):
            started = True
            continue
        if not started or not line:
            continue
        upper = line.upper()
        if upper=="NOT CLASSIFIED":
            section="NC"
            continue
        if upper=="DISQUALIFIED":
            section="DSQ"
            continue
        if upper=="OVERALL FASTEST LAP":
            section="fastest"
            continue
        if upper=="FASTEST LAP ELIGIBLE FOR POINTS":
            section="bonus"
            continue
        if "PENALTIES" in upper or upper.startswith("TIMEKEEPER"):
            break
        if section in ("fastest","bonus"):
            m=re.match(rf"^(\d+)\s+(.+?)\s+({TIME})\s+on lap\s+(\d+)\b",line,re.I)
            if m:
                n=m[1]
                if n not in participants or not name_matches(m[2],participants[n]):
                    raise ValueError("Fastest lap identity mismatch")
                value={"number":n,"best":m[3],"best_lap":int(m[4])}
                if section=="fastest": fastest=value
                else: bonus=value
            continue
        if not line[0].isdigit():
            # Ignore white space, but not a damaged driver row: coverage check below.
            continue
        if section=="classified":
            m=RANKED.fullmatch(line)
            if not m:
                raise ValueError("Unrecognised classified row")
            pos,n,name,laps,total,gap,interval,speed,best,best_lap,points=m.groups()
            # Match both columns as complete tokens, not arbitrary numeric substrings.
            if (gap is None)!=(int(pos)==1) or (interval is None)!=(int(pos)==1):
                raise ValueError("Invalid gap columns")
            if int(pos)!=len(rows)+1 or int(laps)>distance or int(best_lap)>int(laps):
                raise ValueError("Invalid classified position/laps")
            r={"number":n,"position":int(pos),"classification_status":"classified",
               "classified":True,"laps":int(laps),"total_time":total,
               "gap":gap or "–","interval":interval or "–",
               "best":best,"best_lap":int(best_lap),"points":int(points or 0)}
        elif section=="NC":
            m=NC.fullmatch(line)
            if not m:
                raise ValueError("Unrecognised NC row")
            n,name,laps=m.groups()
            r={"number":n,"position":None,"classification_status":"NC","classified":False,
               "laps":int(laps),"points":0}
            if int(laps)>distance:
                raise ValueError("Invalid NC laps")
            best=re.search(rf"\s({TIME})\s+(\d+)$",line)
            if best:
                if int(best[2])>int(laps):
                    raise ValueError("Invalid NC fastest lap")
                r.update(best=best[1],best_lap=int(best[2]))
        else:
            m=re.fullmatch(r"(\d+)\s+(.+)",line)
            if not m:
                raise ValueError("Unrecognised DSQ row")
            n,name=m.groups()
            r={"number":n,"position":None,"classification_status":"DSQ","classified":False,
               "laps":None,"best":"","best_lap":None,"points":0}
        if n in seen or n not in participants or not name_matches(name,participants[n]):
            raise ValueError("Duplicate or unknown driver identity")
        seen.add(n)
        rows.append(r)
    if seen!=set(participants) or not rows or rows[0].get("laps")!=distance:
        raise ValueError("Incomplete classification")
    by_number={r["number"]:r for r in rows}
    for item in (fastest,bonus):
        if item and any(by_number[item["number"]].get(k)!=item[k] for k in ("best","best_lap")):
            raise ValueError("Fastest lap does not match classification")
    if bonus and (not by_number[bonus["number"]]["classified"] or not by_number[bonus["number"]]["points"]):
        raise ValueError("Ineligible bonus driver")
    for r in rows:
        r["bonus"]=bool(bonus and bonus["number"]==r["number"])
    return {"rows":rows,"distance":distance,"fastest":fastest,"bonus":bonus}


def download_pdf(url):
    parts=urlsplit(url)
    if parts.scheme!="https" or parts.netloc!="www.fia.com" or not parts.path.startswith("/system/files/decision-document/") or not parts.path.endswith(".pdf"):
        raise ValueError("Invalid FIA PDF URL")
    request=Request(url,headers={"User-Agent":"FormulaSeries/0.1 (classification validation)"})
    with urlopen(request,timeout=15) as response:
        if urlsplit(response.geturl()).netloc!="www.fia.com" or urlsplit(response.geturl()).scheme!="https":
            raise ValueError("Unexpected FIA PDF redirect")
        content=response.read(MAX_PDF_BYTES+1)
    if len(content)>MAX_PDF_BYTES or not content.startswith(b"%PDF-"):
        raise ValueError("Invalid FIA PDF payload")
    return content


def verify_candidate(candidate, identity, participants):
    # Lazy import so timing can operate even if this optional stage fails.
    from pypdf import PdfReader
    content=download_pdf(candidate["source"])
    pdf=PdfReader(io.BytesIO(content))
    if pdf.is_encrypted or len(pdf.pages)!=2:
        raise ValueError("Unsupported race PDF structure")
    parsed=parse_classification(pdf.pages[0].extract_text() or "",
                                pdf.pages[1].extract_text(extraction_mode="layout") or "",
                                document=candidate["document"],kind=identity["kind"],
                                event=identity["cover_event"],year=identity["year"],
                                participants=participants)
    return {**candidate,**parsed,"sha256":hashlib.sha256(content).hexdigest(),
            "validation":"parsed_candidate"}
