"""URL validation and SSRF protection utilities."""

from __future__ import annotations

import ipaddress
import socket
from urllib.parse import urlparse

from app.config import settings

BLOCKED_HOSTNAMES = {
    "localhost",
    "localhost.localdomain",
    "ip6-localhost",
    "ip6-loopback",
    "metadata.google.internal",
    "metadata",
}

BLOCKED_SUFFIXES = (".local", ".internal", ".localhost", ".lan", ".home", ".corp")


class URLSecurityError(ValueError):
    """Raised when a URL fails validation or SSRF security checks."""


def _is_public_ip(ip_str: str) -> bool:
    ip = ipaddress.ip_address(ip_str)
    if ip.is_private or ip.is_loopback or ip.is_link_local or ip.is_multicast or ip.is_reserved or ip.is_unspecified:
        return False
    return ip.is_global


def validate_public_url(raw_url: str, allow_private: bool | None = None) -> tuple[str, list[str]]:
    """
    Validate that raw_url is a well-formed HTTP/HTTPS URL pointing to a public IP.
    Returns (normalized_url, resolved_ips).
    Raises URLSecurityError on invalid or restricted targets.
    """
    if not raw_url or not isinstance(raw_url, str):
        raise URLSecurityError("URL must be a non-empty string.")

    candidate = raw_url.strip()
    if not candidate.startswith(("http://", "https://")):
        candidate = "https://" + candidate

    parsed = urlparse(candidate)
    if parsed.scheme not in ("http", "https"):
        raise URLSecurityError("Only HTTP and HTTPS protocols are allowed.")

    if not parsed.netloc or not parsed.hostname:
        raise URLSecurityError("Invalid URL: missing hostname.")

    if parsed.username or parsed.password:
        raise URLSecurityError("URLs containing embedded credentials are not permitted.")

    hostname = parsed.hostname.lower().strip(".")
    if not hostname:
        raise URLSecurityError("Invalid URL hostname.")

    allow_priv = settings.ALLOW_PRIVATE_NETWORKS if allow_private is None else allow_private

    if not allow_priv:
        if hostname in BLOCKED_HOSTNAMES or hostname.endswith(BLOCKED_SUFFIXES):
            raise URLSecurityError(f"Access to internal or local hostname '{hostname}' is blocked (SSRF protection).")

        # Direct IP literal check
        try:
            ip_obj = ipaddress.ip_address(hostname)
            if not _is_public_ip(str(ip_obj)):
                raise URLSecurityError(f"Access to non-public IP address '{hostname}' is blocked (SSRF protection).")
            return candidate, [str(ip_obj)]
        except ValueError:
            pass

    # DNS resolution check
    port = parsed.port or (443 if parsed.scheme == "https" else 80)
    try:
        addr_info = socket.getaddrinfo(hostname, port, type=socket.SOCK_STREAM)
    except socket.gaierror as exc:
        raise URLSecurityError(f"Could not resolve hostname '{hostname}': {exc}") from exc

    resolved_ips: list[str] = []
    for family, _, _, _, sockaddr in addr_info:
        ip_str = sockaddr[0]
        if ip_str not in resolved_ips:
            resolved_ips.append(ip_str)
        if not allow_priv and not _is_public_ip(ip_str):
            raise URLSecurityError(
                f"Hostname '{hostname}' resolved to restricted address '{ip_str}' (SSRF protection)."
            )

    if not resolved_ips:
        raise URLSecurityError(f"No IP addresses resolved for hostname '{hostname}'.")

    return candidate, resolved_ips


def validate_navigation_target(url: str, allow_private: bool | None = None) -> bool:
    """Validate intermediate redirect or subresource URL during browser navigation."""
    parsed = urlparse(url)
    if parsed.scheme in ("data", "blob", "about"):
        return True
    if parsed.scheme not in ("http", "https"):
        return False
    try:
        validate_public_url(url, allow_private=allow_private)
        return True
    except URLSecurityError:
        return False
