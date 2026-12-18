#!/usr/bin/env python3
"""Tests for the Mac screen-time reader, against a synthetic usage database."""
import datetime as dt
from pathlib import Path
import sqlite3
import sys
import tempfile
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import screentime_mac as sm  # noqa: E402

DAY = dt.date(2026, 12, 1)


def at(hour, minute=0, day=DAY):
    return dt.datetime.combine(day, dt.time(hour, minute)).astimezone()


def make_db(folder, rows):
    path = Path(folder) / "knowledgeC.db"
    con = sqlite3.connect(path)
    con.execute("CREATE TABLE ZOBJECT (ZSTREAMNAME TEXT, ZVALUESTRING TEXT, ZSTARTDATE REAL, ZENDDATE REAL)")
    con.executemany("INSERT INTO ZOBJECT VALUES (?, ?, ?, ?)",
                    [(stream, app, s.timestamp() - sm.MAC_EPOCH, e.timestamp() - sm.MAC_EPOCH) for stream, app, s, e in rows])
    con.commit()
    con.close()
    return path


class Reader(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.db = make_db(self.tmp.name, [
            ("/app/usage", "com.apple.Safari", at(9), at(10, 30)),
            ("/app/usage", "com.microsoft.VSCode", at(10, 30), at(12)),
            ("/app/usage", "com.apple.Safari", at(14), at(14, 20)),
            ("/app/usage", "com.apple.finder", at(14, 20), at(14, 21)),
            ("/app/usage", "com.spotify.client", at(23, 30), at(0, 45, DAY + dt.timedelta(days=1))),
            ("/app/inFocus", "com.apple.mail", at(15), at(16)),
        ])

    def tearDown(self):
        self.tmp.cleanup()

    def test_rows_per_day_split_at_midnight(self):
        rows = sm.collect(self.db, moment=at(12, day=DAY + dt.timedelta(days=1)))
        self.assertEqual(rows["2026-12-01"], "| 2026-12-01 | 3h51 | 09:00 | 00:00 | Safari 110, VSCode 90, client 30 |")
        self.assertEqual(rows["2026-12-02"], "| 2026-12-02 | 0h45 partial | 00:00 | 00:45 | client 45 |")

    def test_merge_keeps_older_rows_and_replaces_covered_ones(self):
        today = DAY + dt.timedelta(days=1)
        first = sm.merge("", {"2026-11-20": "| 2026-11-20 | 1h00 | 08:00 | 09:00 | Safari 60 |",
                              "2026-12-01": "| 2026-12-01 | 0h10 partial | 09:00 | 09:10 | Safari 10 |"}, DAY)
        text = sm.merge(first, sm.collect(self.db, moment=at(12, day=today)), today)
        table = [line for line in text.split("\n") if line.startswith("| 2026")]
        self.assertEqual([line[2:12] for line in table], ["2026-11-20", "2026-12-01", "2026-12-02"])
        self.assertIn("3h51", table[1])
        self.assertIn("last_updated: 2026-12-02", text)
        self.assertEqual(sm.merge(text, {}, today), text)

    def test_missing_or_broken_database_is_said_plainly(self):
        with self.assertRaisesRegex(sm.NoAccess, "does not exist"):
            sm.read_usage(Path(self.tmp.name) / "nope.db", at(0))
        broken = Path(self.tmp.name) / "broken.db"
        broken.write_text("not a database")
        with self.assertRaisesRegex(sm.NoAccess, "could not be read"):
            sm.read_usage(broken, at(0))

    def test_empty_stream_gives_no_rows(self):
        db = make_db(tempfile.mkdtemp(dir=self.tmp.name), [("/app/inFocus", "x", at(9), at(10))])
        self.assertEqual(sm.collect(db, moment=at(12)), {})


class Browsing(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        folder = Path(self.tmp.name)
        self.chrome = folder / "History"
        con = sqlite3.connect(self.chrome)
        con.execute("CREATE TABLE urls (id INTEGER PRIMARY KEY, url TEXT)")
        con.execute("CREATE TABLE visits (url INTEGER, visit_time INTEGER, visit_duration INTEGER)")
        con.executemany("INSERT INTO urls VALUES (?, ?)", [(1, "https://www.lesswrong.com/posts/abc?x=secret"),
                                                         (2, "https://youtube.com/watch?v=1"), (3, "chrome://settings")])
        micro = lambda d: int((d.timestamp() + sm.CHROMIUM_EPOCH) * 1e6)  # noqa: E731
        con.executemany("INSERT INTO visits VALUES (?, ?, ?)", [
            (1, micro(at(9)), 600 * 10**6), (1, micro(at(10)), 300 * 10**6), (2, micro(at(21)), 5400 * 10**6),
            (3, micro(at(11)), 0), (2, micro(at(8, day=DAY - dt.timedelta(days=40))), 0)])
        con.commit()
        con.close()
        self.safari = folder / "History.db"
        con = sqlite3.connect(self.safari)
        con.execute("CREATE TABLE history_items (id INTEGER PRIMARY KEY, url TEXT)")
        con.execute("CREATE TABLE history_visits (history_item INTEGER, visit_time REAL)")
        con.execute("INSERT INTO history_items VALUES (1, 'https://forum.effectivealtruism.org/posts/x')")
        con.execute("INSERT INTO history_visits VALUES (1, ?)", (at(12).timestamp() - sm.MAC_EPOCH,))
        con.commit()
        con.close()

    def tearDown(self):
        self.tmp.cleanup()

    def test_domains_only_counts_and_minutes(self):
        rows, notes = sm.collect_browsing(moment=at(23), files=[("Chrome", self.chrome), ("Safari", self.safari)])
        self.assertEqual(notes, [])
        self.assertEqual(rows, {"2026-12-01": "| 2026-12-01 | 4 partial | lesswrong.com 2 (15m), "
                                              "forum.effectivealtruism.org 1, youtube.com 1 (60m) |"})
        self.assertNotIn("secret", str(rows))

    def test_an_unreadable_browser_is_noted_and_the_rest_still_read(self):
        rows, notes = sm.collect_browsing(moment=at(23), files=[("Brave", Path(self.tmp.name) / "none"), ("Safari", self.safari)])
        self.assertEqual(len(rows), 1)
        self.assertTrue(notes[0].startswith("Brave: "))

    def test_firefox(self):
        db = Path(self.tmp.name) / "places.sqlite"
        con = sqlite3.connect(db)
        con.execute("CREATE TABLE moz_places (id INTEGER PRIMARY KEY, url TEXT)")
        con.execute("CREATE TABLE moz_historyvisits (place_id INTEGER, visit_date INTEGER)")
        con.execute("INSERT INTO moz_places VALUES (1, 'https://www.alignmentforum.org/posts/y')")
        con.executemany("INSERT INTO moz_historyvisits VALUES (1, ?)", [(int(at(h).timestamp() * 1e6),) for h in (9, 15)])
        con.commit()
        con.close()
        rows, notes = sm.collect_browsing(moment=at(23), files=[("Firefox", db)])
        self.assertEqual((rows, notes), ({"2026-12-01": "| 2026-12-01 | 2 partial | alignmentforum.org 2 |"}, []))

    def test_domain(self):
        self.assertEqual(sm.domain("https://WWW.Example.com:8080/a?b"), "example.com")
        self.assertEqual(sm.domain("about:blank"), "")


if __name__ == "__main__":
    unittest.main()
