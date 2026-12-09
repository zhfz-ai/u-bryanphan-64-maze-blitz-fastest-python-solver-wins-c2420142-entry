from os import listdir

# Byte tables: open cells ('.', 'E', 'S') map to 1, walls/newlines to 0.
TAB_ASCII = b"0" * 46 + b"1" + b"0" * 22 + b"1" + b"0" * 13 + b"1" + b"0" * 172
TAB_BIN = b"\x00" * 46 + b"\x01" + b"\x00" * 22 + b"\x01" + b"\x00" * 13 + b"\x01" + b"\x00" * 172


def run_solve(blk, rows, cols, s_pos, e_pos):
    """Shortest path via Dijkstra over maximal horizontal open runs.

    A state is (distance, run, column): entering a run at a column, the
    cost of leaving it at another column grows with the column gap, so a
    run keeps every non-dominated entry point.  Adjacent runs overlap in
    a column interval; crossing to the run above/below costs 1 plus the
    horizontal walk to that interval.  This collapses long corridors
    (serpentine/spiral/open grids) to a handful of states.
    """
    width = cols + 1
    s_row, s_col = divmod(s_pos, width)
    e_row, e_col = divmod(e_pos, width)
    grid = blk.translate(TAB_BIN)
    find = grid.find
    run_l = []
    run_r = []
    row_start = [0] * (rows + 1)
    pos = 0
    cur_row = 0
    while True:
        start = find(1, pos)
        if start < 0:
            break
        end = find(0, start)
        if end < 0:
            end = len(grid)
        row, left = divmod(start, width)
        while cur_row < row:
            cur_row += 1
            row_start[cur_row] = len(run_l)
        run_l.append(left)
        run_r.append(left + end - start - 1)
        pos = end
    while cur_row < rows:
        cur_row += 1
        row_start[cur_row] = len(run_l)
    total = len(run_l)
    adj = [[] for _ in range(total)]
    for row in range(rows - 1):
        i = row_start[row]
        i_end = row_start[row + 1]
        j = i_end
        j_end = row_start[row + 2]
        while i < i_end and j < j_end:
            lo = run_l[i] if run_l[i] > run_l[j] else run_l[j]
            hi = run_r[i] if run_r[i] < run_r[j] else run_r[j]
            if lo <= hi:
                adj[i].append((j, lo, hi))
                adj[j].append((i, lo, hi))
            if run_r[i] < run_r[j]:
                i += 1
            elif run_r[j] < run_r[i]:
                j += 1
            else:
                i += 1
                j += 1
    s_run = e_run = -1
    for i in range(row_start[s_row], row_start[s_row + 1]):
        if run_l[i] <= s_col <= run_r[i]:
            s_run = i
            break
    for i in range(row_start[e_row], row_start[e_row + 1]):
        if run_l[i] <= e_col <= run_r[i]:
            e_run = i
            break
    if s_run == e_run:
        return abs(s_col - e_col)
    best = [[] for _ in range(total)]
    best[s_run].append((0, s_col))
    queue = [(0, s_run, s_col)]
    answer = -1
    while queue:
        queue.sort()
        dist, run, col = queue.pop(0)
        if 0 <= answer <= dist:
            break
        dominated = False
        for other_dist, other_col in best[run]:
            if (other_dist != dist or other_col != col) and other_dist + abs(col - other_col) <= dist:
                dominated = True
                break
        if dominated:
            continue
        if run == e_run:
            cand = dist + abs(col - e_col)
            if answer < 0 or cand < answer:
                answer = cand
            continue
        for nxt, lo, hi in adj[run]:
            if col < lo:
                n_col = lo
                n_dist = dist + lo - col + 1
            elif col > hi:
                n_col = hi
                n_dist = dist + col - hi + 1
            else:
                n_col = col
                n_dist = dist + 1
            entries = best[nxt]
            skip = False
            for other_dist, other_col in entries:
                if other_dist + abs(n_col - other_col) <= n_dist:
                    skip = True
                    break
            if skip:
                continue
            best[nxt] = [(d, x) for d, x in entries if n_dist + abs(x - n_col) > d]
            best[nxt].append((n_dist, n_col))
            queue.append((n_dist, nxt, n_col))
    return answer


def main():
    name = listdir("/input")[0]
    with open("/input/" + name, "rb") as handle:
        data = handle.read()
    pos = data.find(10) + 1
    count = int(data[:pos - 1])
    answers = []
    append = answers.append
    for _ in range(count):
        nl = data.find(10, pos)
        sp = data.find(32, pos, nl)
        rows = int(data[pos:sp])
        cols = int(data[sp + 1:nl])
        pos = nl + 1
        width = cols + 1
        size = rows * width
        end = pos + size
        blk = data[pos:end]
        pos = end
        s_pos = blk.find(83)
        e_pos = blk.find(69)
        # Packed bitmask of open cells: int(..., 2) puts the last byte in
        # bit 0, i.e. the grid rotated half a turn, which keeps adjacency.
        # The newline column stays a wall column, so left/right shifts
        # never wrap into the neighbouring row.
        open_mask = int(blk.translate(TAB_ASCII), 2)
        cells = rows * cols
        if cells >= 1000:
            open_cells = open_mask.bit_count()
            h_runs = open_cells - (open_mask & (open_mask >> 1)).bit_count()
            v_runs = open_cells - (open_mask & (open_mask >> width)).bit_count()
            if h_runs <= v_runs:
                runs, dim, transposed = h_runs, rows, False
            else:
                runs, dim, transposed = v_runs, cols, True
            s_row, s_col = divmod(s_pos, width)
            e_row, e_col = divmod(e_pos, width)
            manh = abs(s_row - e_row) + abs(s_col - e_col)
            wall_frac = 1.0 - open_cells / cells
            if runs <= 400 and runs <= 3 * dim and (
                wall_frac >= 0.35 or (runs * 2 <= 3 * dim and manh >= 60)
            ):
                if transposed:
                    blk_t = b"\n".join(blk[i::width][:rows] for i in range(cols)) + b"\n"
                    append(run_solve(blk_t, cols, rows, blk_t.find(83), blk_t.find(69)))
                else:
                    append(run_solve(blk, rows, cols, s_pos, e_pos))
                continue
        # Bidirectional bitset BFS: each frontier is one big int, a whole
        # layer expands with four shifts.  Alternating sides makes an
        # unreachable pocket exhaust in a few layers.
        start = 1 << (size - 1 - s_pos)
        goal = 1 << (size - 1 - e_pos)
        front_a = start
        front_b = goal
        free_a = open_mask ^ start
        free_b = open_mask ^ goal
        dist_a = 0
        dist_b = 0
        result = -1
        # Each side's seen set is open_mask ^ free_* and front_* is a
        # subset of open_mask, so a front bit missing from the other
        # side's free set is exactly a meeting bit; this avoids keeping
        # and OR-ing separate seen masks on every layer.
        while front_a and front_b:
            dist_a += 1
            front_a = ((front_a << 1) | (front_a >> 1) | (front_a << width) | (front_a >> width)) & free_a
            if (front_a & free_b) != front_a:
                result = dist_a + dist_b
                break
            free_a ^= front_a
            if not front_a:
                break
            dist_b += 1
            front_b = ((front_b << 1) | (front_b >> 1) | (front_b << width) | (front_b >> width)) & free_b
            if (front_b & free_a) != front_b:
                result = dist_a + dist_b
                break
            free_b ^= front_b
        append(result)
    out_name = name[:-3] + ".out" if name.endswith(".in") else name + ".out"
    with open("/output/" + out_name, "wb") as handle:
        handle.write(("\n".join(map(str, answers)) + "\n").encode())


main()
