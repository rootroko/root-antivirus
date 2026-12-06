import os
import math
import hashlib
import time
from concurrent.futures import ThreadPoolExecutor, as_completed
from signatures import (
    KNOWN_BAD_HASHES,
    SUSPICIOUS_EXT,
    RISKY_PATHS,
    BAD_NAME_PATTERNS,
    SUSPICIOUS_SCORE_THRESHOLD,
    collect_firmware_and_system_checks,
)
from lang import t, fmt_int

ANALYZABLE_EXTS = {
    ".exe", ".dll", ".scr", ".pif", ".hta",
    ".bat", ".cmd", ".ps1", ".vbs", ".js", ".wsf", ".jar"
}

SUSPICIOUS_API_BYTES = (
    (b"CreateRemoteThread", 25, "CreateRemoteThread"),
    (b"VirtualAllocEx", 20, "VirtualAllocEx"),
    (b"WriteProcessMemory", 20, "WriteProcessMemory"),
    (b"NtUnmapViewOfSection", 30, "Process Hollowing API"),
    (b"URLDownloadToFile", 20, "sc_api_remote_download"),
    (b"WinExec", 15, "WinExec"),
)


def fast_hash_head_and_tail(path: str, size: int) -> str:
    """Büyük dosyalarda tüm dosyayı okumak yerine baş + son bloktan hızlı parmak izi çıkarır."""
    h = hashlib.sha256()
    try:
        with open(path, "rb") as f:
            if size <= 2 * 1024 * 1024:
                for chunk in iter(lambda: f.read(131072), b""):
                    h.update(chunk)
            else:
                h.update(f.read(262144))
                f.seek(max(0, size - 262144))
                h.update(f.read(262144))
        return h.hexdigest()
    except (PermissionError, OSError):
        return ""


def calc_entropy_fast(data: bytes) -> float:
    if not data:
        return 0.0
    length = len(data)
    # 64 KB'dan büyükse örnekleme ile hızlandır
    if length > 65536:
        step = length // 65536
        data = data[::step]
        length = len(data)

    counts = [0] * 256
    for b in data:
        counts[b] += 1

    ent = 0.0
    inv_len = 1.0 / length
    log2 = math.log2
    for c in counts:
        if c:
            p = c * inv_len
            ent -= p * log2(p)
    return ent


def inspect_suspicious_exe(path: str, low_path: str, size: int):
    score = 0
    notes = []

    if any(low_path.startswith(r) for r in RISKY_PATHS):
        score += 20
        notes.append(t("sc_risky_dir"))

    if size < 40 * 1024:
        score += 10
        notes.append(t("sc_tiny_exe"))

    try:
        with open(path, "rb") as f:
            sample = f.read(65536)
    except (PermissionError, OSError):
        return 0, []

    if not sample.startswith(b"MZ"):
        score += 35
        notes.append(t("sc_bad_mz"))

    ent = calc_entropy_fast(sample)
    if ent >= 7.2:
        score += 25
        notes.append(t("sc_entropy", ent=f"{ent:.2f}"))

    if b"UPX0" in sample or b"UPX1" in sample:
        score += 15
        notes.append(t("sc_upx"))

    found_apis = [t(label) if label.startswith("sc_") else label
                  for api, _, label in SUSPICIOUS_API_BYTES if api in sample]
    if found_apis:
        score += min(45, len(found_apis) * 15)
        notes.append("API: " + ", ".join(found_apis))

    return score, notes


def analyze_entry(path: str, name: str, size: int, deep: bool):
    low_name = name.lower()
    low_path = path.lower()
    ext = os.path.splitext(low_name)[1]

    name_hit = None
    for pattern, label, sev in BAD_NAME_PATTERNS:
        if pattern.match(name):
            name_hit = {"tip": t("tip_name"), "detay": t(label), "seviye": sev}
            break

    # İsim eşleşmesi yoksa ve uzantı kritik değilse hızlı geç (yüksek hız için kritik adım)
    if not name_hit and ext not in ANALYZABLE_EXTS:
        return None

    findings = []
    if name_hit:
        findings.append(name_hit)

    fhash = ""
    if size < 50 * 1024 * 1024 and (name_hit or ext in {".exe", ".scr", ".pif", ".hta"}):
        fhash = fast_hash_head_and_tail(path, size)
        if fhash in KNOWN_BAD_HASHES:
            n, cat, sev = KNOWN_BAD_HASHES[fhash]
            findings.append({"tip": t("tip_hash"), "detay": f"{n} [{t(cat)}]", "seviye": sev})

    if ext in {".exe", ".scr", ".pif", ".hta"}:
        score, notes = inspect_suspicious_exe(path, low_path, size)
        if score >= SUSPICIOUS_SCORE_THRESHOLD:
            sev = "Yüksek" if score >= 60 else "Orta"
            detay_str = t("sc_score", score=score,
                          notes=(" ; ".join(notes) if notes else t("sc_suspicious_structure")))
            findings.append({"tip": t("tip_exe"), "detay": detay_str, "seviye": sev})
        elif not findings:
            return None

    elif deep and ext in SUSPICIOUS_EXT:
        label, sev = SUSPICIOUS_EXT[ext]
        is_risky_loc = any(low_path.startswith(r) for r in RISKY_PATHS)
        if sev == "Yüksek" or is_risky_loc:
            findings.append({"tip": t("tip_ext"), "detay": f"{t(label)} ({ext})", "seviye": sev})

    if deep and ext in {".bat", ".cmd", ".ps1", ".vbs", ".js"}:
        try:
            with open(path, "rb") as f:
                body = f.read(8192).lower()
            for kw, lbl in (
                (b"invoke-expression", "PowerShell IEX"),
                (b"downloadstring", t("sc_remote_dl")),
                (b"frombase64string", "Base64 Decode"),
            ):
                if kw in body:
                    findings.append({"tip": t("tip_heuristic"), "detay": lbl, "seviye": "Orta"})
        except (PermissionError, OSError):
            pass

    if not findings:
        return None

    rank = {"Düşük": 1, "Orta": 2, "Yüksek": 3}
    maxsev = max(findings, key=lambda x: rank.get(x["seviye"], 0))["seviye"]
    return {
        "yol": path,
        "ad": name,
        "boyut": size,
        "bulgular": findings,
        "seviye": maxsev,
        "hash": fhash,
    }


def _iter_files_scandir(root_paths, stop_flag):
    stack = list(root_paths)
    while stack and not stop_flag.is_set():
        current = stack.pop()
        try:
            with os.scandir(current) as it:
                for entry in it:
                    if stop_flag.is_set():
                        return
                    try:
                        if entry.is_dir(follow_symlinks=False):
                            stack.append(entry.path)
                        elif entry.is_file(follow_symlinks=False):
                            st = entry.stat(follow_symlinks=False)
                            yield entry.path, entry.name, st.st_size
                    except (PermissionError, OSError):
                        continue
        except (PermissionError, OSError):
            continue


def scan_worker(paths, mode, result_queue, stop_flag):
    files_scanned = 0
    hits = []
    start = time.time()

    if mode in ("deep", "firmware") and not stop_flag.is_set():
        result_queue.put(("status", t("st_firmware")))
        fw_items = collect_firmware_and_system_checks()
        for tip, detay, sev in fw_items:
            if stop_flag.is_set():
                break
            if sev != "Düşük":
                fw_hit = {
                    "yol": "FIRMWARE / SYSTEM",
                    "ad": tip,
                    "boyut": 0,
                    "bulgular": [{"tip": tip, "detay": detay, "seviye": sev}],
                    "seviye": sev,
                    "hash": "",
                }
                hits.append(fw_hit)
                result_queue.put(("hit", fw_hit))

    if mode == "firmware":
        result_queue.put(("done", {
            "scanned": 0,
            "hits": hits,
            "elapsed": time.time() - start,
            "mode": mode,
        }))
        return

    # Önce tüm dosyaları saymak yerine anlık hızla tarayıp toplamı dinamik güncelliyoruz
    result_queue.put(("status", t("st_fast")))
    workers = min(6, max(2, (os.cpu_count() or 4)))
    batch_size = 512
    batch = []
    last_ui = time.time()

    def process_batch(items):
        batch_hits = []
        count = 0
        for p, n, sz in items:
            if sz > 100 * 1024 * 1024:
                count += 1
                continue
            res = analyze_entry(p, n, sz, deep=(mode == "deep"))
            count += 1
            if res:
                batch_hits.append(res)
        return count, batch_hits

    with ThreadPoolExecutor(max_workers=workers) as pool:
        futures = []
        for item in _iter_files_scandir(paths, stop_flag):
            batch.append(item)
            if len(batch) >= batch_size:
                futures.append(pool.submit(process_batch, batch))
                batch = []

            # Tamamlanan işleri topla
            done_futs = [f for f in futures if f.done()]
            for f in done_futs:
                futures.remove(f)
                c, bh = f.result()
                files_scanned += c
                for h in bh:
                    hits.append(h)
                    result_queue.put(("hit", h))

            now = time.time()
            if now - last_ui >= 0.15:
                elapsed = max(0.001, now - start)
                speed = int(files_scanned / elapsed)
                result_queue.put(("status", t("st_speed", speed=fmt_int(speed))))
                result_queue.put(("progress", (files_scanned, max(files_scanned + len(futures) * batch_size, 1))))
                last_ui = now

        if batch and not stop_flag.is_set():
            futures.append(pool.submit(process_batch, batch))

        for f in as_completed(futures):
            c, bh = f.result()
            files_scanned += c
            for h in bh:
                hits.append(h)
                result_queue.put(("hit", h))

    result_queue.put(("done", {
        "scanned": files_scanned,
        "hits": hits,
        "elapsed": time.time() - start,
        "mode": mode,
    }))