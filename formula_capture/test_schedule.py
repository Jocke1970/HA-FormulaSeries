import unittest
from schedule import parse_ics, merge, matches_session, event_path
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

if __name__=="__main__":
    unittest.main()
