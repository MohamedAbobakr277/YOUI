"""Start the local API using DNS over HTTPS for MongoDB SRV/TXT discovery."""
import os
import sys
from urllib.parse import parse_qsl, urlencode, urlsplit, urlunsplit

import dns.name
import dns.rdata
import httpx

from app.config.settings import get_settings


class DiscoveryError(ValueError):
    """A diagnostic safe to show without printing connection details."""


def lookup(client, name, record_type):
    response = client.get(
        "https://cloudflare-dns.com/dns-query",
        params={"name": name, "type": record_type},
        headers={"Accept": "application/dns-json"},
    )
    response.raise_for_status()
    data = response.json()
    if data["Status"] != 0:
        raise DiscoveryError(f"{dns.rdatatype.to_text(record_type)} lookup returned DNS status {data['Status']}")
    return [
        dns.rdata.from_text("IN", record_type, record["data"], origin=dns.name.root, relativize=False)
        for record in data.get("Answer", [])
        if record["type"] == record_type
    ]


def resolve_uri(uri):
    parsed = urlsplit(uri)
    if parsed.scheme != "mongodb+srv":
        return uri
    host = parsed.hostname
    domain = dns.name.from_text(host)
    parent = domain.parent() if len(domain.labels) > 3 else domain
    options = {k.lower(): v for k, v in parse_qsl(parsed.query)}
    service = options.pop("srvservicename", "mongodb")
    if int(options.pop("srvmaxhosts", "0")) != 0:
        raise DiscoveryError("This launcher requires the default srvMaxHosts=0")
    with httpx.Client(timeout=10) as client:
        records = lookup(client, f"_{service}._tcp.{host}", 33)
        if not records:
            raise DiscoveryError("No MongoDB servers found")
        seeds = []
        for record in records:
            target = record.target
            if target == parent or not target.is_subdomain(parent) or not record.port:
                raise DiscoveryError("Unexpected MongoDB server in SRV response")
            seeds.append(f"{target.to_text(omit_final_dot=True)}:{record.port}")
        txt = lookup(client, host, 16)
    if len(txt) > 1:
        raise DiscoveryError("Expected at most one MongoDB TXT record")
    if txt:
        for key, value in parse_qsl(b"".join(txt[0].strings).decode()):
            if key.lower() not in {"replicaset", "authsource", "loadbalanced"}:
                raise DiscoveryError("Unsupported MongoDB TXT option")
            options.setdefault(key.lower(), value)
    if "ssl" not in options:
        options.setdefault("tls", "true")
    credentials, separator, _ = parsed.netloc.rpartition("@")
    authority = credentials + separator + ",".join(seeds)
    return urlunsplit(("mongodb", authority, parsed.path or "/", urlencode(options), ""))


if __name__ == "__main__":
    try:
        os.environ["MONGODB_URI"] = resolve_uri(get_settings().mongodb_uri)
    except DiscoveryError as exc:
        sys.exit(f"MongoDB discovery failed: {exc}.")
    except Exception as exc:
        sys.exit(f"MongoDB discovery failed ({type(exc).__name__}).")
    os.execv(sys.executable, [sys.executable, "-m", "uvicorn", "app.main:app", *sys.argv[1:]])
