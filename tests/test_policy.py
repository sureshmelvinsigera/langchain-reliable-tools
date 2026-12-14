import pytest
from policy import lookup_policy

def test_known_policy():
    assert "self-service" in lookup_policy("password_reset")

def test_normalized_topic():
    assert lookup_policy(" Password Reset ") == lookup_policy("password_reset")

def test_unknown_policy_has_safe_fallback():
    assert "Policy not found" in lookup_policy("wire_transfer")

def test_password_alias():
    expected = lookup_policy("password_reset")
    actual = lookup_policy("forgot password")

    assert actual == expected

@pytest.mark.parametrize("topic", [
    "",
    "   ",
    123,
])

def test_invalid_policy_topic(topic):
    with pytest.raises(ValueError, match="non-empty string"):
        lookup_policy(topic)

def test_none_topic_raises_validation_error():
    with pytest.raises(ValueError, match="non-empty string"):
        lookup_policy(None)

@pytest.mark.parametrize(
    "alias, canonical",
    [
        ("forgot password", "password_reset"),
        ("reset my password", "password_reset"),
        ("vpn access", "vpn"),
        (" VPN ACCESS ", "vpn"),
    ],
)
def test_policy_aliases(alias, canonical):
    assert lookup_policy(alias) == lookup_policy(canonical)