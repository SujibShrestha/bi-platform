import pytest
from fastapi import HTTPException

from app.services.auth import (
    current_user,
    hash_password,
    normalize_email,
    token_hash,
    valid_email,
    verify_password,
)


def test_password_hash_roundtrip():
    stored = hash_password("correct horse battery")
    assert stored.startswith("scrypt$")
    assert "correct horse battery" not in stored
    assert verify_password("correct horse battery", stored)
    assert not verify_password("wrong password", stored)


def test_password_rejects_unknown_hash_formats():
    assert not verify_password("anything", "")
    assert not verify_password("anything", "plaintext")
    assert not verify_password("anything", "scrypt$not-hex$00")


def test_token_hash_is_stable_and_hides_the_token():
    token = "secret-token"
    assert token_hash(token) == token_hash(token)
    assert token_hash(token) != token


def test_email_is_normalized_and_validated():
    assert normalize_email("  User@Example.COM ") == "user@example.com"
    assert valid_email("user@example.com")
    assert not valid_email("user@example")
    assert not valid_email("user example.com")
    assert not valid_email("")


def test_current_user_without_credentials_is_401():
    with pytest.raises(HTTPException) as caught:
        current_user(None)
    assert caught.value.status_code == 401
