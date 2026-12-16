"""Draw the cycle state machine from transitions actually taken in simulation.

Every edge is labelled with the event and how many times it fired across the
batch, so the diagram is evidence of which paths the tests and sim exercise.

    python tools/state_graph.py --runs 200 > ../diagrams/state_machine_observed.dot
"""
import argparse
import sys
from collections import Counter
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from toypick import sim  # noqa: E402

SAFETY = {"PAUSED", "ABORTED"}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--runs", type=int, default=200)
    ap.add_argument("--seed", type=int, default=1)
    a = ap.parse_args()
    edges = Counter()
    for i in range(a.runs):
        r = sim.run_once(a.seed + i)
        for _t, src, ev, dst in r.trace:
            edges[(src, ev, dst)] += 1
    # E-stop is not injected by the sim; it is covered by unit tests (test_cycle.py).
    edges[("ANY", "EStop", "ABORTED")] += 0
    print("digraph G {")
    print('  graph [rankdir=TB, fontname="Helvetica", fontsize=12, labelloc=t, nodesep=0.4, ranksep=0.45,')
    print(f'         label="Cycle state machine: transitions observed in {a.runs} simulated runs (edge = event × count)"];')
    print('  node [shape=box, style="rounded,filled", fillcolor="#f5f7fa", color="#7b8794", fontname="Helvetica", fontsize=10];')
    print('  edge [fontname="Helvetica", fontsize=8, color="#52606d"];')
    for s in SAFETY | {"ANY"}:
        print(f'  {s} [fillcolor="#fde8e1", color="#c2410c"];')
    print('  IDLE [fillcolor="#e3edf9", color="#2f6fbd"]; DONE [fillcolor="#e3edf9", color="#2f6fbd"];')
    for (src, ev, dst), n in sorted(edges.items()):
        style = ', style=dashed, color="#c2410c"' if n == 0 else ""
        label = f"{ev} ×{n}" if n else f"{ev} (unit tests)"
        print(f'  {src} -> {dst} [label="{label}"{style}];')
    print("}")


if __name__ == "__main__":
    main()
