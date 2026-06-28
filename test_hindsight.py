import os
import socket
socket.setdefaulttimeout(10)
_orig_getaddrinfo = socket.getaddrinfo
def _getaddrinfo_ipv4(host, port, family=0, type=0, proto=0, flags=0):
    return _orig_getaddrinfo(host, port, socket.AF_INET, type, proto, flags)
socket.getaddrinfo = _getaddrinfo_ipv4

from dotenv import load_dotenv
from hindsight_client import Hindsight
load_dotenv()

hs = Hindsight(
    base_url="https://api.hindsight.vectorize.io",
    api_key=os.getenv("HINDSIGHT_API_KEY")
)

print("Testing recall...")
result = hs.recall(bank_id="test", query="test")
print("Success:", result)
hs.close()