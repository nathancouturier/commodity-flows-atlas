"""The ONLY way the atlas talks to the EIA's programmatic interface (api.eia.gov, version 2).

    python pipeline/common/eia_api.py --dry-run <route> [<name>=<value> ...]

- Host allowed: api.eia.gov, https only, paths beginning v2/. Anything else is refused before any process starts.
- It calls the program curl, which names itself: on 22 December 2026 the edge of the host refused the client name
  of common/fetch.py and accepted curl. This module sends no client name of its own, and never another program's or
  a browser's. A refusal of curl by the host is recorded as a failure and is never worked around: no other client,
  no other name, no retry.
- The key is read from the environment variable EIA_API_KEY at the moment of a request and goes to curl in ONE
  line of a config given on standard input (the header X-Api-Key), NOWHERE else: never in an address, in an argument
  of the process, in the environment of the process, in a file, in a line printed or in the text of an error. When
  the variable is not set no key header is sent, and the interface then answers API_KEY_MISSING.
- One request at a time, at least PAUSE seconds after the END of the one before (kept across calls in the process).
  curl has MAX_TIME seconds for a request and CONNECT seconds to connect; the process is stopped after PROCESS_LIMIT.
- One retry, RETRY_WAIT seconds later, after a server fault (HTTP 5xx) or no answer. A refusal (HTTP 403, 429, any
  other 4xx, any 3xx) and a key error are never retried. A redirect is never followed: the header that carries the
  key would go with it.
- Nothing runs unless live() was called: the module is imported with no runner, and get() then raises. replay()
  gives a runner that serves saved answers of a folder and can never reach the network.
- One line is printed for each attempt: the route, the first row asked, and the status with the rows read or the
  reason of the failure. Never the config, never the query.

--dry-run prints the address and the config that would be sent, the key shown as <EIA_API_KEY>, and sends nothing.
Names of its values: frequency, data, start, end, offset, length; facets.<facet>=<value>,<value>;
sort=<column>:<direction>,<column>:<direction>. For instance:

    python pipeline/common/eia_api.py --dry-run v2/natural-gas/pri/fut/data frequency=daily data=value facets.series=RNGWHHD
"""
import glob
import json
import os
import re
import subprocess
import sys
import tempfile
import time

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))

from common import fetch  # noqa: E402

HOST = "api.eia.gov"
KEY_VARIABLE = "EIA_API_KEY"
# PAGE is the most rows the interface was seen to return in one answer (22 December 2026). Every other figure below
# is the atlas's own choice and NOT a limit that the EIA publishes: no page or answer read gives a figure for one.
PAGE = 5000
PAUSE = 6.0           # seconds between the end of a request and the start of the next
MAX_TIME = 120        # seconds curl has for one request
CONNECT = 20          # seconds curl has to connect
PROCESS_LIMIT = 150   # seconds after which the curl process is stopped
RETRY_WAIT = 30       # seconds before the one retry after a server fault or no answer
MAX_PAGES = 40        # a reading that would need more pages is refused
CURL_ARGS = ["curl", "-q", "--config", "-"]
MSG_KEY_MISSING = ("API_KEY_MISSING: the EIA interface received no key (repository secret EIA_API_KEY not set, empty "
                   "or not passed to the step)")
MSG_KEY_INVALID = "API_KEY_INVALID: the EIA interface refused the key of the repository secret EIA_API_KEY"
ACCESS_DENIED_NOTE = " (Access Denied page)"
MSG_NO_CURL = "curl is not installed"
MESSAGE_CHARS = 200   # no message of this module is longer
ERROR_TEXT_CHARS = 120  # what is kept of the error text of a refusal
ROUTE = re.compile(r"v2/[a-z0-9/-]+")
VALUE = re.compile(r"[A-Za-z0-9_.:-]+")
KEY_ERRORS = {"API_KEY_MISSING": MSG_KEY_MISSING, "API_KEY_INVALID": MSG_KEY_INVALID}

RUNNER = None     # set by live() or by a test; None: get() raises and nothing is started
_last_end = None  # the clock at the end of the last request of this process
_now = time.monotonic


def clean(text, chars=MESSAGE_CHARS):
    """The one function every message of this module passes through: the value of EIA_API_KEY, when set, is replaced
    by <key>, and the text is cut at MESSAGE_CHARS characters (`chars` None: not cut, for the lines of --dry-run, which
    show an address whole)."""
    text = str(text)
    key = os.environ.get(KEY_VARIABLE)
    if key:
        text = text.replace(key, "<key>")
    return text if chars is None else text[:chars]


def say(message, head="", chars=MESSAGE_CHARS):
    """Print one line: `head` (which route and which first row, never a value of the environment) and the message."""
    print(head + clean(message, chars), flush=True)


class EiaError(fetch.FetchError):
    """A request to the interface did not give rows: the readers catch it as any failed download."""

    def __init__(self, message):
        super().__init__(clean(message))


class EiaKeyError(EiaError):
    """The interface received no key or refused it, or the variable holds a value that cannot be sent. Never retried."""


class EiaRefused(EiaError):
    """The host refused the request (HTTP 403, 429, any other 4xx, any 3xx). Never retried, never worked around."""


class EiaUnavailable(EiaError):
    """A server fault or no answer, after the one retry; or no curl on the machine."""


class EiaAnswerError(EiaError):
    """An answer that is not what a reading expects: not JSON, no rows, a page cut short, a total that moved."""


def _value(name, value):
    value = str(value)
    if not VALUE.fullmatch(value):
        raise ValueError(clean(f"{name}: only letters, digits, _ - . and : are sent to the interface"))
    return value


def address(route, params):
    """https://api.eia.gov/<route>?<query>, the query in one fixed order: frequency, the data column, the facets
    ({facet: [values]}), start, end, the sort ([(column, direction)]), offset, length. A route that is not v2/... in
    small letters, or a value holding anything but letters, digits, _ - . and :, raises ValueError. There is no
    parameter for a key: an address never holds one."""
    if not isinstance(route, str) or not ROUTE.fullmatch(route):
        raise ValueError(clean("route: only v2/ and small letters, digits, / and - are asked"))
    unknown = sorted(set(params) - {"frequency", "data", "facets", "start", "end", "sort", "offset", "length"})
    if unknown:
        raise ValueError(clean("the interface is not asked with: " + ", ".join(unknown)))
    q = []
    if params.get("frequency") is not None:
        q.append("frequency=" + _value("frequency", params["frequency"]))
    if params.get("data") is not None:
        q.append("data[0]=" + _value("data", params["data"]))
    for facet, values in (params.get("facets") or {}).items():
        for v in values:
            q.append(f"facets[{_value('facet', facet)}][]=" + _value(facet, v))
    for name in ("start", "end"):
        if params.get(name) is not None:
            q.append(f"{name}=" + _value(name, params[name]))
    for i, (column, direction) in enumerate(params.get("sort") or []):
        q.append(f"sort[{i}][column]=" + _value("sort", column))
        q.append(f"sort[{i}][direction]=" + _value("sort", direction))
    for name in ("offset", "length"):
        if params.get(name) is not None:
            q.append(f"{name}=" + _value(name, params[name]))
    return f"https://{HOST}/{route}" + ("?" + "&".join(q) if q else "")


def echo(route, params):
    """The request as an answer of the interface repeats it: {"command", "params"}, the command "/<route>/", the data
    column and the sort as lists, offset and length as text."""
    out = {}
    if params.get("frequency") is not None:
        out["frequency"] = str(params["frequency"])
    if params.get("data") is not None:
        out["data"] = [str(params["data"])]
    if params.get("facets"):
        out["facets"] = {str(f): [str(v) for v in values] for f, values in params["facets"].items()}
    for name in ("start", "end"):
        if params.get(name) is not None:
            out[name] = str(params[name])
    if params.get("sort"):
        out["sort"] = [{"column": str(c), "direction": str(d)} for c, d in params["sort"]]
    for name in ("offset", "length"):
        if params.get(name) is not None:
            out[name] = str(params[name])
    return {"command": "/" + route + "/", "params": out}


def asked(url):
    """(route, params) of an address that address() built."""
    head = f"https://{HOST}/"
    if not url.startswith(head):
        raise LookupError("not an address of the interface")
    route, _, query = url[len(head):].partition("?")
    params, sort = {}, {}
    for part in query.split("&") if query else []:
        name, _, value = part.partition("=")
        m = re.fullmatch(r"facets\[([^\]]+)\]\[\]", name)
        s = re.fullmatch(r"sort\[(\d+)\]\[(column|direction)\]", name)
        if name == "data[0]":
            params["data"] = value
        elif m:
            params.setdefault("facets", {}).setdefault(m.group(1), []).append(value)
        elif s:
            sort.setdefault(int(s.group(1)), {})[s.group(2)] = value
        else:
            params[name] = value
    if sort:
        params["sort"] = [(sort[i].get("column"), sort[i].get("direction")) for i in sorted(sort)]
    return route, params


def usable_key(value):
    """The value of EIA_API_KEY as it may stand in the header line, or EiaKeyError: a quote, a backslash, a space,
    a control character or a character outside ASCII would change the config that curl reads."""
    if any(ch in '"\\ ' or ord(ch) < 33 or ord(ch) > 126 for ch in value):
        raise EiaKeyError(f"{KEY_VARIABLE} is not usable: unexpected characters")
    return value


def curl_config(url, out_path, key):
    """The text given to curl on standard input: quiet, the brackets of the address kept as they are, the body in
    `out_path`, the HTTP status on standard output, the two time limits and, ONLY when `key` is not empty, the header
    that carries it. No client name, no redirect followed, no retry by curl."""
    lines = ["silent", "show-error", "globoff", f'url = "{url}"', f'output = "{out_path}"', 'write-out = "%{http_code}"',
             f"max-time = {MAX_TIME}", f"connect-timeout = {CONNECT}"]
    if key:
        lines.append(f'header = "X-Api-Key: {usable_key(key)}"')
    return "\n".join(lines) + "\n"


def child_env():
    """The environment of a process this job starts: the parent's, without EIA_API_KEY."""
    return {k: v for k, v in os.environ.items() if k != KEY_VARIABLE}


def curl_run(url):
    """(status, body) of one request made by curl; the only function that starts a process. Status 0 means no
    answer, and the body is then the reason ("curl exit <code>", "process limit"); curl's own error text is never
    returned or printed. No curl on the machine raises EiaUnavailable at once."""
    if not url.startswith(f"https://{HOST}/v2/"):
        raise ValueError(clean(f"only https://{HOST}/v2/ is asked"))
    key = usable_key(os.environ.get(KEY_VARIABLE, ""))
    with tempfile.TemporaryDirectory() as tmp:
        out = os.path.join(tmp, "answer")
        try:
            done = subprocess.run(CURL_ARGS, input=curl_config(url, out, key), env=child_env(), timeout=PROCESS_LIMIT,
                                  capture_output=True, text=True)
        except FileNotFoundError:
            raise EiaUnavailable(MSG_NO_CURL) from None
        except subprocess.TimeoutExpired:
            return 0, "process limit"
        if done.returncode != 0:
            return 0, f"curl exit {done.returncode}"
        code = (done.stdout or "").strip()[-3:]
        if not code.isdigit():
            return 0, "no status"
        try:
            with open(out, encoding="utf-8", errors="replace") as fh:
                body = fh.read()
        except OSError:
            body = ""
        return int(code), body


def live():
    """Requests are made for real from now on. Called in one kind of place: the `if __name__ == "__main__":` block
    of a script that a job runs."""
    global RUNNER
    RUNNER = curl_run


def replay(folder):
    """A runner that serves the saved answers of `folder` and never asks the network: each *.json that is an object
    holding `request.command` and `request.params` answers the address that repeats them (any other file of the folder
    is ignored). An address that no file answers raises LookupError."""
    saved = []
    for path in sorted(glob.glob(os.path.join(folder, "*.json"))):
        try:
            with open(path, encoding="utf-8") as fh:
                body = fh.read()
            request = json.loads(body).get("request")
        except (OSError, ValueError, AttributeError):
            continue
        if isinstance(request, dict) and isinstance(request.get("command"), str) and isinstance(request.get("params"), dict):
            saved.append(({"command": request["command"], "params": request["params"]}, body))

    def runner(url):
        want = echo(*asked(url))
        for request, body in saved:
            if request == want:
                return 200, body
        raise LookupError(f"no saved answer for {want['command']} at offset {want['params'].get('offset')}")

    runner.answers = len(saved)
    return runner


def _wait(seconds):
    """Sleep until `seconds` have passed since the end of the last request of this process."""
    if _last_end is not None:
        left = seconds - (_now() - _last_end)
        if left > 0:
            time.sleep(left)


def _error_text(doc):
    """The `error` of a JSON answer when it is a text (the interface's HTTP 400 answers), else ""."""
    return doc["error"] if isinstance(doc, dict) and isinstance(doc.get("error"), str) else ""


def get(route, params):
    """The parsed answer of one request, or an EiaError. Prints one line for each attempt."""
    global _last_end
    if RUNNER is None:
        raise EiaError("live requests are off")
    url = address(route, params)
    where = f"{HOST}/{route}"
    head = f"  EIA {where} offset {params.get('offset', 0)}: "
    for attempt in (1, 2):
        _wait(PAUSE if attempt == 1 else RETRY_WAIT)
        try:
            status, body = RUNNER(url)
        except EiaError as e:
            say(e, head)
            raise
        finally:
            _last_end = _now()
        try:
            doc = json.loads(body) if status else None
        except ValueError:
            doc = None
        error = doc.get("error") if isinstance(doc, dict) else None
        try:
            if isinstance(error, dict) and error.get("code") in KEY_ERRORS:
                raise EiaKeyError(KEY_ERRORS[error["code"]])
            if status == 0 or 500 <= status <= 599:
                what = f"no answer ({body})" if status == 0 else f"HTTP {status}"
                if attempt == 1:
                    say(f"{what}, one more attempt in {RETRY_WAIT} s", head)
                    continue
                raise EiaUnavailable(f"no answer from {where} ({body}) after 2 attempts" if status == 0
                                     else f"HTTP {status} for {where} after 2 attempts")
            if status != 200:
                note = ""
                if body.lstrip().startswith("<"):
                    note = ACCESS_DENIED_NOTE
                elif _error_text(doc):
                    # the key is taken out before the cut: a text that repeated it across the cut would leave a part of it
                    note = ": " + clean(_error_text(doc), None)[:ERROR_TEXT_CHARS]
                if 300 <= status <= 499:
                    raise EiaRefused(f"HTTP {status} for {where}{note}")
                raise EiaAnswerError(f"HTTP {status} for {where}{note}")
            response = doc.get("response") if isinstance(doc, dict) else None
            if doc is None:
                raise EiaAnswerError(f"the answer of {where} is not JSON")
            if not isinstance(response, dict) or not isinstance(response.get("data"), list):
                raise EiaAnswerError(f"the answer of {where} has no rows object")
        except EiaError as e:
            say(e, head)
            raise
        say(f"HTTP 200, {len(response['data'])} rows of {response.get('total')}", head)
        return doc


def rows(route, params):
    """The rows of a reading, in the order of the interface, asked page by page (PAGE rows) until the total is
    reached. A page that holds fewer rows than are due, a total that changes between two pages, a total that is
    not a number or a reading of more than MAX_PAGES pages raise EiaAnswerError. A `warnings` list at the top of
    an answer never fails a reading: the interface sends one with every answer whose total exceeds its rows."""
    out, total = [], None
    for _ in range(MAX_PAGES):
        offset = len(out)
        response = get(route, {**params, "offset": offset, "length": PAGE})["response"]
        try:
            now = int(response.get("total"))
        except (TypeError, ValueError):
            raise EiaAnswerError(f"the total of {HOST}/{route} is not a number") from None
        if total is not None and now != total:
            raise EiaAnswerError(f"the total of {HOST}/{route} changed between two pages ({total}, then {now})")
        total = now
        if total > MAX_PAGES * PAGE:
            raise EiaAnswerError(f"{total} rows of {HOST}/{route} are more than {MAX_PAGES} pages")
        due = max(0, min(PAGE, total - offset))
        if len(response["data"]) != due:
            raise EiaAnswerError(f"{len(response['data'])} rows of {HOST}/{route} at offset {offset}, {due} were due")
        out += response["data"]
        if len(out) >= total:
            return out
    raise EiaAnswerError(f"the rows of {HOST}/{route} are more than {MAX_PAGES} pages")


def dry_run(args):
    """The lines of --dry-run: the address and the config that would be sent. Starts nothing."""
    route, params = args[0], {}
    for arg in args[1:]:
        name, _, value = arg.partition("=")
        if name.startswith("facets."):
            params.setdefault("facets", {})[name[len("facets."):]] = value.split(",")
        elif name == "sort":
            params["sort"] = [tuple(pair.split(":", 1)) if ":" in pair else (pair, "asc") for pair in value.split(",")]
        else:
            params[name] = value
    url = address(route, params)
    key = usable_key(os.environ.get(KEY_VARIABLE, ""))
    config = curl_config(url, "<a file in a temporary folder>", f"<{KEY_VARIABLE}>" if key else "")
    lines = [url, " ".join(CURL_ARGS) + ", with on standard input:"] + ["  " + line for line in config.splitlines()]
    if not key:
        lines.append(f"  (no key header: {KEY_VARIABLE} is not set)")
    return lines + ["nothing was sent"]


def main(argv):
    if len(argv) < 2 or argv[0] != "--dry-run":
        print("usage: eia_api.py --dry-run <route> [<name>=<value> ...]")
        return 1
    try:
        for line in dry_run(argv[1:]):
            say(line, chars=None)
    except (ValueError, EiaError) as e:
        say(str(e))
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
