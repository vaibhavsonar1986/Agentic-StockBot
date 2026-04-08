from app.broker.base import BrokerAdapter
from app.redis_client import redis_client

DEFAULT_TOKEN_TTL = 79200  # ~22 hours


class BrokerService:
    def __init__(self, broker: BrokerAdapter, user_id: int):
        self.broker = broker
        self.user_id = user_id
        self._token_key = f"broker_token:{user_id}"

    def get_cached_token(self) -> str | None:
        return redis_client.get(self._token_key)

    def cache_token(self, token: str, ttl_seconds: int = DEFAULT_TOKEN_TTL) -> None:
        redis_client.setex(self._token_key, ttl_seconds, token)

    def authenticate(self, request_token: str) -> str:
        access_token = self.broker.authenticate(request_token)
        self.cache_token(access_token)
        self.broker.set_access_token(access_token)
        return access_token

    def ensure_authenticated(self) -> bool:
        token = self.get_cached_token()
        if token:
            self.broker.set_access_token(token)
            return True
        return False

    def is_authenticated(self) -> bool:
        return self.get_cached_token() is not None

    def get_login_url(self) -> str:
        return self.broker.get_login_url()
