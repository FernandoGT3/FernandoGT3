import copy
import unittest

from profile_pipeline.data import calendar_from_json, calendar_to_json, load_profile, parse_calendar, sample_calendar
from profile_pipeline.schema import ProfileError, validate


class CalendarTests(unittest.TestCase):
    def test_sample_is_deterministic_and_sunday_first(self):
        a, b = sample_calendar(), sample_calendar()
        self.assertEqual(a.total, b.total)
        self.assertEqual(a.weeks[0][0].date.weekday(), 6)
        self.assertTrue(all(len(w) == 7 for w in a.weeks[:-1]))

    def test_graphql_payload(self):
        body = {"data": {"user": {"contributionsCollection": {"contributionCalendar": {"weeks": [
            {"contributionDays": [
                {"date": "2026-12-13", "contributionCount": 0, "contributionLevel": "NONE"},
                {"date": "2026-12-14", "contributionCount": 5, "contributionLevel": "FOURTH_QUARTILE"},
            ]}]}}}}}
        body["data"]["user"]["contributionsCollection"]["restrictedContributionsCount"] = 3
        cal = parse_calendar(body)
        self.assertEqual((cal.total, cal.days[1].level, cal.longest_streak, cal.private), (5, 4, 1, 3))

    def test_cache_round_trip(self):
        cal = sample_calendar()
        again = calendar_from_json(calendar_to_json(cal))
        self.assertEqual(again.private, cal.private)
        self.assertEqual([(d.date, d.count, d.level) for d in again.days],
                         [(d.date, d.count, d.level) for d in cal.days])


class SchemaTests(unittest.TestCase):
    def test_profile_is_valid(self):
        validate(load_profile())

    def test_typos_fail_loudly(self):
        bad = copy.deepcopy(load_profile())
        bad["groups"][0]["tools"][0]["ctx"] = "professional"
        bad["groups"][0]["tools"][0]["icon"] = "pyhton"
        bad["person"]["linkedin"] = "linkedin.com/in/x"
        with self.assertRaises(ProfileError) as err:
            validate(bad)
        self.assertEqual(str(err.exception).count("\n  - "), 3)

    def test_no_invented_dates_in_the_path(self):
        import re
        for branch in load_profile()["path"]:
            for commit in branch["commits"]:
                years = re.findall(r"\b(19|20)\d{2}\b", commit)
                self.assertLessEqual(len(years), 1, commit)  # only the confirmed 2026 graduation


if __name__ == "__main__":
    unittest.main()


class GovernanceTests(unittest.TestCase):
    def test_usage_context_is_never_rendered(self):
        from profile_pipeline.components import toolbox
        from profile_pipeline.theme import LIGHT
        svg = toolbox.toolbox(load_profile(), LIGHT)
        for word in ("work", "research", "academic", "familiar"):
            self.assertNotRegex(svg, rf">{word}<", word)


class CalendarValidationTests(unittest.TestCase):
    from datetime import date as _date
    today = _date(2026, 12, 14)

    def _corrupt(self, fn):
        from profile_pipeline.data import CalendarError, validate_calendar
        data = calendar_to_json(sample_calendar())
        fn(data)
        with self.assertRaises(CalendarError):
            validate_calendar(calendar_from_json(data), today=self.today)

    def test_sample_and_cache_round_trip_are_valid(self):
        from profile_pipeline.data import validate_calendar
        validate_calendar(sample_calendar(), today=self.today)
        cached = calendar_from_json(calendar_to_json(sample_calendar()))
        self.assertEqual(cached.source, "cache")
        self.assertEqual(calendar_from_json(calendar_to_json(cached)).source, "cache")  # no "-cache-cache"
        validate_calendar(cached, today=self.today)

    def test_rejects_duplicates_gaps_and_short_calendars(self):
        self._corrupt(lambda d: d["days"].__setitem__(5, d["days"][4]))
        self._corrupt(lambda d: d["days"].pop(100))
        self._corrupt(lambda d: d.__setitem__("days", d["days"][:200]))

    def test_rejects_inconsistent_counts_levels_and_private(self):
        self._corrupt(lambda d: d["days"][10].__setitem__(2, 9))
        self._corrupt(lambda d: d["days"][11].__setitem__(1, -3))
        self._corrupt(lambda d: d["days"][12].__setitem__(1, 0) if d["days"][12][2] else d["days"][12].__setitem__(2, 3))
        self._corrupt(lambda d: d.__setitem__("private", 10 ** 6))

    def test_rejects_stale_and_future_calendars(self):
        from datetime import date
        from profile_pipeline.data import CalendarError, validate_calendar
        with self.assertRaises(CalendarError):
            validate_calendar(sample_calendar(), today=date(2027, 2, 1))
        with self.assertRaises(CalendarError):
            validate_calendar(sample_calendar(), today=date(2026, 11, 1))

    def test_fallback_uses_valid_cache_and_labels_it(self):
        import json, tempfile
        from pathlib import Path
        from unittest import mock
        from profile_pipeline import build
        from profile_pipeline.components import story
        from profile_pipeline.theme import LIGHT
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "calendar.json"
            path.write_text(json.dumps(calendar_to_json(sample_calendar())))
            with mock.patch.object(build, "fetch_calendar", side_effect=OSError("API down")), \
                 mock.patch("profile_pipeline.data.date") as fake_date:
                fake_date.today.return_value = self.today
                fake_date.fromisoformat = __import__("datetime").date.fromisoformat
                cal = build.get_calendar("github", "x", path)
            self.assertEqual(cal.source, "cache")
            from profile_pipeline.components import calendars
            self.assertIn("source: cached GraphQL", calendars.dag_grid(cal, LIGHT))
            meta = {}
            build.build(load_profile(), cal, Path(tmp) / "out", meta)
            self.assertIn(">cache<", (Path(tmp) / "out" / "colophon-light.svg").read_text())

    def test_fallback_without_cache_fails_loudly(self):
        from unittest import mock
        from profile_pipeline import build
        with mock.patch.object(build, "fetch_calendar", side_effect=OSError("API down")):
            with self.assertRaises(OSError):
                build.get_calendar("github", "x", None)
