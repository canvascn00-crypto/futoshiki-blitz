"""Futoshiki Blitz: fastest inequality-grid solver.

Reads a batch of Futoshiki puzzles from the single file in /input
(/input/<id>.in) and writes the solved grids to /output/<id>.out.
For local checks, `python3 main.py in.txt out.txt` uses those paths,
and with no /input directory it reads stdin and writes stdout.

Method: bitmask candidate sets with queue-driven propagation
(singletons leave their row/column; each inequality trims the other
cell's bound), hidden singles in rows/columns (only units dirtied by
a shrink are rescanned), and depth-first search branching on the
cell minimizing domain size over learned weighted degree (dom/wdeg:
cells involved in contradictions gain weight), with restarts at a
growing node budget so a bad early guess cannot dominate the run.
Value order follows the inequality direction of the branch cell.
Deterministic; Python standard library only.
"""

import os
import sys

# Tables over candidate masks (bit v set means value v is possible).
POP = [bin(i).count("1") for i in range(512)]
MINV = [0] * 512
MAXV = [0] * 512
for _i in range(1, 512):
    MINV[_i] = (_i & -_i).bit_length() - 1
    MAXV[_i] = _i.bit_length() - 1
GTMASK = [~((1 << (v + 1)) - 1) for v in range(10)]  # keep values > v
LTMASK = [(1 << v) - 1 for v in range(10)]           # keep values < v
DIGITS = "012345678"

_structures = {}


def structures(n):
    """Per-size shared structure: peers, units, dirty-unit masks."""
    got = _structures.get(n)
    if got is None:
        peers = []
        for r in range(n):
            for c in range(n):
                peers.append(tuple(
                    [r * n + cc for cc in range(n) if cc != c]
                    + [rr * n + c for rr in range(n) if rr != r]))
        units = ([tuple(r * n + c for c in range(n)) for r in range(n)]
                 + [tuple(r * n + c for r in range(n)) for c in range(n)])
        dmask = [(1 << (i // n)) | (1 << (n + i % n)) for i in range(n * n)]
        got = (peers, units, dmask)
        _structures[n] = got
    return got


class _Restart(Exception):
    pass


def solve(n, grid, ineq):
    """Return the solved grid as a list of values (row-major)."""
    nn = n * n
    full = (1 << (n + 1)) - 2
    peers, units, dmask = structures(n)
    gt = [[] for _ in range(nn)]   # gt[x]: cells that must exceed x
    lt = [[] for _ in range(nn)]   # lt[x]: cells that must be below x
    for a, b in ineq:
        gt[a].append(b)
        lt[b].append(a)
    init = [(1 << v) if v else full for v in grid]
    weight = [1.0 + len(gt[i]) + len(lt[i]) for i in range(nn)]
    invw = [1.0 / w for w in weight]
    rev = [len(lt[i]) > len(gt[i]) for i in range(nn)]
    nodes = [0]
    budget = [0]

    def bump(i, amount):
        w = weight[i] + amount
        weight[i] = w
        invw[i] = 1.0 / w

    def propagate(masks, stack, dirty):
        """Queue-driven propagation. Returns dirty-unit bitmask, -1 on
        contradiction. A shrunk cell is queued only if it became a
        singleton or its min/max changed (the only ways it can force
        anything else); every shrink dirties its row and column."""
        while stack:
            x = stack.pop()
            m = masks[x]
            if m & (m - 1) == 0:  # singleton leaves row and column
                for q in peers[x]:
                    qm = masks[q]
                    if qm & m:
                        nm = qm ^ m
                        if nm == 0:
                            bump(q, 1.0)
                            return -1
                        masks[q] = nm
                        dirty |= dmask[q]
                        if (nm & (nm - 1) == 0 or MINV[nm] != MINV[qm]
                                or MAXV[nm] != MAXV[qm]):
                            stack.append(q)
            gx = gt[x]
            if gx:  # cells above x must exceed x's smallest value
                keep = GTMASK[MINV[m]]
                for y in gx:
                    ym = masks[y]
                    nm = ym & keep
                    if nm != ym:
                        if nm == 0:
                            bump(y, 1.0)
                            return -1
                        masks[y] = nm
                        dirty |= dmask[y]
                        stack.append(y)
            lx = lt[x]
            if lx:  # cells below x must be under x's largest value
                keep = LTMASK[MAXV[m]]
                for z in lx:
                    zm = masks[z]
                    nm = zm & keep
                    if nm != zm:
                        if nm == 0:
                            bump(z, 1.0)
                            return -1
                        masks[z] = nm
                        dirty |= dmask[z]
                        stack.append(z)
        return dirty

    def scan(masks, dirty):
        """Hidden singles in dirtied units. Returns (changed, dirty)
        or None on contradiction."""
        changed = []
        new_dirty = 0
        while dirty:
            bit = dirty & -dirty
            dirty ^= bit
            unit = units[bit.bit_length() - 1]
            once = 0
            twice = 0
            for x in unit:
                m = masks[x]
                twice |= once & m
                once |= m
            if once != full:  # some value has nowhere to go
                for x in unit:
                    bump(x, 0.25)
                return None
            singles = once & ~twice
            while singles:
                b = singles & -singles
                singles ^= b
                for x in unit:
                    if masks[x] & b:
                        if masks[x] != b:
                            masks[x] = b
                            changed.append(x)
                            new_dirty |= dmask[x]
                        break
                else:
                    return None
        return changed, new_dirty

    def settle(masks, stack, dirty):
        while True:
            dirty = propagate(masks, stack, dirty)
            if dirty < 0:
                return False
            if not dirty:
                return True
            got = scan(masks, dirty)
            if got is None:
                return False
            changed, dirty = got
            if not changed:
                return True
            stack = changed

    def search(masks, stack, dirty):
        nodes[0] += 1
        if nodes[0] > budget[0]:
            raise _Restart
        if not settle(masks, stack, dirty):
            return None
        best = -1
        best_score = 0.0
        for i, m in enumerate(masks):
            c = POP[m]
            if c > 1:
                s = c * invw[i]  # dom/wdeg: smallest domain, heaviest cell
                if best < 0 or s < best_score:
                    best_score = s
                    best = i
        if best < 0:
            return masks
        m = masks[best]
        vals = []
        while m:
            b = m & -m
            m ^= b
            vals.append(b)
        if rev[best]:  # cell must exceed its neighbours: try large first
            vals.reverse()
        for b in vals:
            child = masks[:]
            child[best] = b
            got = search(child, [best], 0)
            if got is not None:
                return got
            bump(best, 0.5)
        return None

    init_stack = [i for i in range(nn) if init[i] != full or gt[i] or lt[i]]
    limit = 100
    while True:
        budget[0] = nodes[0] + limit
        try:
            masks = search(init[:], init_stack[:], (1 << (2 * n)) - 1)
            break
        except _Restart:
            limit *= 2  # weights persist; only the tree is abandoned
    return [MAXV[m] for m in masks]


def run(data):
    nums = list(map(int, data.split()))
    pos = 1
    out = []
    for _ in range(nums[0]):
        n = nums[pos]
        k = nums[pos + 1]
        pos += 2
        nn = n * n
        grid = nums[pos:pos + nn]
        pos += nn
        ineq = []
        for _ in range(k):
            ineq.append((nums[pos] * n + nums[pos + 1],
                         nums[pos + 2] * n + nums[pos + 3]))
            pos += 4
        sol = solve(n, grid, ineq)
        for r in range(n):
            out.append(" ".join(map(DIGITS.__getitem__, sol[r * n:(r + 1) * n])))
    return "\n".join(out) + "\n"


def main():
    argv = sys.argv
    if len(argv) > 2:
        with open(argv[1], "rb") as f:
            data = f.read()
        result = run(data)
        with open(argv[2], "w") as f:
            f.write(result)
        os.chmod(argv[2], 0o644)
    elif os.path.isdir("/input"):
        name = [f for f in os.listdir("/input") if f.endswith(".in")][0]
        with open("/input/" + name, "rb") as f:
            data = f.read()
        result = run(data)
        out_path = "/output/" + name[:-3] + ".out"
        with open(out_path, "w") as f:
            f.write(result)
        os.chmod(out_path, 0o644)
    else:
        sys.stdout.write(run(sys.stdin.buffer.read()))


if __name__ == "__main__":
    main()
