"""Tests for ML modules (ml, ml_advanced, recommender)."""
import sys, os, unittest

sys.stdout.reconfigure(encoding="utf-8")
sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
os.chdir(os.path.join(os.path.dirname(__file__), ".."))

from data import load_prices
import ml
import ml_advanced
from recommender import find_alternatives, varied_diet_plan, split_into_days


def _df():
    return load_prices()


class TestPriceModel(unittest.TestCase):

    def test_returns_model_and_metrics(self):
        model, metrics, ref = ml.price_model()
        self.assertIsNotNone(model)
        self.assertIn("model_mape", metrics)
        self.assertLess(metrics["model_mape"], 50)

    def test_smart_search(self):
        hits = ml.smart_search("rice")
        self.assertIsInstance(hits, dict)
        self.assertGreater(len(hits), 0)

    def test_market_zones(self):
        zones, sil = ml.market_zones()
        self.assertEqual(len(zones), zones["district"].nunique())
        self.assertGreater(sil, -1)


class TestAnomalyDetection(unittest.TestCase):

    def test_detect_anomalies(self):
        df = ml_advanced.detect_anomalies()
        self.assertIn("product", df.columns)
        self.assertIn("pct_off", df.columns)
        self.assertIn("direction", df.columns)

    def test_check_user_price(self):
        result = ml_advanced.check_user_price("Rice (coarse)", 60)
        self.assertIn("is_anomaly", result)
        self.assertIn("z", result)
        self.assertIn("message", result)

    def test_extreme_price_flagged(self):
        result = ml_advanced.check_user_price("Rice (coarse)", 500)
        self.assertTrue(result["is_anomaly"])


class TestForecasts(unittest.TestCase):

    def test_price_forecasts(self):
        fc = ml_advanced.price_forecasts()
        self.assertGreater(len(fc), 0)
        first = next(iter(fc.values()))
        self.assertIn("current", first)
        self.assertIn("predicted", first)
        self.assertIn("direction", first)


class TestNeuralNet(unittest.TestCase):

    def test_model_trains(self):
        _, _, _, _, _, metrics = ml_advanced.neural_price_model()
        self.assertLess(metrics["mape"], 40)
        self.assertIn("arch", metrics)
        self.assertGreater(metrics["n"], 0)

    def test_predict(self):
        pred = ml_advanced.neural_predict("Rice (coarse)", "Dhaka")
        self.assertIsNotNone(pred)
        self.assertGreater(pred, 0)

    def test_embeddings(self):
        emb = ml_advanced.product_embeddings_2d()
        self.assertFalse(emb.empty)
        self.assertIn("x", emb.columns)
        self.assertIn("y", emb.columns)


class TestRecommender(unittest.TestCase):

    def test_find_alternatives(self):
        df = _df()
        alts = find_alternatives(["Meat (chicken, broiler)"], "Dhaka", df)
        self.assertEqual(len(alts), 1)
        self.assertGreater(len(alts[0]["alternatives"]), 0)
        self.assertIn("similarity", alts[0]["alternatives"][0])

    def test_varied_diet_plan(self):
        df = _df()
        plan, summary, history = varied_diet_plan(df, "Dhaka", 2, 2, 2800, episodes=50)
        self.assertIsNotNone(plan)
        self.assertGreater(len(plan), 0)
        self.assertIn("total", summary)
        self.assertGreater(len(history), 0)

    def test_split_into_days(self):
        df = _df()
        plan, _, _ = varied_diet_plan(df, "Dhaka", 2, 2, 2800, episodes=50)
        daily = split_into_days(plan, 7)
        self.assertEqual(len(daily), 7)
        self.assertEqual(daily[0]["day"], 1)
        self.assertIn("day_name", daily[0])
        self.assertGreater(len(daily[0]["items"]), 0)

    def test_split_into_days_empty(self):
        daily = split_into_days(None)
        self.assertEqual(daily, [])


class TestPriceAlerts(unittest.TestCase):

    def test_alerts_returned(self):
        alerts = ml_advanced.price_alerts()
        self.assertIsInstance(alerts, list)
        if alerts:
            self.assertIn("severity", alerts[0])
            self.assertIn("z_score", alerts[0])


if __name__ == "__main__":
    unittest.main()

