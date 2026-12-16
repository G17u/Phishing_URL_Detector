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

def _extract_tld(domain: str) -> str:
    if(_is_ip(domain) or domain == "" or domain.find(".") == -1):
        return ""
    else:
        return domain.rsplit(".")[-1]

def _char_continuation_rate(host: str) -> float:

    needed_url = host.strip(".")

    if not needed_url:
        return 0.0

    max_letters = max((len(m) for m in re.findall(r'[A-Za-z]+', needed_url)), default=0)
    max_digits = max((len(m) for m in re.findall(r'[0-9]+', needed_url)), default=0)
    max_special_chars = max((len(m) for m in re.findall(r'[^A-Za-z0-9]+', needed_url)), default=0)
    return (max_letters+max_digits+max_special_chars)/len(needed_url)

def _number_of_labels(host:str) -> int:
    return len(host.split("."))

def _number_of_letters(url: str) -> int:
    return sum(c.isalpha() for c in url)

def _letter_ratio(url: str) -> float:
    if not url:
        return 0
    return _number_of_letters(url) / len(url)

def _number_of_digits(url: str) -> int:
    return sum(c.isdigit() for c in url)

def _digit_ratio(url: str) -> float:
    if not url:
        return 0
    return _number_of_digits(url) / len(url)


def _number_of_equals(url: str) -> int:
    return url.count("=")
def _number_of_Qmarks(url: str) -> int:
    return url.count("?")
def _number_of_Ampersand(url: str) -> int:
    return url.count("&")
def _number_of_At(url: str) -> int:
    return url.count("@")

def _special_char_ratio(url: str) -> float:
    if not url:
        return 0
    return (len(url) - _number_of_digits(url) - _number_of_letters(url)) / len(url)

# FEATURES
#
# url lenght
# is https
# is domain ip
# tld lenght
# domain lenght
# char continuation rate
# number of labels
# number of letters + letter ratio
# number of digits + digit ratio
# number of equals
# number of ampersand
# number of question marks
# special char ratio
# number of @
#
def extract_features(url: str) -> dict:

    url = _validate_url(url)

    # new_url is the whole url but without "https://" or "http://"
    o, host, new_url = parse_url(url)

    #url length
    url_length = len(new_url)

    # if the url didn't have a scheme, parse_url would add http, so is_https would still be 0
    #is the protocoll https
    if o.scheme == "https":
        is_https = 1
    else:
        is_https = 0

    #domain lenght
    domain_lenght = len(host)

    #is domain an IP address
    is_domain_ip = _is_ip(host)

    tld = _extract_tld(host)
    #top level domain lenght
    tld_length = len(tld)

    #char continuation rate
    char_continuation_rate = _char_continuation_rate(host)

    #number of labels
    num_of_labels = _number_of_labels(host)

    # number of letters + letter ratio
    num_letters = _number_of_letters(new_url)
    letter_ratio = _letter_ratio(new_url)
    
    # number of digits + digit ratio
    num_digits = _number_of_digits(new_url)
    digit_ratio = _digit_ratio(new_url)
    
    # number of equals
    num_equals = _number_of_equals(new_url)
    
    # number of ampersand
    num_ampersand = _number_of_Ampersand(new_url)
    
    # number of question marks
    num_Qmarks = _number_of_Qmarks(new_url)

    # number of @ symbols
    num_at = _number_of_At(new_url)
    
    # special char ratio
    special_char_ratio = _special_char_ratio(new_url)

    return {
        "url_len": url_length,
        "is_https": is_https,
        "is_domain_ip": is_domain_ip,
        "domain_len": domain_lenght,
        "tld_len": tld_length,
        "char_continuation_rate": char_continuation_rate,
        "num_of_labels": num_of_labels,
        "num_letters": num_letters,
        "letter_ratio": letter_ratio,
        "num_digits": num_digits,
        "digit_ratio": digit_ratio,
        "num_equals": num_equals,
        "num_qmarks": num_Qmarks,
        "num_ampersand": num_ampersand,
        "num_at": num_at,
        "special_char_ratio": special_char_ratio
    }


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