"""The ONLY way the atlas talks to the U.S. Securities and Exchange Commission (decision of the owner, 24 November 2026).

    .venv/bin/python -I pipeline/companies/sec_get.py <url> [<url> ...]

- Hosts allowed: www.sec.gov and data.sec.gov, https only. Anything else is refused before any request.
- The contact that sec.gov asks automated readers to declare is read from the environment variable
  SEC_CONTACT_EMAIL, which the owner sets himself. It goes into the User-Agent header after a generic client name and
  NOWHERE else: it is never printed, never written to a file, never put in a URL. Without the variable nothing is
  fetched.
- One request at a time, at least 3 seconds after the END of the previous one (a stamp file keeps the time at which the
  last answer was read, across runs), far under the SEC's published limit. No retry inside a run. After a 403 or a 429 a
  stop file is written and every later run refuses to fetch: a person decides what happens next. The stop file is
  tested inside the lock, just before a request is sent, so a run that waited for the lock does not send its request
  after another run was refused.
- A redirect is never followed (the header that carries the contact would go with it to whatever host the answer
  names): a 3xx answer is recorded with its code and nothing is saved.
- The request asks for a gzip answer, as the SEC's page shows in its sample header, and a gzip body is decompressed
  before it is saved; any other body is saved as it is.
- The SEC does not allow botnets or automated tools to crawl the site: this program fetches the named documents only,
  one by one, and never a listing or a search.
- A path that robots.txt of the host disallows for every agent is refused. The file is fetched once per host and kept
  when the answer settles it: 200 (the file is read), 404 or 410 (there is no robots file). Any other answer (a redirect,
  a 5xx, no answer at all) is recorded, stops the run with its code and never counts as an answer: the next run asks again,
  except a 403 or a 429, which write the stop file and stop every later run, as on any address.
- A body that is cut short or corrupt (an incomplete read, a bad gzip stream) is recorded as a failed request (-1) and
  nothing is saved; the run goes on to the next address.
- Every response body is saved under raw/sec-edgar/ at the root of the repository (not tracked; file name: a hash of
  the URL) with a line in raw/sec-edgar/index.tsv (time, status, bytes, URL). A URL already in the cache with status
  200 is not fetched again. At most 700 requests are counted in the index; beyond it nothing is fetched until a person
  raises the figure.
Prints one line per URL: status, bytes, cache file. The response headers are not saved.
"""
import fcntl
import gzip
import hashlib
import http.client
import os
import sys
import time
import urllib.error
import urllib.parse
import urllib.request
import urllib.robotparser
import zlib

HERE = os.path.dirname(os.path.abspath(__file__))
CACHE = os.path.abspath(os.path.join(HERE, "..", "..", "raw", "sec-edgar"))
STAMP = os.path.join(CACHE, ".last_request")
STOP = os.path.join(CACHE, "STOPPED")
INDEX = os.path.join(CACHE, "index.tsv")
HOSTS = {"www.sec.gov", "data.sec.gov"}
PAUSE = 3.0  # seconds between two requests
MAX_REQUESTS = 700  # in all, counted in the index: beyond it nothing is fetched until a person raises the figure
LOCK = os.path.join(CACHE, ".lock")
CLIENT = "research-script/1.0"
STOPPED = -2  # fetch() sentinel: the stop file exists, nothing was sent
NO_ROBOTS = (404, 410)  # the answers that mean "this host has no robots file"
ROBOTS_ANSWERS = (200,) + NO_ROBOTS  # the only answers about robots.txt that are kept: any other is asked again at the next run (a 403 or a 429 stops for good)


class NoRedirect(urllib.request.HTTPRedirectHandler):
    """A redirect is never followed: the header that carries the contact would go with it, to whatever host the answer names.
    A 3xx answer is recorded with its code, as any answer that is not 200, and nothing is saved."""

    def redirect_request(self, req, fp, code, msg, headers, newurl):
        return None


OPENER = urllib.request.build_opener(NoRedirect)


def cache_path(url):
    return os.path.join(CACHE, hashlib.sha256(url.encode()).hexdigest()[:24])


def cached(url, statuses=None):
    """(status, path) of an earlier answer, or None; with `statuses`, only the answers with one of those codes count."""
    if not os.path.exists(INDEX):
        return None
    hit = None
    for line in open(INDEX, encoding="utf-8"):
        parts = line.rstrip("\n").split("\t")
        if len(parts) == 4 and parts[3] == url and (statuses is None or int(parts[1]) in statuses):
            hit = (int(parts[1]), cache_path(url))
    return hit


def wait_turn():
    try:
        last = float(open(STAMP).read().strip())
    except (OSError, ValueError):
        last = 0.0
    delay = PAUSE - (time.time() - last)
    if delay > 0:
        time.sleep(delay)
    with open(STAMP, "w") as f:
        f.write(str(time.time()))


def requests_made():
    try:
        return sum(1 for _ in open(INDEX, encoding="utf-8"))
    except OSError:
        return 0


def fetch(url, contact):
    """One request, never beside another one (a lock file serialises every run). Returns (status, body bytes)."""
    os.makedirs(CACHE, exist_ok=True)
    with open(LOCK, "w") as lock:
        fcntl.flock(lock, fcntl.LOCK_EX)
        if os.path.exists(STOP):
            return STOPPED, b""  # a run that held the lock was refused while this one waited: no request is sent
        if requests_made() >= MAX_REQUESTS:
            return 0, b""  # the budget of requests is spent
        wait_turn()
        req = urllib.request.Request(url, headers={"User-Agent": f"{CLIENT} {contact}", "Accept-Encoding": "gzip"})
        try:
            with OPENER.open(req, timeout=120) as r:
                body = r.read()
                if r.headers.get("Content-Encoding", "").lower() == "gzip" and body[:2] == b"\x1f\x8b":
                    body = gzip.decompress(body)
                return r.status, body
        except urllib.error.HTTPError as e:
            return e.code, b""
        except (urllib.error.URLError, TimeoutError, OSError, EOFError, gzip.BadGzipFile, http.client.HTTPException, zlib.error):
            return -1, b""  # no answer, or a body cut short or corrupt: recorded, not retried here, nothing saved
        finally:
            # the pause counts from the END of this request: the next one starts at least PAUSE seconds after it
            with open(STAMP, "w") as f:
                f.write(str(time.time()))


def record(url, status, body):
    os.makedirs(CACHE, exist_ok=True)
    if status == 200:
        with open(cache_path(url), "wb") as f:
            f.write(body)
    with open(INDEX, "a", encoding="utf-8") as f:
        f.write(f"{time.strftime('%Y-%m-%dT%H:%M:%SZ', time.gmtime())}\t{status}\t{len(body)}\t{url}\n")


def allowed_by_robots(url, contact):
    """(True or False, "") when the host's robots file settles the address; (None, why) when the run must stop."""
    host = urllib.parse.urlsplit(url).netloc
    robots = f"https://{host}/robots.txt"
    hit = cached(robots, ROBOTS_ANSWERS)
    if hit is None:
        status, body = fetch(robots, contact)
        if status == STOPPED:
            return None, "stop file"
        if status == 0:
            return None, "budget spent"
        record(robots, status, body)
        if status in (403, 429):
            open(STOP, "w").write(f"{status} on {robots}\n")
            return None, str(status)
        if status not in ROBOTS_ANSWERS:
            # a redirect, a 5xx or no answer is not "no robots file": the restriction stays on, and the next run asks again
            return None, f"the robots file answered {status}" if status > 0 else "the robots file did not answer"
        hit = (status, cache_path(robots))
    if hit[0] in NO_ROBOTS:
        return True, ""  # no robots file: nothing is disallowed
    rp = urllib.robotparser.RobotFileParser()
    rp.parse(open(hit[1], encoding="utf-8", errors="replace").read().splitlines())
    return rp.can_fetch("*", url), ""


def main(urls):
    contact = os.environ.get("SEC_CONTACT_EMAIL", "").strip()
    if not contact:
        print("SEC_CONTACT_EMAIL is not set: nothing fetched")
        return 2
    if "@" not in contact or any(c.isspace() for c in contact):
        print("SEC_CONTACT_EMAIL does not look like one address: nothing fetched")
        return 2
    os.makedirs(CACHE, exist_ok=True)
    rc = 0
    for url in urls:
        parts = urllib.parse.urlsplit(url)
        if parts.scheme != "https" or parts.netloc not in HOSTS:
            print(f"REFUSED (host not allowed)\t{url}")
            rc = 1
            continue
        if contact.lower() in url.lower():
            print("REFUSED (the contact may not be in a URL)")
            rc = 1
            continue
        if os.path.exists(STOP):
            print(f"STOPPED earlier ({open(STOP).read().strip()}): nothing fetched\t{url}")
            return 3
        hit = cached(url)
        if hit and hit[0] == 200:
            print(f"200 (cache)\t{os.path.getsize(hit[1])}\t{hit[1]}\t{url}")
            continue
        ok, why = allowed_by_robots(url, contact)
        if ok is None:
            print(f"STOPPED on robots.txt ({why}): no document is fetched in this run\t{url}")
            return 3
        if not ok:
            print(f"REFUSED (robots.txt disallows the path)\t{url}")
            rc = 1
            continue
        status, body = fetch(url, contact)
        if status == STOPPED:
            print(f"STOPPED earlier ({open(STOP).read().strip()}): nothing fetched\t{url}")
            return 3
        if status == 0:
            print(f"BUDGET SPENT ({MAX_REQUESTS} requests in the index): nothing fetched\t{url}")
            return 4
        record(url, status, body)
        if status in (403, 429):
            open(STOP, "w").write(f"{status} on {url}\n")
            print(f"{status}\t0\t-\t{url}\nSTOPPED: the SEC refused; no further request will be made")
            return 3
        print(f"{status}\t{len(body)}\t{cache_path(url) if status == 200 else '-'}\t{url}")
    return rc


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
