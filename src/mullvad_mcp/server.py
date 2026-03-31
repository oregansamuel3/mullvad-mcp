"""MCP server entrypoint for Mullvad VPN control."""

from mcp.server.fastmcp import FastMCP

from mullvad_mcp import __version__
from mullvad_mcp.tools import account, connection, servers, settings, status

mcp = FastMCP(
    name="mullvad-mcp",
    instructions="MCP server for managing Mullvad VPN via the CLI",
)

connection.register(mcp)
status.register(mcp)
servers.register(mcp)
account.register(mcp)
settings.register(mcp)


def main() -> None:
    """Run the Mullvad MCP server (stdio transport)."""
    mcp.run()


if __name__ == "__main__":
    main()
