"""Core algorithms: Banker's safety check, resource request, deadlock detection,
wait-for graph and cycle finding. No GUI code here, so it is easy to test."""


def compute_need(max_m, alloc):
    return [[m - a for m, a in zip(mr, ar)] for mr, ar in zip(max_m, alloc)]


def _le(a, b):
    """Vector a <= vector b."""
    return all(x <= y for x, y in zip(a, b))


def is_safe(available, allocation, need):
    """Banker's safety algorithm with priority selection.
    Among all runnable processes (Need <= Work) pick:
      1. the smallest total Need,
      2. if tied, the largest total Allocation,
      3. if still tied, the lowest index (the one that came first).
    Returns (safe: bool, sequence: list[int], steps: list[str])."""
    n = len(allocation)
    work = list(available)
    finish = [False] * n
    seq, steps = [], [f"Start: Work = {work}"]
    while len(seq) < n:
        runnable = [i for i in range(n) if not finish[i] and _le(need[i], work)]
        if not runnable:
            stuck = [f"P{i}" for i in range(n) if not finish[i]]
            steps.append(f"No remaining process can proceed with Work = {work}. "
                         f"Stuck: {', '.join(stuck)}")
            return False, seq, steps
        best = min(runnable, key=lambda i: (sum(need[i]), -sum(allocation[i]), i))
        if len(runnable) > 1:
            steps.append("Can run: " + ", ".join(f"P{i}" for i in runnable)
                         + f" -> choose P{best} (smallest Need, then largest Allocation)")
        old = list(work)
        work = [w + a for w, a in zip(work, allocation[best])]
        finish[best] = True
        seq.append(best)
        steps.append(f"P{best}: Need {need[best]} <= Work {old} -> runs to completion, "
                     f"releases {allocation[best]}, Work = {work}")
    return True, seq, steps


def request_resources(pid, request, available, allocation, max_m):
    """Resource-request algorithm. Returns (granted: bool, message: str, steps: list[str])."""
    need = compute_need(max_m, allocation)
    if not _le(request, need[pid]):
        return False, f"Denied: P{pid} requested more than its maximum claim.", []
    if not _le(request, available):
        return False, f"Denied: resources not available, P{pid} must wait.", []
    # Pretend to allocate
    new_avail = [a - r for a, r in zip(available, request)]
    new_alloc = [list(row) for row in allocation]
    new_alloc[pid] = [a + r for a, r in zip(new_alloc[pid], request)]
    new_need = compute_need(max_m, new_alloc)
    safe, seq, steps = is_safe(new_avail, new_alloc, new_need)
    if safe:
        order = " -> ".join(f"P{i}" for i in seq)
        return True, f"Granted: the state stays safe. Safe sequence: {order}", steps
    return False, "Denied: granting this request would leave the system in an UNSAFE state.", steps


def detect_deadlock(available, allocation, request):
    """Detection algorithm for multiple-instance resources.
    Returns (deadlocked: list[int], steps: list[str])."""
    n = len(allocation)
    work = list(available)
    # A process holding nothing cannot be part of a deadlock
    finish = [not any(row) for row in allocation]
    steps = [f"Start: Work = {work}"]
    progress = True
    while progress:
        progress = False
        for i in range(n):
            if not finish[i] and _le(request[i], work):
                old = list(work)
                work = [w + a for w, a in zip(work, allocation[i])]
                finish[i] = True
                progress = True
                steps.append(f"P{i}: Request {request[i]} <= Work {old} -> can finish, Work = {work}")
    dead = [i for i in range(n) if not finish[i]]
    steps.append("Deadlocked processes: " + (", ".join(f"P{i}" for i in dead) if dead else "none"))
    return dead, steps


def wait_for_graph(allocation, request):
    """Edge Pi -> Pj when Pi requests a resource type that Pj currently holds."""
    n, m = len(allocation), len(allocation[0])
    edges = set()
    for i in range(n):
        for r in range(m):
            if request[i][r] > 0:
                for j in range(n):
                    if j != i and allocation[j][r] > 0:
                        edges.add((i, j))
    return sorted(edges)


def find_cycle(n, edges):
    """Return a list of nodes forming a cycle (first node repeated at the end), or None."""
    adj = {i: [] for i in range(n)}
    for a, b in edges:
        adj[a].append(b)
    color = {i: 0 for i in range(n)}  # 0 = unvisited, 1 = in stack, 2 = done
    stack = []

    def dfs(u):
        color[u] = 1
        stack.append(u)
        for v in adj[u]:
            if color[v] == 1:
                return stack[stack.index(v):] + [v]
            if color[v] == 0:
                cyc = dfs(v)
                if cyc:
                    return cyc
        stack.pop()
        color[u] = 2
        return None

    for s in range(n):
        if color[s] == 0:
            cyc = dfs(s)
            if cyc:
                return cyc
    return None


def recovery_suggestion(available, allocation, request):
    """Greedy suggestion: terminate the deadlocked process holding the most resources,
    repeat until no deadlock remains. Returns list of process ids to terminate."""
    alloc = [list(r) for r in allocation]
    avail = list(available)
    victims = []
    while True:
        dead, _ = detect_deadlock(avail, alloc, request)
        if not dead:
            return victims
        v = max(dead, key=lambda i: sum(alloc[i]))
        victims.append(v)
        avail = [a + x for a, x in zip(avail, alloc[v])]
        alloc[v] = [0] * len(avail)


if __name__ == "__main__":
    # Quick self-test with the classic textbook example
    alloc = [[0, 1, 0], [2, 0, 0], [3, 0, 2], [2, 1, 1], [0, 0, 2]]
    mx = [[7, 5, 3], [3, 2, 2], [9, 0, 2], [2, 2, 2], [4, 3, 3]]
    avail = [3, 3, 2]
    safe, seq, _ = is_safe(avail, alloc, compute_need(mx, alloc))
    print("Safe:", safe, "Sequence:", ["P%d" % i for i in seq])
    print(request_resources(1, [1, 0, 2], avail, alloc, mx)[:2])
    print(request_resources(0, [0, 2, 0], avail, alloc, mx)[:2])
