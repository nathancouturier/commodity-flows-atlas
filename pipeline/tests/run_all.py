"""Runs the test files of pipeline/tests side by side, each in a process of its own.

In one process the whole suite takes 20 to 32 minutes on a machine of GitHub, which has four processors (runs of 30 December 2026). No test
writes in the working tree: on that day the whole suite passed on a read-only view of it, so the files can share one checkout. A new test
that has to write does it on a copy in a temporary folder, as the others do.

    python pipeline/tests/run_all.py                                 every test file, as many at a time as there are processors
    python pipeline/tests/run_all.py -j 2 test_lanes.py test_clean.py

Each file runs as `python -m unittest discover -s pipeline/tests -p <file>` does, so that one that fails here can be run alone with that
command. The output of a file that fails is printed whole when it ends, and its name again at the end. The exit code is 0 when every file
passed, and 1 when one failed or held no test at all.
"""
import argparse
import concurrent.futures
import os
import re
import subprocess
import sys
import time

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
FOLDER = os.path.join("pipeline", "tests")
# the longest files, started first so that none is left to run alone at the end: the order changes the time, never the result
LONGEST = ("test_monthly_trade.py", "test_monthly_step_stops.py", "test_census_first_load.py", "test_lanes.py", "test_update_one_source.py",
           "test_census_foreign.py", "test_clean.py", "test_comtrade_builder.py", "test_census_domestic.py", "test_counted_twice.py")


def files(root=ROOT):
    """The names of all the test files, the longest first."""
    names = sorted(n for n in os.listdir(os.path.join(root, FOLDER)) if n.startswith("test_") and n.endswith(".py"))
    return [n for n in LONGEST if n in names] + [n for n in names if n not in LONGEST]


def run(name, root=ROOT):
    """One test file in a process of its own: its name, exit code, seconds, number of tests, number skipped, and output."""
    start = time.monotonic()
    p = subprocess.run([sys.executable, "-m", "unittest", "discover", "-s", FOLDER, "-p", name], cwd=root, stdout=subprocess.PIPE,
                       stderr=subprocess.STDOUT, text=True, encoding="utf-8", errors="replace")
    ran, skipped = re.findall(r"(?m)^Ran (\d+) tests? in ", p.stdout), re.findall(r"(?m)^(?:OK|FAILED) \(.*?skipped=(\d+)", p.stdout)
    return name, p.returncode, time.monotonic() - start, int(ran[-1]) if ran else 0, int(skipped[-1]) if skipped else 0, p.stdout


def main(argv=None, root=ROOT):
    parser = argparse.ArgumentParser(description="Runs the test files of pipeline/tests side by side, each in a process of its own.")
    parser.add_argument("-j", type=int, default=os.cpu_count() or 1, metavar="N", help="how many files at a time (default: the number of processors)")
    parser.add_argument("files", nargs="*", help="names of test files of pipeline/tests (default: all of them)")
    args = parser.parse_args(argv)
    start, names = time.monotonic(), args.files or files(root)
    failed, tests, skipped = [], 0, 0
    with concurrent.futures.ThreadPoolExecutor(max_workers=max(1, args.j)) as pool:
        for one in concurrent.futures.as_completed([pool.submit(run, n, root) for n in names]):
            name, code, seconds, n, k, out = one.result()
            tests, skipped = tests + n, skipped + k
            ok = code == 0 and n > 0  # a file that runs no test is a mistake: a wrong name, or tests that unittest does not see
            print(f"{'ok' if ok else 'FAILED':6} {name}: {n} tests{f', {k} skipped' if k else ''}, {seconds:.0f} s", flush=True)
            if not ok:
                failed.append(name)
                print(out, flush=True)
    print(f"{len(names)} files, {tests} tests, {skipped} skipped, {time.monotonic() - start:.0f} s, {args.j} files at a time")
    if failed:
        print(f"{len(failed)} files failed: {', '.join(sorted(failed))}")
    return 1 if failed or not names else 0


if __name__ == "__main__":
    sys.exit(main())
