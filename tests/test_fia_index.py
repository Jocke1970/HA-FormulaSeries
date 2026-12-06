import importlib.util
import tempfile
import unittest
from datetime import datetime, timezone, timedelta
from pathlib import Path
spec=importlib.util.spec_from_file_location("fia_index",Path(__file__).parents[1]/"custom_components/formula_series/fia_index.py")
fia=importlib.util.module_from_spec(spec)
spec.loader.exec_module(fia)

LINK="/system/files/decision-document/feature.pdf"
def link(doc=73,kind="Feature",time="16:42",href=LINK,extra=""):
    return f'<a href="{href}"><span>Doc {doc} - F2 Race {2 if kind=="Feature" else 1} ({kind}) - {extra}final classification</span> Published on 06.12.26 {time} CET</a>'

class FIATests(unittest.TestCase):
    def view(self):
        return {"matching":True,"session":"Finalised","details":{"Season":"Formula 2 2026","Round":"Round 14","Date":"2026-12-06","Session":"Feature Race"}}

    def test_discovery(self):
        html=link()+link(75,time="17:00",extra="amended ")+link(99,href="https://evil.example/feature.pdf")+link(88,kind="Sprint")
        self.assertEqual(fia.discover(html,fia.INDEX_URL,"feature")["document"],75)
        self.assertEqual(fia.discover(html,fia.INDEX_URL,"feature")["published_at"],"2026-12-06T16:00:00+00:00")
        self.assertIsNone(fia.discover(link().replace("final classification","provisional classification"),fia.INDEX_URL,"feature"))
        self.assertIsNone(fia.discover(link().replace(" Published on 06.12.26 16:42 CET",""),fia.INDEX_URL,"feature"))

    def test_persistent_poll_schedule_and_failure(self):
        with tempfile.TemporaryDirectory() as temp:
            path=Path(temp)/"index.json"
            calls=[]
            def fetch(url):
                calls.append(url)
                return link()
            now=datetime(2026,12,6,16,tzinfo=timezone.utc)
            w=fia.FIAIndex(path,fetch)
            w.tick(self.view(),now)
            self.assertEqual(w.status(self.view())["candidate"]["document"],73)
            w=fia.FIAIndex(path,fetch)
            w.tick(self.view(),now+timedelta(minutes=15))
            self.assertEqual(len(calls),1)
            def fail(url):
                raise OSError("network")
            w.fetch=fail
            w.tick(self.view(),now+timedelta(hours=1))
            self.assertEqual(w.status(self.view())["state"],"error")
            self.assertEqual(w.status(self.view())["candidate"]["document"],73)

    def test_later_day_revision(self):
        with tempfile.TemporaryDirectory() as temp:
            path=Path(temp)/"index.json"
            now=datetime(2026,12,6,16,tzinfo=timezone.utc)
            w=fia.FIAIndex(path,lambda url:link())
            w.tick(self.view(),now)
            w.fetch=lambda url:link(76,extra="revised ").replace("06.12.26","07.12.26")
            w.tick(self.view(),now+timedelta(days=1,hours=1))
            self.assertEqual(w.status(self.view())["candidate"]["document"],76)

    def test_pending_interval_and_live_guard(self):
        with tempfile.TemporaryDirectory() as temp:
            calls=[]
            w=fia.FIAIndex(Path(temp)/"index.json",lambda url:calls.append(url) or "")
            now=datetime(2026,12,6,12,tzinfo=timezone.utc)
            view=self.view()
            view["session"]="Started"
            w.tick(view,now)
            self.assertEqual(calls,[])
            view["session"]="Finished"
            w.tick(view,now)
            w.tick(view,now+timedelta(minutes=14))
            self.assertEqual(len(calls),1)
            w.tick(view,now+timedelta(minutes=15))
            self.assertEqual(len(calls),2)
