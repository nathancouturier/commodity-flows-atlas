"""Copies of pages and answers that were saved outside the repository when they were read.

The fixtures of quotations hold the address of a page, the date it was read and the quotation, and name the saved copy by its bare file name. The copy is
found through one variable of the environment, SAVED_PAGES: the folder, or the folders separated by the path separator of the machine, that hold the copies.
The variable has no default. A comparison with a saved copy skips, with a message that says what to set, when the variable is not set or the copy is not in
the folders it names.
"""
import os

VARIABLE = "SAVED_PAGES"


def folders():
    """The folders that the variable names, in the order it names them (none when it is not set)."""
    return [f for f in os.environ.get(VARIABLE, "").split(os.pathsep) if f]


def find(name):
    """The path of the saved copy called ``name`` in the first folder that holds it, or None."""
    for folder in folders():
        path = os.path.join(folder, name)
        if os.path.isfile(path):
            return path
    return None


def message(*names):
    """The text of a skip: what to set, and which copies the comparison reads."""
    return (f"set {VARIABLE} to the folder, or the folders separated by '{os.pathsep}', that hold the copies of the pages saved outside the repository"
            + (f" (files wanted: {', '.join(names)})" if names else ""))


def require(case, *names):
    """Skip the test of ``case`` when one of the copies called ``names`` is not found; otherwise return their paths in the order of the names."""
    paths = [find(n) for n in names]
    if not all(paths):
        case.skipTest(message(*[n for n, p in zip(names, paths) if not p]))
    return paths
