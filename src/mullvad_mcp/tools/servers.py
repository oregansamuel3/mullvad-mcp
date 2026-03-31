"""Server selection tools: list_countries, list_cities, list_servers, set_location."""

from __future__ import annotations

from typing import Any

from mcp.server.fastmcp import FastMCP

from mullvad_mcp.cli import MullvadCLIError, run_mullvad
from mullvad_mcp.parsers import parse_relay_get, parse_relay_list


def register(mcp: FastMCP) -> None:
    """Register server selection tools on the MCP server."""

    @mcp.tool()
    async def list_countries() -> dict[str, Any]:
        """List all available Mullvad VPN countries with server counts.

        Returns:
            Dict with a ``countries`` key containing a list of dicts,
            each with ``name``, ``code``, ``city_count``, and ``server_count``.
        """
        try:
            raw = await run_mullvad("relay", "list", timeout=15)
            countries = parse_relay_list(raw)
            return {
                "countries": [
                    {
                        "name": c["name"],
                        "code": c["code"],
                        "city_count": len(c["cities"]),
                        "server_count": sum(
                            len(city["servers"]) for city in c["cities"]
                        ),
                    }
                    for c in countries
                ]
            }
        except FileNotFoundError as e:
            return {"error": str(e)}
        except MullvadCLIError as e:
            return {"error": f"CLI error: {e.stderr}", "command": " ".join(e.command)}
        except TimeoutError as e:
            return {"error": str(e)}
        except Exception as e:
            return {"error": f"Unexpected error: {e}"}

    @mcp.tool()
    async def list_cities(country: str) -> dict[str, Any]:
        """List available cities for a given country.

        Args:
            country: Two-letter country code (e.g. "se", "us", "de").

        Returns:
            Dict with a ``cities`` key containing a list of dicts,
            each with ``name``, ``code``, ``coordinates``, and ``server_count``.
        """
        try:
            raw = await run_mullvad("relay", "list", timeout=15)
            countries = parse_relay_list(raw)

            for c in countries:
                if c["code"].lower() == country.lower():
                    return {
                        "country": c["name"],
                        "country_code": c["code"],
                        "cities": [
                            {
                                "name": city["name"],
                                "code": city["code"],
                                "coordinates": city["coordinates"],
                                "server_count": len(city["servers"]),
                            }
                            for city in c["cities"]
                        ],
                    }

            return {"error": f"Country '{country}' not found"}
        except FileNotFoundError as e:
            return {"error": str(e)}
        except MullvadCLIError as e:
            return {"error": f"CLI error: {e.stderr}", "command": " ".join(e.command)}
        except TimeoutError as e:
            return {"error": str(e)}
        except Exception as e:
            return {"error": f"Unexpected error: {e}"}

    @mcp.tool()
    async def list_servers(
        country: str | None = None,
        city: str | None = None,
        owned_only: bool = False,
    ) -> dict[str, Any]:
        """List available Mullvad VPN servers with optional filters.

        Args:
            country: Filter by two-letter country code (e.g. "se").
            city: Filter by three-letter city code (e.g. "got").
                Requires ``country`` to also be set.
            owned_only: If True, only show Mullvad-owned servers.

        Returns:
            Dict with a ``servers`` key containing a list of server dicts,
            each with ``hostname``, ``country``, ``city``, ``ips``,
            ``provider``, ``ownership``, and ``protocol``.
        """
        try:
            raw = await run_mullvad("relay", "list", timeout=15)
            all_countries = parse_relay_list(raw)
            servers: list[dict[str, Any]] = []

            for c in all_countries:
                if country and c["code"].lower() != country.lower():
                    continue
                for ct in c["cities"]:
                    if city and ct["code"].lower() != city.lower():
                        continue
                    for srv in ct["servers"]:
                        if owned_only and srv["ownership"] != "owned":
                            continue
                        servers.append(
                            {
                                "hostname": srv["hostname"],
                                "country": c["name"],
                                "country_code": c["code"],
                                "city": ct["name"],
                                "city_code": ct["code"],
                                "ips": srv["ips"],
                                "provider": srv["provider"],
                                "ownership": srv["ownership"],
                                "protocol": srv["protocol"],
                            }
                        )

            return {"servers": servers, "count": len(servers)}
        except FileNotFoundError as e:
            return {"error": str(e)}
        except MullvadCLIError as e:
            return {"error": f"CLI error: {e.stderr}", "command": " ".join(e.command)}
        except TimeoutError as e:
            return {"error": str(e)}
        except Exception as e:
            return {"error": f"Unexpected error: {e}"}

    @mcp.tool()
    async def set_location(
        country: str,
        city: str | None = None,
        hostname: str | None = None,
    ) -> dict[str, Any]:
        """Set preferred VPN connection location.

        Args:
            country: Two-letter country code (e.g. "se") or "any" for automatic.
            city: Three-letter city code (e.g. "got").
            hostname: Specific server hostname (e.g. "se-got-wg-004").

        Returns:
            Current relay constraints after the change.
        """
        try:
            args = ["relay", "set", "location"]
            if hostname:
                args.append(hostname)
            else:
                args.append(country)
                if city:
                    args.append(city)

            await run_mullvad(*args)
            raw = await run_mullvad("relay", "get")
            return parse_relay_get(raw)
        except FileNotFoundError as e:
            return {"error": str(e)}
        except MullvadCLIError as e:
            return {"error": f"CLI error: {e.stderr}", "command": " ".join(e.command)}
        except TimeoutError as e:
            return {"error": str(e)}
        except Exception as e:
            return {"error": f"Unexpected error: {e}"}
