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
