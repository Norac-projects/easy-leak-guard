import queue
import re
import threading
import urllib.request

# Fixed anycast IPs. These stay reachable while the kill-switch is engaged
# (we explicitly allow them), so recovery detection keeps working no matter
# what the tunnel interface is called after it reconnects.
CLOUDFLARE_IPS = ["1.1.1.1", "1.0.0.1"]

IPV4_ENDPOINTS = [
    "https://1.1.1.1/cdn-cgi/trace",
    "https://1.0.0.1/cdn-cgi/trace",
    "https://api.ipify.org",
    "https://ipv4.icanhazip.com",
]
IPV6_ENDPOINTS = [
    "https://api6.ipify.org",
    "https://ipv6.icanhazip.com",
]

TRACE_IP = re.compile(r"^ip=([0-9a-fA-F.:]+)", re.MULTILINE)
IPV4_RE = re.compile(r"^\d{1,3}(?:\.\d{1,3}){3}$")


def _fetch(url: str, timeout: float) -> str:
    req = urllib.request.Request(url, headers={"User-Agent": "EasyLeakGuard/1.0"})
    with urllib.request.urlopen(req, timeout=timeout) as resp:
        return resp.read(512).decode(errors="replace").strip()


def _parse(body: str, want6: bool) -> str | None:
    m = TRACE_IP.search(body)
    candidate = m.group(1) if m else body.split("\n")[0].strip()
    if want6:
        return candidate if ":" in candidate else None
    return candidate if IPV4_RE.match(candidate) else None


def _race(urls: list[str], timeout: float, want6: bool) -> str | None:
    """First usable answer wins.

    Querying serially meant one dead endpoint added a full timeout to the
    detection delay - with a dropped tunnel that stacked up to four of them
    before the UI could be told anything.
    """
    results: queue.Queue = queue.Queue()

    def worker(url):
        try:
            results.put(_parse(_fetch(url, timeout), want6))
        except Exception:
            results.put(None)

    for url in urls:
        threading.Thread(target=worker, args=(url,), daemon=True).start()

    deadline = timeout + 0.5
    for _ in urls:
        try:
            ip = results.get(timeout=deadline)
        except queue.Empty:
            return None
        if ip:
            return ip
    return None


def public_ipv4(timeout: float = 2) -> str | None:
    return _race(IPV4_ENDPOINTS, timeout, want6=False)


def public_ipv6(timeout: float = 2) -> str | None:
    return _race(IPV6_ENDPOINTS, timeout, want6=True)
