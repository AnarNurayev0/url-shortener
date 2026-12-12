from services.request_info import get_client_ip, hash_client_ip
from fastapi import HTTPException, Request, status
from services.redis import redis_client as r
import logging


logger = logging.getLogger(__name__)


def rate_limit(name: str, limit: int, window: int):
    def checker(request: Request) -> None:
        ip_hash = hash_client_ip(get_client_ip(request)) or "unknown"
        key = f"rl:{name}:{ip_hash}"

        try:
            count = r.incr(key)         
            if count == 1:
                r.expire(key, window) 

            if count > limit:
                retry_after = max(r.ttl(key), 1)
                raise HTTPException(
                    status_code=status.HTTP_429_TOO_MANY_REQUESTS,
                    detail="Too many requests",
                    headers={"Retry-After": str(retry_after)},
                )
        except HTTPException:
            raise                    
        except Exception:
            logger.exception("Rate limiter failed")

    return checker