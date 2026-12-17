"""RAG lokal untuk materi Sistem Operasi (tanpa training ulang).

Pemakaian:
  python rag_os.py build
  python rag_os.py cari "perbedaan deadlock prevention dan avoidance" --k 5
  python rag_os.py tanya "Jelaskan deadlock avoidance" --model qwen3.5-2b-sisop-rafa --k 4
  python rag_os.py tanya "..." --show-context
  python rag_os.py tanya  (mode interaktif)
"""
import argparse
import collections
import json
import math
import os
import pickle
import re
import subprocess
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parent
INDEX = ROOT / "rag" / "index.pkl"
DEFAULT_DOCS = Path.home() / "Documents" / "sisop"

try:
    import pymupdf as fitz
except Exception:  # pragma: no cover
    import fitz

SYNONYM_PHRASES = {
    "sistem berkas": "file system filesystem inode directory",
    "sistem file": "file system filesystem inode directory",
    "memori virtual": "virtual memory paging page fault",
    "penjadwalan cpu": "cpu scheduling scheduler",
    "penjadwalan proses": "cpu scheduling process scheduling",
    "sinkronisasi proses": "process synchronization semaphore mutex",
    "sinkronisasi": "synchronization semaphore mutex critical section",
    "penjadwalan": "scheduling",
    "halaman": "page paging",
    "penggantian halaman": "page replacement fifo lru optimal clock",
    "kebuntuan": "deadlock",
    "cegah": "prevention",
    "penghindaran": "avoidance",
    "pendeteksian": "detection",
    "deteksi": "detection",
    "algoritma bankir": "banker algorithm safe state",
    "proteksi": "protection access matrix",
    "keamanan": "security authentication",
    "utas": "thread",
    "proses": "process",
    "berkas": "file",
    "direktori": "directory",
    "penyimpanan": "storage disk",
    "penjadwalan disk": "disk scheduling",
    "pemrograman shell": "shell script bash",
    "skrip shell": "shell script bash",
    "variabel": "variable",
    "perulangan": "loop for while",
    "percabangan": "if case",
    "izin akses": "permission mode chmod",
}
# Kata query yang terlalu umum tapi jangan sampai menenggelamkan istilah teknis.
STOP = set("yang dan di ke dari untuk pada dengan itu ini atau dalam sebagai oleh adalah akan dapat bisa juga tidak ada apa apakah bagaimana mengapa kenapa jelaskan sebutkan berikan tuliskan buatlah dimaksud maksud penyebabnya penyebab mengatasi atasi contohnya contoh bedanya perbedaan caranya cara tolong coba menurut the of and to in a is are for that with as by on be this it an or from what how why explain describe".split())
EXPAND = {
    "penjadwalan": ["scheduling", "scheduler"], "halaman": ["page", "paging"], "proses": ["process"],
    "utas": ["thread"], "berkas": ["file"], "direktori": ["directory"], "sinkronisasi": ["synchronization", "semaphore", "mutex"],
    "deadlock": ["deadlock"], "kebuntuan": ["deadlock"], "semaphore": ["semaphore"], "mutex": ["mutex"],
    "paging": ["paging", "page", "frame"], "segmentasi": ["segmentation"], "cache": ["cache"],
    "keamanan": ["security"], "proteksi": ["protection"], "jaringan": ["network"], "memori": ["memory"],
    "virtual": ["virtual"], "berkas": ["file"], "inode": ["inode"], "shell": ["shell", "bash"],
    "variabel": ["variable"], "kode": ["code"], "segmen": ["segment", "code segment"], "terpisah": ["separate"],
    "dimiliki": ["owned", "shared"], "eksekusi": ["execution"], "eksekusinya": ["execution"], "menjalankan": ["run", "execute"],
    "alur": ["flow", "execution"], "tabel": ["table"], "descriptor": ["descriptor"], "global": ["global"],
    "stack": ["stack"], "register": ["register"], "heap": ["heap"], "program": ["program"],
}


def clean_text(s: str) -> str:
    s = s.replace("\ufffd", "-").replace("\u2022", "-").replace("\xa0", " ")
    s = re.sub(r"-\s*\n\s*(?=[a-z])", "", s)
    return re.sub(r"\s+", " ", s).strip()


def chunk_text(text: str, max_chars: int = 1400, overlap: int = 180):
    text = clean_text(text)
    if not text:
        return []
    chunks, start = [], 0
    while start < len(text):
        end = min(len(text), start + max_chars)
        if end < len(text):
            # potong di batas kalimat/spasi terdekat sebelum max_chars
            cut = max(text.rfind(". ", start + max_chars // 2, end), text.rfind(" ", start + max_chars // 2, end))
            if cut > start:
                end = cut + 1
        piece = text[start:end].strip()
        if piece:
            chunks.append(piece)
        if end >= len(text):
            break
        start = max(start + 1, end - overlap)
    return chunks


def tokenize(text: str):
    return re.findall(r"[a-zA-Z0-9_]+", text.lower())


def extract_chunks(docs_dir: Path):
    chunks = []
    for pdf in sorted(docs_dir.glob("*.pdf")):
        doc = fitz.open(pdf)
        chapter_map = {}
        if "Operating System Concepts" in pdf.name:
            for lvl, title, page in doc.get_toc():
                if lvl == 2:
                    chapter_map[page] = title
        for i, page in enumerate(doc):
            page_no = i + 1
            if "Operating System Concepts" in pdf.name and page_no < 31:
                continue  # lewati cover/front matter/daftar isi
            text = clean_text(page.get_text() or "")
            if len(text) < 60:
                continue
            chapter = chapter_map.get(page_no, "")
            # cari chapter terdekat sebelumnya (halaman dalam bab yang sama)
            if not chapter:
                prev = [p for p in chapter_map if p <= page_no]
                if prev:
                    chapter = chapter_map[max(prev)]
            for j, piece in enumerate(chunk_text(text)):
                chunks.append({"id": len(chunks), "source": pdf.name, "page": page_no, "chapter": chapter, "chunk": j, "text": piece})
    return chunks


def build(docs_dir: Path):
    t0 = time.time()
    chunks = extract_chunks(docs_dir)
    if not chunks:
        raise SystemExit("Tidak ada teks yang bisa diindeks.")
    doc_tf, doc_len, df = [], [], collections.Counter()
    for c in chunks:
        toks = tokenize(c["text"])
        tf = collections.Counter(toks)
        doc_tf.append(tf)
        doc_len.append(len(toks))
        df.update(tf.keys())
    index = {"chunks": chunks, "doc_tf": doc_tf, "doc_len": doc_len, "df": dict(df), "N": len(chunks), "avgdl": sum(doc_len) / len(doc_len)}
    INDEX.parent.mkdir(parents=True, exist_ok=True)
    with INDEX.open("wb") as f:
        pickle.dump(index, f, protocol=4)
    by_source = collections.Counter(c["source"] for c in chunks)
    print(f"Index dibuat: {len(chunks)} chunk dari {len(by_source)} PDF, {time.time()-t0:.1f}s -> {INDEX} ({INDEX.stat().st_size/1024/1024:.1f} MB)")
    for s, n in by_source.items():
        print(f"  {n:4d} chunk  {s}")


def load_index():
    if not INDEX.exists():
        raise SystemExit("Index belum ada. Jalankan: python rag_os.py build")
    with INDEX.open("rb") as f:
        return pickle.load(f)


def query_tokens(query: str):
    ql = clean_text(query).lower()
    toks = tokenize(query)
    # ekspansi frasa Indonesia -> istilah teknis Inggris/Indonesia
    ql_padded = " " + ql + " "
    for phrase, add in SYNONYM_PHRASES.items():
        if phrase in ql_padded:
            toks += tokenize(add)
    expanded = []
    for t in toks:
        expanded.append(t)
        expanded.extend(EXPAND.get(t, []))
    out = [t for t in expanded if t not in STOP and len(t) > 1]
    return out or toks


def search(index, query: str, k: int = 5):
    q = query_tokens(query)
    if not q:
        return []
    k1, b = 1.5, 0.75
    N, avgdl, df = index["N"], index["avgdl"], index["df"]
    qtf = collections.Counter(q)
    idf = {t: math.log(1 + (N - df.get(t, 0) + 0.5) / (df.get(t, 0) + 0.5)) for t in qtf}
    idf_total = sum(idf[t] for t in qtf) or 1.0
    candidates = []
    for i, tf in enumerate(index["doc_tf"]):
        dl = index["doc_len"][i] or 1
        s = 0.0
        matched_idf = 0.0
        for t, qn in qtf.items():
            f = tf.get(t, 0)
            if not f:
                continue
            matched_idf += idf[t]
            s += (qn * idf[t] * f * (k1 + 1)) / (f + k1 * (1 - b + b * dl / avgdl))
        if s > 0:
            # rerank: BM25 dikali cakupan istilah unik (bukan hanya frekuensi satu kata)
            coverage = matched_idf / idf_total
            candidates.append((s * (0.55 + 0.45 * coverage), s, i))
    candidates.sort(reverse=True)
    scored = [(rer, idx) for rer, _, idx in candidates]
    scores = scored
    # ambil top-k dengan dedup ringan: jangan 2 chunk berurutan dari halaman yang sama jika sudah terwakili
    picked, seen_pages = [], collections.Counter()
    for s, i in scores:
        c = index["chunks"][i]
        key = (c["source"], c["page"])
        if seen_pages[key] >= 2:
            continue
        picked.append((s, c))
        seen_pages[key] += 1
        if len(picked) >= k:
            break
    return picked


def build_prompt(question: str, hits):
    ctx = []
    for n, (score, c) in enumerate(hits, 1):
        loc = f"{c['source']}, halaman {c['page']}" + (f" ({c['chapter']})" if c["chapter"] else "")
        ctx.append(f"[Konteks {n} — {loc}]\n{c['text']}")
    ctx_text = "\n\n".join(ctx)
    return (
        "Kamu adalah asisten belajar Sistem Operasi. Jawab pertanyaan pengguna HANYA berdasarkan KONTEKS di bawah ini. "
        "Gunakan bahasa Indonesia yang jelas dan ringkas. Sebutkan sumber (nama file dan halaman) yang kamu pakai. "
        "Jika konteks tidak cukup untuk menjawab, katakan dengan jujur bahwa informasi itu tidak ada di konteks, lalu boleh beri saran umum yang paling aman.\n\n"
        f"{ctx_text}\n\nPertanyaan: {question}\nJawaban:"
    )


def ask_ollama(prompt: str, model: str, timeout: int = 300):
    exe = Path(os.environ.get("LOCALAPPDATA", "")) / "Programs" / "Ollama" / "ollama.exe"
    if not exe.exists():
        exe = Path("ollama")
    cmd = [str(exe), "run", model, "--think=false"]
    p = subprocess.run(cmd, input=prompt, text=True, encoding="utf-8", errors="replace", capture_output=True, timeout=timeout)
    if p.returncode != 0:
        raise RuntimeError((p.stderr or p.stdout or "").strip()[:800])
    return (p.stdout or "").strip()


def cmd_search(args):
    index = load_index()
    hits = search(index, args.query, args.k)
    for n, (score, c) in enumerate(hits, 1):
        print(f"\n[{n}] score={score:.2f} | {c['source']} hal. {c['page']}" + (f" | {c['chapter']}" if c["chapter"] else ""))
        print(c["text"][:700] + ("..." if len(c["text"]) > 700 else ""))


def cmd_ask(args):
    index = load_index()
    questions = [args.question] if args.question else []
    if not questions:
        print("Mode interaktif RAG. Ketik pertanyaan, kosongkan untuk keluar.")
        while True:
            try:
                q = input("\nTanya> ").strip()
            except (EOFError, KeyboardInterrupt):
                break
            if not q:
                break
            answer_one(index, q, args)
        return
    answer_one(index, questions[0], args)


def answer_one(index, question, args):
    hits = search(index, question, args.k)
    if not hits:
        print("Tidak ada konteks yang cocok di index.")
        return
    prompt = build_prompt(question, hits)
    if args.show_context:
        print("=== KONTEKS TERAMBIL ===")
        for n, (s, c) in enumerate(hits, 1):
            print(f"[{n}] {c['source']} hal. {c['page']} (skor {s:.2f})\n{c['text'][:500]}...\n")
    t0 = time.time()
    try:
        ans = ask_ollama(prompt, args.model, timeout=args.timeout)
    except Exception as e:
        print("Gagal memanggil Ollama:", e)
        return
    print(f"\n=== JAWABAN ({args.model}, {time.time()-t0:.1f}s) ===\n{ans}\n")
    print("Sumber yang diambil:")
    for n, (s, c) in enumerate(hits, 1):
        print(f"  [{n}] {c['source']} hal. {c['page']}" + (f" — {c['chapter']}" if c["chapter"] else ""))


def main():
    ap = argparse.ArgumentParser(description="RAG lokal materi Sistem Operasi")
    sub = ap.add_subparsers(dest="cmd", required=True)
    b = sub.add_parser("build", help="Bangun index dari folder PDF")
    b.add_argument("--docs", default=str(DEFAULT_DOCS))
    c = sub.add_parser("cari", help="Lihat chunk teratas untuk sebuah query")
    c.add_argument("query"); c.add_argument("--k", type=int, default=5)
    q = sub.add_parser("tanya", help="Tanya RAG (kosongkan pertanyaan untuk mode interaktif)")
    q.add_argument("question", nargs="?")
    q.add_argument("--model", default="qwen3.5-2b-sisop-rafa")
    q.add_argument("--k", type=int, default=4)
    q.add_argument("--show-context", action="store_true")
    q.add_argument("--timeout", type=int, default=300)
    args = ap.parse_args()
    if args.cmd == "build":
        build(Path(args.docs))
    elif args.cmd == "cari":
        cmd_search(args)
    else:
        cmd_ask(args)


if __name__ == "__main__":
    main()
