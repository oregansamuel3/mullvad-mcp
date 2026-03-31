"""Pure parsing functions for mullvad CLI text output.

Every function here takes a raw string and returns structured data.
No side effects, no CLI calls — designed for easy testing.
"""

from __future__ import annotations

import re
from typing import Any

# ---------------------------------------------------------------------------
# Generic helpers
# ---------------------------------------------------------------------------

_BOOL_TRUE = frozenset({"true", "on", "yes"})
_BOOL_FALSE = frozenset({"false", "off", "no"})


def parse_bool_value(val: str) -> bool | str:
    """Convert common boolean-ish strings to Python bools.

    Returns the original string if it doesn't match a known pattern.
    """
    lower = val.strip().lower()
    if lower in _BOOL_TRUE:
        return True
    if lower in _BOOL_FALSE:
        return False
    return val


def parse_key_value(raw: str) -> dict[str, Any]:
    """Parse colon-separated key-value lines into a dict.

    Keys are normalised to snake_case. Boolean-like values are coerced.
    Lines without a colon are silently skipped.
    """
    result: dict[str, Any] = {}
    for line in raw.splitlines():
        if ":" not in line:
            continue
        key, _, value = line.partition(":")
        key = _normalise_key(key.strip())
        value = value.strip()
        if not value:
            continue
        result[key] = parse_bool_value(value)
    return result


def _normalise_key(key: str) -> str:
    """Turn a human-readable key into a snake_case identifier."""
    return (
        key.lower()
        .replace(" ", "_")
        .replace("(", "")
        .replace(")", "")
        .replace("-", "_")
    )


# ---------------------------------------------------------------------------
# mullvad relay list
# ---------------------------------------------------------------------------

_COUNTRY_RE = re.compile(r"^(\S.+?)\s+\((\w+)\)\s*$")
_CITY_RE = re.compile(r"^\t(\S.+?)\s+\((\w+)\)\s+@\s+(.+)$")
_SERVER_RE = re.compile(
    r"^\t\t(\S+)\s+\(([^)]+)\)\s+-\s+hosted by\s+(.+?)\s+\(([^)]+)\)"
)


def parse_relay_list(raw: str) -> list[dict[str, Any]]:
    """Parse the hierarchical output of ``mullvad relay list``.

    Returns a list of country dicts, each containing a list of city dicts,
    each containing a list of server dicts.
    """
    countries: list[dict[str, Any]] = []
    current_country: dict[str, Any] | None = None
    current_city: dict[str, Any] | None = None

    for line in raw.splitlines():
        m = _COUNTRY_RE.match(line)
        if m:
            current_country = {
                "name": m.group(1),
                "code": m.group(2),
                "cities": [],
            }
            countries.append(current_country)
            current_city = None
            continue

        m = _CITY_RE.match(line)
        if m and current_country is not None:
            current_city = {
                "name": m.group(1),
                "code": m.group(2),
                "coordinates": m.group(3),
                "servers": [],
            }
            current_country["cities"].append(current_city)
            continue

        m = _SERVER_RE.match(line)
        if m and current_city is not None:
            hostname = m.group(1)
            current_city["servers"].append(
                {
                    "hostname": hostname,
                    "ips": m.group(2),
                    "provider": m.group(3),
                    "ownership": m.group(4),
                    "protocol": "wireguard" if "-wg-" in hostname else "openvpn",
                }
            )

    return countries


# ---------------------------------------------------------------------------
# mullvad relay get
# ---------------------------------------------------------------------------


def parse_relay_get(raw: str) -> dict[str, Any]:
    """Parse sectioned output of ``mullvad relay get``.

    Returns a dict with section names as keys, each mapping to a dict of
    key-value settings within that section.
    """
    result: dict[str, Any] = {}
    section = "general"

    for line in raw.splitlines():
        stripped = line.strip()
        if not stripped:
            continue
        if stripped.lower().endswith("constraints"):
            section = _normalise_key(
                stripped.lower().replace("constraints", "").strip()
            )
            result.setdefault(section, {})
            continue
        if ":" in stripped:
            key, _, value = stripped.partition(":")
            key = _normalise_key(key.strip())
            value = value.strip()
            result.setdefault(section, {})[key] = parse_bool_value(value)

    return result


# ---------------------------------------------------------------------------
# mullvad tunnel get
# ---------------------------------------------------------------------------


def parse_tunnel(raw: str) -> dict[str, Any]:
    """Parse ``mullvad tunnel get`` output."""
    result: dict[str, Any] = {}
    # Match lines with the pattern "    Key:                    Value"
    # The separator is a colon followed by spaces (at least 2).
    import re

    kv_re = re.compile(r"^\s+(.+?):\s{2,}(.+)$")
    for line in raw.splitlines():
        stripped = line.strip()
        if not stripped or stripped.endswith("options"):
            continue
        m = kv_re.match(line)
        if m:
            key = _normalise_key(m.group(1).strip())
            value = m.group(2).strip()
            result[key] = parse_bool_value(value)
        elif stripped.startswith("Created "):
            result["key_created"] = stripped.removeprefix("Created ").strip()
    return result


# ---------------------------------------------------------------------------
# mullvad dns get
# ---------------------------------------------------------------------------


def parse_dns(raw: str) -> dict[str, Any]:
    """Parse ``mullvad dns get`` output."""
    return parse_key_value(raw)


# ---------------------------------------------------------------------------
# mullvad lockdown-mode get
# ---------------------------------------------------------------------------


def parse_lockdown(raw: str) -> dict[str, bool]:
    """Parse ``mullvad lockdown-mode get`` output.

    Example input: ``Block traffic when the VPN is disconnected: off``
    """
    value = raw.split(":")[-1].strip().lower()
    return {"enabled": value == "on"}


# ---------------------------------------------------------------------------
# mullvad anti-censorship get
# ---------------------------------------------------------------------------


def parse_anti_censorship(raw: str) -> dict[str, Any]:
    """Parse ``mullvad anti-censorship get`` output."""
    return parse_key_value(raw)


# ---------------------------------------------------------------------------
# mullvad account get
# ---------------------------------------------------------------------------


def parse_account(raw: str) -> dict[str, Any]:
    """Parse ``mullvad account get`` output.

    The account number is masked for security — only the last 4 digits
    are shown.
    """
    data = parse_key_value(raw)
    account_key = "mullvad_account"
    if account_key in data and isinstance(data[account_key], str):
        num = data[account_key]
        data[account_key] = f"{'*' * (len(num) - 4)}{num[-4:]}" if len(num) > 4 else num
    return data


# ---------------------------------------------------------------------------
# mullvad account list-devices
# ---------------------------------------------------------------------------


def parse_device_list(raw: str) -> list[str]:
    """Parse ``mullvad account list-devices`` output.

    Skips the header line (``Devices on the account:``) and returns a list
    of device names.
    """
    lines = raw.strip().splitlines()
    devices: list[str] = []
    for line in lines:
        stripped = line.strip()
        if stripped and not stripped.startswith("Devices on"):
            devices.append(stripped)
    return devices
