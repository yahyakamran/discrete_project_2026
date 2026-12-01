import gzip
import itertools
import random
import tempfile
import unittest
from pathlib import Path

from motifs import (
    CODE_TO_CLASS,
    CONNECTED_CANONICAL_CODES,
    EDGE_BIT,
    build_adjacency,
    canonical_code,
    classify_z_score,
    induced_subgraph,
    load_graph,
    randomize,
    top20_departments,
    triad_census,
    triad_class,
    z_scores,
    run_department,
)


def edges_from_code(code):
    """Build arcs in positional-node form from a canonical six-bit code."""
    return {
        edge for edge, bit in EDGE_BIT.items()
        if code & (1 << bit)
    }


def adjacency_from_positional_edges(edges, labels=(0, 1, 2)):
    out = {node: set() for node in labels}
    for source_index, target_index in edges:
        out[labels[source_index]].add(labels[target_index])
    return out


def brute_force_census_for_test_only(edges):
    """Tiny-graph oracle. Production code must not use this approach."""
    nodes = sorted({node for edge in edges for node in edge})
    out, _ = build_adjacency(edges)
    counts = [0] * 13
    for triple in itertools.combinations(nodes, 3):
        class_number = triad_class(*triple, out)
        if class_number is not None:
            counts[class_number - 1] += 1
    return counts


class TriadClassificationTests(unittest.TestCase):
    def test_all_thirteen_canonical_codes(self):
        self.assertEqual(len(CONNECTED_CANONICAL_CODES), 13)
        for code in CONNECTED_CANONICAL_CODES:
            with self.subTest(code=code):
                arcs = edges_from_code(code)
                self.assertEqual(canonical_code(arcs), code)
                out = adjacency_from_positional_edges(arcs)
                self.assertEqual(triad_class(0, 1, 2, out), CODE_TO_CLASS[code])

    def test_all_six_permutations_for_each_canonical_class(self):
        for code in CONNECTED_CANONICAL_CODES:
            expected_class = CODE_TO_CLASS[code]
            arcs = edges_from_code(code)
            for permutation in itertools.permutations((10, 20, 30)):
                with self.subTest(code=code, permutation=permutation):
                    out = adjacency_from_positional_edges(arcs, labels=permutation)
                    self.assertEqual(
                        triad_class(permutation[0], permutation[1], permutation[2], out),
                        expected_class,
                    )

    def test_disconnected_configurations_return_none(self):
        self.assertIsNone(triad_class(0, 1, 2, {0: set(), 1: set(), 2: set()}))
        self.assertIsNone(triad_class(0, 1, 2, {0: {1}, 1: set(), 2: set()}))

    def test_repeated_node_is_rejected(self):
        with self.assertRaises(ValueError):
            triad_class(0, 0, 1, {0: {1}, 1: set()})


class TriadCensusTests(unittest.TestCase):
    def test_each_canonical_connected_triad_counts_once(self):
        for code in CONNECTED_CANONICAL_CODES:
            with self.subTest(code=code):
                edges = edges_from_code(code)
                counts = triad_census(edges)
                expected = [0] * 13
                expected[CODE_TO_CLASS[code] - 1] = 1
                self.assertEqual(counts, expected)

    def test_triangle_discovered_from_multiple_centres_is_counted_once(self):
        # Fully reciprocal triangle is adjacent from each of its three centres.
        edges = {(0, 1), (1, 0), (0, 2), (2, 0), (1, 2), (2, 1)}
        counts = triad_census(edges)
        self.assertEqual(counts[12], 1)
        self.assertEqual(sum(counts), 1)

    def test_neighbour_pair_census_matches_small_brute_force_oracle(self):
        test_graphs = [
            {(0, 1), (1, 2)},
            {(0, 1), (1, 0), (0, 2), (2, 0)},
            {(0, 1), (1, 2), (2, 0), (3, 4)},
            {(0, 1), (1, 0), (0, 2), (2, 0), (1, 2), (2, 1), (3, 4)},
            set(),
        ]
        for edges in test_graphs:
            with self.subTest(edges=edges):
                self.assertEqual(triad_census(edges), brute_force_census_for_test_only(edges))

    def test_census_always_has_thirteen_entries_including_zeros(self):
        self.assertEqual(len(triad_census({(0, 1)})), 13)


class RandomizationTests(unittest.TestCase):
    def setUp(self):
        self.edges = {(0, 1), (2, 3), (4, 5), (6, 7)}
        self.nodes = set(range(9))  # node 8 is an isolate in the department

    def test_seeded_randomization_is_reproducible_across_input_order(self):
        first = randomize(self.edges, attempts=200, seed=888, nodes=self.nodes)
        second = randomize(list(reversed(sorted(self.edges))), attempts=200, seed=888, nodes=self.nodes)
        self.assertEqual(first, second)

    def test_randomization_preserves_simple_graph_and_degrees(self):
        before_out, before_in = _degree_sequences(self.edges, self.nodes)
        randomized = randomize(self.edges, attempts=500, seed=12345, nodes=self.nodes)
        after_out, after_in = _degree_sequences(randomized, self.nodes)
        self.assertEqual(len(randomized), len(self.edges))
        self.assertEqual(len(set(randomized)), len(randomized))
        self.assertTrue(all(source != target for source, target in randomized))
        self.assertEqual(before_out, after_out)
        self.assertEqual(before_in, after_in)
        self.assertIn(8, after_out)
        self.assertEqual(after_out[8], 0)
        self.assertEqual(after_in[8], 0)

    def test_randomizer_does_not_mutate_original_edges(self):
        original = set(self.edges)
        randomize(self.edges, attempts=100, seed=6, nodes=self.nodes)
        self.assertEqual(self.edges, original)

    def test_zero_attempts_returns_equivalent_simple_graph(self):
        self.assertEqual(randomize(self.edges, attempts=0, seed=888), sorted(self.edges))

    def test_randomizer_accepts_one_shot_edge_iterables(self):
        result = randomize(iter(self.edges), attempts=25, seed=888, nodes=self.nodes)
        before_out, before_in = _degree_sequences(self.edges, self.nodes)
        after_out, after_in = _degree_sequences(result, self.nodes)
        self.assertEqual(len(result), len(self.edges))
        self.assertEqual(len(set(result)), len(result))
        self.assertEqual(before_out, after_out)
        self.assertEqual(before_in, after_in)

    def test_invalid_attempt_count_and_graph_are_rejected(self):
        with self.assertRaises(ValueError):
            randomize(self.edges, attempts=-1, seed=1)
        with self.assertRaises(ValueError):
            randomize([(0, 0)], attempts=1, seed=1)
        with self.assertRaises(ValueError):
            randomize([(0, 1), (0, 1)], attempts=1, seed=1)


def _degree_sequences(edges, nodes):
    out = {node: 0 for node in nodes}
    inn = {node: 0 for node in nodes}
    for source, target in edges:
        out[source] = out.get(source, 0) + 1
        inn[target] = inn.get(target, 0) + 1
    return out, inn


class ZScoreTests(unittest.TestCase):
    def test_population_standard_deviation_and_z_score(self):
        real = [5] + [0] * 12
        randomized = [[1] + [0] * 12, [3] + [0] * 12]
        z, means, deviations = z_scores(real, randomized)
        self.assertEqual(means[0], 2.0)
        self.assertEqual(deviations[0], 1.0)  # population SD of [1, 3]
        self.assertEqual(z[0], 3.0)

    def test_zero_population_standard_deviation_reports_zero_z(self):
        real = [99] + [0] * 12
        randomized = [[7] + [0] * 12 for _ in range(4)]
        z, means, deviations = z_scores(real, randomized)
        self.assertEqual(means[0], 7.0)
        self.assertEqual(deviations[0], 0.0)
        self.assertEqual(z[0], 0.0)

    def test_strict_classification_thresholds(self):
        self.assertEqual(classify_z_score(2.0001), "Motif")
        self.assertEqual(classify_z_score(2.0), "Neither")
        self.assertEqual(classify_z_score(-2.0), "Neither")
        self.assertEqual(classify_z_score(-2.0001), "Anti-motif")

    def test_invalid_census_shapes_are_rejected(self):
        with self.assertRaises(ValueError):
            z_scores([0] * 12, [[0] * 13])
        with self.assertRaises(ValueError):
            z_scores([0] * 13, [])


class DatasetAndSubgraphTests(unittest.TestCase):
    def test_loader_removes_loops_and_duplicate_edges_and_preserves_direction(self):
        with tempfile.TemporaryDirectory() as temporary_directory:
            root = Path(temporary_directory)
            edges_path = root / "edges.txt.gz"
            labels_path = root / "labels.txt.gz"
            with gzip.open(str(edges_path), "wt", encoding="utf-8") as file:
                file.write("0 1\n1 0\n0 0\n0 1\n1 2\n")
            with gzip.open(str(labels_path), "wt", encoding="utf-8") as file:
                file.write("0 4\n1 4\n2 7\n3 7\n")

            edges, labels, raw, loops, duplicates = load_graph(edges_path, labels_path)
            self.assertEqual(edges, {(0, 1), (1, 0), (1, 2)})
            self.assertEqual(raw, 5)
            self.assertEqual(loops, 1)
            self.assertEqual(duplicates, 1)
            self.assertIn((0, 1), edges)
            self.assertIn((1, 0), edges)

    def test_top_departments_sort_by_internal_edges_then_department_id(self):
        labels = {0: 3, 1: 3, 2: 2, 3: 2, 4: 1}
        edges = {(0, 1), (1, 0), (2, 3)}
        ranking, counts = top20_departments(edges, labels)
        self.assertEqual(ranking, [3, 2, 1])
        self.assertEqual(counts, {1: 0, 2: 1, 3: 2})

    def test_induced_subgraph_includes_isolates_and_excludes_external_edges(self):
        labels = {0: 1, 1: 1, 2: 1, 3: 2}
        edges = {(0, 1), (1, 0), (1, 3), (3, 2)}
        members, induced_edges = induced_subgraph(edges, labels, 1)
        self.assertEqual(members, {0, 1, 2})
        self.assertEqual(induced_edges, {(0, 1), (1, 0)})
        self.assertTrue(all(u in members and v in members for u, v in induced_edges))


class DepartmentRunTests(unittest.TestCase):
    def test_all_40_networks_restart_from_original_and_use_exact_attempt_count(self):
        import contextlib
        import io
        from unittest import mock
        import motifs

        labels = {0: 8, 1: 8, 2: 8, 3: 8}
        original_edges = {(0, 1), (1, 2), (2, 3), (3, 0)}
        seen_inputs = []
        seen_attempts = []

        def identity_randomizer(edges, attempts, seed, nodes=None):
            seen_inputs.append(frozenset(edges))
            seen_attempts.append(attempts)
            return sorted(edges)

        parameters = {"num_random_networks": 40, "swap_factor": 5, "seed": 888}
        with mock.patch.object(motifs, "randomize", side_effect=identity_randomizer):
            with contextlib.redirect_stdout(io.StringIO()):
                result = run_department(
                    original_edges, labels, 8, parameters, random.Random(888), "A"
                )

        self.assertEqual(len(seen_inputs), 40)
        self.assertEqual(set(seen_inputs), {frozenset(original_edges)})
        self.assertEqual(seen_attempts, [5 * len(original_edges)] * 40)
        self.assertEqual(result["num_random_networks"], 40)
        self.assertEqual(result["swap_attempts_per_network"], 20)
        self.assertEqual(len(result["randomized_counts"]), 40)


if __name__ == "__main__":
    unittest.main()
