import unittest

from risk_matrix import RiskMatrix


class RiskMatrixTests(unittest.TestCase):
    def test_classifies_all_cells_of_a_rectangular_matrix(self):
        matrix = RiskMatrix([
            ["bajo", "medio", "alto"],
            ["medio", "alto", "crítico"],
        ])
        for probability, impact, expected in (
            (1, 1, "bajo"), (1, 2, "medio"), (1, 3, "alto"),
            (2, 1, "medio"), (2, 2, "alto"), (2, 3, "crítico"),
        ):
            with self.subTest(probability=probability, impact=impact):
                self.assertEqual(matrix.classify(probability, impact), expected)

    def test_uses_custom_levels_and_copies_configuration(self):
        levels = [["prioridad local"]]
        matrix = RiskMatrix(levels)
        levels[0][0] = "otro nivel"
        self.assertEqual(matrix.classify(1, 1), "prioridad local")

    def test_rejects_invalid_matrices(self):
        for levels in ([], [[]], [["bajo"], ["medio", "alto"]],
                       [[" "]], [[1]], ["bajo"], "bajo"):
            with self.subTest(levels=levels):
                with self.assertRaises(ValueError):
                    RiskMatrix(levels)

    def test_rejects_invalid_scores_for_each_axis(self):
        matrix = RiskMatrix([["bajo", "alto"]])
        for probability, impact, axis in (
            (0, 1, "probabilidad"), (2, 1, "probabilidad"),
            (-1, 1, "probabilidad"), (1.0, 1, "probabilidad"),
            (1, 0, "impacto"), (1, 3, "impacto"),
            (1, True, "impacto"), (1, "2", "impacto"),
        ):
            with self.subTest(probability=probability, impact=impact):
                with self.assertRaisesRegex(ValueError, axis):
                    matrix.classify(probability, impact)
