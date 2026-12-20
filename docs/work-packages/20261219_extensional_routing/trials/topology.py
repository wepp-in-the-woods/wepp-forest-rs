"""Audit the channel-only tree in a Forest watershed deck and optionally its task trace."""
import argparse
from collections import Counter, defaultdict
import csv
import json
from pathlib import Path
import tomllib


def reconstruct(deck):
    inputs = tomllib.loads(deck.read_text())["inputs"]
    hills = len(inputs["hillslopes_block"])
    structure = deck.parent / inputs["structure"]
    lines = [line.split() for line in structure.read_text().splitlines()
             if line.strip() and not line.lstrip().startswith("#")]
    if lines[0] != ["99.1"]:
        raise ValueError("This diagnostic expects the 99.1 structure format")
    nodes = {}
    receiver = {}
    assigned = Counter()
    for i, fields in enumerate(lines[1:], hills + 1):
        kind, *links = map(int, fields)
        if len(links) != 9 or kind != 2 or any(links[6:]):
            raise ValueError(f"Expected a channel-only structure at element {i}")
        local = [x for x in links[:3] if x]
        assigned.update(local)
        parents = [x for x in links[3:6] if x]
        for parent in parents:
            if parent not in nodes or parent in receiver:
                raise ValueError(f"Invalid tree edge {parent} -> {i}")
            receiver[parent] = i
        orders = [nodes[p]["order"] for p in parents]
        largest = max(orders, default=1)
        nodes[i] = {
            "parents": parents,
            "slots": links[:6],
            "order": largest + int(orders.count(largest) > 1),
            "depth": 1 + max((nodes[p]["depth"] for p in parents), default=0),
            "hills": len(local) + sum(nodes[p]["hills"] for p in parents),
            "reaches": 1 + sum(nodes[p]["reaches"] for p in parents),
        }
    if assigned != Counter(range(1, hills + 1)):
        raise ValueError("Expected each hillslope once")
    if len(nodes) - len(receiver) != 1:
        raise ValueError("Expected one outlet")
    for i in reversed(nodes):
        nodes[i]["downstream"] = receiver.get(i)
        nodes[i]["distance"] = 1 + nodes[receiver[i]]["distance"] if i in receiver else 0
    return hills, nodes


def check_trace(trace, hills, nodes, blocks):
    tasks = {}
    starts = []
    for line in trace.read_text().splitlines():
        if line.startswith("HEADS "):
            starts = json.loads(line[6:])
        if line.startswith("TASK "):
            _, task, index, name, block, count, successors = line.split(" ", 6)
            key = (hills + 1 + int(index), name, int(block))
            tasks[int(task)] = (key, int(count), json.loads(successors))
    stages = [("water", 0), ("hydraulics", 0)] + [("sediment", b) for b in range(1, blocks + 1)]
    expected = {(i, *stage) for i in nodes for stage in stages}
    if len(tasks) != len(expected) or {value[0] for value in tasks.values()} != expected:
        raise ValueError("Scheduler task set differs from the structure")
    heads = sorted((i for i in nodes if not nodes[i]["parents"]),
                   key=lambda i: -nodes[i]["distance"])
    if [tasks[t][0] for t in starts] != [(i, "water", 0) for i in heads]:
        raise ValueError("Unexpected headwater dispatch order")
    incoming = defaultdict(list)
    for source, _, successors in tasks.values():
        for target in successors:
            incoming[tasks[target][0]].append(source)
    for key, count, _ in tasks.values():
        i, name, block = key
        step = stages.index((name, block))
        deps = [(i, *stages[step - 1])] if step else []
        if name != "hydraulics":
            deps.extend((p, name, block) for p in nodes[i]["parents"])
        if count != len(deps) or sorted(incoming[key]) != sorted(deps):
            raise ValueError(f"{key} expected {deps}, got {incoming[key]} with count {count}")
    print(f"Verified {len(tasks)} tasks and {sum(map(len, incoming.values()))} dependencies")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("deck", type=Path)
    parser.add_argument("output", type=Path, help="New CSV file")
    parser.add_argument("--trace", type=Path, help="stderr from the task trace patch")
    parser.add_argument("--blocks", type=int, choices=(4, 8), default=4,
                        help="Expected sediment blocks per reach in the trace (default 4)")
    args = parser.parse_args()
    hills, nodes = reconstruct(args.deck)
    if args.trace:
        check_trace(args.trace, hills, nodes, args.blocks)
    longest = max(n["depth"] for n in nodes.values())
    with args.output.open("x", newline="") as stream:
        writer = csv.writer(stream)
        writer.writerow(["wepp_id", "strahler", "downstream", "channel_left", "channel_right",
                         "channel_top", "hill_left", "hill_right", "hill_top",
                         "upstream_depth_incl_self", "remaining_links", "contributing_hills",
                         "contributing_reaches_incl_self", "on_a_longest_path"])
        for i, node in nodes.items():
            slots = node["slots"]
            writer.writerow([i, node["order"], node["downstream"], *slots[3:], *slots[:3],
                             node["depth"], node["distance"], node["hills"], node["reaches"],
                             node["depth"] + node["distance"] == longest])
    print(f"{len(nodes)} reaches, {hills} hillslopes, longest path {longest} reaches")


if __name__ == "__main__":
    main()
