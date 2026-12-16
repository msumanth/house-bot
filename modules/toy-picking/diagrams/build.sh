#!/usr/bin/env bash
# Renders every .dot here to SVG and PNG (needs Graphviz), and regenerates the
# observed state graph from a simulation batch (needs the software package).
cd "$(dirname "$0")"
python3 ../software/tools/state_graph.py --runs 200 > state_machine_observed.dot
for f in *.dot; do
  dot -Tsvg "$f" -o "${f%.dot}.svg"
  dot -Tpng -Gdpi=110 "$f" -o "${f%.dot}.png"
  echo "${f%.dot}"
done
