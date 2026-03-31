"""Account management tools: get_account_info, get_device_info."""

from __future__ import annotations

from typing import Any

from mcp.server.fastmcp import FastMCP

from mullvad_mcp.cli import MullvadCLIError, run_mullvad
from mullvad_mcp.parsers import parse_account, parse_device_list


def register(mcp: FastMCP) -> None:
    """Register account management tools on the MCP server."""

    @mcp.tool()
    async def get_account_info() -> dict[str, Any]:
        """Get Mullvad account information.

        Returns:
            Dict with masked account number (last 4 digits visible),
            expiry date, and device name.
        """
        try:
            raw = await run_mullvad("account", "get")
            return parse_account(raw)
        except FileNotFoundError as e:
            return {"error": str(e)}
        except MullvadCLIError as e:
            return {"error": f"CLI error: {e.stderr}", "command": " ".join(e.command)}
        except TimeoutError as e:
            return {"error": str(e)}
        except Exception as e:
            return {"error": f"Unexpected error: {e}"}

    @mcp.tool()
    async def get_device_info() -> dict[str, Any]:
        """Get information about devices registered to the Mullvad account.

        Returns:
            Dict with a ``devices`` list of device names registered
            on the account.
        """
        try:
            raw = await run_mullvad("account", "list-devices")
            devices = parse_device_list(raw)
            return {"devices": devices, "device_count": len(devices)}
        except FileNotFoundError as e:
            return {"error": str(e)}
        except MullvadCLIError as e:
            return {"error": f"CLI error: {e.stderr}", "command": " ".join(e.command)}
        except TimeoutError as e:
            return {"error": str(e)}
        except Exception as e:
            return {"error": f"Unexpected error: {e}"}
