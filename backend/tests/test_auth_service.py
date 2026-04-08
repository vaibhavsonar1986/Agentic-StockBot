from app.services.auth_service import (
    create_access_token,
    create_refresh_token,
    create_trade_approval_token,
    decode_token,
    hash_password,
    verify_password,
)


def test_hash_and_verify_password():
    password = "my_secure_password"
    hashed = hash_password(password)
    assert hashed != password
    assert verify_password(password, hashed) is True
    assert verify_password("wrong_password", hashed) is False


def test_create_and_decode_access_token():
    token = create_access_token(user_id=42)
    payload = decode_token(token)
    assert payload["sub"] == "42"
    assert payload["type"] == "access"


def test_create_and_decode_refresh_token():
    token = create_refresh_token(user_id=42)
    payload = decode_token(token)
    assert payload["sub"] == "42"
    assert payload["type"] == "refresh"


def test_decode_invalid_token():
    payload = decode_token("invalid.token.here")
    assert payload is None


def test_create_trade_approval_token():
    token = create_trade_approval_token(trade_id=99, action="approve")
    payload = decode_token(token)
    assert payload["trade_id"] == 99
    assert payload["action"] == "approve"
    assert payload["type"] == "trade_approval"
