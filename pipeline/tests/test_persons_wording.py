"""No text of the repository guesses a person's pronouns.

The project does not know the pronouns of the persons it writes about: the owner of the atlas, a visitor, a person who
checked the work, a person that a source names. A text therefore names the person again, by role or by name ("the
owner", "the owner's", "the visitor"), or is turned so that it needs no pronoun. It does not write the words listed in
WORDS below.

  * Every text file of the repository is read (the documents, the site's sources, the scripts and the tests, the
    workflows, the data files), and one of these words standing as a word fails the test. Case is not looked at. The
    end of a word written with a character class in a regular expression ("[Tt]he") is not such a word.
  * In a Python file only the comments and the strings are read: a name of the code is not a text.
  * A line that must keep such a word (a quotation of a source, a made-up sentence that a test of texts feeds to the
    code) is listed in ALLOWED with the reason, and an entry of ALLOWED that no longer matches a line fails the test.
  * Not read: files that are not text (archives, images, fonts, map tiles), the tables of data in CSV (names of things,
    not sentences), the lock file of the web packages (names of packages) and this file (it lists the words).

Run: .venv/bin/python -I -m unittest discover -s pipeline/tests -p "test_persons_wording.py"
"""
import io
import os
import re
import subprocess
import tokenize
import unittest

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))

WORDS = ("he", "him", "his", "himself", "she", "her", "hers", "herself")
# "[Tt]he" in a regular expression is the word "the": what follows the bracket of a character class is the end of a word
WORD = re.compile(r"(?<!\])\b(?:" + "|".join(WORDS) + r")\b", re.I)

TEXT = {".md", ".txt", ".json", ".jsonl", ".geojson", ".py", ".mjs", ".cjs", ".js", ".ts", ".tsx", ".css", ".html", ".yml", ".yaml",
        ".sh", ".xml", ".atom", ".svg", ".webmanifest", ".str", ".gitignore", ".gitattributes", ""}
NOT_READ = {
    "web/package-lock.json": "names of packages, written by npm",
    "pipeline/tests/test_persons_wording.py": "this file lists the words",
}
# never part of the repository, whatever git says or does not say
OUTSIDE = {".git", "node_modules", ".venv", "raw", ".cache", "__pycache__", "dist"}

# (file, a piece of the line): why the line keeps the word
ALLOWED = {
    ("pipeline/tests/test_shared_text_runs.py", "says that takes ships of up to"):
        "a made-up sentence about nobody, fed to the comparison of texts",
}


def tracked():
    """The files of the repository, as git lists them, with the new files that git does not ignore (a file is read before
    it is committed); without git (a copy of the tree), every file outside OUTSIDE."""
    try:
        out = subprocess.run(["git", "-C", ROOT, "ls-files", "-z", "--cached", "--others", "--exclude-standard"],
                             capture_output=True, check=True, timeout=120).stdout.decode("utf-8")
        files = [f for f in out.split("\0") if f]
        if files:
            return sorted(files)
    except (OSError, subprocess.SubprocessError, UnicodeDecodeError):
        pass
    files = []
    for folder, dirs, names in os.walk(ROOT):
        dirs[:] = [d for d in dirs if d not in OUTSIDE and not os.path.islink(os.path.join(folder, d))]
        files += [os.path.relpath(os.path.join(folder, n), ROOT).replace(os.sep, "/") for n in names]
    return sorted(files)


def is_text(rel):
    return os.path.splitext(rel)[1].lower() in TEXT and rel not in NOT_READ


def python_texts(source):
    """[(line number, text)] of the comments and of the strings of a Python source; the whole source, line by line, when
    it cannot be read as Python."""
    kinds = {tokenize.COMMENT, tokenize.STRING}
    middle = getattr(tokenize, "FSTRING_MIDDLE", None)  # the text between the braces of an f-string, from Python 3.12
    if middle is not None:
        kinds.add(middle)
    out = []
    try:
        for tok in tokenize.generate_tokens(io.StringIO(source).readline):
            if tok.type in kinds:
                out += [(tok.start[0] + k, part) for k, part in enumerate(tok.string.split("\n"))]
    except (tokenize.TokenError, IndentationError, SyntaxError):
        return list(enumerate(source.split("\n"), 1))
    return out


def texts(rel, source):
    return python_texts(source) if rel.endswith(".py") else list(enumerate(source.split("\n"), 1))


def findings(rel, source):
    """[(file, line number, the word, the text around it)] for one file."""
    out = []
    for n, line in texts(rel, source):
        for m in WORD.finditer(line):
            out.append((rel, n, m.group(0), line[max(0, m.start() - 60):m.end() + 40].strip()))
    return out


def allowed(finding, source_line):
    return any(rel == finding[0] and piece in source_line for rel, piece in ALLOWED)


class Rule(unittest.TestCase):
    def test_the_words_are_found_as_words_and_nowhere_else(self):
        # mutations: the pattern without its word boundaries; a word taken out of WORDS; case looked at
        for text in ("The owner tried the button himself.", "as he did for the BLS", "by his decision", "put to him", "Her answer",
                     "HE decided", "she said so", "the files are hers", "he's the owner", "(his)", "left to him:"):
            self.assertTrue(findings("x.md", text), text)
        for text in ("the theme of the other chart", "there, where it is shown", "Hershey and Hessen", "ashes, this and that", "her0 and _his",
                     "The owner tried the button in person.", "they said so; the owner's word; themselves", "hectares (ha), helium", "ether",
                     "[Tt]he owner decided", "/[Ss]he[a-z]+/"):
            self.assertEqual(findings("x.md", text), [], text)

    def test_in_python_only_the_comments_and_the_strings_are_read(self):
        # mutations: every token read; the comments left out; the strings left out
        src = 'he = 1  # as he decided\nhis = f"the word of {x} is his word"\nx = """\nleft to him\n"""\n'
        self.assertEqual([(n, w) for _, n, w, _ in findings("x.py", src)], [(1, "he"), (2, "his"), (4, "him")])
        self.assertEqual(findings("x.py", "he = his + her\n"), [])
        # a source that is not Python is read whole, so that nothing slips through
        self.assertEqual([(n, w) for _, n, w, _ in findings("x.py", "def (:\n    he said\n")], [(2, "he")])

    def test_the_files_that_are_read(self):
        # mutations: the documents, the data or the site's sources left out of what is read
        files = tracked()
        read = {f for f in files if is_text(f)}
        for f in ("PROGRESS.md", "NOTICE.md", "METHODOLOGY.md", "README.md", "docs/UPDATING.md", "data/sources.json", "data/freight/events.json",
                  "web/src/components/AboutDialog.tsx", "web/scripts/validate-data.mjs", "pipeline/common/status.py", ".github/workflows/ci.yml"):
            self.assertTrue(f in read, f)
        for f in NOT_READ:
            self.assertTrue(f in files, f"{f} is not read, and is no longer in the repository: take it out of NOT_READ")
            self.assertFalse(f in read, f)
        self.assertGreater(len(read), 1500)
        self.assertFalse([f for f in read if f.split("/")[0] in OUTSIDE or "/node_modules/" in f])

    def test_no_text_of_the_repository_writes_a_pronoun_for_a_person(self):
        found, used = [], set()
        for rel in tracked():
            if not is_text(rel):
                continue
            path = os.path.join(ROOT, rel)
            if os.path.islink(path) or not os.path.isfile(path):
                continue
            with open(path, encoding="utf-8", errors="replace") as f:
                source = f.read()
            if not WORD.search(source):
                continue
            lines = source.split("\n")
            for hit in findings(rel, source):
                line = lines[hit[1] - 1] if hit[1] <= len(lines) else hit[3]
                key = next(((r, p) for r, p in ALLOWED if r == rel and p in line), None)
                if key:
                    used.add(key)
                else:
                    found.append(hit)
        self.assertEqual(
            found, [],
            "a text writes a pronoun for a person whose pronouns the project does not know. Name the person again (\"the owner\", "
            "\"the owner's\", \"the visitor\", the name) or turn the sentence so that it needs no pronoun; a quotation of a source that "
            "must keep the word goes into ALLOWED of this test with its reason. Found:\n"
            + "\n".join(f"  {rel}:{n}: [{w}] ...{around}..." for rel, n, w, around in found[:40]))
        self.assertEqual(set(ALLOWED) - used, set(), "an entry of ALLOWED matches no line any more: take it out")


if __name__ == "__main__":
    unittest.main()
