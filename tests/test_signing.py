"""Tester för signing.py – den fristående signaturmodulen."""

from __future__ import annotations

import time

from custom_components.innebandy import signing


def test_sha256_hex_empty_string():
    assert signing.sha256_hex("") == (
        "e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855"
    )


def test_sign_message_known_vector():
    """Förberäknad golden-vector: HMAC-SHA256 av
    'GET\\n/v2/api/public/venues/222222\\n1700000000000\\nnonce-1\\n'
    + sha256hex('') med nyckeln 'ss-key'."""
    signature = signing.sign_message(
        method="GET",
        path="/v2/api/public/venues/222222",
        timestamp=1700000000000,
        nonce="nonce-1",
        body="",
        session_secret="ss-key",
    )
    assert signature == (
        "73bb8cbe2c379bfe9fa68a12228f66608a2ab0a85ed6d3d4afc8182bd69a08db"
    )


def test_sign_message_includes_body_hash():
    """Ändrad body (samma längd) måste ge en annan signatur."""
    base = {
        "method": "POST",
        "path": "/v2/api/public/search",
        "timestamp": 1700000000000,
        "nonce": "nonce-1",
        "session_secret": "ss-key",
    }
    sig_a = signing.sign_message(body='{"a":1}', **base)
    sig_b = signing.sign_message(body='{"a":2}', **base)
    assert sig_a != sig_b


def test_build_signed_headers_deterministic():
    headers = signing.build_signed_headers(
        method="GET",
        path="/v2/api/public/venues/222222",
        body="",
        session_secret="ss-key",
        clock_offset_ms=0,
        timestamp=1700000000000,
        nonce="nonce-1",
    )
    assert headers == {
        "X-Signature": (
            "73bb8cbe2c379bfe9fa68a12228f66608a2ab0a85ed6d3d4afc8182bd69a08db"
        ),
        "X-Timestamp": "1700000000000",
        "X-Nonce": "nonce-1",
    }


def test_build_signed_headers_applies_clock_offset():
    headers = signing.build_signed_headers(
        method="GET",
        path="/x",
        body="",
        session_secret="k",
        clock_offset_ms=1234,
        nonce="n",
    )
    expected = str(int(time.time() * 1000) + 1234)
    assert abs(int(headers["X-Timestamp"]) - int(expected)) <= 50


def test_extract_session():
    now_ms = int(time.time() * 1000)
    secret, offset, verified = signing.extract_session(
        {"ss": "abc=", "st": now_ms + 7000, "vf": True}
    )
    assert secret == "abc="
    assert verified is True
    assert 6500 <= offset <= 7500
