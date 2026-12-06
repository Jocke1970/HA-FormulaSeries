import importlib.util
import unittest
from pathlib import Path
spec=importlib.util.spec_from_file_location("fia_pdf",Path(__file__).parents[1]/"custom_components/formula_series/fia_pdf.py")
pdf=importlib.util.module_from_spec(spec)
spec.loader.exec_module(pdf)

# Synthetic layout fixture; test structure, not copied FIA result values.
COVER="Document 42 2026 TEST EVENT Title F2 Race 2 (Feature) - final classification"
BODY="""Feature Race Final Classification after 22 Laps - 100 km
NO DRIVER NAT TEAM LAPS TIME GAP INT KM/H FASTEST ON PTS
1 1 Alex Example Team A 22 1:11:24.054 97.538 1:39.957 12 19
2 2 T. Driver Team B 22 1:11:24.624 0.570 0.570 97.525 1:39.629 14 15
3 3 Pat Test Team C 21 1:12:34.624 1 LAP 1 LAP 95.525 1:40.222 14
NOT CLASSIFIED
4 Lee Sample Team A 3 7:28.039 DNF 126.414
5 Kim Other Team B 0 DNF
DISQUALIFIED
6 Robin Demo * Team C
OVERALL FASTEST LAP
2 T. Driver Team B 1:39.629 on lap 14 192.075
FASTEST LAP ELIGIBLE FOR POINTS
2 T. Driver Team B 1:39.629 on lap 14 192.075
* PENALTIES
"""
PARTICIPANTS={"1":"Alex Example","2":"Taylor Driver","3":"Pat Test","4":"Lee Sample","5":"Kim Other","6":"Robin Demo"}

class ParserTests(unittest.TestCase):
    def parse(self,cover=COVER,body=BODY,**changes):
        args=dict(document=42,kind="feature",event="TEST",year=2026,participants=PARTICIPANTS)
        args.update(changes)
        return pdf.parse_classification(cover,body,**args)
    def test_parse(self):
        r=self.parse()
        self.assertEqual(len(r["rows"]),6)
        self.assertEqual(r["rows"][0]["points"],19)
        self.assertEqual(r["rows"][1]["gap"],"0.570")
        self.assertEqual(r["rows"][2]["gap"],"1 LAP")
        self.assertEqual(r["rows"][2]["points"],0)
        self.assertEqual(r["rows"][3]["laps"],3)
        self.assertEqual(r["rows"][-1]["classification_status"],"DSQ")
        self.assertTrue(r["rows"][1]["bonus"])
    def test_gap_columns(self):
        for gap,interval in (("2 LAPS","1 LAP"),("1 LAP","0.570"),("0.570","0.570")):
            with self.subTest(gap=gap,interval=interval):
                r=self.parse(body=BODY.replace("1 LAP 1 LAP",gap+" "+interval))
                self.assertEqual((r["rows"][2]["gap"],r["rows"][2]["interval"]),(gap,interval))
        for bad in ("1 LAP", "1 LAP 1 LAP 1 LAP", "0.570garbled0.570", "0.570 0.570x", "0.570 0.570 1"):
            with self.subTest(bad=bad), self.assertRaises(ValueError):
                self.parse(body=BODY.replace("1 LAP 1 LAP",bad))
        with self.assertRaises(ValueError):
            self.parse(body=BODY.replace("0.570 0.570 ",""))
        with self.assertRaises(ValueError):
            self.parse(body=BODY.replace("1:11:24.054 97.538","1:11:24.054 0.100 0.100 97.538"))

    def test_fail_closed(self):
        for body in (BODY.replace("Taylor","wrong").replace("T. Driver","Z. Driver"),
                     BODY.replace("6 Robin Demo * Team C",""),
                     BODY.replace("2 2 T. Driver","3 2 T. Driver"),
                     BODY.replace("0.570 0.570","garbled"),
                     BODY.replace("1:39.629 on lap 14","1:39.629 on lap 15")):
            with self.assertRaises(ValueError):
                self.parse(body=body)
        for kwargs in ({"document":41},{"kind":"sprint"},{"event":"WRONG"},{"year":2027}):
            with self.assertRaises(ValueError):
                self.parse(**kwargs)
