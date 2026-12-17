"""Verifier deterministik untuk soal hitungan Sistem Operasi.

Contoh:
  python os_verifier.py paging --logical 13500 --page-size 4096 --frames 5,2,7,9,1
  python os_verifier.py srtf --procs "P1:0:8,P2:1:4,P3:2:2,P4:4:2"
  python os_verifier.py bankers --available 2,1 --alloc "P1:1,2;P2:2,0;P3:3,1;P4:1,1" --need "P1:4,2;P2:2,1;P3:6,0;P4:3,3"
  python os_verifier.py bankers-min-x --y 1 --x-min 0 --x-max 20 --alloc "P1:1,2;P2:2,0;P3:3,1;P4:1,1" --need "P1:4,2;P2:2,1;P3:6,0;P4:3,3"
"""
import argparse


def parse_procs(s):
    out = []
    for part in s.split(";"):
        part = part.strip()
        if not part:
            continue
        name, vals = part.split(":")
        out.append((name.strip(), tuple(int(x) for x in vals.split(","))))
    return out


def paging(logical, page_size, frames):
    page = logical // page_size
    offset = logical % page_size
    frame = frames[page]
    physical = frame * page_size + offset
    print(f"page = {logical} // {page_size} = {page}")
    print(f"offset = {logical} % {page_size} = {offset}")
    print(f"frame(page {page}) = {frame}")
    print(f"alamat fisik = {frame} * {page_size} + {offset} = {physical}")


def safe_sequence(available, alloc, need):
    amap, remaining = dict(alloc), dict(need)
    seq, work = [], list(available)
    while remaining:
        found = None
        for name, nd in remaining.items():
            if all(nd[j] <= work[j] for j in range(len(work))):
                found = name
                break
        if found is None:
            return None, work
        seq.append(found)
        work = [work[j] + amap[found][j] for j in range(len(work))]
        del remaining[found]
    return seq, work


def bankers(args):
    alloc, need = parse_procs(args.alloc), parse_procs(args.need)
    avail = tuple(int(x) for x in args.available.split(","))
    seq, work = safe_sequence(avail, alloc, need)
    if seq:
        print(f"SAFE — urutan: {' -> '.join(seq)}; Available akhir = {tuple(work)}")
    else:
        print(f"TIDAK SAFE — Available tersisa = {tuple(work)}")


def bankers_min_x(args):
    alloc, need = parse_procs(args.alloc), parse_procs(args.need)
    for x in range(args.x_min, args.x_max + 1):
        avail = (x, args.y)
        seq, work = safe_sequence(avail, alloc, need)
        print(f"x={x:2d} Available={avail}: " + (f"SAFE {' -> '.join(seq)}" if seq else "tidak safe"))
        if seq:
            print(f"Minimum x yang membuat safe = {x}")
            return
    print("Tidak ditemukan x yang safe dalam rentang.")


def srtf(args):
    procs = []
    for part in args.procs.split(","):
        name, arr, burst = part.strip().split(":")
        procs.append((name, int(arr), int(burst)))
    remaining = {name: burst for name, arr, burst in procs}
    arrival = {name: arr for name, arr, burst in procs}
    burst = {name: burst for name, arr, burst in procs}
    done, timeline, t = {}, [], 0
    while len(done) < len(procs):
        ready = [name for name, arr, _ in procs if arr <= t and name not in done]
        if not ready:
            t = min(arr for name, arr, _ in procs if name not in done)
            continue
        cur = min(ready, key=lambda n: (remaining[n], arrival[n]))
        start = t
        remaining[cur] -= 1
        t += 1
        if timeline and timeline[-1][0] == cur and timeline[-1][2] == start:
            timeline[-1] = (cur, timeline[-1][1], t)
        else:
            timeline.append((cur, start, t))
        if remaining[cur] == 0:
            done[cur] = t
    print("Gantt: " + " | ".join(f"{n}:{s}-{e}" for n, s, e in timeline))
    tw = 0
    for name, arr, b in procs:
        tat = done[name] - arr
        wt = tat - b
        tw += wt
        print(f"{name}: selesai={done[name]}, turnaround={tat}, waiting={wt}")
    print(f"Rata-rata waiting time = {tw}/{len(procs)} = {tw/len(procs):.2f} ms")


def main():
    ap = argparse.ArgumentParser()
    sub = ap.add_subparsers(dest="cmd", required=True)
    p = sub.add_parser("paging"); p.add_argument("--logical", type=int, required=True); p.add_argument("--page-size", type=int, default=4096); p.add_argument("--frames", required=True)
    s = sub.add_parser("srtf"); s.add_argument("--procs", required=True)
    b = sub.add_parser("bankers"); b.add_argument("--available", required=True); b.add_argument("--alloc", required=True); b.add_argument("--need", required=True)
    m = sub.add_parser("bankers-min-x"); m.add_argument("--y", type=int, required=True); m.add_argument("--x-min", type=int, default=0); m.add_argument("--x-max", type=int, default=20); m.add_argument("--alloc", required=True); m.add_argument("--need", required=True)
    a = ap.parse_args()
    if a.cmd == "paging":
        paging(a.logical, a.page_size, [int(x) for x in a.frames.split(",")])
    elif a.cmd == "srtf":
        srtf(a)
    elif a.cmd == "bankers":
        bankers(a)
    else:
        bankers_min_x(a)


if __name__ == "__main__":
    main()
