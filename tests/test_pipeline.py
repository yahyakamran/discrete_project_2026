import contextlib
import gzip
import io
import tempfile
import unittest
from pathlib import Path
from unittest import mock

import config
import main


class PipelineIntegrationTests(unittest.TestCase):
    def _write_synthetic_snap_data(self, data_dir):
        """Write 20 equally ranked four-node departments for a fast full-pipeline test."""
        edge_path = data_dir / "email-Eu-core.txt.gz"
        labels_path = data_dir / "email-Eu-core-department-labels.txt.gz"
        with gzip.open(edge_path, "wt", encoding="utf-8") as file:
            for department in range(20):
                base = department * 10
                # Directed 4-cycle: four internal edges, same ranking for every department.
                file.write("{} {}\n".format(base, base + 1))
                file.write("{} {}\n".format(base + 1, base + 2))
                file.write("{} {}\n".format(base + 2, base + 3))
                file.write("{} {}\n".format(base + 3, base))
        with gzip.open(labels_path, "wt", encoding="utf-8") as file:
            for department in range(20):
                base = department * 10
                for offset in range(4):
                    file.write("{} {}\n".format(base + offset, department))
        return edge_path, labels_path

    def test_complete_pipeline_selects_departments_runs_40_networks_and_writes_outputs(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            data_dir = root / "data"
            output_dir = root / "outputs"
            data_dir.mkdir()
            self._write_synthetic_snap_data(data_dir)

            # Keep the fixture run isolated: never replace the real README with synthetic data.
            with mock.patch.object(main, "update_readme_results"):
                with contextlib.redirect_stdout(io.StringIO()):
                    report = main.run_pipeline(data_dir=data_dir, output_dir=output_dir, download=False)

            result_a = report["department_a"]
            result_b = report["department_b"]
            self.assertEqual(result_a["department_id"], 8)
            self.assertEqual(result_b["department_id"], 13)
            for result in (result_a, result_b):
                self.assertEqual(result["node_count"], 4)
                self.assertEqual(result["edge_count"], 4)
                self.assertEqual(result["num_random_networks"], 40)
                self.assertEqual(result["swap_attempts_per_network"], 20)
                self.assertEqual(len(result["randomized_counts"]), 40)
                self.assertEqual(len(result["real_counts"]), 13)
                self.assertEqual(len(result["z_scores"]), 13)

            for output_name in ("triad_counts", "zscores", "parameters", "chart"):
                self.assertTrue(report["outputs"][output_name].is_file(), output_name)
            self.assertEqual(report["outputs"]["chart"].read_bytes()[:8], b"\x89PNG\r\n\x1a\n")

            with report["outputs"]["zscores"].open(encoding="utf-8") as file:
                rows = file.read().strip().splitlines()
            self.assertEqual(len(rows), 1 + 2 * 13)
            with report["outputs"]["parameters"].open(encoding="utf-8") as file:
                parameter_text = file.read()
            self.assertIn("R=888", parameter_text)
            self.assertIn("Department A: ID=8", parameter_text)
            self.assertIn("Department B: ID=13", parameter_text)
            self.assertIn("attempts/network=20", parameter_text)


if __name__ == "__main__":
    unittest.main()
