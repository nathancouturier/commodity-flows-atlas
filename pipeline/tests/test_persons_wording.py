"""No text of the repository guesses a person's pronouns.

The project does not know the pronouns of the persons it writes about: the owner of the atlas, a visitor, a person who
checked the work, a person that a source names. A text therefore names the person again, by role or by name ("the
owner", "the owner's", "the visitor"), or is turned so that it needs no pronoun. It does not write the words listed in
WORDS below.

  * Every text file of the repository is read (the documents, the site's sources, the scripts and the tests, the
    workflows, the data files and their tables), and one of these words standing as a word fails the test. Case is not
    looked at. The end of a word written with a character class in a regular expression ("[Tt]he") is not such a
    word. An escape written in a string is read as the character it stands for, and the underscores of emphasis
    around a word are taken off.
  * In a Python file only the comments and the strings are read: a name of the code is not a text, and neither is
    what stands between the braces of an f-string.
  * A line that must keep such a word is listed in ALLOWED with the reason: a quotation of a source, a made-up
    sentence that a test of texts feeds to the code, and a word that is no pronoun at all (a name that a source gives,
    the symbol of helium). An entry excuses the words of its piece and no other word of the line, and an entry that no
    longer matches a line fails the test.
  * In the checks of a scheduled data update (ci.yml sets COVERAGE_CHECKS=warn) a word found in a file that the data
    jobs write is a warning: a name that a source gives keeps no data from being published. In every other run it
    fails as any test does.
  * Not read: files that are not text (archives, images, fonts, map tiles: the kinds of NOT_TEXT, and any file whose
    first bytes hold a zero byte), the lock file of the web packages (names of packages) and this file (it lists the
    words).

Run: .venv/bin/python -I -m unittest discover -s pipeline/tests -p "test_persons_wording.py"
"""
import io
import os
import re
import subprocess
import tempfile
import tokenize
import unittest
import warnings
from unittest import mock

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))

WORDS = ("he", "him", "his", "himself", "she", "her", "hers", "herself")
# "[Tt]he" in a regular expression is the word "the": what follows a character class of two letters is the end of a word
WORD = re.compile(r"(?<!\[\w\w\])\b(?:" + "|".join(WORDS) + r")\b", re.I)

# the kinds of files that are not text; every other file is read, so that a new kind of text file is not skipped in silence
NOT_TEXT = {".gz", ".zip", ".png", ".jpg", ".jpeg", ".gif", ".webp", ".ico", ".pdf", ".woff", ".woff2", ".ttf", ".otf",
            ".pbf", ".pmtiles", ".mbtiles", ".xlsx", ".parquet"}
NOT_READ = {
    "web/package-lock.json": "names of packages, written by npm",
    "pipeline/tests/test_persons_wording.py": "this file lists the words",
}
# never part of the repository: left out when the files are walked without git, and checked in test_the_files_that_are_read
OUTSIDE = {".git", "node_modules", ".venv", "raw", ".cache", "__pycache__", "dist"}

# (file, a piece of the line, written as the line reads): why the line keeps the word
ALLOWED = {
    ("pipeline/tests/test_shared_text_runs.py", "He says that takes ships of up to"):
        "a made-up sentence about nobody, fed to the comparison of texts",
}

# what the data jobs write (the `paths` of the update-* workflows)
WRITTEN = ("data/", "pipeline/cache/", "pipeline/commodities/QA.md", "pipeline/freight/QA_routes.md", "web/public/changes.atom")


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
        files += [os.path.relpath(os.path.join(folder, n), ROOT).replace(os.sep, "/") for n in names if n not in OUTSIDE]
    return sorted(files)


def is_text(rel):
    return os.path.splitext(rel)[1].lower() not in NOT_TEXT and rel not in NOT_READ


def as_text(data):
    """The bytes of a file as text; None for a file that is not text, whatever its name says (a zero byte near its start)."""
    if b"\0" in data[:8000]:
        return None
    return data.decode("utf-8", errors="replace").replace("\r\n", "\n")


def plain(text):
    """The text as it reads: an escape written in a string is the character it stands for (a letter stays part of its
    word, a quotation mark ends one), an end of line or a tab written as an escape is a space, and the underscores of
    emphasis around a word are taken off."""
    text = re.sub(r"\\u([0-9a-fA-F]{4})", lambda m: chr(int(m.group(1), 16)), text)
    text = re.sub(r"\\[ntr]", " ", text)
    return re.sub(r"(?<!\w)(_{1,2})([A-Za-z]+)\1(?!\w)", r" \2 ", text)


def without_fields(text):
    """An f-string as one piece of source (a Python before 3.12 gives it whole): the same text without what stands between
    its braces, which is code. "{{" and "}}" are braces of the text; the ends of lines are kept, for the line numbers."""
    out, depth, i = [], 0, 0
    while i < len(text):
        c = text[i]
        if depth == 0 and text[i:i + 2] in ("{{", "}}"):
            out.append(c)
            i += 2
            continue
        if c == "{":
            depth += 1
        elif c == "}" and depth:
            depth -= 1
            out.append(" ")  # the words on the two sides of a field stay apart
        elif depth == 0 or c == "\n":
            out.append(c)
        i += 1
    return "".join(out)


def python_texts(source):
    """[(line number, text)] of the comments and of the strings of a Python source; the whole source, line by line, when
    it cannot be cut into tokens."""
    kinds = {tokenize.COMMENT, tokenize.STRING}
    for name in ("FSTRING_MIDDLE", "TSTRING_MIDDLE"):  # the text outside the braces of an f-string (from Python 3.12)
        if getattr(tokenize, name, None) is not None:
            kinds.add(getattr(tokenize, name))
    out = []
    try:
        for tok in tokenize.generate_tokens(io.StringIO(source).readline):
            if tok.type in kinds:
                text = tok.string
                if tok.type == tokenize.STRING and "f" in re.match(r"[A-Za-z]*", text).group(0).lower():
                    text = without_fields(text)
                out += [(tok.start[0] + k, part) for k, part in enumerate(text.split("\n"))]
    except (tokenize.TokenError, IndentationError, SyntaxError):
        return list(enumerate(source.split("\n"), 1))
    return out


def texts(rel, source):
    return python_texts(source) if rel.endswith(".py") else list(enumerate(source.split("\n"), 1))


def excused(rel, text):
    """The entries of ALLOWED that excuse a text of a file, or None: an entry excuses the words of its piece, no other
    word of the text."""
    keys = [(r, piece) for r, piece in ALLOWED if r == rel and piece in text]
    rest = text
    for _, piece in keys:
        rest = rest.replace(piece, " ")
    return keys if keys and not WORD.search(rest) else None


def findings(rel, source, used=None):
    """[(file, line number, the word, the text around it)] for one file. A text that entries of ALLOWED excuse is left
    out, and these entries are added to `used`."""
    out = []
    for n, text in texts(rel, source):
        text = plain(text)
        if not WORD.search(text):
            continue
        keys = excused(rel, text)
        if keys:
            if used is not None:
                used.update(keys)
            continue
        for m in WORD.finditer(text):
            out.append((rel, n, m.group(0), text[max(0, m.start() - 60):m.end() + 40].strip()))
    return out


def soft(found, stale):
    """(what fails, the entries of ALLOWED without a line that fail, what only warns). In the checks of a data update a
    word in a file that a data job writes only warns, and so does an entry of ALLOWED for such a file."""
    if os.environ.get("COVERAGE_CHECKS") != "warn":
        return found, stale, []
    return ([h for h in found if not h[0].startswith(WRITTEN)], {k for k in stale if not k[0].startswith(WRITTEN)},
            [h for h in found if h[0].startswith(WRITTEN)])


class Rule(unittest.TestCase):
    def test_the_words_are_found_as_words_and_nowhere_else(self):
        # mutations: the pattern without its word boundaries; a word taken out of WORDS; case looked at; an escape or the
        # underscores of emphasis left as written; the look-behind widened to any closing bracket
        for text in ("The owner tried the button himself.", "The owner tried it herself.", "as he did for the BLS", "by his decision",
                     "put to him", "Her answer", "HE decided", "she said so", "the files are hers", "he's the owner", "(his)", "left to him:",
                     "[1]His answer", "_he_ said", "__her__ answer", r"first line\nhis decision", r"a tab\the said", r"\u201cHe said"):
            self.assertTrue(findings("x.md", text), text)
        for text in ("the theme of the other chart", "there, where it is shown", "Hershey and Hessen", "ashes, this and that", "her0 and _his",
                     "The owner tried the button in person.", "they said so; the owner's word; themselves", "hectares (ha), helium", "ether",
                     "[Tt]he owner decided", "/[Ss]he[a-z]+/", r"fr\u00fcher and H\u00f6he", "früher and Höhe", "a_he_b and snake_his_case"):
            self.assertEqual(findings("x.md", text), [], text)

    def test_in_python_only_the_comments_and_the_strings_are_read(self):
        # mutations: every token read; the comments left out; the strings left out; the braces of an f-string read as text
        src = 'he = 1  # as he decided\nhis = f"the word of {x} is his word"\nx = """\nleft to him\n"""\n'
        self.assertEqual([(n, w) for _, n, w, _ in findings("x.py", src)], [(1, "he"), (2, "his"), (4, "him")])
        self.assertEqual(findings("x.py", "he = his + her\n"), [])
        # the names between the braces of an f-string are code, on every version of Python; doubled braces are text
        src = 'x = f"years {sorted(he)} of {her[0]:>{his}} and {{his}} word"\ny = rf"""{he}\n{\nher\n} him"""\n'
        self.assertEqual([(n, w) for _, n, w, _ in findings("x.py", src)], [(1, "his"), (5, "him")])
        self.assertEqual(without_fields('f"a {b} c {{d}} {e:{f}}"'), 'f"a   c {d}   "')
        whole = tokenize.TokenInfo(tokenize.STRING, 'f"years {he} late"', (1, 4), (1, 22), 'x = f"years {he} late"\n')
        with mock.patch.object(tokenize, "generate_tokens", return_value=iter([whole])):  # as a Python before 3.12 gives it
            self.assertEqual(python_texts("x"), [(1, 'f"years   late"')])
        # a source that the tokenizer cannot cut up is read whole, so that nothing slips through
        self.assertEqual([(n, w) for _, n, w, _ in findings("x.py", "def (:\n    he said\n")], [(2, "he")])

    def test_an_entry_of_the_allowed_lines_excuses_its_own_words_only(self):
        # mutations: an entry excuses the whole line; an entry excuses a line of another file
        rel, piece = next(iter(ALLOWED))
        used = set()
        self.assertEqual(findings(rel, f'a = ["{piece} 82,000 dwt"]\n', used), [])
        self.assertEqual(used, {(rel, piece)})
        self.assertEqual([w for _, _, w, _ in findings(rel, f'a = ["{piece} 82,000 dwt and he gave his answer"]\n')], ["He", "he", "his"])
        self.assertEqual([w for _, _, w, _ in findings("x.py", f'a = ["{piece} 82,000 dwt"]\n')], ["He"])

    def test_in_the_checks_of_a_data_update_a_word_in_a_file_the_jobs_write_only_warns(self):
        # mutations: every finding warns; no finding warns; the mode not read
        found = [("data/freight/portwatch/ports.json", 1, "He", "Yuan He Hai"), ("pipeline/cache/wpi_ports.csv", 7, "HE", "HE"),
                 ("NOTICE.md", 3, "his", "by his decision"), ("web/src/types.ts", 9, "her", "her")]
        stale = {("data/x.json", "piece"), ("NOTICE.md", "piece")}
        with mock.patch.dict(os.environ, {"COVERAGE_CHECKS": "warn"}):
            self.assertEqual(soft(found, stale), (found[2:], {("NOTICE.md", "piece")}, found[:2]))
        for mode in ("fail", ""):
            with mock.patch.dict(os.environ, {"COVERAGE_CHECKS": mode}):
                self.assertEqual(soft(found, stale), (found, stale, []))
        with mock.patch.dict(os.environ):
            os.environ.pop("COVERAGE_CHECKS", None)
            self.assertEqual(soft(found, stale), (found, stale, []))

    def test_the_files_that_are_read(self):
        # mutations: a kind of text file, the documents, the data or the site's sources left out of what is read; a file
        # that is not text read as text
        files = tracked()
        read = {f for f in files if is_text(f)}
        for f in ("PROGRESS.md", "NOTICE.md", "METHODOLOGY.md", "README.md", "docs/UPDATING.md", "LICENSE", "data/sources.json",
                  "data/freight/events.json", "data/infrastructure/lng.geojson", "data/_status/log.jsonl", "pipeline/cache/wpi_ports.csv",
                  "web/src/components/AboutDialog.tsx", "web/src/types.ts", "web/src/styles/app.css", "web/index.html",
                  "web/scripts/validate-data.mjs", "pipeline/common/status.py", ".github/workflows/ci.yml"):
            self.assertTrue(f in read, f"{f} is no longer read, or no longer there: name another file of its kind")
        for f in NOT_READ:
            self.assertTrue(f in files, f"{f} is not read, and is no longer in the repository: take it out of NOT_READ")
            self.assertFalse(f in read, f)
        self.assertGreater(len(read), 1000)
        self.assertFalse([f for f in read if f.split("/")[0] in OUTSIDE or "/node_modules/" in f])
        self.assertFalse([f for f in files if f.endswith((".png", ".gz", ".zip", ".pbf")) and is_text(f)])
        self.assertIsNone(as_text(b"\x89PNG\r\n\x1a\n\x00\x00\x00\rIHDR he"))
        self.assertEqual(as_text("as he said\r\nH\u00f6he".encode("utf-8")), "as he said\nH\u00f6he")

    def test_without_git_the_files_are_walked_and_what_is_outside_the_repository_is_left_out(self):
        # mutations: a folder of OUTSIDE walked; a file named as one of OUTSIDE listed (the `.git` file of a work tree)
        with tempfile.TemporaryDirectory() as tmp:
            for rel in ("a.md", ".git", "sub/d.txt", "node_modules/b.md", "sub/node_modules/b.md", "raw/c.md", ".venv/lib/e.py"):
                os.makedirs(os.path.dirname(os.path.join(tmp, rel)), exist_ok=True)
                with open(os.path.join(tmp, rel), "w", encoding="utf-8") as f:
                    f.write("as he said\n")
            with mock.patch.object(subprocess, "run", side_effect=OSError("no git")), mock.patch(f"{__name__}.ROOT", tmp):
                self.assertEqual(tracked(), ["a.md", "sub/d.txt"])

    def test_no_text_of_the_repository_writes_a_pronoun_for_a_person(self):
        found, used = [], set()
        for rel in tracked():
            if not is_text(rel):
                continue
            path = os.path.join(ROOT, rel)
            if os.path.islink(path) or not os.path.isfile(path):
                continue
            with open(path, "rb") as f:
                source = as_text(f.read())
            if source is None or not WORD.search(plain(source)):
                continue
            found += findings(rel, source, used)
        found, stale, warned = soft(found, set(ALLOWED) - used)
        for rel, n, w, _ in warned:
            warnings.warn(f"{rel}:{n}: [{w}] a word of the list of pronouns in a file that a data job writes")
        self.assertEqual(
            found, [],
            "a text writes a pronoun for a person whose pronouns the project does not know. Name the person again (\"the owner\", "
            "\"the owner's\", \"the visitor\", the name) or turn the sentence so that it needs no pronoun; a quotation of a source that "
            "must keep the word goes into ALLOWED of this test with its reason. So does a word that is no pronoun (a name that a "
            "source gives, such as Yuan He Hai or His Majesty's Revenue and Customs, the symbol He of helium, a language code): never "
            "reword a name that a source gives. Found:\n"
            + "\n".join(f"  {rel}:{n}: [{w}] ...{around}..." for rel, n, w, around in found[:40]))
        self.assertEqual(stale, set(), "an entry of ALLOWED matches no line any more: take it out")


if __name__ == "__main__":
    unittest.main()
