"""Fictional deterministic IT policies for the learning lab."""
POLICIES = {
    "password_reset": "Use the corporate self-service password reset portal. Never share passwords or MFA codes.",
    "vpn": "Open an IT ticket if the VPN fails after restarting the client and checking connectivity.",
    "equipment": "Request replacement equipment through the approved IT service catalog.",
}

POLICY_ALIASES = {
    "forgot password": "password_reset",
    "reset my password": "password_reset",
    "vpn access": "vpn",
}

def lookup_policy(topic: str) -> str:
    """Return a company policy, resolving known aliases."""

    if not isinstance(topic, str) or not topic.strip():
        raise ValueError("Policy topic must be a non-empty string")

    normalized = topic.strip().lower()

    key = POLICY_ALIASES.get(
        normalized,
        normalized.replace(" ", "_")
    )

    return POLICIES.get(
        key,
        "Policy not found. Refer the question to the IT service desk."
    )