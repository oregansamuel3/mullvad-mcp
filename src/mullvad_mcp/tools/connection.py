"""Connection control tools: connect, disconnect, reconnect."""

from __future__ import annotations

import json
from typing import Any

from mcp.server.fastmcp import FastMCP

from mullvad_mcp.cli import MullvadCLIError, run_mullvad


async def _get_status() -> dict[str, Any]:
    """Fetch current VPN status as a parsed dict."""
    raw = await run_mullvad("status", "--json")
    return json.loads(raw)


def register(mcp: FastMCP) -> None:
    """Register connection control tools on the MCP server."""

    @mcp.tool()
    async def connect(
        country: str | None = None,
        city: str | None = None,
        hostname: str | None = None,
    ) -> dict[str, Any]:
        """Connect to Mullvad VPN.

        Optionally set the relay location before connecting. If no location
        parameters are provided, connects using the currently configured relay.

        Args:
            country: Two-letter country code (e.g. "se", "us").
            city: Three-letter city code (e.g. "got", "nyc").
            hostname: Specific server hostname (e.g. "se-got-wg-004").

        Returns:
            Current VPN status after the connect attempt, including
            connection state, relay hostname, country, city, and IP addresses.
        """
        try:
            if hostname:
                await run_mullvad("relay", "set", "location", hostname)
            elif country:
                args = ["relay", "set", "location", country]
                if city:
                    args.append(city)
                await run_mullvad(*args)

            await run_mullvad("connect", "--wait", timeout=30)
            return await _get_status()
        except FileNotFoundError as e:
            return {"error": str(e)}
        except MullvadCLIError as e:
            return {"error": f"CLI error: {e.stderr}", "command": " ".join(e.command)}
        except TimeoutError as e:
            return {"error": str(e)}
        except Exception as e:
            return {"error": f"Unexpected error: {e}"}

    @mcp.tool()
    async def disconnect() -> dict[str, Any]:
        """Disconnect from Mullvad VPN.

        Idempotent — returns current status even if already disconnected.

        Returns:
            Current VPN status after the disconnect attempt.
        """
        try:
            await run_mullvad("disconnect", "--wait", timeout=30)
            return await _get_status()
        except FileNotFoundError as e:
            return {"error": str(e)}
        except MullvadCLIError as e:
            return {"error": f"CLI error: {e.stderr}", "command": " ".join(e.command)}
        except TimeoutError as e:
            return {"error": str(e)}
        except Exception as e:
            return {"error": f"Unexpected error: {e}"}

    @mcp.tool()
    async def reconnect(
        country: str | None = None,
        city: str | None = None,
        hostname: str | None = None,
    ) -> dict[str, Any]:
        """Reconnect to Mullvad VPN.

        Disconnects and reconnects, optionally to a new relay location.

        Args:
            country: Two-letter country code (e.g. "se", "us").
            city: Three-letter city code (e.g. "got", "nyc").
            hostname: Specific server hostname (e.g. "se-got-wg-004").

        Returns:
            Current VPN status after the reconnect attempt.
        """
        try:
            if hostname:
                await run_mullvad("relay", "set", "location", hostname)
            elif country:
                args = ["relay", "set", "location", country]
                if city:
                    args.append(city)
                await run_mullvad(*args)

            await run_mullvad("reconnect", "--wait", timeout=30)
            return await _get_status()
        except FileNotFoundError as e:
            return {"error": str(e)}
        except MullvadCLIError as e:
            return {"error": f"CLI error: {e.stderr}", "command": " ".join(e.command)}
        except TimeoutError as e:
            return {"error": str(e)}
        except Exception as e:
            return {"error": f"Unexpected error: {e}"}
