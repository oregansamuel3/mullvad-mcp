"""Centralised subprocess wrapper for all mullvad CLI interactions.

No other module should call subprocess directly — all CLI access goes
through ``run_mullvad``.
"""

from __future__ import annotations

import asyncio
import os
import shutil

_MULLVAD_PATH: str | None = os.environ.get(
    "MULLVAD_CLI_PATH", shutil.which("mullvad")
)
DEFAULT_TIMEOUT: int = int(os.environ.get("MULLVAD_CLI_TIMEOUT", "10"))


class MullvadCLIError(Exception):
    """Raised when the mullvad CLI returns a non-zero exit code."""

    def __init__(self, returncode: int, stderr: str, command: list[str]) -> None:
        self.returncode = returncode
        self.stderr = stderr
        self.command = command
        super().__init__(
            f"mullvad {' '.join(command)} failed (rc={returncode}): {stderr}"
        )


def _get_cli_path() -> str:
    """Resolve the mullvad binary path, raising FileNotFoundError if missing."""
    path = _MULLVAD_PATH
    if path is None:
        raise FileNotFoundError(
            "Mullvad CLI not found. Ensure the Mullvad app is installed "
            "and 'mullvad' is in your PATH."
        )
    return path


async def run_mullvad(*args: str, timeout: int | None = None) -> str:
    """Run a mullvad CLI command and return its stdout as a stripped string.

    Args:
        *args: Arguments to pass to the mullvad binary
            (e.g. ``"status", "--json"``).
        timeout: Command timeout in seconds. Defaults to
            ``MULLVAD_CLI_TIMEOUT`` env var or 10s.

    Returns:
        The stripped stdout output of the command.

    Raises:
        FileNotFoundError: If the mullvad binary cannot be found.
        MullvadCLIError: If the command exits with a non-zero return code.
        TimeoutError: If the command exceeds the timeout.
    """
    cli_path = _get_cli_path()
    effective_timeout = timeout or DEFAULT_TIMEOUT

    proc = await asyncio.create_subprocess_exec(
        cli_path,
        *args,
        stdout=asyncio.subprocess.PIPE,
        stderr=asyncio.subprocess.PIPE,
    )

    try:
        stdout_bytes, stderr_bytes = await asyncio.wait_for(
            proc.communicate(),
            timeout=effective_timeout,
        )
    except asyncio.TimeoutError:
        proc.kill()
        await proc.wait()
        raise TimeoutError(
            f"mullvad {' '.join(args)} timed out after {effective_timeout}s"
        )

    if proc.returncode != 0:
        raise MullvadCLIError(
            proc.returncode,
            stderr_bytes.decode().strip(),
            list(args),
        )

    return stdout_bytes.decode().strip()
