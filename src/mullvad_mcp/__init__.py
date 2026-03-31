"""MCP server for managing Mullvad VPN via the CLI."""

from enum import StrEnum

__version__ = "0.1.0"


class AntiCensorshipMode(StrEnum):
    AUTO = "auto"
    OFF = "off"
    WIREGUARD_PORT = "wireguard-port"
    UDP2TCP = "udp2tcp"
    SHADOWSOCKS = "shadowsocks"
    QUIC = "quic"
    LWO = "lwo"


class DnsBlockOption(StrEnum):
    ADS = "block-ads"
    TRACKERS = "block-trackers"
    MALWARE = "block-malware"
    ADULT_CONTENT = "block-adult-content"
    GAMBLING = "block-gambling"
    SOCIAL_MEDIA = "block-social-media"
