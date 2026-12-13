import unittest

from alerts import AlertEvaluation, Threshold, evaluate_alert


class AlertTests(unittest.TestCase):
    def test_alert_on_inclusive_upper_threshold(self):
        threshold = Threshold("temperatura_c", 35, "at_least")
        for value, status in [(34.9, "clear"), (35, "triggered"), (36, "triggered")]:
            with self.subTest(value=value):
                result = evaluate_alert(threshold, {"temperatura_c": value})
                self.assertEqual(result, AlertEvaluation(threshold, value, status))

    def test_alert_on_inclusive_lower_threshold(self):
        threshold = Threshold("precipitacion_mm", 2, "at_most")
        for value, status in [(0, "triggered"), (2, "triggered"), (2.1, "clear")]:
            with self.subTest(value=value):
                result = evaluate_alert(threshold, {"precipitacion_mm": value})
                self.assertEqual(result, AlertEvaluation(threshold, value, status))

    def test_missing_observation(self):
        threshold = Threshold("precipitacion_mm", 2, "at_most")
        for observations in [{"temperatura_c": 35}, {"precipitacion_mm": None}]:
            with self.subTest(observations=observations):
                result = evaluate_alert(threshold, observations)
                self.assertEqual(result, AlertEvaluation(threshold, None, "missing"))

    def test_limit_is_configurable(self):
        observations = {"temperatura_c": 35}
        self.assertEqual(
            evaluate_alert(Threshold("temperatura_c", 36, "at_least"), observations).status,
            "clear",
        )
        self.assertEqual(
            evaluate_alert(Threshold("temperatura_c", 34, "at_least"), observations).status,
            "triggered",
        )

    def test_invalid_limit_or_observation(self):
        threshold = Threshold("temperatura_c", 35, "at_least")
        for value in [True, "35", float("nan"), float("inf"), float("-inf")]:
            with self.subTest(value=value):
                with self.assertRaisesRegex(ValueError, "umbral"):
                    Threshold("temperatura_c", value, "at_least")
                with self.assertRaisesRegex(ValueError, "observación"):
                    evaluate_alert(threshold, {"temperatura_c": value})

    def test_invalid_rule(self):
        with self.assertRaisesRegex(ValueError, "métrica"):
            Threshold(" ", 35, "at_least")
        with self.assertRaisesRegex(ValueError, "dirección"):
            Threshold("temperatura_c", 35, "above")
