import redis
from app.core.config import settings

redis_url = settings.get("REDIS_URL")

if not redis_url:
    raise RuntimeError("REDIS_URL is not configured.")


redis_client = redis.Redis.from_url(
    redis_url,
    decode_responses=True,
    socket_connect_timeout=5,
    socket_timeout=5,
    health_check_interval=30,
)
