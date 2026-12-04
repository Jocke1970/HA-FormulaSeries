import unittest
import asyncio
from schedule import parse_ics, merge, matches_session, event_path, read_calendar_body
from pathlib import Path

class ScheduleTests(unittest.TestCase):
    def test_calendar(self):
        raw = b"BEGIN:VCALENDAR\r\nVERSION:2.0\r\nBEGIN:VEVENT\r\nUID:test\r\nDTSTART:20261205T121500Z\r\nSUMMARY:F2 Sprint Race\r\nEND:VEVENT\r\nEND:VCALENDAR\r\n"
        event = parse_ics(raw)[0]
        self.assertEqual(event["kind"],"sprint_race")
        self.assertEqual(event["start"],"2026-12-05T12:15:00+00:00")
        self.assertEqual(len(merge([event])),2)
        self.assertEqual(event_path(Path("/tmp"),event).name,"2026-12-05_sprint_race")
    def test_stale_session(self):
        event = merge([])[0]
        snapshot = {"data":[None,{"Series":"F2","Session":"Qualifying"}],"racedetailsfeed":[None,{"Date":"2026-12-04","Session":"Qualifying Session"}]}
        self.assertFalse(matches_session(snapshot,event))
        snapshot["data"][1]["Session"]="Sprint Race"
        snapshot["racedetailsfeed"][1]={"Date":"2026-12-05","Session":"Sprint Race"}
        self.assertTrue(matches_session(snapshot,event))
        self.assertFalse(matches_session({},event))

class FakeContent:
    def __init__(self, chunks):
        self.chunks = chunks
    async def iter_chunked(self, size):
        for chunk in self.chunks:
            await asyncio.sleep(0)
            yield chunk

class CalendarDownloadTests(unittest.IsolatedAsyncioTestCase):
    async def test_fragmented_calendar(self):
        raw = ("BEGIN:VCALENDAR\r\nVERSION:2.0\r\n"
               "PRODID:-//GreenFlag TV//EN\r\n"
               "BEGIN:VEVENT\r\nUID:test\r\n"
               "DTSTART:20261205T121500Z\r\n"
               "DTEND:20261205T131500Z\r\n"
               "SUMMARY:FIA Formula 2 Championship - Sprint Race\r\n"
               "LOCATION:Yas Marina · UAE\r\n"
               "DESCRIPTION:TV: Apple TV\\nHow to watch: https://example.com/how-to-\r\n"
               " watch/f2/\r\nEND:VEVENT\r\nEND:VCALENDAR\r\n").encode("utf-8")
        chunks = [raw[i:i+7] for i in range(0,len(raw),7)]
        body = await read_calendar_body(FakeContent(chunks))
        self.assertEqual(body,raw)
        event = parse_ics(body)[0]
        self.assertEqual(event["kind"],"sprint_race")
        self.assertEqual(event["start"],"2026-12-05T12:15:00+00:00")
    async def test_size_limit(self):
        with self.assertRaisesRegex(ValueError,"too large"):
            await read_calendar_body(FakeContent([b"1234",b"5678"]),limit=7)
    async def test_truncated_calendar(self):
        with self.assertRaisesRegex(ValueError,"missing END:VCALENDAR"):
            await read_calendar_body(FakeContent([b"BEGIN:VCALENDAR\r\n"]))

if __name__=="__main__":
    unittest.main()
