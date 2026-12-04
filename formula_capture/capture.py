"""Read-only classic SignalR F2 capture for Home Assistant."""
import asyncio
import json
import signal
import time
from datetime import datetime, timezone
from pathlib import Path
import aiohttp

BASE = "https://ltss.fiaformula2.com/streaming"
COMMON = {"clientProtocol": "2.1", "connectionData": '[{"name":"streaming"}]'}
CALLS = [
    {"H":"streaming","M":"JoinFeeds","A":["F2",["data","weather","status","time","commentary","racedetails"]],"I":0},
    {"H":"streaming","M":"GetData2","A":["F2",["data","statsfeed","weatherfeed","sessionfeed","trackfeed","commentaryfeed","timefeed","racedetailsfeed"]],"I":1},
]
ROOT = Path("/share/HA-FormulaSeries/captures")
SECRET_KEYS = {"G", "ConnectionToken", "ConnectionId", "GroupsToken"}

def redact(value):
    if isinstance(value, dict):
        return {k: redact(v) for k,v in value.items() if k not in SECRET_KEYS}
    if isinstance(value, list):
        return [redact(v) for v in value]
    return value

def utc():
    return datetime.now(timezone.utc).isoformat()

def write_json(path, value):
    tmp = path.with_suffix(".tmp")
    tmp.write_text(json.dumps(value, ensure_ascii=False, indent=2), encoding="utf-8")
    tmp.replace(path)

async def connection(log, out, deadline, stop):
    def record(direction, frame):
        log.write(json.dumps({"at":utc(),"direction":direction,"payload":redact(frame)},ensure_ascii=False)+"\n")

    timeout = aiohttp.ClientTimeout(total=20)
    async with aiohttp.ClientSession(timeout=timeout,headers={"Origin":"https://www.fiaformula2.com"}) as client:
        async with client.get(BASE+"/negotiate",params=COMMON) as response:
            response.raise_for_status()
            negotiation = await response.json(content_type=None)
        params = {**COMMON,"transport":"webSockets","connectionToken":negotiation["ConnectionToken"]}
        print("Negotiate OK")
        async with client.ws_connect(BASE+"/connect",params=params,max_msg_size=16*1024*1024) as ws:
            async def receive(wait):
                msg = await ws.receive(timeout=wait)
                if msg.type in (aiohttp.WSMsgType.TEXT,aiohttp.WSMsgType.BINARY):
                    try:
                        return json.loads(msg.data)
                    except (ValueError,UnicodeError):
                        print("Non-JSON frame omitted")
                        return None
                raise ConnectionError("WebSocket closed")
            init_deadline = min(deadline,time.monotonic()+20)
            while not stop.is_set():
                left = init_deadline-time.monotonic()
                if left <= 0:
                    raise TimeoutError("Initialization timeout")
                frame = await receive(left)
                record("in",frame)
                if isinstance(frame,dict) and frame.get("S")==1:
                    break
            if stop.is_set():
                return
            async with client.get(BASE+"/start",params=params) as response:
                response.raise_for_status()
                if (await response.json(content_type=None)).get("Response")!="started":
                    raise RuntimeError("Start not acknowledged")
            print("WebSocket initialized; start OK")
            for call in CALLS:
                await ws.send_json(call)
                record("out",call)
                print("Sent "+call["M"])
            snapshot = False
            last_report = time.monotonic()
            count = 0
            while not stop.is_set() and time.monotonic()<deadline:
                try:
                    frame = await receive(max(0.01,min(2,deadline-time.monotonic())))
                except asyncio.TimeoutError:
                    continue
                count += 1
                record("in",frame)
                if isinstance(frame,dict):
                    if "E" in frame:
                        print("Hub error for invocation",frame.get("I"))
                    if str(frame.get("I"))=="1" and isinstance(frame.get("R"),dict):
                        snapshot = True
                        clean = redact(frame)
                        name = datetime.now(timezone.utc).strftime("snapshot_%Y%m%dT%H%M%S_%fZ.json")
                        write_json(out/name,clean)
                        write_json(out/"snapshot.json",clean)
                        data = frame["R"].get("data",[])
                        drivers = data[2] if isinstance(data,list) and len(data)>2 else {}
                        print("Snapshot received:",len(drivers),"drivers; feeds:",", ".join(frame["R"]))
                    if time.monotonic()-last_report>=30:
                        print("Frames received:",count)
                        last_report = time.monotonic()
            print("Connection finished:",count,"frames; snapshot:",snapshot)

async def main():
    options = json.loads(Path("/data/options.json").read_text())
    seconds = int(options.get("seconds",60))
    if not 30<=seconds<=14400:
        raise ValueError("seconds outside allowed range")
    stop = asyncio.Event()
    loop = asyncio.get_running_loop()
    for sig in (signal.SIGTERM,signal.SIGINT):
        loop.add_signal_handler(sig,stop.set)
    out = ROOT/("f2_"+datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%S_%fZ"))
    out.mkdir(parents=True,exist_ok=False)
    print("Capture directory:",out)
    deadline = time.monotonic()+seconds
    delay = 5
    with (out/"frames.jsonl").open("w",encoding="utf-8",buffering=1) as log:
        while not stop.is_set() and time.monotonic()<deadline:
            try:
                await connection(log,out,deadline,stop)
                break
            except (aiohttp.ClientError,asyncio.TimeoutError,ConnectionError,RuntimeError,KeyError) as exc:
                # Do not print exception URLs or tokens.
                print("Connection failed:",type(exc).__name__,"HTTP",getattr(exc,"status","-"))
                log.write(json.dumps({"at":utc(),"event":"connection_error","type":type(exc).__name__})+"\n")
                try:
                    await asyncio.wait_for(stop.wait(),timeout=max(0,min(delay,deadline-time.monotonic())))
                except asyncio.TimeoutError:
                    pass
                delay = min(delay*2,60)
    print("Capture ended; snapshot saved:",(out/"snapshot.json").exists())
    return 0 if (out/"snapshot.json").exists() else 2

if __name__=="__main__":
    raise SystemExit(asyncio.run(main()))
