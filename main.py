"""Run the complete CS1005 Fall 2026 network-motif analysis.

GROUP PARAMETERS (CS1005, Section B)
  Members: Muhammad Yahya Kamran (25K-0874), Muhammad Abdullah (25I-0014)
  R = 874 + 14 = 888
  Pair index = R mod 190 = 128
  Selected top-20 positions = (8, 13) [zero-based positions, not department IDs]
  Randomized networks = 20 + (R mod 31) = 40 per department
  Swap attempts per randomized network = (5 + (R mod 6)) x original edge count
                                           = 5 x original edge count
  Random seed = R = 888

The authoritative calculations and assertions live in config.py. This
module-level summary is included to satisfy the requirement to state R and
its derived parameters at the top of the main code file.
"""

import argparse
import csv
import random
import sys
from pathlib import Path

import config
from motifs import (
    ensure_dataset_files,
    load_graph,
    run_department,
    top20_departments,
)


def _format_float(value):
    return "{:.6f}".format(value)


def _render_markdown_table(headers, rows):
    lines = ["| " + " | ".join(headers) + " |", "|" + "|".join(["---"] * len(headers)) + "|"]
    lines.extend("| " + " | ".join(str(cell) for cell in row) + " |" for row in rows)
    return "\n".join(lines)


def _analysis_text(result_a, result_b):
    """Create a cautious comparison grounded exclusively in the computed Z-scores."""
    results = (result_a, result_b)
    summaries = []
    for result in results:
        motif_classes = [i + 1 for i, value in enumerate(result["z_scores"]) if value > 2]
        anti_classes = [i + 1 for i, value in enumerate(result["z_scores"]) if value < -2]
        motif_excess = sum(value - 2 for value in result["z_scores"] if value > 2)
        highest_class = max(range(13), key=lambda index: result["z_scores"][index]) + 1
        summaries.append({
            "motifs": motif_classes,
            "anti": anti_classes,
            "excess": motif_excess,
            "highest_class": highest_class,
        })

    a_summary, b_summary = summaries
    a_count, b_count = len(a_summary["motifs"]), len(b_summary["motifs"])
    if a_count != b_count:
        leading = "Department {} (ID {}) has more motif classes ({} vs {}).".format(
            "A" if a_count > b_count else "B",
            result_a["department_id"] if a_count > b_count else result_b["department_id"],
            max(a_count, b_count), min(a_count, b_count),
        )
    elif a_summary["excess"] != b_summary["excess"]:
        leading = (
            "Both departments have {} motif classes; Department {} has the larger "
            "combined Z-score excess above the +2 threshold ({:.3f} vs {:.3f})."
        ).format(
            a_count,
            "A" if a_summary["excess"] > b_summary["excess"] else "B",
            max(a_summary["excess"], b_summary["excess"]),
            min(a_summary["excess"], b_summary["excess"]),
        )
    else:
        leading = "Both departments have {} motif classes and equal combined Z-score excess above +2.".format(a_count)

    def class_list(values):
        return ", ".join(str(value) for value in values) if values else "none"

    def z_for(result, class_number):
        return result["z_scores"][class_number - 1]

    def class_status(result, class_number):
        return "{} (Z={:.6f})".format(
            result["classifications"][class_number - 1], z_for(result, class_number)
        )

    lines = [
        leading,
        "",
        "- Department A (ID {}): motif classes {}; anti-motif classes {}; highest overall Z-score is class {} (Z={:.6f}).".format(
            result_a["department_id"], class_list(a_summary["motifs"]),
            class_list(a_summary["anti"]), a_summary["highest_class"],
            z_for(result_a, a_summary["highest_class"]),
        ),
        "- Department B (ID {}): motif classes {}; anti-motif classes {}; highest overall Z-score is class {} (Z={:.6f}).".format(
            result_b["department_id"], class_list(b_summary["motifs"]),
            class_list(b_summary["anti"]), b_summary["highest_class"],
            z_for(result_b, b_summary["highest_class"]),
        ),
        "",
        "Reciprocal communication patterns:",
        "- Class 8 (canonical code 23; a reciprocal centre connected mutually to two non-connected outer nodes): Department A is {}; Department B is {}.".format(
            class_status(result_a, 8), class_status(result_b, 8)
        ),
        "- Class 13 (canonical code 63; all three node pairs communicate in both directions): Department A is {}; Department B is {}.".format(
            class_status(result_a, 13), class_status(result_b, 13)
        ),
        "",
        "Interpretation: a positive Z-score above +2 means the directed triad appears more often than in the degree-preserving randomized baseline; a Z-score below -2 means it appears less often. Because each randomized network preserves every node's in-degree and out-degree, differences indicate a triad arrangement beyond what those degree totals alone explain. The directed classes also distinguish sender-to-receiver orientation. These are structural observations only: they do not reveal message content, intent, social roles, or causation.",
    ]
    return "\n".join(lines)


def _build_generated_readme_section(result_a, result_b, metadata):
    count_rows = []
    for class_number in range(1, 14):
        count_rows.append((
            class_number,
            result_a["real_counts"][class_number - 1],
            result_b["real_counts"][class_number - 1],
        ))
    counts_table = _render_markdown_table(
        ["Class", "Department A (ID {})".format(result_a["department_id"]),
         "Department B (ID {})".format(result_b["department_id"])], count_rows
    )

    z_rows = []
    for result in (result_a, result_b):
        for class_index in range(13):
            z_rows.append((
                "{} (ID {})".format(result["label"], result["department_id"]),
                class_index + 1,
                result["real_counts"][class_index],
                _format_float(result["random_means"][class_index]),
                _format_float(result["population_stds"][class_index]),
                _format_float(result["z_scores"][class_index]),
                result["classifications"][class_index],
            ))
    z_table = _render_markdown_table(
        ["Department", "Class", "Original", "Random mean", "Population SD", "Z-score", "Classification"],
        z_rows,
    )

    top20_text = ", ".join(
        "{}:{}".format(department, internal_count)
        for department, internal_count in metadata["top20_with_counts"]
    )
    section = [
        "## Computed results for this dataset run",
        "",
        "These values are populated by `python main.py` from the official SNAP files. Department labels in the source are numeric department IDs; the dataset does not provide human-readable department names.",
        "",
        "- Raw directed edge records: **{}**".format(metadata["raw_edge_records"]),
        "- Removed self-loops: **{}**".format(metadata["removed_self_loops"]),
        "- Removed duplicate directed edges: **{}**".format(metadata["removed_duplicate_edges"]),
        "- Clean directed edges: **{}**".format(metadata["clean_edge_count"]),
        "- Labelled nodes: **{}**".format(metadata["labelled_node_count"]),
        "- Top-20 department IDs and internal-edge counts: `{}`".format(top20_text),
        "- Department A: **{}** (top20[{}]), **{}** nodes, **{}** internal edges".format(
            result_a["department_id"], config.DEPARTMENT_INDICES[0], result_a["node_count"], result_a["edge_count"]
        ),
        "- Department B: **{}** (top20[{}]), **{}** nodes, **{}** internal edges".format(
            result_b["department_id"], config.DEPARTMENT_INDICES[1], result_b["node_count"], result_b["edge_count"]
        ),
        "",
        "### Real triad census",
        "",
        counts_table,
        "",
        "### Z-score tables",
        "",
        z_table,
        "",
        "### Communication-pattern comparison",
        "",
        _analysis_text(result_a, result_b),
        "",
        "### Chart",
        "",
        "![Computed department Z-scores](outputs/zscores.png)",
        "",
        "The chart and tables are reproducible outputs from the exact run recorded in `outputs/department_parameters.txt`.",
    ]
    return "\n".join(section)


def update_readme_results(readme_path, generated_section):
    """Replace only the delimited generated-results block in the project README."""
    readme_path = Path(readme_path)
    begin = "<!-- BEGIN GENERATED RESULTS -->"
    end = "<!-- END GENERATED RESULTS -->"
    contents = readme_path.read_text(encoding="utf-8")
    if begin not in contents or end not in contents:
        raise ValueError("README.md is missing generated-results marker comments")
    before, remainder = contents.split(begin, 1)
    _old_section, after = remainder.split(end, 1)
    updated = before + begin + "\n\n" + generated_section + "\n\n" + end + after
    readme_path.write_text(updated, encoding="utf-8")


def write_outputs(output_dir, result_a, result_b, metadata):
    """Write CSV result tables, the parameter log, and the grouped Z-score chart."""
    output_dir = Path(output_dir)
    output_dir.mkdir(parents=True, exist_ok=True)

    counts_path = output_dir / "triad_counts.csv"
    with counts_path.open("w", newline="", encoding="utf-8") as output_file:
        writer = csv.writer(output_file)
        writer.writerow(["department_label", "department_id", "class", "original_count"])
        for result in (result_a, result_b):
            for index, count in enumerate(result["real_counts"], 1):
                writer.writerow([result["label"], result["department_id"], index, count])

    zscores_path = output_dir / "zscores.csv"
    with zscores_path.open("w", newline="", encoding="utf-8") as output_file:
        writer = csv.writer(output_file)
        writer.writerow([
            "department_label", "department_id", "class", "original_count",
            "randomized_mean", "population_std", "z_score", "classification",
        ])
        for result in (result_a, result_b):
            for index in range(13):
                writer.writerow([
                    result["label"], result["department_id"], index + 1,
                    result["real_counts"][index], result["random_means"][index],
                    result["population_stds"][index], result["z_scores"][index],
                    result["classifications"][index],
                ])

    params_path = output_dir / "department_parameters.txt"
    with params_path.open("w", encoding="utf-8") as output_file:
        output_file.write("CS1005 Fall 2026 — computed project parameters\n")
        output_file.write("Group: {} / {} | Section {}\n".format(
            config.MEMBERS[0]["name"], config.MEMBERS[1]["name"], config.SECTION
        ))
        output_file.write("R={} | pair index={} | top20 indices={} | networks={} | swap factor={} | seed={}\n".format(
            config.R, config.PAIR_INDEX, config.DEPARTMENT_INDICES,
            config.NUM_RANDOM_NETWORKS, config.SWAP_FACTOR, config.RANDOM_SEED
        ))
        output_file.write("Raw edge records={} | removed self-loops={} | removed duplicates={} | clean edges={} | labelled nodes={}\n".format(
            metadata["raw_edge_records"], metadata["removed_self_loops"],
            metadata["removed_duplicate_edges"], metadata["clean_edge_count"],
            metadata["labelled_node_count"]
        ))
        output_file.write("Top-20 (department_id, internal_edges): {}\n".format(metadata["top20_with_counts"]))
        for result in (result_a, result_b):
            output_file.write("Department {}: ID={}, nodes={}, internal edges={}, swap attempts/network={}\n".format(
                result["label"], result["department_id"], result["node_count"],
                result["edge_count"], config.SWAP_FACTOR * result["edge_count"]
            ))

    chart_path = output_dir / "zscores.png"
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt

    classes = list(range(1, 14))
    bar_width = 0.38
    figure, axis = plt.subplots(figsize=(12, 6.5))
    axis.bar(
        [value - bar_width / 2 for value in classes], result_a["z_scores"],
        bar_width, label="Department A (ID {})".format(result_a["department_id"]),
    )
    axis.bar(
        [value + bar_width / 2 for value in classes], result_b["z_scores"],
        bar_width, label="Department B (ID {})".format(result_b["department_id"]),
    )
    axis.axhline(2, linestyle="--", linewidth=1.2, color="black", label="Motif threshold (+2)")
    axis.axhline(-2, linestyle="--", linewidth=1.2, color="dimgray", label="Anti-motif threshold (-2)")
    axis.axhline(0, linewidth=0.7, color="gray")
    axis.set_xticks(classes)
    axis.set_xlabel("Directed triad class")
    axis.set_ylabel("Z-score")
    axis.set_title("Network motif Z-scores (R=888; Department A={}, Department B={})".format(
        result_a["department_id"], result_b["department_id"]
    ))
    axis.grid(axis="y", alpha=0.2)
    axis.legend(ncol=2, fontsize=9)
    figure.tight_layout()
    figure.savefig(str(chart_path), dpi=180)
    plt.close(figure)

    return {
        "triad_counts": counts_path,
        "zscores": zscores_path,
        "parameters": params_path,
        "chart": chart_path,
    }


def run_pipeline(data_dir=None, output_dir=None, download=True):
    """Execute T1–T8, write outputs, and update the README generated-results block."""
    data_dir = Path(data_dir or config.DATA_DIR)
    output_dir = Path(output_dir or config.OUTPUT_DIR)

    print("=== FIXED GROUP PARAMETERS ===")
    print("Members: {} ({}), {} ({})".format(
        config.MEMBERS[0]["name"], config.MEMBERS[0]["roll_number"],
        config.MEMBERS[1]["name"], config.MEMBERS[1]["roll_number"],
    ))
    print("Section: {} | R = {}".format(config.SECTION, config.R))
    print("Department-pair index: {} -> top20 indices {}".format(
        config.PAIR_INDEX, config.DEPARTMENT_INDICES
    ))
    print("Random networks/department: {} | Swap attempts: {} x edges | Seed: {}".format(
        config.NUM_RANDOM_NETWORKS, config.SWAP_FACTOR, config.RANDOM_SEED
    ))

    edges_path, departments_path = ensure_dataset_files(data_dir, download=download)
    edge_set, department_by_node, raw_count, self_loops, duplicates = load_graph(
        edges_path, departments_path
    )
    all_nodes = set(department_by_node)
    all_nodes.update(node for edge in edge_set for node in edge)
    top20, internal_counts = top20_departments(edge_set, department_by_node)
    if len(top20) < 20:
        raise ValueError("The dataset must contain at least 20 labelled departments")

    department_a = top20[config.DEPARTMENT_INDICES[0]]
    department_b = top20[config.DEPARTMENT_INDICES[1]]
    print("\n=== T1: DATASET ===")
    print("Raw edge records: {} | removed self-loops: {} | removed duplicate edges: {}".format(
        raw_count, self_loops, duplicates
    ))
    print("Clean directed edges: {} | labelled nodes: {} | all represented nodes: {}".format(
        len(edge_set), len(department_by_node), len(all_nodes)
    ))
    print("Top-20 (rank: department ID / internal edges):")
    for rank, department in enumerate(top20):
        print("  {:>2}: {} / {}".format(rank, department, internal_counts[department]))
    print("Selected Department A = top20[{}] = {}".format(
        config.DEPARTMENT_INDICES[0], department_a
    ))
    print("Selected Department B = top20[{}] = {}".format(
        config.DEPARTMENT_INDICES[1], department_b
    ))

    parameters = {
        "num_random_networks": config.NUM_RANDOM_NETWORKS,
        "swap_factor": config.SWAP_FACTOR,
        "seed": config.RANDOM_SEED,
    }
    # A single seeded generator is advanced across A then B; this defines the
    # reproducible random stream for the complete two-department experiment.
    rng = random.Random(config.RANDOM_SEED)
    result_a = run_department(
        edge_set, department_by_node, department_a, parameters, rng, "A"
    )
    result_b = run_department(
        edge_set, department_by_node, department_b, parameters, rng, "B"
    )

    metadata = {
        "raw_edge_records": raw_count,
        "removed_self_loops": self_loops,
        "removed_duplicate_edges": duplicates,
        "clean_edge_count": len(edge_set),
        "labelled_node_count": len(department_by_node),
        "top20_with_counts": [(department, internal_counts[department]) for department in top20],
    }
    output_paths = write_outputs(output_dir, result_a, result_b, metadata)
    readme_path = Path(__file__).resolve().parent / "README.md"
    generated_section = _build_generated_readme_section(result_a, result_b, metadata)
    update_readme_results(readme_path, generated_section)

    print("\n=== T4–T8 RESULTS ===")
    print("Class | A original | B original | A Z | B Z | A flag | B flag")
    for index in range(13):
        print("{:>5} | {:>10} | {:>10} | {:>8.3f} | {:>8.3f} | {:<10} | {}".format(
            index + 1,
            result_a["real_counts"][index], result_b["real_counts"][index],
            result_a["z_scores"][index], result_b["z_scores"][index],
            result_a["classifications"][index], result_b["classifications"][index],
        ))
    print("\nGenerated files:")
    for name, path in output_paths.items():
        print("  {}: {}".format(name, path))
    print("README.md generated-results section updated.")
    return {"department_a": result_a, "department_b": result_b, "outputs": output_paths}


def main():
    parser = argparse.ArgumentParser(description="Run the CS1005 email-network motif project")
    parser.add_argument(
        "--data-dir", default=str(config.DATA_DIR),
        help="directory containing the two official SNAP .txt.gz dataset files",
    )
    parser.add_argument(
        "--output-dir", default=str(config.OUTPUT_DIR),
        help="directory for CSV, text, and chart outputs",
    )
    parser.add_argument(
        "--no-download", action="store_true",
        help="fail when dataset files are missing instead of downloading them",
    )
    arguments = parser.parse_args()
    try:
        run_pipeline(arguments.data_dir, arguments.output_dir, download=not arguments.no_download)
    except (FileNotFoundError, RuntimeError, ValueError) as exc:
        print("ERROR: {}".format(exc), file=sys.stderr)
        raise SystemExit(1) from exc


if __name__ == "__main__":
    main()
