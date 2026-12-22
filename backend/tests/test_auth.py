"""
Tests for Password Hashing and JWT Token Management.
"""
import pytest
from app.services.auth_service import hash_password, verify_password, create_access_token, decode_token


def test_password_hashing():
    """Test bcrypt hashing and verification."""
    password = "SuperSecretPassword123!"
    hashed = hash_password(password)

    assert hashed != password
    assert verify_password(password, hashed) is True
    assert verify_password("WrongPassword", hashed) is False


def test_jwt_token_generation_and_decoding():
    """Test JWT access token creation and payload decoding."""
    user_data = {"sub": "42", "email": "doctor@hospital.com", "role": "doctor"}
    token = create_access_token(user_data)

    assert isinstance(token, str)
    assert len(token) > 20

    decoded = decode_token(token)
    assert decoded is not None
    assert decoded.user_id == 42
    assert decoded.email == "doctor@hospital.com"
    assert decoded.role == "doctor"


def test_invalid_jwt_token():
    """Test decoding an invalid token returns None."""
    invalid_token = "invalid.token.payload"
    decoded = decode_token(invalid_token)
    assert decoded is None
