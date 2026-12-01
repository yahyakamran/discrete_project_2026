"""Graph algorithms for the CS1005 email-network motif project.

The core implementations use only the Python standard library.  Matplotlib is
used by the reporting layer for the chart.  No NetworkX motif, census, or graph
randomization routine is used here.

Provenance: the uploaded starting archive explicitly labelled its original
implementation as a benchmark/reference implementation for instructor use.
This revision preserves and refactors valid algorithms from that archive.  See
PROVENANCE.md and README.md; do not misrepresent inherited code as independently
written or assume that its use is authorized by the course.
"""

import gzip
import itertools
import os
import random
import shutil
import ssl
import statistics
import tempfile
import urllib.error
import urllib.request
from collections import defaultdict
from pathlib import Path

EDGES_URL = "https://snap.stanford.edu/data/email-Eu-core.txt.gz"
DEPARTMENTS_URL = "https://snap.stanford.edu/data/email-Eu-core-department-labels.txt.gz"

# The six directed positions required by the assignment.
EDGE_BIT = {
    (0, 1): 0,
    (0, 2): 1,
    (1, 0): 2,
    (1, 2): 3,
    (2, 0): 4,
    (2, 1): 5,
}
CONNECTED_CANONICAL_CODES = (3, 6, 7, 10, 11, 15, 21, 23, 25, 27, 30, 31, 63)
CODE_TO_CLASS = {code: class_number for class_number, code in enumerate(CONNECTED_CANONICAL_CODES, 1)}
NODE_PERMUTATIONS = tuple(itertools.permutations(range(3)))


def _ssl_context():
    """Build a TLS context, using certifi when it happens to be installed."""
    try:
        import certifi  # optional dependency
    except ImportError:
        return ssl.create_default_context()
    return ssl.create_default_context(cafile=certifi.where())


def download_if_missing(url, destination):
    """Atomically download a compressed dataset file if it is absent."""
    destination = Path(destination)
    if destination.exists():
        return destination
    destination.parent.mkdir(parents=True, exist_ok=True)
    print("Downloading {} ...".format(url))
    file_descriptor, temporary_name = tempfile.mkstemp(
        prefix=destination.name + ".", suffix=".part", dir=str(destination.parent)
    )
    try:
        with os.fdopen(file_descriptor, "wb") as output_file:
            with urllib.request.urlopen(url, context=_ssl_context(), timeout=90) as response:
                shutil.copyfileobj(response, output_file)
        os.replace(temporary_name, str(destination))
    except (urllib.error.URLError, OSError, ssl.SSLError) as exc:
        try:
            os.remove(temporary_name)
        except FileNotFoundError:
            pass
        raise RuntimeError(
            "Could not download {} ({}). Download it manually from the SNAP "
            "email-Eu-core page and save it as {}.".format(url, exc, destination)
        ) from exc
    return destination


def ensure_dataset_files(data_dir, download=True):
    """Return paths to both SNAP files, downloading them when allowed."""
    data_dir = Path(data_dir)
    edges_path = data_dir / "email-Eu-core.txt.gz"
    departments_path = data_dir / "email-Eu-core-department-labels.txt.gz"
    missing = [path for path in (edges_path, departments_path) if not path.exists()]
    if missing and not download:
        names = ", ".join(path.name for path in missing)
        raise FileNotFoundError(
            "Missing dataset file(s): {}. Place the official SNAP files in {}.".format(
                names, data_dir
            )
        )
    if download:
        download_if_missing(EDGES_URL, edges_path)
        download_if_missing(DEPARTMENTS_URL, departments_path)
    return edges_path, departments_path


def load_graph(edges_path, departments_path):
    """Load directed SNAP edges and labels, dropping self-loops and duplicates.

    Returns (clean_edges, department_by_node, raw_edge_records, removed_loops,
    removed_duplicate_edges).
    """
    raw_records = 0
    self_loops = 0
    duplicate_edges = 0
    edge_set = set()

    with gzip.open(str(edges_path), "rt", encoding="utf-8") as input_file:
        for line_number, line in enumerate(input_file, 1):
            fields = line.split()
            if not fields:
                continue
            if len(fields) != 2:
                raise ValueError(
                    "Invalid edge record at {}:{}: {!r}".format(edges_path, line_number, line.rstrip())
                )
            source, target = map(int, fields)
            raw_records += 1
            if source == target:
                self_loops += 1
                continue
            edge = (source, target)
            if edge in edge_set:
                duplicate_edges += 1
                continue
            edge_set.add(edge)

    department_by_node = {}
    with gzip.open(str(departments_path), "rt", encoding="utf-8") as input_file:
        for line_number, line in enumerate(input_file, 1):
            fields = line.split()
            if not fields:
                continue
            if len(fields) != 2:
                raise ValueError(
                    "Invalid department record at {}:{}: {!r}".format(
                        departments_path, line_number, line.rstrip()
                    )
                )
            node, department = map(int, fields)
            if node in department_by_node and department_by_node[node] != department:
                raise ValueError("Node {} has more than one department label".format(node))
            department_by_node[node] = department

    if not edge_set or not department_by_node:
        raise ValueError("The supplied SNAP dataset files appear to be empty or invalid")

    return edge_set, department_by_node, raw_records, self_loops, duplicate_edges


def top20_departments(edge_set, department_by_node):
    """Rank departments by internal directed edges, descending, then ID ascending."""
    internal_counts = {department: 0 for department in set(department_by_node.values())}
    for source, target in edge_set:
        source_department = department_by_node.get(source)
        target_department = department_by_node.get(target)
        if source_department is not None and source_department == target_department:
            internal_counts[source_department] += 1
    ranked = sorted(internal_counts.items(), key=lambda item: (-item[1], item[0]))
    return [department for department, _ in ranked[:20]], internal_counts


def induced_subgraph(edge_set, department_by_node, department):
    """Return all labelled department members and their directed induced edges."""
    members = {
        node for node, node_department in department_by_node.items()
        if node_department == department
    }
    induced_edges = {
        (source, target) for source, target in edge_set
        if source in members and target in members
    }
    if any(source not in members or target not in members for source, target in induced_edges):
        raise AssertionError("Induced subgraph contains an external endpoint")
    return members, induced_edges


def code_of_ordering(present_edges, order):
    """Encode one node ordering as a 6-bit integer."""
    code = 0
    for directed_pair, bit in EDGE_BIT.items():
        if (order[directed_pair[0]], order[directed_pair[1]]) in present_edges:
            code |= 1 << bit
    return code


def canonical_code(present_edges):
    """Return the minimum 6-bit code over all six permutations of three nodes."""
    return min(code_of_ordering(present_edges, order) for order in NODE_PERMUTATIONS)


def triad_class(a, b, c, out_neighbours):
    """Return connected triad class 1..13, or None for a disconnected triad.

    ``out_neighbours`` maps each node to its directed out-neighbour set.  The
    function encodes all six possible arcs, canonicalizes over all permutations,
    then applies the exact assignment mapping.
    """
    nodes = (a, b, c)
    if len(set(nodes)) != 3:
        raise ValueError("triad_class requires three distinct nodes")
    present = set()
    for source_index, source in enumerate(nodes):
        targets = out_neighbours.get(source, ())
        for target_index, target in enumerate(nodes):
            if source_index != target_index and target in targets:
                present.add((source_index, target_index))
    return CODE_TO_CLASS.get(canonical_code(present))


def build_adjacency(edges):
    """Build directed out- and in-neighbour maps."""
    out_neighbours = defaultdict(set)
    in_neighbours = defaultdict(set)
    for source, target in edges:
        out_neighbours[source].add(target)
        in_neighbours[target].add(source)
    return out_neighbours, in_neighbours


def triad_census(edges):
    """Count the 13 connected triad classes using neighbour-pair enumeration.

    This is deliberately not an all-node-triples enumeration.  A connected
    undirected three-node set has at least one node adjacent to both others.
    Candidate sets are collected from pairs of in/out neighbours and deduplicated.
    """
    out_neighbours, in_neighbours = build_adjacency(edges)
    nodes = set(out_neighbours) | set(in_neighbours)
    connected_triples = set()

    for centre in nodes:
        neighbours = out_neighbours.get(centre, set()) | in_neighbours.get(centre, set())
        for first, second in itertools.combinations(sorted(neighbours), 2):
            connected_triples.add(tuple(sorted((centre, first, second))))

    counts = [0] * 13
    for first, second, third in connected_triples:
        class_number = triad_class(first, second, third, out_neighbours)
        if class_number is None:
            raise AssertionError("Neighbour-pair enumeration produced a disconnected triad")
        counts[class_number - 1] += 1
    return counts


def degree_sequences(edges, nodes=None):
    """Return (out_degree, in_degree) dictionaries, optionally including isolates."""
    all_nodes = set(nodes or ())
    for source, target in edges:
        all_nodes.add(source)
        all_nodes.add(target)
    out_degree = {node: 0 for node in all_nodes}
    in_degree = {node: 0 for node in all_nodes}
    for source, target in edges:
        out_degree[source] += 1
        in_degree[target] += 1
    return out_degree, in_degree


def randomize(edges, attempts, seed, nodes=None):
    """Return a randomized copy using the assignment's directed double-edge swap.

    Each attempt samples two distinct positions from the current edge list.  It
    proposes (a,d) and (c,b), rejecting self-loops or either proposed edge if it
    already exists in the current graph.  Rejected attempts consume an attempt.
    Sorting the initial edge list makes seeded output reproducible across Python
    processes (set iteration order is otherwise not stable across hash seeds).
    """
    if not isinstance(attempts, int) or attempts < 0:
        raise ValueError("attempts must be a non-negative integer")

    # Materialize once so callers may safely provide any iterable of edges.
    edge_list = sorted(list(edges))
    original_edge_count = len(edge_list)
    if len(edge_list) != len(set(edge_list)):
        raise ValueError("randomize expects a simple graph with no duplicate edges")
    if any(source == target for source, target in edge_list):
        raise ValueError("randomize expects a graph without self-loops")

    rng = seed if isinstance(seed, random.Random) else random.Random(seed)
    edge_set = set(edge_list)
    edge_count = len(edge_list)
    original_out, original_in = degree_sequences(edge_list, nodes)

    for _ in range(attempts):
        if edge_count < 2:
            continue
        first_index = rng.randrange(edge_count)
        second_index = rng.randrange(edge_count - 1)
        if second_index >= first_index:
            second_index += 1

        a, b = edge_list[first_index]
        c, d = edge_list[second_index]
        proposed_first = (a, d)
        proposed_second = (c, b)

        if a == d or c == b:
            continue
        if proposed_first in edge_set or proposed_second in edge_set:
            continue

        # The two selected edges are distinct and known to exist.
        edge_set.remove((a, b))
        edge_set.remove((c, d))
        edge_set.add(proposed_first)
        edge_set.add(proposed_second)
        edge_list[first_index] = proposed_first
        edge_list[second_index] = proposed_second

    randomized_edges = sorted(edge_list)
    randomized_out, randomized_in = degree_sequences(randomized_edges, nodes)

    assert len(edge_set) == len(randomized_edges) == original_edge_count
    assert len(set(randomized_edges)) == len(randomized_edges)
    assert all(source != target for source, target in randomized_edges)
    assert randomized_out == original_out, "Out-degree sequence changed during randomization"
    assert randomized_in == original_in, "In-degree sequence changed during randomization"
    return randomized_edges


def z_scores(real_counts, randomized_counts):
    """Return per-class (z, mean, population std) arrays for 13 triad classes."""
    if len(real_counts) != 13 or any(len(row) != 13 for row in randomized_counts):
        raise ValueError("real and randomized triad censuses must each contain 13 classes")
    if not randomized_counts:
        raise ValueError("at least one randomized census is required")

    z_values, means, population_stds = [], [], []
    for class_index in range(13):
        values = [row[class_index] for row in randomized_counts]
        mean_value = statistics.fmean(values)
        std_value = statistics.pstdev(values)
        means.append(mean_value)
        population_stds.append(std_value)
        z_values.append(0.0 if std_value == 0 else (real_counts[class_index] - mean_value) / std_value)
    return z_values, means, population_stds


def classify_z_score(z_value):
    """Apply the strict assignment thresholds to one Z-score."""
    if z_value > 2:
        return "Motif"
    if z_value < -2:
        return "Anti-motif"
    return "Neither"


def run_department(edge_set, department_by_node, department, parameters, rng, label):
    """Run real and randomized triad censuses for one selected department."""
    members, induced_edges = induced_subgraph(edge_set, department_by_node, department)
    expected_members = {node for node, value in department_by_node.items() if value == department}
    assert members == expected_members
    assert all(source in members and target in members for source, target in induced_edges)

    print("\n[{}] Department {}: {} nodes, {} internal directed edges".format(
        label, department, len(members), len(induced_edges)
    ))
    real_counts = triad_census(induced_edges)
    swap_attempts = parameters["swap_factor"] * len(induced_edges)
    randomized_counts = []

    # Every call receives the same immutable original induced-edge set.
    original_edges = frozenset(induced_edges)
    for run_number in range(parameters["num_random_networks"]):
        randomized_edges = randomize(
            original_edges, swap_attempts, rng, nodes=members
        )
        randomized_counts.append(triad_census(randomized_edges))
        if (run_number + 1) % 10 == 0 or run_number + 1 == parameters["num_random_networks"]:
            print("  Random networks: {}/{}".format(
                run_number + 1, parameters["num_random_networks"]
            ))

    z_values, means, standard_deviations = z_scores(real_counts, randomized_counts)
    if len(randomized_counts) != parameters["num_random_networks"]:
        raise AssertionError("The number of randomized networks does not match the assignment")

    return {
        "label": label,
        "department_id": department,
        "node_count": len(members),
        "edge_count": len(induced_edges),
        "num_random_networks": len(randomized_counts),
        "swap_attempts_per_network": swap_attempts,
        "real_counts": real_counts,
        "randomized_counts": randomized_counts,
        "random_means": means,
        "population_stds": standard_deviations,
        "z_scores": z_values,
        "classifications": [classify_z_score(value) for value in z_values],
    }
