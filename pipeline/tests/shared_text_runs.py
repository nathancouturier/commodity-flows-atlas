"""The comparison of two texts by the longest run of words they share, and the rule that the tests hold the atlas's sentences to with it.

The rule: a sentence of the atlas that states what a page says is in the atlas's own words. It shares no run of more than MAX_SHARED words with the
passage of the page quoted for it, nor with the saved copy of the page where the copy is on the machine, whatever the page. The only pages that may be
quoted at length are those of REUSABLE, whose publisher says that its text may be reused; a page of any other host is compared, so a page added later is
held to the rule unless its host is listed there with the publisher's own statement.
Not a test file: the tests import it."""
import html
import re
from urllib.parse import urlsplit

MAX_SHARED = 5

# The pages that may be quoted at length, by host: the publisher's own words that let its text be reused, and the entry of data/sources.json whose
# licence text quotes them (NOTICE.md holds them too). test_shared_text_runs.py fails on an entry whose words are not in both places.
REUSABLE = {
    "www.eia.gov": {"statement": "U.S. government publications are in the public domain and are not subject to copyright protection", "source": "sca-rules"},
}


def run_words(s):
    """The words of a text as the comparison reads them: entities read, citation marks ("[ 3 ]") dropped, lower case, hyphens and punctuation
    separate words, a figure keeps its point, comma and apostrophe ("20.5", "300,000", "world's")."""
    s = html.unescape(s).replace("\xa0", " ").lower()
    s = re.sub(r"\[[^\]]{1,14}\]", "", s)
    return re.findall(r"\w+(?:['’.,]\w+)*", s)


def longest_shared_run(a, b):
    """The longest run of words that two texts share: (number of words, the run)."""
    a, b = run_words(a), run_words(b)
    best, end = 0, 0
    prev = [0] * (len(b) + 1)
    for i, word in enumerate(a):
        cur = [0] * (len(b) + 1)
        for j, other in enumerate(b):
            if word == other:
                cur[j + 1] = prev[j] + 1
                if cur[j + 1] > best:
                    best, end = cur[j + 1], i + 1
        prev = cur
    return best, " ".join(a[end - best:end])


def host(address):
    return urlsplit(address).hostname or ""


def may_be_quoted(address):
    return host(address) in REUSABLE


def copies(items):
    """The texts that break the rule. `items` yields (name, text, address of the page, passages of the page); the answer holds one line, opening with the
    name, for each text that shares more than MAX_SHARED words with a passage of a page that is not in REUSABLE."""
    found = []
    for name, text, address, passages in items:
        if may_be_quoted(address):
            continue
        n, run = max((longest_shared_run(text, p) for p in passages), key=lambda r: r[0], default=(0, ""))
        if n > MAX_SHARED:
            found.append(f"{name}: {n} words in common with {host(address)}: {run!r}")
    return found


def unstated(reusable, registry, notice):
    """The hosts of `reusable` without their publisher's statement: no words, words that are not in the licence text of the entry of `registry` (the
    registry, by id) or not in `notice` (the text of NOTICE.md), or an entry whose own address is on another host."""
    def one_line(s):
        return " ".join(s.split())

    out = []
    for name, entry in reusable.items():
        words, source = one_line(entry.get("statement", "")), registry.get(entry.get("source"), {})
        if not (words and host(source.get("url", "")) == name and words in one_line(source.get("licence", "")) and words in one_line(notice)):
            out.append(name)
    return sorted(out)
