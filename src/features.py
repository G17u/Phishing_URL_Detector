import ipaddress
from urllib.parse import *
import re

# 500 discards roughly 120 urls, all phishing
# 1000 discards 19 url, all phishing
# --> I imagine that a long url is a usefull information for the model to detect a phishing url
MAX_LEN_URL = 3000

RAW_INVALID = re.compile(r'[\x00-\x20\x7f]')

DECODED_CONTROL = re.compile(r'[\x00-\x1f\x7f]')

class InvalidURLError(ValueError):
    pass

def _validate_url(url: str)-> str:
    url = url.strip()
    if not url:
        raise InvalidURLError("URL empty")
    if len(url)>MAX_LEN_URL:
        raise InvalidURLError("URL too long")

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
    url_no_scheme = p.netloc + p.path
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

    tmp = host.split(".")
    needed_url = ""
    if len(tmp) > 1:
        for i in tmp[:-1]:
            needed_url = needed_url + "." + i
        needed_url = needed_url[1:]
    else:
        needed_url = tmp[0]

    if not needed_url:
        return 0.0

    max_letters = max((len(m) for m in re.findall(r'[A-Za-z]+', needed_url)), default=0)
    max_digits = max((len(m) for m in re.findall(r'[0-9]+', needed_url)), default=0)
    max_special_chars = max((len(m) for m in re.findall(r'[^A-Za-z0-9]+', needed_url)), default=0)
    return (max_letters+max_digits+max_special_chars)/len(needed_url)

def _number_of_subdomains(host:str) -> int:
    return len(host.split("."))

def _number_of_letters(url: str) -> int:

    if url.startswith("www."):
        url = url[4:]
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
# number of subdomains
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

    # new_url is the whole url but without "https://" or analogous
    o, host, new_url = parse_url(url)

    #url length
    url_length = len(new_url)

    # this if is in case no scheme is present
    if "://" not in url:
        is_https = 0
    else:
        #is the protocoll https
        if o.scheme.lower() == "https":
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

    #number of subdomains
    num_of_subdomains = _number_of_subdomains(host)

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
        "num_of_subdomains": num_of_subdomains,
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