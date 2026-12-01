import tempfile
import unittest
from pathlib import Path

import main
from motifs import classify_z_score


def sample_result(label, department_id, z_scores):
    return {
        "label": label,
        "department_id": department_id,
        "z_scores": z_scores,
        "classifications": [classify_z_score(value) for value in z_scores],
        "real_counts": [0] * 13,
        "random_means": [0.0] * 13,
        "population_stds": [0.0] * 13,
    }


class ReportingTests(unittest.TestCase):
    def test_analysis_refers_to_actual_motif_and_reciprocity_scores(self):
        z_a = [0.0] * 13
        z_b = [0.0] * 13
        z_a[7] = 3.2       # Class 8 motif
        z_b[12] = -2.6     # Class 13 anti-motif
        result_a = sample_result("A", 17, z_a)
        result_b = sample_result("B", 29, z_b)

        text = main._analysis_text(result_a, result_b)
        self.assertIn("Department A (ID 17) has more motif classes", text)
        self.assertIn("Class 8", text)
        self.assertIn("Motif (Z=3.200000)", text)
        self.assertIn("Anti-motif (Z=-2.600000)", text)

    def test_generated_readme_block_replaces_only_marked_section(self):
        with tempfile.TemporaryDirectory() as temp:
            readme = Path(temp) / "README.md"
            readme.write_text(
                "Before\n\n<!-- BEGIN GENERATED RESULTS -->\nold\n"
                "<!-- END GENERATED RESULTS -->\n\nAfter\n",
                encoding="utf-8",
            )
            main.update_readme_results(readme, "new computed section")
            content = readme.read_text(encoding="utf-8")
            self.assertIn("Before", content)
            self.assertIn("new computed section", content)
            self.assertIn("After", content)
            self.assertNotIn("old", content)


if __name__ == "__main__":
    unittest.main()
