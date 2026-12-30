# the archive of CEPII BACI V202601, with the repository's own downloader and the same call as src_baci() of update_annual.py; no other file is touched
import os, sys, time
sys.path.insert(0, "pipeline")
from common import fetch
url = "https://www.cepii.fr/DATA_DOWNLOAD/baci/data/BACI_HS92_V202601.zip"
dest = os.path.join("raw", "baci", "BACI_HS92_V202601.zip")
t = time.time()
try:
    print(fetch.download(url, dest, kind="zip", min_bytes=500_000_000, resume=True, timeout=(20, 120)), "bytes in", round(time.time() - t), "s")
except fetch.FetchError as e:
    print("refused or failed:", e); sys.exit(1)
