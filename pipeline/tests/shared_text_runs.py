"""The comparison of two texts by the longest run of words they share, for the tests that hold a sentence of the atlas to the page it rests on:
a sentence that restates a fact in the atlas's own words shares no run of more than five words with the page (the pages of Wikipedia are licensed
CC BY-SA 4.0 and the terms of the Panama Canal Authority prohibit copying its text: the atlas states their facts and copies their sentences nowhere).
Not a test file: the tests import it."""
import html
import re

MAX_SHARED = 5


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
