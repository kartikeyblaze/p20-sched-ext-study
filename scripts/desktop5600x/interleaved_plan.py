#!/usr/bin/env python3
"""Print a randomized interleaved run order for repeated scheduler comparisons.

usage: interleaved_plan.py <reps> <config> [config ...]
Example: interleaved_plan.py 10 eevdf p2dq_default p2dq_deadline
The operator starts/stops each scheduler to match the config name before its
repeat block; load gate before every block.
"""
import random
import sys

reps = int(sys.argv[1])
configs = sys.argv[2:]
random.seed(20261225)
for rep in range(1, reps + 1):
    order = configs[:]
    random.shuffle(order)
    print(f"repeat {rep}: " + " -> ".join(order))
