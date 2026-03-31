"""Settings tools: get_settings and setters for killswitch, DAITA, multihop, DNS, protocol, obfuscation."""

from __future__ import annotations

import asyncio
from typing import Any

from mcp.server.fastmcp import FastMCP

from mullvad_mcp.cli import MullvadCLIError, run_mullvad
from mullvad_mcp.parsers import (
    parse_anti_censorship,
    parse_dns,
    parse_lockdown,
    parse_relay_get,
    parse_tunnel,
)


def register(mcp: FastMCP) -> None:
    """Register settings tools on the MCP server."""

    @mcp.tool()
    async def get_settings() -> dict[str, Any]:
        """Get all current Mullvad VPN settings as a structured object.

        Returns:
            Dict with keys: ``killswitch``, ``dns``, ``tunnel``, ``relay``,
            and ``anti_censorship``, each containing the relevant settings.
        """
        try:
            lockdown_raw, dns_raw, tunnel_raw, relay_raw, ac_raw = (
                await asyncio.gather(
                    run_mullvad("lockdown-mode", "get"),
                    run_mullvad("dns", "get"),
                    run_mullvad("tunnel", "get"),
                    run_mullvad("relay", "get"),
                    run_mullvad("anti-censorship", "get"),
                )
            )
            return {
                "killswitch": parse_lockdown(lockdown_raw),
                "dns": parse_dns(dns_raw),
                "tunnel": parse_tunnel(tunnel_raw),
                "relay": parse_relay_get(relay_raw),
                "anti_censorship": parse_anti_censorship(ac_raw),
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
    async def set_killswitch(enabled: bool) -> dict[str, Any]:
        """Enable or disable the kill switch (lockdown mode).

        When enabled, all network traffic is blocked unless the VPN is connected.

        Args:
            enabled: True to enable, False to disable.

        Returns:
            Dict with ``enabled`` boolean confirming the new state.
        """
        try:
            state = "on" if enabled else "off"
            await run_mullvad("lockdown-mode", "set", state)
            raw = await run_mullvad("lockdown-mode", "get")
            return parse_lockdown(raw)
        except FileNotFoundError as e:
            return {"error": str(e)}
        except MullvadCLIError as e:
            return {"error": f"CLI error: {e.stderr}", "command": " ".join(e.command)}
        except TimeoutError as e:
            return {"error": str(e)}
        except Exception as e:
            return {"error": f"Unexpected error: {e}"}

    @mcp.tool()
    async def set_daita(enabled: bool) -> dict[str, Any]:
        """Enable or disable DAITA (Defence Against AI-guided Traffic Analysis).

        DAITA adds padding to WireGuard traffic to defeat traffic analysis.

        Args:
            enabled: True to enable, False to disable.

        Returns:
            Current tunnel settings after the change.
        """
        try:
            state = "on" if enabled else "off"
            await run_mullvad("tunnel", "set", "daita", state)
            raw = await run_mullvad("tunnel", "get")
            return parse_tunnel(raw)
        except FileNotFoundError as e:
            return {"error": str(e)}
        except MullvadCLIError as e:
            return {"error": f"CLI error: {e.stderr}", "command": " ".join(e.command)}
        except TimeoutError as e:
            return {"error": str(e)}
        except Exception as e:
            return {"error": f"Unexpected error: {e}"}

    @mcp.tool()
    async def set_multihop(
        enabled: bool,
        entry_country: str | None = None,
        entry_city: str | None = None,
    ) -> dict[str, Any]:
        """Enable or disable multihop (chained VPN connections).

        When enabled, traffic is routed through an entry server before
        reaching the exit server, adding an extra layer of privacy.

        Args:
            enabled: True to enable, False to disable.
            entry_country: Two-letter country code for the entry server.
            entry_city: Three-letter city code for the entry server.

        Returns:
            Current relay constraints after the change.
        """
        try:
            state = "on" if enabled else "off"
            await run_mullvad("relay", "set", "multihop", state)

            if enabled and entry_country:
                args = ["relay", "set", "entry", "location", entry_country]
                if entry_city:
                    args.append(entry_city)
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

    @mcp.tool()
    async def set_dns(
        mode: str = "default",
        servers: list[str] | None = None,
        block_ads: bool = False,
        block_trackers: bool = False,
        block_malware: bool = False,
        block_adult_content: bool = False,
        block_gambling: bool = False,
        block_social_media: bool = False,
    ) -> dict[str, Any]:
        """Configure DNS settings.

        Args:
            mode: "default" for Mullvad DNS (with optional blocking), or
                "custom" to use your own DNS servers.
            servers: List of DNS server IPs when mode is "custom".
            block_ads: Block ad domains (default DNS mode only).
            block_trackers: Block tracker domains (default DNS mode only).
            block_malware: Block malware domains (default DNS mode only).
            block_adult_content: Block adult content domains (default DNS mode only).
            block_gambling: Block gambling domains (default DNS mode only).
            block_social_media: Block social media domains (default DNS mode only).

        Returns:
            Current DNS settings after the change.
        """
        try:
            if mode == "custom" and servers:
                await run_mullvad("dns", "set", "custom", *servers)
            else:
                args = ["dns", "set", "default"]
                if block_ads:
                    args.append("--block-ads")
                if block_trackers:
                    args.append("--block-trackers")
                if block_malware:
                    args.append("--block-malware")
                if block_adult_content:
                    args.append("--block-adult-content")
                if block_gambling:
                    args.append("--block-gambling")
                if block_social_media:
                    args.append("--block-social-media")
                await run_mullvad(*args)

            raw = await run_mullvad("dns", "get")
            return parse_dns(raw)
        except FileNotFoundError as e:
            return {"error": str(e)}
        except MullvadCLIError as e:
            return {"error": f"CLI error: {e.stderr}", "command": " ".join(e.command)}
        except TimeoutError as e:
            return {"error": str(e)}
        except Exception as e:
            return {"error": f"Unexpected error: {e}"}

    @mcp.tool()
    async def set_protocol(
        quantum_resistant: str | None = None,
        ipv6: str | None = None,
    ) -> dict[str, Any]:
        """Configure WireGuard tunnel protocol options.

        Note: Mullvad CLI 2026.1 is WireGuard-only. This tool configures
        WireGuard-specific options like quantum resistance and IPv6.

        Args:
            quantum_resistant: Enable quantum-resistant key exchange
                ("on" or "off").
            ipv6: Enable IPv6 in the tunnel ("on" or "off").

        Returns:
            Current tunnel settings after the change.
        """
        try:
            if quantum_resistant:
                await run_mullvad(
                    "tunnel", "set", "quantum-resistant", quantum_resistant
                )
            if ipv6:
                await run_mullvad("tunnel", "set", "ipv6", ipv6)

            raw = await run_mullvad("tunnel", "get")
            return parse_tunnel(raw)
        except FileNotFoundError as e:
            return {"error": str(e)}
        except MullvadCLIError as e:
            return {"error": f"CLI error: {e.stderr}", "command": " ".join(e.command)}
        except TimeoutError as e:
            return {"error": str(e)}
        except Exception as e:
            return {"error": f"Unexpected error: {e}"}

    @mcp.tool()
    async def set_obfuscation(mode: str) -> dict[str, Any]:
        """Set anti-censorship / obfuscation mode.

        Controls how Mullvad disguises VPN traffic to bypass censorship.

        Args:
            mode: One of "auto", "off", "wireguard-port", "udp2tcp",
                "shadowsocks", "quic", or "lwo".

        Returns:
            Current anti-censorship settings after the change.
        """
        try:
            await run_mullvad("anti-censorship", "set", "mode", mode)
            raw = await run_mullvad("anti-censorship", "get")
            return parse_anti_censorship(raw)
        except FileNotFoundError as e:
            return {"error": str(e)}
        except MullvadCLIError as e:
            return {"error": f"CLI error: {e.stderr}", "command": " ".join(e.command)}
        except TimeoutError as e:
            return {"error": str(e)}
        except Exception as e:
            return {"error": f"Unexpected error: {e}"}
