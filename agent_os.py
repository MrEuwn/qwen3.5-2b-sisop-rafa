"""Sisop-Rafa Agent: router deterministik + verifier Python + eksekusi Bash + fallback LLM lokal.

Pemakaian:
  python agent_os.py tanya "soal..."
  python agent_os.py bench data/benchmark3_soal.txt --model qwen3.5-2b-sisop-rafa
"""
import argparse, os, re, subprocess, sys, tempfile, time
from pathlib import Path

ROOT = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT))
import rag_os

BASH = r"C:\Program Files\Git\bin\bash.exe"
OLLAMA = os.path.join(os.environ.get("LOCALAPPDATA", ""), "Programs", "Ollama", "ollama.exe")


def parse_options(text):
    opts = {}
    for m in re.finditer(r"(?m)^([A-E])\.\s+(.+?)\s*$", text):
        opts[m.group(1)] = m.group(2).replace("`", "").strip()
    return opts


def norm(s):
    return re.sub(r"\s+", " ", s.replace("`", "").replace("\r", "")).strip().lower()


def match_value(value, opts):
    """Pilih opsi yang teksnya cocok dengan value (angka/teks)."""
    try:
        v = float(str(value).replace(",", ".").strip())
        best = None
        for k, o in opts.items():
            m = re.search(r"-?\d+(?:[.,]\d+)?", o)
            if m:
                try:
                    if abs(float(m.group(0).replace(",", ".")) - v) < 1e-6:
                        return k
                except Exception:
                    pass
        return None
    except Exception:
        pass
    nv = norm(str(value)).replace(", ", ",")
    norm_opts = {k: norm(o).replace(", ", ",") for k, o in opts.items()}
    for k, no in norm_opts.items():
        if nv == no:
            return k
    for k, no in norm_opts.items():
        if nv and (nv in no or no in nv):
            return k
    return None


def run_bash(script, files=None):
    with tempfile.TemporaryDirectory() as td:
        if files:
            for name, content in files.items():
                p = Path(td) / name
                p.parent.mkdir(parents=True, exist_ok=True)
                p.write_text(content, encoding="utf-8", newline="\n")
        p = subprocess.run([BASH, "-c", script], cwd=td, text=True, encoding="utf-8", errors="replace", capture_output=True, timeout=30)
        return (p.stdout or "").replace("\r\n", "\n").rstrip("\n"), (p.stderr or "")


# ---------------- Paging ----------------
def route_paging(q, opts):
    if not re.search(r"paging|page\s*size|ukuran\s+page|alamat\s+fisik", q, re.I):
        return None
    frames = {int(a): int(b) for a, b in re.findall(r"Page\s+(\d+)\s*->\s*Frame\s+(\d+)", q, re.I)}
    m = re.search(r"alamat\s+logis(?:\s*\(?desimal\)?)?\s+(\d+)", q, re.I)
    ms = re.search(r"ukuran\s+page(?:\s+(?:adalah|=|:))?\s*(\d+)\s*(KB|byte|bytes)?|page\s+size(?:\s+(?:is|=|:))?\s*(\d+)\s*(KB|byte|bytes)?", q, re.I)
    if not (frames and m and ms):
        return None
    ps = int(ms.group(1) or ms.group(3))
    unit = (ms.group(2) or ms.group(4) or "").lower()
    if unit == "kb":
        ps *= 1024
    logical = int(m.group(1))
    page, offset = divmod(logical, ps)
    if page not in frames:
        return None
    frame = frames[page]
    phys = frame * ps + offset
    letter = match_value(phys, opts)
    if not letter:
        return None
    return letter, f"paging: page={logical}//{ps}={page}, offset={logical}%{ps}={offset}, frame(page {page})={frame}, fisik={frame}*{ps}+{offset}={phys}"


# ---------------- Scheduling ----------------
def srtf_calc(procs):
    rem = {n: b for n, a, b in procs}; arr = {n: a for n, a, b in procs}
    t = 0; done = {}; tl = []
    while len(done) < len(procs):
        ready = [n for n, a, b in procs if a <= t and n not in done]
        if not ready:
            t = min(a for n, a, b in procs if n not in done); continue
        cur = min(ready, key=lambda n: (rem[n], arr[n]))
        start = t; rem[cur] -= 1; t += 1
        if tl and tl[-1][0] == cur and tl[-1][2] == start:
            tl[-1] = (cur, tl[-1][1], t)
        else:
            tl.append((cur, start, t))
        if rem[cur] == 0:
            done[cur] = t
    return tl, done


def sjf_calc(procs):
    t = 0; done = {}; tl = []; rem = list(procs)
    while rem:
        ready = [p for p in rem if p[1] <= t]
        if not ready:
            t = min(p[1] for p in rem); continue
        cur = min(ready, key=lambda p: (p[2], p[1], p[0]))
        n, a, b = cur; tl.append((n, t, t + b)); t += b; done[n] = t; rem.remove(cur)
    return tl, done


def route_scheduling(q, opts):
    ql = q.lower()
    if not re.search(r"srtf|shortest remaining|sjf|shortest job|fcfs|first.come|round robin", ql):
        return None
    procs = [(f"P{a}", int(b), int(c)) for a, b, c in re.findall(r"(P\d+)\s*:\s*arrival\s*(\d+)\s*ms\s*,\s*burst\s*(\d+)\s*ms", q, re.I)]
    if len(procs) < 2:
        # variasi format "P1: 0, 6" / tabel Markdown
        rows = re.findall(r"(?m)^\s*\|?\s*(P\d+)\s*\|\s*(\d+)\s*\|\s*(\d+)\s*\|?", q)
        procs = [(a, int(b), int(c)) for a, b, c in rows]
    if len(procs) < 2:
        return None
    if "srtf" in ql or "shortest remaining" in ql:
        tl, done = srtf_calc(procs); alg = "SRTF"
    elif "sjf" in ql or "shortest job" in ql:
        tl, done = sjf_calc(procs); alg = "SJF"
    else:
        return None
    wts = []
    for n, a, b in procs:
        wts.append((done[n] - a) - b)
    avg = sum(wts) / len(wts)
    letter = match_value(avg, opts)
    if not letter:
        return None
    return letter, f"{alg}: Gantt " + " | ".join(f"{n}:{s}-{e}" for n, s, e in tl) + f"; WT={wts}; rata-rata={avg:.2f} ms"


# ---------------- Banker ----------------
def banker_safe(avail, alloc, need):
    work = list(avail); rem = dict(need); seq = []
    while rem:
        found = None
        for n, nd in rem.items():
            if all(nd[i] <= work[i] for i in range(len(work))):
                found = n; break
        if not found:
            return None
        seq.append(found)
        work = [work[i] + alloc[found][i] for i in range(len(work))]
        del rem[found]
    return seq, work


def route_banker(q, opts):
    if "banker" not in q.lower() and "safe state" not in q.lower():
        return None
    rows = re.findall(r"(?m)^\s*\|?\s*(P\d+)\s*\|\s*\((\d+)\s*,\s*(\d+)\)\s*\|\s*\((\d+)\s*,\s*(\d+)\)", q)
    alloc = {r[0]: (int(r[1]), int(r[2])) for r in rows}
    need = {r[0]: (int(r[3]), int(r[4])) for r in rows}
    if len(alloc) < 2:
        return None
    mav = re.search(r"Available(?:\s+awal)?\s*=\s*\(\s*([^,]+),\s*([^)]+)\)", q, re.I)
    if not mav:
        return None
    a0, a1 = mav.group(1).strip(), mav.group(2).strip()
    if "x" in (a0 + a1).lower():
        if "x" in a1.lower():
            # x pada resource kedua: tukar sementara tidak didukung; cukup kasus benchmark
            return None
        for x in range(0, 21):
            seq = banker_safe((x, int(a1)), alloc, need)
            if seq:
                letter = match_value(x, opts)
                if letter:
                    return letter, f"Banker: x minimum={x}, safe sequence {' -> '.join(seq[0])}, Available akhir {seq[1]}"
        return None
    avail = (int(a0), int(a1))
    seq = banker_safe(avail, alloc, need)
    letter = match_value("AMAN" if seq else "TIDAK AMAN", opts)
    if letter:
        return letter, f"Banker: {'SAFE ' + ' -> '.join(seq[0]) if seq else 'TIDAK SAFE'}"
    return None


# ---------------- Shell execution ----------------
def extract_code_lines(q):
    # blok skrip ber-shebang
    m = re.search(r"(?ms)^#!/bin/bash\s*\n(.*?)(?=\n(?:Apa|$))", q)
    if m:
        return "#!/bin/bash\n" + m.group(1).strip()
    return None


def route_shell(q, opts):
    ql = q.lower()
    # 1) skrip ber-shebang: eksekusi atau test stdin/args
    script = extract_code_lines(q)
    if script:
        margs = re.search(r"bash\s+\S+\s+([0-9 \-]+)", q)
        with tempfile.TemporaryDirectory() as td:
            Path(td, "script.sh").write_text(script, encoding="utf-8", newline="\n")
            cmd = [BASH, "script.sh"] + (margs.group(1).split() if margs else [])
            p = subprocess.run(cmd, cwd=td, text=True, encoding="utf-8", errors="replace", capture_output=True, timeout=30)
            out = (p.stdout or "").replace("\r\n", "\n").rstrip("\n")
        # output multi-baris/angka: coba cocokkan dengan opsi
        for cand in (out, out.replace("\n", ", "), out.replace(" ", "")):
            letter = match_value(cand, opts)
            if letter:
                return letter, f"Bash eksekusi skrip -> output: {out!r}"
        # fallback khusus output "0" vs opsi berisi 0
        return None

    # 2) deretan perintah redirection/echo/printf/cat
    if ("echo" in ql or "printf" in ql) and ("a.txt" in ql or "data.txt" in ql or ">" in q) and "cat " in q:
        lines = [l.strip() for l in q.splitlines() if re.match(r"^(printf|echo|cat)\b", l.strip())]
        if lines:
            script = "\n".join(lines)
            out, err = run_bash(script)
            cand = out.replace("\n", ", ")
            letter = match_value(cand, opts)
            if letter:
                return letter, f"Bash redirection -> output: {out.splitlines()}"

    # 3) awk + data file
    if "awk " in q and "berisi" in ql:
        mf = re.search(r"File\s+`?([\w.\-]+)`?\s+berisi", q)
        if mf:
            fname = mf.group(1)
            # data dimulai setelah baris yang diakhiri ':' dan berhenti sebelum 'Perintah berikut'
            pre = q.split("Perintah berikut", 1)[0]
            data_lines = []
            started = False
            for ln in pre.splitlines():
                s = ln.strip()
                if not started:
                    if s.startswith("File ") or s.endswith(":"):
                        started = True
                    continue
                if s.startswith("`") or not s:
                    continue
                if re.match(r"^[A-Za-z0-9_]+[:;,|\-][^ ]+$", s) or s.count(":") >= 2:
                    data_lines.append(s)
            if data_lines:
                cmdpart = q.split("Perintah berikut", 1)[1].split("Apa outputnya", 1)[0]
                cmd_lines = []
                for ln in cmdpart.splitlines():
                    s = ln.strip()
                    if not s or s.startswith("dijalankan") or s.startswith("Perintah"):
                        continue
                    cmd_lines.append(s)
                cmd = "\n".join(cmd_lines)
                script = f"cat > {fname} <<'EOF'\n" + "\n".join(data_lines) + f"\nEOF\n{cmd}"
                out, err = run_bash(script)
                letter = match_value(out, opts)
                if letter:
                    return letter, f"Bash awk -> output: {out!r}"

    # 4) find newline: uji kandidat perintah pada direktori uji
    if "find" in ql and "newline" in ql and ".log" in ql:
        cmd_opts = {k: v for k, v in opts.items() if "find" in v.lower()}
        with tempfile.TemporaryDirectory() as td:
            d = Path(td) / "root"; d.mkdir()
            setup = "mkdir -p sub dir.log && touch a.log 'b c.log' $'d\\ne.log' sub/in.log catatan.txt"
            subprocess.run([BASH, "-c", setup], cwd=str(d), text=True, encoding="utf-8", errors="replace", capture_output=True, timeout=15)
            expected = 4
            hits = []
            for k, cmd in cmd_opts.items():
                wrapped = 'set -- "$0"\n' + cmd
                p = subprocess.run([BASH, "-c", wrapped, str(d)], text=True, encoding="utf-8", errors="replace", capture_output=True, timeout=15)
                out = (p.stdout or "").strip()
                if out == str(expected):
                    hits.append(k)
            if len(hits) == 1:
                return hits[0], f"Bash uji find newline: hanya opsi {hits[0]} menghasilkan {expected}"
    return None


def route(q, opts):
    for fn in (route_paging, route_scheduling, route_banker, route_shell):
        try:
            r = fn(q, opts)
            if r:
                return r[0], r[1], fn.__name__
        except Exception as e:
            print(f"[warn {fn.__name__}: {e}]", file=sys.stderr)
    return None


def llm_answer(q, opts, model):
    hits = rag_os.search(rag_os.load_index(), q, 3) if os.path.exists(ROOT / "rag" / "index.pkl") else []
    # fallback polos ke model (format opsi); hindari konteks yang tidak relevan
    cmd = [OLLAMA, "run", model, "--think=false"]
    p = subprocess.run(cmd, input=q, text=True, encoding="utf-8", errors="replace", capture_output=True, timeout=240)
    ans = (p.stdout or "").strip()
    m = re.search(r"\b([A-E])\b", ans)
    return (m.group(1) if m else "?"), ans, "llm_fallback"


def load_blocks(path):
    src = Path(path).read_text(encoding="utf-8")
    body = src.split("\n", 1)[1].strip()
    return [b.strip() for b in re.split(r"(?m)^(?=\d{1,2}\.\s+\[)", body) if b.strip()]


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("cmd", choices=["tanya", "bench"])
    ap.add_argument("arg")
    ap.add_argument("--model", default="qwen3.5-2b-sisop-rafa")
    args = ap.parse_args()
    if args.cmd == "tanya":
        q = args.arg; opts = parse_options(q)
        r = route(q, opts)
        if r:
            print(f"Jawaban: {r[0]}. [{r[2]}] {r[1]}")
        else:
            a, text, src = llm_answer(q, opts, args.model)
            print(f"Jawaban: {a}. [{src}]\n{text[:600]}")
        return
    blocks = load_blocks(args.arg)
    key = "CBDABDBCBD"
    correct = 0; total_t = 0.0
    for i, (q, k) in enumerate(zip(blocks, key), 1):
        opts = parse_options(q)
        t0 = time.time()
        r = route(q, opts)
        if r:
            letter, info, src = r; text = info
        else:
            letter, text, src = llm_answer(q, opts, args.model)
        dt = time.time() - t0; total_t += dt
        ok = letter == k
        correct += ok
        print(f"{i:2d}. {letter} (kunci {k}) {'BENAR' if ok else 'SALAH'} [{src}, {dt:.1f}s] {text[:180]}")
    print(f"SKOR: {correct}/10 | durasi {total_t:.1f}s")


if __name__ == "__main__":
    main()
