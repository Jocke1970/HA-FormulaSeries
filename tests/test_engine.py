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

    def test_results_keep_both_versions(self):
        rows=[{"number":n,"tla":m[0],"name":m[0],"team":m[2],"position":i,
               "laps":23,"best":"1:40.000"} for i,(n,m) in enumerate(engine.ROSTER.items(),1)]
        details={"Season":"Formula 2 2026","Round":"Round 14","Date":"2026-12-05","Session":"Sprint Race"}
        original=__import__("copy").deepcopy(rows)
        result=engine.classifications(rows,details,"Finalised")
        self.assertEqual(rows,original)
        self.assertEqual(result["provisional"]["rows"][2]["number"],"5")
        self.assertEqual(result["official"]["rows"][2]["number"],"6")
        self.assertEqual(result["official"]["rows"][2]["points"],7)
        self.assertFalse(result["official"]["rows"][-1]["classified"])
        leon=next(r for r in result["changes"] if r["number"]=="5")
        self.assertEqual((leon["before"],leon["after"],leon["seconds"],leon["points_delta"]),(3,6,5,-3))
        bennett=next(r for r in result["changes"] if r["number"]=="25")
        self.assertEqual(bennett["seconds"],10)
        self.assertEqual(result["standings"]["drivers"][0]["points"],223)
        self.assertIsNone(engine.classifications(rows,details,"Started")["official"])
        details.update(Date="2026-12-06",Session="Feature Race")
        self.assertIsNone(engine.classifications(rows,details,"Finalised")["provisional"]["rows"][0]["points"])
        for r in rows: r["laps"]=33
        feature=engine.classifications(rows,details,"Finalised")
        self.assertEqual(feature["provisional"]["rows"][0]["points"],25)
        self.assertIsNone(feature["official"])
        self.assertEqual(engine.classifications(rows,details,"Finalised"),feature)

    def test_feature_verified_classification(self):
        rows=[{"number":n,"tla":m[0],"name":m[0],"team":m[2],"position":i,
               "laps":22,"best":"1:40.000"} for i,(n,m) in enumerate(engine.ROSTER.items(),1)]
        rows[0]["position"],rows[18]["position"]=19,1
        details={"Season":"Formula 2 2026","Round":"Round 14","Date":"2026-12-06","Session":"Feature Race"}
        original=__import__("copy").deepcopy(rows)
        result=engine.classifications(rows,details,"Finalised")
        self.assertEqual(rows,original)
        official=result["official"]
        self.assertEqual([r["number"] for r in official["rows"][:3]],["15","7","25"])
        self.assertEqual(official["rows"][-1]["classification_status"],"DSQ")
        self.assertEqual(official["rows"][-1]["best"],"")
        dunne=next(r for r in result["changes"] if r["number"]=="15")
        self.assertEqual(dunne["penalty_seconds"],5)
        self.assertEqual(dunne["penalty_source"],"Timing commentary")
        self.assertEqual(next(r for r in result["changes"] if r["number"]=="22")["after"],"DSQ")
        self.assertEqual(sum(r["points"] for r in official["rows"]),80)
        self.assertEqual(official["rows"][8]["points"],3)
        self.assertTrue(official["rows"][8]["bonus"])
        self.assertEqual(result["standings"]["drivers"][0]["points"],242)
        self.assertEqual(next(r for r in result["standings"]["drivers"] if r["name"]=="F. Slater")["points"],7)
        self.assertIsNone(engine.classifications(rows,details,"Started")["official"])
        self.assertIsNone(engine.feature_official(rows[:-1]))
        self.assertEqual(result,engine.classifications(rows,details,"Finalised"))

    def test_timing_colors(self):
        self.assertEqual(engine.timing_color("21.2",{"OverallFastest":True,"PersonalFastest":True}),"purple")
        self.assertEqual(engine.timing_color("21.2",{"OverallFastest":False,"PersonalFastest":True}),"green")
        self.assertEqual(engine.timing_color("21.2",{"OverallFastest":False,"PersonalFastest":False}),"yellow")
        self.assertEqual(engine.timing_color("21.2",{}),"")
        self.assertEqual(engine.timing_color("",{"OverallFastest":True}),"missing")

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
    def test_independent_receipt_times(self):
        s=engine.State()
        def event(at,name,args):
            s.apply({"at":at,"direction":"in","payload":{"M":[{"M":name,"A":args}]}})
        event("2026-12-06T09:05:00Z","racedetailsfeed",["t",{"Date":"2026-12-06","Session":"Feature Race"}])
        event("2026-12-06T09:05:01Z","weatherfeed",["t","airtemp",25.5])
        event("2026-12-06T09:05:02Z","datafeed",["t",0,{"lines":[{"driver":{"RacingNumber":"7"}}]}])
        event("2026-12-06T09:05:03Z","trackfeed",["t",{"Message":"Clear"}])
        event("2026-12-06T09:05:04Z","timefeed",["t",True,"00:01:00"])
        self.assertEqual(s.view()["received_at"],{"weather":"2026-12-06T09:05:01Z","timing":"2026-12-06T09:05:02Z","track":"2026-12-06T09:05:03Z","clock":"2026-12-06T09:05:04Z"})
        event("2026-12-06T09:05:05Z","weatherfeed",["t","airtemp",None])
        self.assertEqual(s.view()["received_at"]["weather"],"2026-12-06T09:05:01Z")
        event("2026-12-06T09:05:06Z","racedetailsfeed",["t",{"Date":"2026-12-06","Session":"Qualifying"}])
        self.assertEqual(s.view()["received_at"],{})

    def test_snapshot_receipt_time(self):
        s=engine.State()
        s.apply({"direction":"in","at":"2026-12-06T09:05:00Z","payload":{"R":{
            "racedetailsfeed":["t",{"Date":"2026-12-06","Session":"Feature Race"}],
            "data":["t",{},{"7":{"driver":{"RacingNumber":"7"}}}],
            "weatherfeed":["t",{"airtemp":25.5}]
        }}})
        self.assertEqual(s.view()["received_at"],{"weather":"2026-12-06T09:05:00Z","timing":"2026-12-06T09:05:00Z"})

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
