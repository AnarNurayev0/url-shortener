from app.settings import settings
import redis

redis_client = redis.Redis.from_url(settings.redis_url, decode_responses=True)

def redis_write(key: str, value: str, ttl: int = 3600) -> None:

    try:
        redis_client.set(key, value, ex=ttl)
    except redis.RedisError:
        pass

def redis_read(key: str) -> None:

    try:
        return redis_client.get(key)
    except redis.RedisError:
        return None

def redis_delete(keys: list[str] | str) -> None:

    if not keys:
        return 

    try:
        if isinstance(keys, str):
            redis_client.delete(keys)
        else:
            redis_client.delete(*keys)
    except redis.RedisError:
        pass