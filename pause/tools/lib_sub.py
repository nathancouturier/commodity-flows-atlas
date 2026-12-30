"""Replacements in a copy of the repository, all or none: `from lib_sub import sub, text, write` with the root as first argument of the script."""
import sys

ROOT = sys.argv[1]
mem = {}


def text(path):
    if path not in mem:
        mem[path] = open(f"{ROOT}/{path}", encoding="utf-8").read()
    return mem[path]


def sub(path, old, new, count=1):
    s = text(path)
    n = s.count(old)
    if n != count:
        raise SystemExit(f"{path}: {n} times, {count} expected: {old[:120]!r}")
    mem[path] = s.replace(old, new)


def write():
    for path, t in mem.items():
        open(f"{ROOT}/{path}", "w", encoding="utf-8").write(t)
    print("written:", *mem)
