"""BlockBridge Voice API v1 - quick start for Python 3.11+.

Creates a temporary device key, verifies a Minecraft (Java Edition) account through a
game address, prints the Minecraft servers that account is on, then exits.
    pip install -r requirements.txt
    python quickstart.py <MinecraftName>
BB_VOICE_URL overrides the endpoint (default: the public BlockBridge voice endpoint).
"""
import asyncio
import base64
import json
import os
import re
import sys
from urllib.parse import urlsplit

from cryptography.hazmat.primitives import hashes, serialization
from cryptography.hazmat.primitives.asymmetric import ec
from cryptography.hazmat.primitives.asymmetric.utils import decode_dss_signature
from websockets.asyncio.client import connect
from websockets.exceptions import ConnectionClosed, InvalidHandshake

URL = os.environ.get("BB_VOICE_URL", "wss://voice.blockbrg.com/voice/v1/ws")


def b64url(data: bytes) -> str:
    return base64.urlsafe_b64encode(data).rstrip(b"=").decode()


def signed_host(url: str) -> str:
    # Host of the URL we connect to (lowercase, port only when not the default one).
    # Never use a host sent by the BlockBridge server.
    parts = urlsplit(url)
    default_port = 443 if parts.scheme == "wss" else 80
    port = parts.port
    return parts.hostname + (f":{port}" if port and port != default_port else "")


def sign_p1363(key: ec.EllipticCurvePrivateKey, text: str) -> str:
    # cryptography returns DER; the API needs raw r||s (64 bytes, P1363).
    r, s = decode_dss_signature(key.sign(text.encode(), ec.ECDSA(hashes.SHA256())))
    return b64url(r.to_bytes(32, "big") + s.to_bytes(32, "big"))


async def main(nick: str) -> int:
    # Device key: ECDSA P-256, kept in memory only and registered with remember:false,
    # so nothing is stored on either side. A real client stores it.
    key = ec.generate_private_key(ec.SECP256R1())
    pub = b64url(key.public_key().public_bytes(
        serialization.Encoding.DER, serialization.PublicFormat.SubjectPublicKeyInfo))
    host = signed_host(URL)
    async with connect(URL) as ws:  # no Origin header, which a mod must not send
        await ws.send(json.dumps({"t": "auth", "v": 1, "client": "mod", "mod": "QuickStart",
                                  "ver": "1.0.0", "fresh": True}))
        try:
            async for raw in ws:
                if isinstance(raw, bytes):
                    continue  # binary audio frames are not used here
                print("<- " + raw, flush=True)
                msg = json.loads(raw)
                kind = msg["t"]
                if kind == "challenge":
                    sig = sign_p1363(key, "bb-voice-v1|" + host + "|" + msg["nonce"])
                    await ws.send(json.dumps({"t": "sign", "sig": sig, "pub": pub, "remember": False}))
                elif kind == "keyok":
                    await ws.send(json.dumps({"t": "vauth", "nick": nick}))
                elif kind == "vauth":
                    print(f"Join this address in Minecraft (Java Edition): {msg['host']} "
                          f"(expires in {msg['ttl']} s)", flush=True)
                elif kind == "vseen":
                    print("First join received. Join the same address once more.", flush=True)
                elif kind == "servers":
                    names = ", ".join(s["n"] for s in msg["s"]) or "(none)"
                    print("Minecraft servers: " + names, flush=True)
                    return 0
                elif kind in ("nickbad", "vauthoff"):
                    return 1
        except ConnectionClosed:
            pass
        print(f"closed: {ws.close_code} {ws.close_reason}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    name = sys.argv[1] if len(sys.argv) > 1 else ""
    if not re.fullmatch(r"[A-Za-z0-9_]{3,16}", name):
        print("usage: python quickstart.py <MinecraftName>", file=sys.stderr)
        sys.exit(2)
    try:
        sys.exit(asyncio.run(main(name)))
    except (InvalidHandshake, OSError) as err:  # refused before the WebSocket opened (HTTP 403, 404, 429) or no network
        print(f"closed: {err}", file=sys.stderr)
        sys.exit(1)
