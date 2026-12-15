"""Alternative sample. Hold only each compared pair of rosters fixed."""

from collections import defaultdict
from itertools import pairwise

from history_source import H, check


def compare_pairs(out, V, N, read, metrics):
    sets = defaultdict(dict)
    for v, z, p in read(H / "roster.csv"):
        sets[v][z] = p
    runs = defaultdict(list)
    for p, a, b, w in read(out / "windows.csv"):
        runs[p].append((int(b), w))
    matched = set.intersection(*(set(s) for s in sets.values()))
    rows = []
    details = []
    for a, b in [*pairwise(V), (V[0], V[-1])]:
        common = sets[a].keys() & sets[b].keys()
        valid = changed = duration = outside = 0
        for z in sorted(common):
            before = (valid, changed, duration)
            left, right = runs[sets[a][z]], runs[sets[b][z]]
            i = j = start = 0
            while start < N:
                x, u = left[i]
                y, v = right[j]
                end = min(x, y)
                check(end > start, "pair overlap")
                k = end - start
                if u != "NA" and v != "NA":
                    valid += k
                    if u != v:
                        changed += k
                        duration += k * (metrics(u)[0] != metrics(v)[0])
                        outside += k * (z not in matched)
                i += x == end
                j += y == end
                start = end
            if changed > before[1]:
                details.append(
                    (
                        a,
                        b,
                        z,
                        int(z in matched),
                        valid - before[0],
                        changed - before[1],
                        duration - before[2],
                    )
                )
        rows.append((a, b, len(common), valid, changed, duration, outside))
    return rows, details
