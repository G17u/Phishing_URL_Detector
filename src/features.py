import ipaddress
from urllib.parse import urlsplit, unquote
import re

from src.exceptions import *

# 500 discards roughly 120 urls, all phishing
# 1000 discards 19 url, all phishing
# with 3000 i discard 8 urls, all phishing from the dataset
# --> I imagine that a long url is a usefull information for the model to detect a phishing url
MAX_LEN_URL = 3000

RAW_INVALID = re.compile(r'[\x00-\x20\x7f]')

DECODED_CONTROL = re.compile(r'[\x00-\x1f\x7f]')



def _validate_url(url: str)-> str:
    url = url.strip()
    if not url:
        raise InvalidURLError("URL empty")
    if len(url)>MAX_LEN_URL:
        raise URLTooLongError("URL too long")

    m = RAW_INVALID.search(url)
    if m:
        raise InvalidURLError("URL contains invalid characters")

    #check for encoded invalid characters
    decoded = url
    for _ in range(3):
        new = unquote(decoded)
        if new == decoded:
            break
        decoded = new
        m = DECODED_CONTROL.search(decoded)
        if m:
            raise InvalidURLError("URL contains invalid characters")

    try:
        p = urlsplit(url if re.match(r"[a-zA-Z][a-zA-Z0-9+.-]*://", url) else "http://" + url)
        #forcing port and hostname validation
        _ = p.port
        _ = p.hostname
    except ValueError as e:
        raise InvalidURLError("URL malformed") from e

    if not p.hostname:
        raise InvalidURLError("URL doesn't contain a hostname")

    if(p.scheme != "http" and p.scheme != "https"):
        raise InvalidURLError("URL has invalid scheme")

    return url


def parse_url(url: str):
    u = url.strip()
    if not re.match(r"[a-zA-Z][a-zA-Z0-9+.-]*://", u):
        u = "http://" + u

    p = urlsplit(u)

    host = p.hostname or ""
    if host.startswith("www."):
        host = host[4:]

    # all the url without https or http
    url_no_scheme = p.netloc.lower() + p.path
    if p.query:
        url_no_scheme += "?" + p.query
    if p.fragment:
        url_no_scheme += "#" + p.fragment

    if url_no_scheme.startswith("www."):
        url_no_scheme = url_no_scheme[4:]

    return p, host, url_no_scheme

def _is_ip(host: str) -> int:

    try:
        ipaddress.ip_address(host)
        return 1
    except ValueError:
        return 0

# ------------------------------------------------------------------------------

# Always call this function before calculating features

def prepare_url(url: str) -> tuple:

    url = _validate_url(url)

    # new_url is the whole url but without "https://" or "http://"
    o, host, new_url = parse_url(url)
    return o, host, new_url


def url_len(o, host, new_url: str):
    return len(new_url)

def is_https(o, host, new_url: str):
    if o.scheme == "https":
        return 1
    else:
        return 0

def is_domain_ip(o, host, new_url: str) -> int:

    try:
        ipaddress.ip_address(host)
        return 1
    except ValueError:
        return 0

def domain_len(o, host, new_url: str):
    return len(host)

def tld_len(o, host, new_url: str):
    if(_is_ip(host) or host == "" or host.find(".") == -1):
        tld = ""
    else:
        tld = host.rsplit(".")[-1]
    return len(tld)

def char_continuation_rate(o, host, new_url: str) -> float:

    needed_url = host.strip(".")

    if not needed_url:
        return 0.0

    max_letters = max((len(m) for m in re.findall(r'[A-Za-z]+', needed_url)), default=0)
    max_digits = max((len(m) for m in re.findall(r'[0-9]+', needed_url)), default=0)
    max_special_chars = max((len(m) for m in re.findall(r'[^A-Za-z0-9]+', needed_url)), default=0)
    return (max_letters+max_digits+max_special_chars)/len(needed_url)

def num_of_labels(o, host, new_url: str) -> int:
    return len(host.split("."))

def num_letters(o, host, new_url: str) -> int:
    return sum(c.isalpha() for c in new_url)

def letter_ratio(o, host, new_url: str) -> float:
    if not new_url:
        return 0
    return num_letters(o, host, new_url) / len(new_url)

def num_digits(o, host, new_url: str) -> int:
    return sum(c.isdigit() for c in new_url)

def digit_ratio(o, host, new_url: str) -> float:
    if not new_url:
        return 0
    return num_digits(o, host, new_url) / len(new_url)

def num_equals(o, host, new_url: str) -> int:
    return new_url.count("=")

def num_qmarks(o, host, new_url: str) -> int:
    return new_url.count("?")

def num_ampersand(o, host, new_url: str) -> int:
    return new_url.count("&")

def num_at(o, host, new_url: str) -> int:
    return new_url.count("@")

def special_char_ratio(o, host, new_url: str) -> float:
    if not new_url:
        return 0
    return (len(new_url) - num_digits(o, host, new_url) - num_letters(o, host, new_url)) / len(new_url)