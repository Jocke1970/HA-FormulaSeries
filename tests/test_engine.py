import json
import tempfile
import unittest
from pathlib import Path
import importlib.util
spec=importlib.util.spec_from_file_location("engine",Path(__file__).parents[1]/"custom_components/formula_series/engine.py")
engine=importlib.util.module_from_spec(spec)
spec.loader.exec_module(engine)

class StateTests(unittest.TestCase):
    def event(self,state,name,args):
        state.apply({"at":"2026-12-05T12:15:00Z","direction":"in","payload":{"M":[{"M":name,"A":args}]}})
    def test_event_roster(self):
        s=engine.State()
        s.details={"Season":"Formula 2 2026","Round":"Round 14","Date":"2026-12-05"}
        s.drivers={"7":{"driver":{"RacingNumber":"7","TLA":"BEG"},"position":{"Value":"1"}}}
        row=s.view()["drivers"][0]
        self.assertEqual(row["nationality"],"SE")
        self.assertEqual(row["team"],"DAMS Lucas Oil")
        self.assertEqual(len(engine.ROSTER),22)
        s.details["Date"]="2027-03-01"
        self.assertNotIn("team",s.view()["drivers"][0])
        s.details["Date"]="2026-12-05"
        s.drivers["7"]["driver"]["TLA"]="OTHER"
        self.assertNotIn("team",s.view()["drivers"][0])

    def test_partial_merge(self):
        s=engine.State()
        self.event(s,"datafeed",["t",0,{"lines":[{"Number":"2","driver":{"RacingNumber":"7","FullName":"Driver"},"position":{"Value":"2"},"sectors":[{"Id":"1","Value":"20.1"},{"Id":"2","Value":"40.2"}]}]}])
        self.event(s,"datafeed",["t",0,{"lines":[{"driver":{"RacingNumber":"7"},"position":{"Value":"1"},"sectors":[{"Id":"2","Value":"40.0"}]}]}])
        self.assertEqual(s.drivers["7"]["driver"]["FullName"],"Driver")
        self.assertEqual(s.view()["drivers"][0]["position"],1)
        self.assertEqual([x["Value"] for x in s.view()["drivers"][0]["sectors"]],["20.1","40.0"])
        self.event(s,"statsfeed",["t",{"lines":[{"driver":{"RacingNumber":"7"},"BestSpeeds":[{"Id":"ST","Value":"300"}],"BestSectors":None}]}])
        self.event(s,"statsfeed",["t",{"lines":[{"driver":{"RacingNumber":"7"},"BestSpeeds":None,"BestSectors":[{"Id":"1","Value":"20.0"}]}]}])
        self.assertEqual(s.stats["7"]["BestSpeeds"][0]["Value"],"300")
    def test_session_reset(self):
        s=engine.State()
        self.event(s,"racedetailsfeed",["t",{"Date":"2026-12-04","Session":"Qualifying"}])
        self.event(s,"datafeed",["t",0,{"lines":[{"driver":{"RacingNumber":"7"}}]}])
        self.assertFalse(s.view({"start":"2026-12-05T12:15:00Z","kind":"sprint_race"})["matching"])
        self.event(s,"racedetailsfeed",["t",{"Date":"2026-12-05","Session":"Sprint Race"}])
        self.assertFalse(s.drivers)
    def test_tail_and_partial_line(self):
        with tempfile.TemporaryDirectory() as temp:
            path=Path(temp)/"F2/2026/2026-12-05_sprint_race"
            path.mkdir(parents=True)
            (path/"session.json").write_text(json.dumps({"start":"2026-12-05T12:15:00+00:00","kind":"sprint_race"}))
            log=path/"frames.jsonl"
            line=json.dumps({"direction":"in","at":"t","payload":{"M":[{"M":"racedetailsfeed","A":["t",{"Date":"2026-12-05","Session":"Sprint Race"}]}]}})
            log.write_text(line)
            r=engine.Reader(temp)
            self.assertEqual(r.read()["frames"],0)
            with log.open("a") as f:f.write("\n")
            self.assertEqual(r.read()["frames"],1)
            self.assertTrue(r.read()["matching"])
            self.assertEqual(r.read()["frames"],1)
if __name__=="__main__":
    unittest.main()
