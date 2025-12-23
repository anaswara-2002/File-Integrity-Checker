
"""
Simple Local File Integrity Checker
Usage:
  - Create baseline:
      python integrity_checker.py create /path/to/folder --baseline /path/to/baseline.json
  - Verify against baseline:
      python integrity_checker.py verify /path/to/folder --baseline /path/to/baseline.json
  - Create baseline with default baseline.json in current folder:
      python integrity_checker.py create /path/to/folder
"""

import os
import hashlib
import json
import time
import argparse
from collections import defaultdict
from datetime import datetime

CHUNK_SIZE = 8192  


def get_file_hash(path):
    sha256 = hashlib.sha256()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(CHUNK_SIZE), b""):
            sha256.update(chunk)
    return sha256.hexdigest()


def scan_folder(folder, abs_baseline_path):
    folder = os.path.abspath(folder)
    result = {}
    for root, _, files in os.walk(folder):
        for fname in files:
            path = os.path.join(root, fname)
            if abs_baseline_path and os.path.abspath(path) == abs_baseline_path:
                continue
            rel = os.path.relpath(path, start=folder)
            try:
                h = get_file_hash(path)
                stat = os.stat(path)
                result[rel] = {
                    "hash": h,
                    "size": stat.st_size,
                    "mtime": stat.st_mtime
                }
            except (PermissionError, FileNotFoundError) as e:
                result[rel] = {"error": str(e)}
    return result


def create_baseline(folder, baseline_file):
    abs_baseline = os.path.abspath(baseline_file)
    data = {
        "meta": {
            "created_at": datetime.utcnow().isoformat() + "Z",
            "folder": os.path.abspath(folder),
        },
        "files": scan_folder(folder, abs_baseline)
    }
    with open(baseline_file, "w") as f:
        json.dump(data, f, indent=2)
    print(f"[+] Baseline saved to: {baseline_file}")
    print(f"[+] Files recorded: {len(data['files'])}")


def verify_integrity(folder, baseline_file, update=False):
    abs_baseline = os.path.abspath(baseline_file)
    if not os.path.exists(baseline_file):
        print(f"[!] Baseline file not found: {baseline_file}")
        return

    with open(baseline_file, "r") as f:
        baseline_data = json.load(f)
    baseline_files = baseline_data.get("files", {})

    current = scan_folder(folder, abs_baseline)
    hash_to_current = defaultdict(list)
    for p, info in current.items():
        if "hash" in info:
            hash_to_current[info["hash"]].append(p)

    missing = []
    modified = []
    unchanged = []
    moved = []
    for p, old_info in baseline_files.items():
        if p not in current:
            old_hash = old_info.get("hash")
            if old_hash and old_hash in hash_to_current:
                moved.append((p, hash_to_current[old_hash]))
            else:
                missing.append(p)
        else:
            cur_info = current[p]
            if "error" in cur_info:
                print(f"[!] Could not read {p}: {cur_info['error']}")
                continue
            if cur_info["hash"] != old_info.get("hash"):
                modified.append(p)
            else:
                unchanged.append(p)

    new_files = [p for p in current.keys() if p not in baseline_files]
    print("=== Integrity Check Report ===")
    print(f"Baseline file: {baseline_file}")
    print(f"Monitored folder: {os.path.abspath(folder)}")
    print(f"Total baseline entries: {len(baseline_files)}")
    print(f"Total current files: {len(current)}")
    print()
    if modified:
        print(f"[!] Modified ({len(modified)}):")
        for p in modified:
            print("   -", p)
    if missing:
        print(f"[!] Missing ({len(missing)}):")
        for p in missing:
            print("   -", p)
    if moved:
        print(f"[!] Possibly moved/renamed ({len(moved)}):")
        for old_p, new_ps in moved:
            print(f"   - {old_p} -> {', '.join(new_ps)}")
    if new_files:
        print(f"[+] New files detected ({len(new_files)}):")
        for p in new_files:
            print("   +", p)
    if not (modified or missing or new_files or moved):
        print("[✓] No changes detected. All good!")

    print()
    if update:
        baseline_data["meta"]["updated_at"] = datetime.utcnow().isoformat() + "Z"
        baseline_data["files"] = current
        with open(baseline_file, "w") as f:
            json.dump(baseline_data, f, indent=2)
        print(f"[+] Baseline updated with current state: {baseline_file}")


def main():
    parser = argparse.ArgumentParser(description="Local File Integrity Checker")
    sub = parser.add_subparsers(dest="command", required=True)

    p_create = sub.add_parser("create", help="Create baseline for a folder")
    p_create.add_argument("folder", help="Folder to scan")
    p_create.add_argument("--baseline", "-b", default="baseline.json",
                          help="Where to save baseline JSON")

    p_verify = sub.add_parser("verify", help="Verify folder against baseline")
    p_verify.add_argument("folder", help="Folder to verify")
    p_verify.add_argument("--baseline", "-b", default="baseline.json",
                          help="Baseline JSON to compare against")
    p_verify.add_argument("--update", action="store_true",
                          help="If set, replace baseline with current state after verification")

    args = parser.parse_args()

    if args.command == "create":
        create_baseline(args.folder, args.baseline)
    elif args.command == "verify":
        verify_integrity(args.folder, args.baseline, update=args.update)


if __name__ == "__main__":
    main()
