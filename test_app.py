import os, tempfile, unittest, urllib.error
import app
from connectors import BadQuery, NotFound, SourceError, build

SAMPLE = {"resultList": {"result": [{"id": "1", "source": "MED", "title": "Test"}]}}


def broken(url):
    raise OSError("offline")


class Tests(unittest.TestCase):
    def test_normalises_and_caches(self):
        c = build(lambda url: SAMPLE)["literature"]
        self.assertEqual(c.search("x")["records"][0]["title"], "Test")
        self.assertTrue(c.search("x")["cached"])

    def test_stale_fallback(self):
        c = build(lambda url: SAMPLE)["literature"]
        c.search("x")
        c.cache["x", ""] = (0, c.cache["x", ""][1])
        c.fetch = broken
        self.assertTrue(c.search("x")["stale"])

    def test_pagination(self):
        def fake(url):
            if "esearch.fcgi" in url:
                return {"esearchresult": {"count": "11", "idlist": ["1"]}}
            return {"result": {"1": {"name": "G", "organism": {"scientificname": "H"}}}}
        c = build(fake)["gene"]
        self.assertEqual(c.search("g")["next"], "1")
        self.assertIsNone(c.search("g", "10")["next"])
        with self.assertRaises(BadQuery):
            c.search("g", "a&b")

    def test_single_page_sources(self):
        data = [{}, [{"date": "2024", "value": 1.0}]]
        self.assertIsNone(build(lambda url: data)["health"].search("IND")["next"])

    def test_unknown_names(self):
        def missing(url):
            raise urllib.error.HTTPError(url, 400, "Bad Request", {}, None)
        with self.assertRaises(NotFound):
            build(missing)["genome"].search("NOTAGENE")
        with self.assertRaises(SourceError):      # same code elsewhere is a real failure
            build(missing)["literature"].search("x")
        reply = [{"message": [{"id": "120", "key": "Invalid value"}]}]
        with self.assertRaises(NotFound):
            build(lambda url: reply)["health"].search("ZZZ")
        self.assertEqual(build(lambda url: [{}, None])["health"].search("IND")["records"], [])

    def test_who_is_off(self):
        self.assertEqual(app.route("/api/search/who?q=diabetes")[0], 404)

    def test_logs_hide_search_text(self):
        handler = app.Handler.__new__(app.Handler)
        handler.command, handler.path = "GET", "/api/search/literature?q=private"
        handler.client_address = ("203.0.113.9", 1)
        with self.assertLogs("app", "INFO") as logs:
            handler.log_request(200)
        self.assertNotIn("private", logs.output[0])
        self.assertNotIn("203.0.113.9", logs.output[0])

    def test_failures(self):
        with self.assertRaises(SourceError):
            build(broken)["literature"].search("x")
        with self.assertRaises(SourceError):
            build(lambda url: {"unexpected": 1})["literature"].search("x")
        with self.assertRaises(BadQuery):
            build()["health"].search("IND/../x")

    def test_routes(self):
        self.assertEqual(app.route("/api/health")[0], 200)
        self.assertEqual(app.route("/api/search/nope?q=a")[0], 404)
        self.assertEqual(app.route("/api/search/literature?q=")[0], 400)

    def test_migration_runs_once(self):
        with tempfile.TemporaryDirectory() as d:
            path = os.path.join(d, "t.db")
            self.assertEqual(app.migrate(path), 5)
            self.assertEqual(app.migrate(path), 5)


if __name__ == "__main__":
    unittest.main()
