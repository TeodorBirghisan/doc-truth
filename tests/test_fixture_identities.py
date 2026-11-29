import ipaddress
import re
import subprocess
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parent.parent


def _text_files() -> list[Path]:
    listing = subprocess.run(
        ["git", "-C", str(ROOT), "ls-files", "-z", "--cached", "--others", "--exclude-standard"],
        capture_output=True,
        check=False,
    )
    if listing.returncode != 0:
        raise RuntimeError(f"git ls-files failed: {listing.stderr.decode().strip()}")
    paths = []
    for name in set(listing.stdout.decode().split("\0")):
        path = ROOT / name
        if not name or path.is_symlink() or path == Path(__file__).resolve() or not path.is_file():
            continue
        try:
            path.read_text(encoding="utf-8")
        except UnicodeDecodeError:
            continue
        paths.append(path)
    return sorted(paths)


SCANNED = _text_files()

HOSTS = {"homeserver"}
USERS = {"ops", "root", "admin"}
TIME_ZONES = {"UTC", "Europe/Berlin", "Africa/Nairobi"}
ZONE_LABELS = {"UTC", "CET", "CEST", "EAT"}
EMAIL_DOMAINS = ("example.org", "example.com")
URL_HOSTS = {"host", "github.com"}
URL_USERS = {"user", "default", "git", "x-access-token"}
TAILNET_RANGE = ipaddress.ip_network("100.64.0.0/10")

_NAME = r"([A-Za-z_][A-Za-z0-9_.-]*)"
_IPV4 = re.compile(r"(?<!\d)(?<!\d\.)(\d{1,3}(?:\.\d{1,3}){3})(/\d{1,2})?(?!\.?\d)")
_TAILNET_V6 = re.compile(r"fd7a:115c:a1e0[0-9a-f:]*(/\d{1,3})?", re.IGNORECASE)
_IANA_ZONE = re.compile(
    r"\b(?:Africa|America|Antarctica|Asia|Atlantic|Australia|Europe|Indian|Pacific)/[A-Z][A-Za-z_]+"
)
_HOME = re.compile(r"(?:/home|/Users)/([A-Za-z0-9_.-]+)")
_USER = re.compile(
    rf"""["']?\buser["']?\s*[:=]\s*["']{_NAME}["']|\b(?:User|[A-Z0-9_]*USER|LOGNAME)={_NAME}"""
    rf"""|running as user `{_NAME}`""",
)
_HOST = re.compile(
    rf"""["']?\bhost(?:name)?["']?\s*[:=]\s*["']{_NAME}["']|(?:report for|from host) `{_NAME}`"""
    rf"""|^\s*\d{{4}}-\d\d-\d\dT[\d:.]+(?:[+-]\d\d:\d\d|Z) {_NAME} """
    rf"""|^\s*[A-Z][a-z]{{2}} [ \d]\d \d\d:\d\d:\d\d(?:\.\d+)? {_NAME} """,
    re.MULTILINE,
)
_YAML_KEY = re.compile(rf"^\s*(user|host|hostname):\s+{_NAME}\s*$", re.MULTILINE)
_AT = re.compile(r"(?<![\w.%+:=/-])(\w[\w.%+-]*)@([A-Za-z][\w-]{2,}(?:\.[\w-]+)*)")
_URL_USERINFO = re.compile(
    r"[a-z][a-z0-9+.-]*://([^/\s'\"`?#:@]+)(?::[^/\s'\"`?#]*)?@([^/:\s'\"`@?#\[\]]+)"
)
_ZONE = re.compile(
    r"""["']?\btimezone["']?\s*[:=]\s*["']([^"'\n]+)["']|time zone is (\S+) \("""
    r"""|\b\d\d:\d\d(?::\d\d)? ([A-Z]{3,5})\b|\b[A-Z0-9_]*TZ=["']?([A-Za-z][A-Za-z0-9_/+-]*)"""
)
_UNIT_SUFFIXES = (".service", ".timer", ".socket", ".target", ".path", ".mount")


def _allowed_domain(host: str) -> bool:
    return any(host == domain or host.endswith("." + domain) for domain in EMAIL_DOMAINS)


def _text(path: Path) -> str:
    return path.read_text(encoding="utf-8")


def _values(pattern: re.Pattern[str], text: str) -> set[str]:
    return {next(group for group in match.groups() if group) for match in pattern.finditer(text)}


def _id(path: Path) -> str:
    return str(path.relative_to(ROOT))


def test_the_scan_covers_the_fixtures_and_the_docs() -> None:
    scanned = {_id(path) for path in SCANNED}
    assert {
        "README.md",
        "tests/golden/evidence.md",
        "evals/cases/haystack/evidence.toml",
    } <= scanned


@pytest.mark.parametrize("path", SCANNED, ids=_id)
def test_a_tailnet_is_named_only_by_its_range(path: Path) -> None:
    text = _text(path)
    for address, prefix in _IPV4.findall(text):
        if ipaddress.ip_address(address) in TAILNET_RANGE:
            assert (address, prefix) == ("100.64.0.0", "/10"), (path, address)
    for match in _TAILNET_V6.finditer(text):
        assert match.group(0).lower() == "fd7a:115c:a1e0::/48", path


@pytest.mark.parametrize("path", SCANNED, ids=_id)
def test_only_the_made_up_time_zones_are_used(path: Path) -> None:
    text = _text(path)
    assert set(_IANA_ZONE.findall(text)) <= TIME_ZONES, path
    assert _values(_ZONE, text) <= ZONE_LABELS | TIME_ZONES, path


@pytest.mark.parametrize("path", SCANNED, ids=_id)
def test_only_the_made_up_user_and_host_are_used(path: Path) -> None:
    text = _text(path)
    assert set(_HOME.findall(text)) <= USERS, path
    assert _values(_USER, text) <= USERS, path
    assert _values(_HOST, text) <= HOSTS, path
    if path.suffix != ".py":
        for key, value in _YAML_KEY.findall(text):
            if key == "user":
                assert value in USERS, path
            else:
                label, _, domain = value.rstrip(".").partition(".")
                assert label in HOSTS and (not domain or _allowed_domain(domain)), path
    for user, host in _URL_USERINFO.findall(text):
        host = host.rstrip(".,;:)")
        assert host in HOSTS | URL_HOSTS or _allowed_domain(host), path
        assert user in USERS | URL_USERS or user.startswith("{"), path
    for user, host in _AT.findall(text):
        if host.endswith(_UNIT_SUFFIXES):
            continue
        if "." in host:
            assert _allowed_domain(host) or _id(path) == "CODE_OF_CONDUCT.md", path
        else:
            assert (user, host) in {(u, h) for u in USERS for h in HOSTS}, path
