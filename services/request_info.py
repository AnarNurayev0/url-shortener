from app.settings import settings
from fastapi import Request
import hashlib
import hmac

def get_client_ip(request: Request) -> str | None:

    if settings.trust_proxy:
        forwarded = request.headers.get("x-forwarded-for")
        if forwarded:
            return forwarded.split(",")[-1].strip()

    if request.client:
        return request.client.host
    
    return None


def hash_client_ip(ip: str) -> str:

    if not ip:
        return None
    
    key = settings.ip_hash_secret

    hex_signature = hmac.new(key.encode("utf-8"), ip.encode("utf-8"), hashlib.sha256).hexdigest()

    return hex_signature