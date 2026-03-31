"""Status and diagnostics tools: get_status, check_leak."""

from __future__ import annotations

import json
from typing import Any

import httpx
from mcp.server.fastmcp import FastMCP

from mullvad_mcp.cli import MullvadCLIError, run_mullvad

_LEAK_CHECK_URL = "https://am.i.mullvad.net/json"
_LEAK_CHECK_TIMEOUT = 10.0


def register(mcp: FastMCP) -> None:
    """Register status and diagnostics tools on the MCP server."""

    @mcp.tool()
    async def get_status() -> dict[str, Any]:
        """Get current Mullvad VPN connection status.

        Returns:
            Dict with connection state, relay details, protocol, IP addresses,
            country, city, and whether traffic is locked down.
        """
        try:
            raw = await run_mullvad("status", "--json")
            return json.loads(raw)
        except FileNotFoundError as e:
            return {"error": str(e)}
        except MullvadCLIError as e:
            return {"error": f"CLI error: {e.stderr}", "command": " ".join(e.command)}
        except TimeoutError as e:
            return {"error": str(e)}
        except Exception as e:
            return {"error": f"Unexpected error: {e}"}

    @mcp.tool()
    async def check_leak() -> dict[str, Any]:
        """Check if your connection is protected by Mullvad VPN.

        Queries am.i.mullvad.net to verify whether traffic exits through
        a Mullvad server. Use this to confirm the VPN is working correctly.

        Returns:
            Dict with your visible IP, country, city, whether traffic exits
            through a Mullvad server, the exit hostname, and a leak_detected
            boolean (True means traffic is NOT going through Mullvad).
        """
        try:
            async with httpx.AsyncClient(timeout=_LEAK_CHECK_TIMEOUT) as client:
                resp = await client.get(_LEAK_CHECK_URL)
                resp.raise_for_status()
                data = resp.json()

            is_mullvad = data.get("mullvad_exit_ip", False)
            return {
                "ip": data.get("ip"),
                "country": data.get("country"),
                "city": data.get("city"),
                "is_mullvad_exit": is_mullvad,
                "exit_hostname": data.get("mullvad_exit_ip_hostname"),
                "leak_detected": not is_mullvad,
            }
        except httpx.HTTPStatusError as e:
            return {"error": f"Leak check HTTP error: {e.response.status_code}"}
        except httpx.RequestError as e:
            return {"error": f"Leak check request failed: {e}"}
        except Exception as e:
            return {"error": f"Unexpected error: {e}"}
