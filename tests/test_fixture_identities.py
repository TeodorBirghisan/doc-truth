import ipaddress
import re
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parent.parent
FIXTURES = sorted(
    path
    for base in (ROOT / "evals" / "cases", ROOT / "tests" / "golden")
    for path in base.rglob("*")
    if path.is_file()
)
TESTS = sorted(path for path in (ROOT / "tests").glob("*.py") if path != Path(__file__).resolve())
SCANNED = FIXTURES + TESTS

HOSTS = {"homeserver"}
USERS = {"ops", "root"}
TIME_ZONES = {"UTC", "Europe/Berlin", "Africa/Nairobi"}
ZONE_LABELS = {"UTC", "CEST", "EAT"}
TAILNET_RANGE = ipaddress.ip_network("100.64.0.0/10")

_IPV4 = re.compile(r"(?<![\d.])(\d{1,3}(?:\.\d{1,3}){3})(/\d{1,2})?(?![\d.])")
_IANA_ZONE = re.compile(
    r"\b(?:Africa|America|Antarctica|Asia|Atlantic|Australia|Europe|Indian|Pacific)/[A-Z][A-Za-z_]+"
)
_HOME = re.compile(r"/home/([A-Za-z0-9_-]+)")
_USER = re.compile(r"""\buser\s*=\s*["']([a-z_][a-z0-9_-]*)["']|running as user `([^`\n]+)`""")
_HOST = re.compile(r"""\bhost\s*=\s*["']([^"'\s]+)["']|report for `([^`\n]+)`""")
_ZONE = re.compile(r"""\btimezone\s*=\s*["']([^"']+)["']|time zone is (\S+) \(""")


def _text(path: Path) -> str:
    return path.read_text(encoding="utf-8", errors="ignore")


def _values(pattern: re.Pattern[str], text: str) -> list[str]:
    return [next(group for group in match.groups() if group) for match in pattern.finditer(text)]


@pytest.mark.parametrize("path", SCANNED, ids=lambda path: str(path.relative_to(ROOT)))
def test_a_tailnet_is_named_only_by_its_range(path: Path) -> None:
    for address, prefix in _IPV4.findall(_text(path)):
        ip = ipaddress.ip_address(address)
        if ip in TAILNET_RANGE:
            assert (address, prefix) == ("100.64.0.0", "/10"), (path, address)


@pytest.mark.parametrize("path", SCANNED, ids=lambda path: str(path.relative_to(ROOT)))
def test_only_the_made_up_time_zones_are_used(path: Path) -> None:
    text = _text(path)
    assert set(_IANA_ZONE.findall(text)) <= TIME_ZONES, path
    assert set(_values(_ZONE, text)) <= ZONE_LABELS | TIME_ZONES, path


@pytest.mark.parametrize("path", SCANNED, ids=lambda path: str(path.relative_to(ROOT)))
def test_only_the_made_up_user_and_host_are_used(path: Path) -> None:
    text = _text(path)
    assert set(_HOME.findall(text)) <= USERS, path
    assert set(_values(_USER, text)) <= USERS, path
    assert set(_values(_HOST, text)) <= HOSTS, path
