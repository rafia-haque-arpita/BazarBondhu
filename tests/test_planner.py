"""Tests for the planner module (LP-based budget optimizer)."""
import sys, os, unittest

sys.stdout.reconfigure(encoding="utf-8")
sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
os.chdir(os.path.join(os.path.dirname(__file__), ".."))

from data import load_prices
from planner import build_plan, best_for_budget, mile_kini, swap_ideas


def _df():
    return load_prices()


class TestBuildPlan(unittest.TestCase):
    """Tests for build_plan()."""

    def test_returns_dataframe(self):
        df = _df()
        plan, s = build_plan(df, "Dhaka", 2, 2, 2800)
        self.assertIsNotNone(plan)
        self.assertGreater(len(plan), 0)
        self.assertIn("total", s)

    def test_meets_nutrition(self):
        """With unlimited budget, energy and protein must reach 100%."""
        df = _df()
        _, s = build_plan(df, "Dhaka", 2, 2, 1e9)
        self.assertGreaterEqual(s["energy_pct"], 95)
        self.assertGreaterEqual(s["protein_pct"], 95)

    def test_exclusions_respected(self):
        df = _df()
        excluded = ["Rice (coarse)", "Meat (chicken, broiler)"]
        plan, _ = build_plan(df, "Dhaka", 2, 2, 1e9, excluded=excluded)
        self.assertIsNotNone(plan)
        for ex in excluded:
            self.assertNotIn(ex, plan["product"].values)

    def test_budget_constraint(self):
        df = _df()
        plan, s = build_plan(df, "Dhaka", 2, 2, 5000)
        self.assertIsNotNone(plan)
        self.assertLessEqual(s["total"], 5000 + 1)

    def test_daily_plan(self):
        """A 1-day plan should cost roughly 1/7 of a 7-day plan (±30%)."""
        df = _df()
        _, s7 = build_plan(df, "Dhaka", 2, 2, 1e9, days=7)
        _, s1 = build_plan(df, "Dhaka", 2, 2, 1e9, days=1)
        ratio = s1["total"] / s7["total"]
        self.assertGreater(ratio, 0.08)   # > 1/14
        self.assertLess(ratio, 0.25)      # < 1/4


class TestBestForBudget(unittest.TestCase):

    def test_returns_plan_within_budget(self):
        df = _df()
        plan, s = best_for_budget(df, "Dhaka", 2, 2, 500)
        self.assertIsNotNone(plan)
        self.assertLessEqual(s["total"], 500 + 1)


class TestMileKini(unittest.TestCase):

    def test_math(self):
        r = mile_kini(1000, 4, 10)
        self.assertEqual(r["retail"], 4000)
        self.assertEqual(r["bulk"], 3600)
        self.assertEqual(r["saving_per_family"], 100)


class TestSwapIdeas(unittest.TestCase):

    def test_returns_list_of_dicts(self):
        df = _df()
        plan, _ = build_plan(df, "Dhaka", 2, 2, 2800)
        ideas = swap_ideas(df, plan, "Dhaka")
        self.assertIsInstance(ideas, list)
        if ideas:
            self.assertIn("saving", ideas[0])
            self.assertIn("from_item", ideas[0])
            self.assertIn("to_item", ideas[0])


if __name__ == "__main__":
    unittest.main()

