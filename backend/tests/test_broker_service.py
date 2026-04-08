from unittest.mock import MagicMock, patch

import pytest

from app.services.broker_service import BrokerService


@pytest.fixture
def mock_redis():
    with patch("app.services.broker_service.redis_client") as mock_r:
        mock_r.get.return_value = None
        mock_r.setex.return_value = True
        yield mock_r


@pytest.fixture
def mock_broker():
    return MagicMock()


@pytest.fixture
def service(mock_broker, mock_redis):
    return BrokerService(broker=mock_broker, user_id=1)


def test_get_cached_token_returns_none_when_empty(service, mock_redis):
    mock_redis.get.return_value = None
    token = service.get_cached_token()
    assert token is None


def test_get_cached_token_returns_token(service, mock_redis):
    mock_redis.get.return_value = "cached_token_abc"
    token = service.get_cached_token()
    assert token == "cached_token_abc"


def test_cache_token_stores_with_ttl(service, mock_redis):
    service.cache_token("new_token_abc", ttl_seconds=3600)
    mock_redis.setex.assert_called_once_with("broker_token:1", 3600, "new_token_abc")


def test_authenticate_caches_token(service, mock_broker, mock_redis):
    mock_broker.authenticate.return_value = "fresh_token"
    token = service.authenticate("request_token_xyz")
    assert token == "fresh_token"
    mock_redis.setex.assert_called_once()
    mock_broker.set_access_token.assert_called_once_with("fresh_token")


def test_is_authenticated_true(service, mock_redis):
    mock_redis.get.return_value = "some_token"
    assert service.is_authenticated() is True


def test_is_authenticated_false(service, mock_redis):
    mock_redis.get.return_value = None
    assert service.is_authenticated() is False
