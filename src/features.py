import ipaddress
from urllib.parse import *
import re

def parse_url(url: str):
    u = url.strip()
    if "://" not in u:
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

def _char_continuation_rate(url: str) -> float:
    if not url:
        return 0.0

    if "://" not in url:
        new_url = "http://" + url
        o = urlsplit(new_url)
    else:
        o = urlsplit(url)

    #i'm removing some parts of the url
    domain = o.netloc
    tmp = domain.split(".")
    needed_url = ""
    for i in tmp[1:-1]:
        needed_url = needed_url + "." + i

    needed_url = needed_url[1:]
    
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

def _letter_ratio(url: str) -> int:
    if url.startswith("www."):
        url = url[4:]
    return _number_of_letters(url) / len(url)

def _number_of_digits(url: str) -> int:
    if url.startswith("www."):
        url = url[4:]
    return sum(c.isdigit() for c in url)

def _digit_ratio(url: str) -> int:
    if url.startswith("www."):
        url = url[4:]
    return _number_of_digits(url) / len(url)


def _number_of_equals(url: str) -> int:
    return url.count("=")
def _number_of_Qmarks(url: str) -> int:
    return url.count("?")
def _number_of_Ampersand(url: str) -> int:
    return url.count("%")

def _special_char_ratio(url: str) -> float:
    if url.startswith("www."):
        url = url[4:]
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
#
def extract_features(url: str) -> dict:

    #url lenght
    url_lenght = len(url)

    o, host, new_url = parse_url(url)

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

    tld = _extract_tld
    #top level domain lenght
    tld_length = len(tld)

    #char continuation rate
    char_continuation_rate = _char_continuation_rate(url)

    #number of subdomains
    num_of_subdomains = _number_of_subdomains(host)

    # number of letters + letter ratio
    num_letters = _number_of_letters(url)
    letter_ratio = _letter_ratio(url)
    
    # number of digits + digit ratio
    num_digits = _number_of_digits(url)
    digit_ratio = _digit_ratio(url)
    
    # number of equals
    num_equals = _number_of_equals(url)
    
    # number of ampersand
    num_ampersand = _number_of_Ampersand(url)
    
    # number of question marks
    num_Qmarks = _number_of_Qmarks(url)
    
    # special char ratio
    special_char_ratio = _special_char_ratio(url)

    return {
        "url_len": url_lenght,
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
        "num_Qmarks": num_Qmarks,
        "num_Ampersand": num_ampersand,
        "special_char_ratio": special_char_ratio
    }