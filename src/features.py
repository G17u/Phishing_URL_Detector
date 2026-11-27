import ipaddress
from urllib.parse import *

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
       
# FEATURES
#
# url lenght
# is https
# tld lenght
# domain lenght
# 
#
#
#
#
#
def extract_features(url: str) -> dict:

#url lenght
    url_lenght = len(url)

    

    # this if is here so urlsplit function operates correctly
    if "://" not in url:
        new_url = "http://" + url
        is_https = None
        o = urlsplit(new_url)
    else:
#is the protocoll https
        o = urlsplit(url)
        if o.scheme.lower() == "https":
            is_https = 1
        else:
            is_https = 0


#domain name
    domain = o.netloc
#domain lenght
    domain_lenght = len(domain)

#is domain an IP address
    is_domain_ip = _is_ip(domain)

#top level domain
    tld = _extract_tld
#top level domain lenght
    tld_length = len(tld)
        



    
    pass