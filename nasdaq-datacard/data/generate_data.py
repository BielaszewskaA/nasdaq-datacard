"""
Generate synthetic edge-list datasets for the assignment:
  - investor_edges.csv
  - influencer_edges.csv
  - survey_edges.csv
  - twitter_edges.csv

Each file has two columns: source,target  (undirected edges).
Networks are built with different structural properties so that the
descriptive / centrality comparison in the notebook is interesting.
"""

import random
import csv
import os
from pathlib import Path

random.seed(42)
OUT = Path(__file__).parent

# ---------- helpers -----------------------------------------------------------

def save_edges(name, edges):
    path = OUT / f"{name}_edges.csv"
    with open(path, "w", newline="") as f:
        w = csv.writer(f)
        w.writerow(["source", "target"])
        for u, v in sorted({tuple(sorted(e)) for e in edges if e[0] != e[1]}):
            w.writerow([u, v])
    print(f"{name:10s} -> {path.name}  |  edges: {len(edges)}")


def barabasi_albert(n, m):
    """Simple BA preferential attachment generator (undirected)."""
    edges = []
    targets = list(range(m))
    # seed fully-connected core
    for i in range(m):
        for j in range(i + 1, m):
            edges.append((i, j))
    repeated = list(targets)
    for new in range(m, n):
        chosen = set()
        while len(chosen) < m:
            chosen.add(random.choice(repeated))
        for t in chosen:
            edges.append((new, t))
        repeated.extend(chosen)
        repeated.extend([new] * m)
    return edges


def watts_strogatz(n, k, p):
    """Small-world ring rewiring generator."""
    edges = set()
    for i in range(n):
        for j in range(1, k // 2 + 1):
            edges.add(tuple(sorted((i, (i + j) % n))))
    edges = list(edges)
    rewired = []
    for u, v in edges:
        if random.random() < p:
            w = random.randrange(n)
            while w == u or tuple(sorted((u, w))) in set(rewired):
                w = random.randrange(n)
            rewired.append(tuple(sorted((u, w))))
        else:
            rewired.append((u, v))
    return rewired


def erdos_renyi(n, p):
    edges = []
    for i in range(n):
        for j in range(i + 1, n):
            if random.random() < p:
                edges.append((i, j))
    return edges


# ---------- datasets ----------------------------------------------------------

# 1. Investor network: scale-free, moderately sparse (few big hubs)
inv = barabasi_albert(n=60, m=2)
save_edges("investor", [(f"INV_{u}", f"INV_{v}") for u, v in inv])

# 2. Influencer network: scale-free + higher density (influencers connect more)
inf = barabasi_albert(n=70, m=4)
save_edges("influencer", [(f"IFL_{u}", f"IFL_{v}") for u, v in inf])

# 3. Survey network: small-world (respondents cluster locally)
sur = watts_strogatz(n=50, k=6, p=0.15)
save_edges("survey", [(f"SUR_{u}", f"SUR_{v}") for u, v in sur])

# 4. Twitter network: mixed — a dense core + sparse periphery
#    built so that *some* nodes end up with closeness >= 0.50 and some below,
#    which makes Task 2's filter meaningful.
core_n = 25
peri_n = 45
core_edges = erdos_renyi(core_n, 0.35)
peri_edges = []
# attach periphery nodes to a random core node (hub-and-spoke-ish)
for p in range(core_n, core_n + peri_n):
    # 1 link to core, plus a small chance of a peripheral triangle
    c = random.randrange(core_n)
    peri_edges.append((p, c))
    if random.random() < 0.30:
        c2 = random.randrange(core_n)
        peri_edges.append((p, c2))
    if random.random() < 0.15:
        p2 = random.randrange(core_n, core_n + peri_n)
        if p2 != p:
            peri_edges.append((p, p2))

twitter_edges = core_edges + peri_edges
save_edges("twitter", [(f"TW_{u}", f"TW_{v}") for u, v in twitter_edges])

print("\nAll edge lists written to:", OUT)
