# 블록브릿지 음성 API v1

[English](README.md) · **한국어**

블록브릿지 음성 채팅에 붙는 클라이언트(마인크래프트 자바 모드, 독립 프로그램)를 만드는 개발자와 그 코드를 짜는 AI 를 위한 공개 규격이에요. 블록브릿지 음성 웹 화면도 이 규격을 그대로 쓰는 클라이언트 중 하나예요.

- AI 에게 맡길 때는 같은 폴더의 [SKILL.ko.md](SKILL.ko.md)(AI 스킬 파일, 영어판 [SKILL.md](SKILL.md))를 함께 주세요.
- 바뀐 내용은 [CHANGELOG.ko.md](CHANGELOG.ko.md) 에 적어요.
- 메시지·필드·한도·닫힘 코드 표는 블록브릿지 서버가 메시지를 검사할 때 쓰는 정의 파일에서 자동으로 만들어요. 한도 값은 바뀔 수 있으니 이 문서의 글에 나오는 숫자 대신 [한도 표](#속도-제한과-크기-제한)의 이름과 값을 기준으로 하세요.

## 목차

- [개요](#개요)
- [빠른 시작](#빠른-시작)
- [인증 흐름](#인증-흐름)
- [연결](#연결)
- [말하기 키 기기 (client: ptt)](#말하기-키-기기-client-ptt)
- [메시지 레퍼런스](#메시지-레퍼런스)
- [소리 형식](#소리-형식)
- [오류](#오류)
- [속도 제한과 크기 제한](#속도-제한과-크기-제한)
- [보안 주의](#보안-주의)
- [Java 조각 (Fabric, Forge 공통)](#java-조각-fabric-forge-공통)
- [버전 정책](#버전-정책)

## 개요

- 클라이언트(웹 화면 또는 모드)는 웹소켓 하나로 블록브릿지 서버에 붙어요. 주소는 `wss://voice.blockbrg.com/voice/v1/ws` 예요.
- 기기마다 ECDSA P-256 열쇠 한 쌍을 만들어요. 블록브릿지 서버에는 공개키와 그 지문만 저장되고, 개인키는 기기 밖으로 나가지 않아요.
- 처음 한 번은 마인크래프트 정품 계정으로 확인해요(게임 주소 인증). 그다음부터는 연결할 때마다 블록브릿지 서버가 주는 1회용 도전값에 서명해서 같은 기기임을 증명해요.
- 위치·거리·채널·권한 계산은 마인크래프트 서버의 블록브릿지 플러그인과 블록브릿지 서버가 해요. 클라이언트는 내 목소리 조각을 보내고, 받은 조각을 그대로 재생하면 돼요.
- 소리는 저장하거나 녹음하지 않아요. 블록브릿지 서버는 받은 조각을 바로 들을 사람에게만 보내요.

## 빠른 시작

가장 작은 연결 예제예요. 새 기기 열쇠를 만들어 `remember:false` 로 등록하고(블록브릿지 서버도 메모리에만 잠시 둬요), 게임 주소 인증으로 마인크래프트 계정을 확인한 뒤, 그 계정이 지금 접속해 있는 마인크래프트 서버 목록을 보여 주고 끝나요. 두 예제는 블록브릿지 저장소의 자동 시험이 시험용 블록브릿지 서버에 실제로 붙여 끝까지 돌려 봐요.

| | Node.js | Python |
| --- | --- | --- |
| 필요한 것 | Node.js 22 이상 (내장 `WebSocket`, 추가 패키지 없음) | Python 3.11 이상, [requirements.txt](examples/requirements.txt) 의 websockets · cryptography |
| 파일 | [examples/quickstart.mjs](examples/quickstart.mjs) | [examples/quickstart.py](examples/quickstart.py) |
| 실행 | `node quickstart.mjs <마인크래프트 닉네임>` | `pip install -r requirements.txt` 뒤 `python quickstart.py <마인크래프트 닉네임>` |

1. 받은 글 메시지를 `<- {…}` 모양으로 한 줄씩 보여 줘요.
2. `Join this address in Minecraft (Java Edition): …` 가 나오면 마인크래프트(자바)에서 그 주소로 접속해요. `vseen` 이 오면 같은 주소로 한 번 더 접속해요.
3. `servers` 를 받으면 목록을 보여 주고 종료 코드 0 으로 끝나요. 중간에 연결이 닫히면 닫힘 코드를, 연결을 거절당하면(HTTP 403·404·429) 까닭을 보여 주고 1 로 끝나요.
4. 환경 변수 `BB_VOICE_URL` 로 접속 주소를 바꿀 수 있어요(시험용).

실제 클라이언트는 여기서 더 나아가요: 열쇠를 운영체제 보안 저장소에 두고 `remember:true` 로 등록해 다음부터 `kid` 로 다시 연결하고, `servers` 에서 사용자가 고른 마인크래프트 서버로 `pick` → `claim` 을 사용자에게 보여 주고 `allow` → `hello` 뒤 소리 조각을 주고받아요.

### Node.js

```js
// BlockBridge Voice API v1 — quick start for Node.js 22+ (no dependencies).
// Creates a temporary device key, verifies a Minecraft (Java Edition) account through a
// game address, prints the Minecraft servers that account is on, then exits.
//   node quickstart.mjs <MinecraftName>
//   BB_VOICE_URL overrides the endpoint (default: the public BlockBridge voice endpoint).
import { generateKeyPairSync, sign } from 'node:crypto'

const url = process.env.BB_VOICE_URL || 'wss://voice.blockbrg.com/voice/v1/ws'
const nick = process.argv[2] || ''
if (!/^[A-Za-z0-9_]{3,16}$/.test(nick)) {
  console.error('usage: node quickstart.mjs <MinecraftName>')
  process.exit(2)
}

// Device key: ECDSA P-256. This example keeps it in memory only and registers it
// with remember:false, so nothing is stored on either side. A real client stores it.
const { privateKey, publicKey } = generateKeyPairSync('ec', { namedCurve: 'P-256' })
const pub = publicKey.export({ type: 'spki', format: 'der' }).toString('base64url')

// The signed host comes from the URL we connect to, never from the BlockBridge server.
// URL.host is lowercase and includes the port only when it is not the default one.
const host = new URL(url).host
const ws = new WebSocket(url) // Node's WebSocket sends no Origin header, which a mod must not send
const send = (msg) => ws.send(JSON.stringify(msg))
let isDone = false

ws.onopen = () => send({ t: 'auth', v: 1, client: 'mod', mod: 'QuickStart', ver: '1.0.0', fresh: true })

ws.onmessage = (event) => {
  if (typeof event.data !== 'string') return // binary audio frames are not used here
  console.log('<- ' + event.data)
  const msg = JSON.parse(event.data)
  switch (msg.t) {
    case 'challenge': {
      const text = 'bb-voice-v1|' + host + '|' + msg.nonce
      const sig = sign('sha256', Buffer.from(text), { key: privateKey, dsaEncoding: 'ieee-p1363' }) // 64 bytes, not DER
      send({ t: 'sign', sig: sig.toString('base64url'), pub, remember: false })
      break
    }
    case 'keyok':
      send({ t: 'vauth', nick })
      break
    case 'vauth':
      console.log('Join this address in Minecraft (Java Edition): ' + msg.host + ' (expires in ' + msg.ttl + ' s)')
      break
    case 'vseen':
      console.log('First join received. Join the same address once more.')
      break
    case 'servers':
      console.log('Minecraft servers: ' + (msg.s.map((s) => s.n).join(', ') || '(none)'))
      isDone = true
      ws.close(1000)
      break
    case 'nickbad':
    case 'vauthoff':
      ws.close(1000)
      break
  }
}

// Refused before the WebSocket opened (HTTP 403, 404, 429) or no network: Node.js may report
// only 'error' here, without 'close', so handle both.
ws.onerror = (event) => {
  if (isDone) return
  console.error('closed: ' + (event.message || 'the connection was refused'))
  process.exit(1)
}

ws.onclose = (event) => {
  if (!isDone) console.error('closed: ' + event.code + ' ' + event.reason)
  process.exit(isDone ? 0 : 1)
}
```

### Python

```python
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
```

## 인증 흐름

### 처음 쓰는 기기

```mermaid
sequenceDiagram
    autonumber
    participant C as 클라이언트(모드)
    participant B as 블록브릿지 서버
    participant G as 사용자의 마인크래프트(자바)
    participant J as 모장(Mojang)
    C->>B: 웹소켓 연결 (Origin 헤더 없음)
    C->>B: auth (client mod, mod, ver, fresh true)
    B->>C: challenge (nonce, ttl)
    Note over C: "bb-voice-v1|호스트|nonce" 를 개인키로 서명 (P1363, 64바이트)
    C->>B: sign (sig, pub, remember)
    B->>C: keyok
    C->>B: vauth (nick)
    B->>C: vauth (code, host, ttl, nick)
    G->>B: host 주소로 첫 접속
    B->>J: hasJoined 로 정품 확인
    B->>C: vseen (ttl)
    G->>B: 같은 주소로 두 번째 접속
    B->>C: verified (name)
    B->>C: acct (name)
    B->>C: servers (s, sel)
```

1. 열쇠 한 쌍(P-256)을 만들어요. `kid` 는 아직 보내지 않아요.
2. 연결 → `{"t":"auth","v":1,"client":"mod","mod":"MyVoice","ver":"1.0.0","fresh":true}`
3. 블록브릿지 서버 → `{"t":"challenge","nonce":"…","ttl":30}`
4. 서명 → `{"t":"sign","sig":"…","pub":"<공개키 SPKI base64url>","remember":true}`
5. 블록브릿지 서버 → `{"t":"keyok"}`. 이제 `{"t":"vauth","nick":"Steve"}` 로 게임 닉네임을 알려요.
6. 블록브릿지 서버 → `{"t":"vauth","code":"123456","host":"v123456.…","ttl":120,"nick":"Steve"}`. 사용자가 이 주소로 마인크래프트에 접속하면 블록브릿지 서버가 모장 정품 확인(hasJoined)으로 계정을 확인해요. 첫 접속 뒤에는 `vseen` 이 오고, 같은 주소로 한 번 더 접속하면 끝나요.
7. 블록브릿지 서버 → `verified` → `acct` → `servers`. 이 기기 열쇠가 그 계정에 등록됐어요.

### 다시 연결

1. 연결 → `auth` 에 저장해 둔 `kid` 를 넣어요.
2. 블록브릿지 서버가 연결마다 새 도전값을 줘요. 도전값은 한 번만 쓰이고 수명이 짧아요.
3. `sign` 을 보내면 등록된 공개키로 확인해요. 맞으면 `acct`·`servers`(새로 연 화면, `fresh:true`) 또는 바로 `hello`(끊겼다 돌아온 연결)가 와요. `fresh` 를 빼도 그사이 게임에서 나갔거나, 마인크래프트 서버나 블록브릿지 서버가 다시 켜졌으면 `acct`·`servers` 가 와요. 두 경우를 모두 처리하세요.
4. 서명이 틀리거나, 도전값이 만료됐거나, 등록된 것과 다른 공개키를 보내면 4408 로 닫혀요. 실패가 이어지면 그 기기 열쇠와 IP 가 잠시 막혀요(4414).
5. 오래 쓰지 않은 기기의 등록은 지워져요(기간은 블록브릿지가 정하고 바뀔 수 있어요). 등록이 지워진 `kid` 를 `pub` 없이 쓰면 4408 이에요. `sign` 에 `pub` 을 늘 함께 보내면 그때 4408 대신 `keyok` 이 와서, 같은 열쇠로 게임 주소 인증부터 다시 할 수 있어요.

```mermaid
sequenceDiagram
    participant C as 클라이언트(모드)
    participant B as 블록브릿지 서버
    C->>B: auth (kid, fresh)
    B->>C: challenge (nonce, ttl)
    C->>B: sign (sig)
    alt fresh true (새로 연 화면)
        B->>C: acct, servers
        C->>B: pick (i)
        opt 처음 고르는 마인크래프트 서버
            B->>C: claim (server, player, stok)
            C->>B: allow (stok) - 사용자가 허용했을 때만
            B->>C: approved
        end
        B->>C: hello (sid, server, name, role, multi)
    else fresh 없음 (끊겼다 바로 돌아옴)
        B->>C: hello
    end
    loop 말하는 동안 20ms 마다
        C->>B: 이진 종류 1 (323바이트)
    end
    B->>C: 이진 종류 2 (326바이트), me, who, talk
```

### 서명

| 항목 | 값 |
| --- | --- |
| 곡선 | P-256 (secp256r1, prime256v1) |
| 해시 | SHA-256 |
| 서명 형식 | P1363 — r‖s 그대로 64바이트(DER 아님) |
| 서명할 글 | `bb-voice-v1\|{host}\|{nonce}` |
| 호스트 | 클라이언트가 접속한 웹소켓 주소의 호스트(소문자, 기본 포트가 아니면 :포트까지). 블록브릿지 서버가 알려 주는 값을 쓰지 않는다 |
| 공개키 | SPKI(DER) 를 base64url(채움 문자 없음)로 |
| 기기 열쇠 지문(kid) | base64url(SHA-256(SPKI DER)), 43자 |
| 짝 요청 서명할 글 | `bb-voice-v1-pair\|{host}\|{rid}` — 말하기 키 기기의 짝 요청(pairreq)에 넣는 서명. 같은 기기 열쇠·같은 형식(P1363). host 는 도전값 서명과 같고 rid 는 기기가 만든 요청 id |

호스트는 클라이언트가 실제로 접속한 웹소켓 주소에서 직접 계산해요. 블록브릿지 서버가 알려 주는 값을 쓰지 않아야 다른 주소로 유도된 서명을 막을 수 있어요.

### 마인크래프트 서버 고르기

목록(`servers`)에는 그 계정이 지금 접속해 있다고 플러그인이 알린 마인크래프트 서버만 나와요. 처음 고르는 마인크래프트 서버는 `claim` 으로 마인크래프트 서버 이름과 플레이어 이름을 보여 주고, 사용자가 허용(`allow`)해야 마이크 소리를 보내요. 허용하면 그 마인크래프트 서버의 게임 채팅으로 **새 기기(웹 / 모드(이름))가 음성에 연결됐어요** 안내가 가요.

### 단계

| 단계 | 뜻 |
| --- | --- |
| `auth` | 연결 직후 — 첫 메시지 auth 만 받는다 |
| `sign` | 도전값을 받은 뒤 — sign 만 받는다 |
| `unverified` | 새 기기 열쇠를 받았고 아직 게임 주소 인증 전 |
| `idle` | 인증됨 — 마인크래프트 서버 목록 화면 |
| `claim` | 처음 보는 마인크래프트 서버의 허용 확인 중 |
| `live` | 마인크래프트 서버 음성에 연결됨 |
| `pair` | 말하기 키 기기: 새 열쇠를 받았고 음성 웹에서 짝 요청을 확인하기 전 |
| `ptt` | 말하기 키 기기: 짝 맺은 플레이어에 연결됨(소리는 보내지도 받지도 않는다) |

## 연결

- 웹 화면(브라우저)은 음성 웹 주소의 Origin 으로 붙어요. 다른 사이트의 Origin 으로 오는 연결은 HTTP 403 으로 거절해요.
- 모드는 Origin 헤더 없이 붙어요. Origin 을 보내지 마세요. 첫 메시지 `auth` 의 `client` 값이 Origin 과 맞아야 해요(Origin 있음 = `web`, 없음 = `mod`).
- 모드는 `mod` 에 모드 이름을 넣어요(영문·숫자·공백·`._-`, 32자까지). 이 이름은 게임 채팅 안내와 기기 목록에 **모드(이름)** 으로 보여요.
- 한 사람(마인크래프트 계정)은 한 마인크래프트 서버에 기기를 `devicesPerPlayer` 대까지 붙일 수 있어요. 웹과 모드를 합쳐서 세요. 넘는 기기는 4419 로 닫혀요.
- 모드의 한도는 웹 화면과 같아요. 모드라서 더 받거나 덜 받는 것은 없어요.
- 블록브릿지 서버는 기기 열쇠를 확인한 뒤부터(게임 주소 인증을 기다리는 동안에도) `pingMs` 마다 웹소켓 ping 을 보내요. 웹소켓 라이브러리가 pong 으로 답하게 두세요(대부분 자동이에요). 답이 없으면 연결을 끊어요.
- 플레이어가 게임에서 나가도 연결은 열려 있고 `me` 의 `online` 이 `false` 로 와요. 마인크래프트 서버가 꺼지면 4410 으로 닫혀요. 마인크래프트 서버가 다시 켜지고 플레이어가 접속한 뒤 다시 붙으면 `servers` 목록부터 시작해요.

| 버전 | 나온 날 | 경로 |
| --- | --- | --- |
| v1 | 2026-11-29 | `/voice/v1/ws` |

## 말하기 키 기기 (client: ptt)

블록브릿지가 내주는 작은 윈도우 프로그램(말하기 키 도우미)과 블록브릿지 PC 앱이 쓰는 종류예요. 마인크래프트 창이 앞에 있어도 정해 둔 키 하나를 누르고 있는지 알아내 같은 플레이어의 음성 웹에 알려 줘요. 소리와 마이크는 음성 웹이 다뤄요. 두 프로그램에는 설정 창이 없고, 짝 맺기·키 바꾸기·짝 해제는 모두 음성 웹에서 해요.

- 키는 정해 둔 키 하나의 상태만 짧은 간격으로 확인해요(Windows `GetAsyncKeyState`). 전역 키보드 훅을 쓰지 않고, 다른 키 입력은 읽지도 기록하지도 않아요.
- 소리 기기가 아니에요. 소리 조각을 보낼 수도 받을 수도 없고, 보낼 수 있는 메시지는 `ptt`·`pttcfg`·`unlink` 뿐이에요. 그래서 소리 기기 한도(`devicesPerPlayer`)에 세지 않고, 한 사람에 `pttPerPlayer` 개만(도우미·PC 앱 합쳐서) 등록돼요. 새 기기와 짝을 맺으면 앞 기기는 4416 이에요.
- 짝 맺기: 기기가 새 열쇠로 `auth`(`"client":"ptt"`, Origin 없음)·`sign` → `pairneed` → 기기가 만든 1회용 요청 `{"t":"pairreq","rid","sig","src"}`(`sig` 는 같은 열쇠로 `pairPayload` 에 서명) → `pairwait` → 기기가 이 PC 의 기본 브라우저로 음성 웹 주소에 `?ptt=<rid>.<sig>` 를 붙여 열어요. → 인증된 음성 웹(`idle`·`live`)이 `pttreq` 로 요청을 확인하고 사람이 허용하면 `pttpair`(`allow:true`) → 기기에 `paired` → `pttok`. 게임 주소 인증은 하지 않아요. 그 플레이어로 검증된 음성 웹만 확인할 수 있어서예요.
- 짝 요청은 `pttPairTtlMs` 동안만 살아 있고 한 번만 쓰여요. 처음 확인한 플레이어에 묶여서 다른 플레이어의 음성 웹은 확인할 수 없고, 기기와 음성 웹이 같은 공인 IP(IPv6 는 /64)에서 온 것으로 확인될 때만 받아요. 다르거나 IPv4·IPv6 가 섞여 확인할 수 없으면 거절해요. 거절하면 기기 연결은 4416, 수명이 지나면 4412 예요.
- 다시 연결은 다른 기기와 같아요: 저장한 `kid` 로 도전값에 서명해요. 같은 열쇠가 서로 다른 IP 에서 동시에 붙으면 4417, 같은 IP 에서 다시 붙으면 4409 예요. 기기 열쇠로 웹·모드처럼 붙거나 그 반대로 붙으면 4408 이에요.
- 기기의 `{"t":"ptt","on":true|false}` 는 같은 플레이어의 음성 웹 연결 전부에 `{"t":"ptt","on"}` 으로 전해져요. PC 에서 키를 누르고 폰 음성 웹으로 말할 수도 있어요. 누르고 있는 동안은 `pttRefreshMs` 마다 다시 보내고, 기기가 끊기거나 `pttStaleMs` 동안 소식이 없으면 블록브릿지 서버가 `on:false` 를 보내요.
- 설정: 음성 웹은 `pttlink`(등록됨·연결됨·키·윈도우 켤 때 같이 켜기·기기 종류)를 받아요. `pttset` 으로 키(`vk`, 윈도우 가상 키 코드)·자동 시작(`auto`, 도우미만)을 바꾸면 블록브릿지 서버가 기기에 `pttset` 으로 전하고, 기기가 적용한 값을 `pttcfg` 로 알리면 `pttlink` 로 돌아와요. 블록브릿지 서버는 이 설정을 저장하지 않아요. `pttunlink` 는 짝을 풀어요.

## 메시지 레퍼런스

글 메시지는 모두 JSON 이고 `t` 로 종류를 나눠요. 정의에 없는 종류·필드·값은 버려지고, 첫 메시지(`auth`·`sign`)가 틀리면 연결이 닫혀요.

| 종류 | 방향 | 단계 | 설명 |
| --- | --- | --- | --- |
| `auth` | 클라이언트 → 블록브릿지 서버 | `auth` | 연결 뒤 authWaitMs 안에 보내는 첫 메시지. 클라이언트 종류·버전과 (있으면) 기기 열쇠 지문을 알린다. |
| `challenge` | 블록브릿지 서버 → 클라이언트 | `sign` | 연결마다 새로 만드는 1회용 도전값. 클라이언트는 'bb-voice-v1\|'+호스트+'\|'+nonce 를 개인키로 서명해 sign 으로 보낸다. |
| `sign` | 클라이언트 → 블록브릿지 서버 | `sign` | 도전값 서명. 알려진 기기면 등록된 공개키로, 새 기기면 함께 보낸 공개키로 검증한다(그 공개키를 가진 것도 이걸로 증명된다). |
| `keyok` | 블록브릿지 서버 → 클라이언트 | `unverified` | 새 기기 열쇠를 받았다. 이제 vauth 로 게임 닉네임을 알려 인증 주소를 받는다. |
| `vauth` | 클라이언트 → 블록브릿지 서버 | `unverified` | 게임 닉네임을 알리고 일회용 인증 주소를 받는다(다시 보내면 앞 코드는 무효, 연결당 10번까지). |
| `msauth` | 클라이언트 → 블록브릿지 서버 | `unverified` | 닉네임 없이 마이크로소프트 계정 확인 전용 일회용 코드를 받는다(답은 vauth, nick 은 빈 값). 이 코드는 게임 접속으로는 확인되지 않고 msdone 으로만 끝나며, 이름은 확인한 마이크로소프트 계정의 것이다. 마이크로소프트 계정 확인이 꺼져 있으면 vauthoff. vauth 와 합쳐 연결당 10번까지. |
| `nickbad` | 블록브릿지 서버 → 클라이언트 | `unverified` | 닉네임 형식이 틀렸다. |
| `vauthoff` | 블록브릿지 서버 → 클라이언트 | `unverified` | 지금은 게임 주소 인증을 쓸 수 없다(잠시 뒤 다시). |
| `vauth` | 블록브릿지 서버 → 클라이언트 | `unverified` | 인증 주소. 사용자가 이 주소(host)로 마인크래프트에 접속하면 블록브릿지 서버가 모장 정품 확인(hasJoined)으로 계정을 확인한다. 만료되면 4412 로 닫힌다. |
| `vseen` | 블록브릿지 서버 → 클라이언트 | `unverified` | 첫 접속을 받았다: 같은 주소로 한 번 더 접속하면 확인이 끝난다(사기 방지 두 번 접속). |
| `msdone` | 클라이언트 → 블록브릿지 서버 | `unverified` | 마이크로소프트 계정 확인을 마치고 같은 탭으로 돌아온 웹 화면이 보낸다. 증표는 그 화면이 확인하러 가기 전에 스스로 만들어 sessionStorage 에 두고(확인 주소에는 SHA-256 만 보냄), 확인이 끝나면 블록브릿지 서버가 확인한 그 브라우저에만 일회용 값(k)을 돌아오는 주소의 # 뒤로 주고, 증표 해시와 k 를 합친 것에 확인한 계정을 3분 걸어 둔다. 새 연결이 증표 원문과 k 를 같이 보내면 맞을 때 verified 가 오고(msauth 로 받은 코드가 없어도 된다), 틀리거나 걸어 둔 것이 없으면 아무 답도 없다(연결당 10번까지). 외부 클라이언트는 쓸 일이 없다. |
| `verified` | 블록브릿지 서버 → 클라이언트 | `unverified` | 정품 확인 끝. 이 기기 열쇠가 그 계정(UUID)에 등록됐다(remember:false 면 저장하지 않고 블록브릿지 서버 메모리에만 잠시 둔다). |
| `acct` | 블록브릿지 서버 → 클라이언트 | `idle` | 인증된 계정. 이어서 servers 가 온다. |
| `servers` | 블록브릿지 서버 → 클라이언트 | `idle` `claim` | 이 계정이 지금 접속해 있다고 플러그인이 알린 마인크래프트 서버(여러 곳이면 가장 나중에 들어간 하나). 목록 화면에 들어올 때와 바뀔 때 온다. |
| `pick` | 클라이언트 → 블록브릿지 서버 | `idle` | 마인크래프트 서버를 고른다. 허용한 적 있으면 바로 hello, 처음이면 claim. 그사이 목록에서 빠진 항목이면 바뀐 servers 가 온다. |
| `claim` | 블록브릿지 서버 → 클라이언트 | `claim` | 처음 보는 마인크래프트 서버: 마인크래프트 서버 이름과 플레이어 이름을 보여 주고 사용자에게 허용/거절을 받는다(마이크를 넘겨도 되는지). claimTtlMs 안에 답이 없으면 denied. |
| `allow` | 클라이언트 → 블록브릿지 서버 | `claim` | 허용. 이 기기가 그 마인크래프트 서버를 기억하고 바로 연결한다. |
| `deny` | 클라이언트 → 블록브릿지 서버 | `claim` | 거절. 목록으로 돌아간다. |
| `approved` | 블록브릿지 서버 → 클라이언트 | `claim` | 허용을 받았다. 곧 hello 가 온다. |
| `denied` | 블록브릿지 서버 → 클라이언트 | `idle` `claim` | 거절됐거나 시간이 지났다(또는 같은 사람의 다른 기기가 그 마인크래프트 서버를 확인 중). 목록으로 돌아간다. |
| `hello` | 블록브릿지 서버 → 클라이언트 | `idle` `claim` `live` | 마인크래프트 서버 음성에 연결됐다. |
| `me` | 블록브릿지 서버 → 클라이언트 | `live` | 내 상태(바뀔 때만). |
| `who` | 블록브릿지 서버 → 클라이언트 | `live` | 같은 마인크래프트 서버 음성에 붙은 사람. 연결하면 이미 붙어 있는 사람마다 하나씩, 그 뒤에는 들어올 때마다 온다. 이 기기 자신도 한 번 온다(sid 가 hello 의 sid 와 같음). |
| `gone` | 블록브릿지 서버 → 클라이언트 | `live` | 그 연결이 나갔다. |
| `talk` | 블록브릿지 서버 → 클라이언트 | `live` | 지금 말하는 사람 중 내가 실제로 듣는 사람만(바뀔 때만). |
| `pvs` | 블록브릿지 서버 → 클라이언트 | `live` | 사람별 음량(내가 정한 값, 바뀔 때만). |
| `pv` | 클라이언트 → 블록브릿지 서버 | `live` | 사람별 음량 바꾸기(플러그인에 전해져 게임 설정과 같은 값이 된다). 단계: 0·20·40·60·80·100·125·150·200 에 맞춘다. |
| `role` | 클라이언트 → 블록브릿지 서버 | `live` | 이 기기의 역할. 같은 사람의 두 기기는 역할이 겹치지 않는다(나중에 정한 기기가 이긴다). |
| `role` | 블록브릿지 서버 → 클라이언트 | `live` | 다른 기기가 역할을 가져가서 이 기기의 역할이 바뀌었다. |
| `leave` | 클라이언트 → 블록브릿지 서버 | `live` | 마인크래프트 서버 음성에서 나와 목록으로(4418 로 닫힌다, 인증은 그대로). 다시 붙을 때 fresh:true. |
| `hud` | 클라이언트 → 블록브릿지 서버 | `live` | 게임 화면 마이크 표시(마이크 HUD)를 보일지와 자리. 블록브릿지 서버는 저장하지 않고 메모리에만 두어 마인크래프트 서버 플러그인에 전한다. 연결할 때마다 다시 보낸다. |
| `lvl` | 클라이언트 → 블록브릿지 서버 | `live` | 마이크 입력 크기 단계(게임 화면 마이크 HUD 의 막대 미터). 바뀔 때만 보내고(같은 값 반복 금지) 초당 4번 정도까지. 말하기 역할 기기 것만 쓴다. 블록브릿지 서버는 저장·기록하지 않고 메모리에서 마인크래프트 서버 플러그인에 전하기만 한다. 마이크를 끄거나 못 쓰면 0. |
| `unlink` | 클라이언트 → 블록브릿지 서버 | `idle` `claim` `live` `ptt` | 이 기기 등록 취소(4416 으로 닫힌다). 클라이언트도 개인키를 지운다. 말하기 키 기기가 스스로 짝을 풀 때도 이것이다. |
| `pttlink` | 블록브릿지 서버 → 클라이언트 | `live` | 음성 웹: 이 플레이어의 말하기 키 기기 상태와 설정. 마인크래프트 서버 음성에 붙을 때와 바뀔 때 온다. |
| `pttreq` | 클라이언트 → 블록브릿지 서버 | `idle` `live` | 음성 웹만(인증된 뒤): 주소의 ?ptt= 로 받은 짝 요청이 살아 있는지 묻는다. 처음 물은 플레이어에게 묶인다(다른 플레이어는 확인할 수 없다). 연결당 pttReqPerConn 번까지. |
| `pttreq` | 블록브릿지 서버 → 클라이언트 | `idle` `live` | 짝 요청 확인 결과. ok:false 면 없음·만료·이미 쓰임·다른 플레이어·다른 인터넷 연결을 가르지 않는다. |
| `pttpair` | 클라이언트 → 블록브릿지 서버 | `idle` `live` | 음성 웹만: 짝 요청에 답한다. allow:true 면 그 기기 공개키를 이 연결의 검증된 플레이어에 등록하고, false 면 요청을 지운다(기기 연결은 4416). |
| `pttpaired` | 블록브릿지 서버 → 클라이언트 | `idle` `live` | pttpair 결과. |
| `pttset` | 클라이언트 → 블록브릿지 서버 | `live` | 음성 웹만: 이 플레이어의 말하기 키 기기 설정을 바꾼다. 기기가 연결돼 있을 때만 전해지고, 기기가 적용한 값은 pttlink 로 돌아온다. |
| `pttunlink` | 클라이언트 → 블록브릿지 서버 | `live` | 음성 웹만: 이 플레이어의 말하기 키 기기 짝을 푼다(기기가 연결돼 있으면 4416 으로 끊긴다). 연결돼 있지 않아도 등록은 지워진다. |
| `ptt` | 블록브릿지 서버 → 클라이언트 | `live` | 음성 웹: 짝 맺은 도우미의 말하기 키 상태를 그대로 전한다. 도우미가 끊기거나 pttStaleMs 동안 소식이 없으면 on:false 가 온다. |
| `pairneed` | 블록브릿지 서버 → 클라이언트 | `pair` | 말하기 키 기기: 새 열쇠를 확인했다. 기기가 만든 1회용 요청 id 와 그 서명을 pairreq 로 보낸다(게임 주소 인증은 하지 않는다). |
| `pairreq` | 클라이언트 → 블록브릿지 서버 | `pair` | 말하기 키 기기: 짝 요청. rid 는 기기가 만든 무작위 16바이트(base64url 22자), sig 는 pairPayload 서명. 연결 하나에 한 번. 받으면 pairwait 가 온다. |
| `pairwait` | 블록브릿지 서버 → 클라이언트 | `pair` | 짝 요청을 받았다. 기기는 이 PC 의 기본 브라우저로 음성 웹 주소에 ?ptt=\<rid>.\<sig> 를 붙여 연다. 플레이어가 음성 웹에서 확인하면 paired, 거절하면 4416, 수명이 지나면 4412 로 닫힌다. |
| `paired` | 블록브릿지 서버 → 클라이언트 | `pair` | 짝을 맺었다. 이 열쇠가 그 플레이어의 말하기 키 기기로 등록됐다(한 사람에 pttPerPlayer 개: 앞 기기는 등록 취소). 이어서 pttok 이 온다. |
| `pttok` | 블록브릿지 서버 → 클라이언트 | `ptt` | 말하기 키 도우미로 연결됐다. 그 플레이어의 음성 웹 연결 상태가 바뀔 때마다 다시 온다. |
| `pttcfg` | 클라이언트 → 블록브릿지 서버 | `ptt` | 말하기 키 기기: 지금 설정을 알린다. pttok 을 받은 뒤 한 번, 설정이 바뀔 때마다. 블록브릿지 서버는 저장하지 않고 음성 웹에 pttlink 로 전한다. |
| `pttset` | 블록브릿지 서버 → 클라이언트 | `ptt` | 말하기 키 기기: 음성 웹에서 바꾼 설정. 기기는 쓸 수 있는 값만 적용하고 pttcfg 로 지금 설정을 다시 알린다. |
| `ptt` | 클라이언트 → 블록브릿지 서버 | `ptt` | 말하기 키 상태. 누르면 on:true, 떼면 on:false. 누르고 있는 동안 pttRefreshMs 마다 on:true 를 다시 보낸다. 블록브릿지 서버는 같은 플레이어의 음성 웹 연결에 그대로 전한다. 이 연결은 소리 조각을 보낼 수도 받을 수도 없다. |

### `auth` — 클라이언트 → 블록브릿지 서버

단계: `auth`

연결 뒤 authWaitMs 안에 보내는 첫 메시지. 클라이언트 종류·버전과 (있으면) 기기 열쇠 지문을 알린다.

| 필드 | 타입 | 필수 | 한도 | 설명 |
| --- | --- | --- | --- | --- |
| `v` | 정수 (`int`) | 필수 | 1~99 | 프로토콜 버전(지금은 1). 지원하지 않는 버전이면 4426 으로 닫힌다 |
| `client` | 값 중 하나 (`enum`) | 필수 | `web` · `mod` · `ptt` | web = 음성 웹(브라우저, Origin 있음) · mod = 모드(Origin 없음) · ptt = 말하기 키 기기(말하기 키 도우미·PC 앱, Origin 없음, 소리 없이 말하기 키 상태만). 연결의 Origin 과 맞아야 한다 |
| `mod` | 글 (`string`) | 선택 | 최대 32자 / 모양 `^[A-Za-z0-9][A-Za-z0-9 ._-]{0,31}$` | 모드 이름(client 가 mod 일 때 필수, web 이면 보내지 않는다). 게임 채팅·기기 목록에 보인다 |
| `ver` | 글 (`string`) | 필수 | 최대 24자 / 모양 `^[0-9A-Za-z.+_-]{1,24}$` | 클라이언트 자체 버전(예: 1.0.3) |
| `kid` | 글 (`string`) | 선택 | 최대 43자 / 모양 `^[A-Za-z0-9_-]{43}$` | 저장해 둔 기기 열쇠의 지문. 없으면 새 기기 |
| `fresh` | 참/거짓 (`bool`) | 선택 | — | true = 화면·게임을 새로 열었다(마인크래프트 서버 목록부터). false/없음 = 끊겼다 바로 돌아온 같은 화면(쓰던 마인크래프트 서버로 바로 hello). 그사이 게임에서 나갔거나 마인크래프트 서버나 블록브릿지 서버가 다시 켜졌으면 false 여도 acct·servers 가 온다 |

예시:

```json
{"t":"auth","v":1,"client":"mod","mod":"MyVoice","ver":"1.0.0","kid":"yKTV9mJKezxnQTwJIFRAucbV3A4Qr0UzXHKXsGUlXwE","fresh":true}
```

### `challenge` — 블록브릿지 서버 → 클라이언트

단계: `sign`

연결마다 새로 만드는 1회용 도전값. 클라이언트는 'bb-voice-v1|'+호스트+'|'+nonce 를 개인키로 서명해 sign 으로 보낸다.

| 필드 | 타입 | 필수 | 한도 | 설명 |
| --- | --- | --- | --- | --- |
| `nonce` | 글 (`string`) | 필수 | 최대 43자 | 무작위 32바이트(base64url) |
| `ttl` | 정수 (`int`) | 필수 | 1~600 | 남은 수명(초) |

예시:

```json
{"t":"challenge","nonce":"O1X9sUKHiPBL0UuwNnmaQTymJr_IcBFwFw83_QLh_mM","ttl":30}
```

### `sign` — 클라이언트 → 블록브릿지 서버

단계: `sign`

도전값 서명. 알려진 기기면 등록된 공개키로, 새 기기면 함께 보낸 공개키로 검증한다(그 공개키를 가진 것도 이걸로 증명된다).

| 필드 | 타입 | 필수 | 한도 | 설명 |
| --- | --- | --- | --- | --- |
| `sig` | 글 (`string`) | 필수 | 최대 86자 / 모양 `^[A-Za-z0-9_-]{86}$` | ECDSA P-256 / SHA-256 서명, P1363 형식(r‖s 64바이트) base64url |
| `pub` | 글 (`string`) | 선택 | 최대 200자 / 모양 `^[A-Za-z0-9_-]{60,200}$` | 공개키 SPKI(DER) base64url. 새 기기(kid 없음·모르는 kid)면 필수. 알려진 기기는 빼거나 등록된 것과 같은 공개키를 보낸다(다르면 실패). kid 와 함께 늘 보내면 등록이 지워진 열쇠일 때 4408 대신 keyok 이 와서 바로 다시 인증할 수 있다 |
| `remember` | 참/거짓 (`bool`) | 선택 | — | false = 공용 PC: 블록브릿지 서버가 이 기기를 저장하지 않는다(끊긴 뒤 다시 붙을 수 있게 메모리에만 6시간 두고 잊는다). 새 기기일 때만 뜻이 있다. 말하기 키 도우미는 이 값과 상관없이 저장한다 |

예시:

```json
{"t":"sign","sig":"zxRAa0FLywkxYNmsEp5hXHb12YnE-60_hF6_1Mo_EKWOobMWtiLNstZZx3a3m_1Me42UAPKJZm2nMMCJgv3Lvg","pub":"MFkwEwYHKoZIzj0CAQYIKoZIzj0DAQcDQgAEKdBr3hWqgMtM4syrc4Z1GgwBcOpMrkObUsdmHvVYs4aou3csqGaQELKMULgNgoDTibqHz4cmagVogzz27lc_Vw","remember":true}
```

### `keyok` — 블록브릿지 서버 → 클라이언트

단계: `unverified`

새 기기 열쇠를 받았다. 이제 vauth 로 게임 닉네임을 알려 인증 주소를 받는다.

필드 없음

예시:

```json
{"t":"keyok"}
```

### `vauth` — 클라이언트 → 블록브릿지 서버

단계: `unverified`

게임 닉네임을 알리고 일회용 인증 주소를 받는다(다시 보내면 앞 코드는 무효, 연결당 10번까지).

| 필드 | 타입 | 필수 | 한도 | 설명 |
| --- | --- | --- | --- | --- |
| `nick` | 글 (`string`) | 필수 | 최대 16자 / 모양 `^[A-Za-z0-9_]{3,16}$` | 마인크래프트(자바) 닉네임 |

예시:

```json
{"t":"vauth","nick":"Steve"}
```

### `msauth` — 클라이언트 → 블록브릿지 서버

단계: `unverified`

닉네임 없이 마이크로소프트 계정 확인 전용 일회용 코드를 받는다(답은 vauth, nick 은 빈 값). 이 코드는 게임 접속으로는 확인되지 않고 msdone 으로만 끝나며, 이름은 확인한 마이크로소프트 계정의 것이다. 마이크로소프트 계정 확인이 꺼져 있으면 vauthoff. vauth 와 합쳐 연결당 10번까지.

필드 없음

예시:

```json
{"t":"msauth"}
```

### `nickbad` — 블록브릿지 서버 → 클라이언트

단계: `unverified`

닉네임 형식이 틀렸다.

필드 없음

예시:

```json
{"t":"nickbad"}
```

### `vauthoff` — 블록브릿지 서버 → 클라이언트

단계: `unverified`

지금은 게임 주소 인증을 쓸 수 없다(잠시 뒤 다시).

필드 없음

예시:

```json
{"t":"vauthoff"}
```

### `vauth` — 블록브릿지 서버 → 클라이언트

단계: `unverified`

인증 주소. 사용자가 이 주소(host)로 마인크래프트에 접속하면 블록브릿지 서버가 모장 정품 확인(hasJoined)으로 계정을 확인한다. 만료되면 4412 로 닫힌다.

| 필드 | 타입 | 필수 | 한도 | 설명 |
| --- | --- | --- | --- | --- |
| `code` | 글 (`string`) | 필수 | 최대 6자 | 6자리 숫자 |
| `host` | 글 (`string`) | 필수 | 최대 80자 | 접속할 주소 v######.\<도메인> |
| `ttl` | 정수 (`int`) | 필수 | 1~3600 | 남은 수명(초) |
| `nick` | 글 (`string`) | 필수 | 최대 16자 | 코드가 묶인 닉네임(msauth 로 받은 코드는 빈 값) |

예시:

```json
{"t":"vauth","code":"123456","host":"v123456.blockbrg.com","ttl":120,"nick":"Steve"}
```

### `vseen` — 블록브릿지 서버 → 클라이언트

단계: `unverified`

첫 접속을 받았다: 같은 주소로 한 번 더 접속하면 확인이 끝난다(사기 방지 두 번 접속).

| 필드 | 타입 | 필수 | 한도 | 설명 |
| --- | --- | --- | --- | --- |
| `ttl` | 정수 (`int`) | 필수 | 1~3600 | 두 번째 접속까지 남은 시간(초) |

예시:

```json
{"t":"vseen","ttl":104}
```

### `msdone` — 클라이언트 → 블록브릿지 서버

단계: `unverified`

마이크로소프트 계정 확인을 마치고 같은 탭으로 돌아온 웹 화면이 보낸다. 증표는 그 화면이 확인하러 가기 전에 스스로 만들어 sessionStorage 에 두고(확인 주소에는 SHA-256 만 보냄), 확인이 끝나면 블록브릿지 서버가 확인한 그 브라우저에만 일회용 값(k)을 돌아오는 주소의 # 뒤로 주고, 증표 해시와 k 를 합친 것에 확인한 계정을 3분 걸어 둔다. 새 연결이 증표 원문과 k 를 같이 보내면 맞을 때 verified 가 오고(msauth 로 받은 코드가 없어도 된다), 틀리거나 걸어 둔 것이 없으면 아무 답도 없다(연결당 10번까지). 외부 클라이언트는 쓸 일이 없다.

| 필드 | 타입 | 필수 | 한도 | 설명 |
| --- | --- | --- | --- | --- |
| `r` | 글 (`string`) | 필수 | 최대 43자 / 모양 `^[A-Za-z0-9_-]{43}$` | 일회용 증표(base64url 43자) |
| `k` | 글 (`string`) | 필수 | 최대 43자 / 모양 `^[A-Za-z0-9_-]{43}$` | 확인을 마친 브라우저에만 준 일회용 값(base64url 43자) |

예시:

```json
{"t":"msdone","r":"q8xY2mN0pL4tR7vW1zA3cE5gI9kO6sU-bD_fH2jK4lM","k":"Zt5rB8nV1cX4mK7jH0gF3dS6aQ9wE2yU-oP_iL5kJ8h"}
```

### `verified` — 블록브릿지 서버 → 클라이언트

단계: `unverified`

정품 확인 끝. 이 기기 열쇠가 그 계정(UUID)에 등록됐다(remember:false 면 저장하지 않고 블록브릿지 서버 메모리에만 잠시 둔다).

| 필드 | 타입 | 필수 | 한도 | 설명 |
| --- | --- | --- | --- | --- |
| `name` | 글 (`string`) | 필수 | 최대 16자 | 모장이 확인한 닉네임 |

예시:

```json
{"t":"verified","name":"Steve"}
```

### `acct` — 블록브릿지 서버 → 클라이언트

단계: `idle`

인증된 계정. 이어서 servers 가 온다.

| 필드 | 타입 | 필수 | 한도 | 설명 |
| --- | --- | --- | --- | --- |
| `name` | 글 (`string`) | 필수 | 최대 24자 | 닉네임 |

예시:

```json
{"t":"acct","name":"Steve"}
```

### `servers` — 블록브릿지 서버 → 클라이언트

단계: `idle` `claim`

이 계정이 지금 접속해 있다고 플러그인이 알린 마인크래프트 서버(여러 곳이면 가장 나중에 들어간 하나). 목록 화면에 들어올 때와 바뀔 때 온다.

| 필드 | 타입 | 필수 | 한도 | 설명 |
| --- | --- | --- | --- | --- |
| `s` | 목록 (`array`) | 필수 | 최대 100개 / 항목 { i: 항목 번호(연결마다 다른 불투명 값), n: 마인크래프트 서버 이름, c: 접속 인원, k: 1=허용한 적 있음 / 0=처음 } | 마인크래프트 서버 목록 |
| `sel` | 글 (`string`) | 필수 | 최대 16자 | 마지막에 쓴 마인크래프트 서버의 항목 번호(없으면 빈 글) |

예시:

```json
{"t":"servers","s":[{"i":"AD4lObFbRB","n":"Cozy Fox","c":4,"k":1}],"sel":"AD4lObFbRB"}
```

### `pick` — 클라이언트 → 블록브릿지 서버

단계: `idle`

마인크래프트 서버를 고른다. 허용한 적 있으면 바로 hello, 처음이면 claim. 그사이 목록에서 빠진 항목이면 바뀐 servers 가 온다.

| 필드 | 타입 | 필수 | 한도 | 설명 |
| --- | --- | --- | --- | --- |
| `i` | 글 (`string`) | 필수 | 최대 16자 | servers 의 항목 번호 |

예시:

```json
{"t":"pick","i":"AD4lObFbRB"}
```

### `claim` — 블록브릿지 서버 → 클라이언트

단계: `claim`

처음 보는 마인크래프트 서버: 마인크래프트 서버 이름과 플레이어 이름을 보여 주고 사용자에게 허용/거절을 받는다(마이크를 넘겨도 되는지). claimTtlMs 안에 답이 없으면 denied.

| 필드 | 타입 | 필수 | 한도 | 설명 |
| --- | --- | --- | --- | --- |
| `server` | 글 (`string`) | 필수 | 최대 40자 | 마인크래프트 서버 이름 |
| `player` | 글 (`string`) | 필수 | 최대 24자 | 그 마인크래프트 서버에서의 플레이어 이름 |
| `stok` | 글 (`string`) | 필수 | 최대 32자 | 이 연결의 확인 토큰 — allow/deny 에 그대로 돌려준다 |

예시:

```json
{"t":"claim","server":"Cozy Fox","player":"Steve","stok":"WqcxlNsBlKQF7YchJDVdJePJ"}
```

### `allow` — 클라이언트 → 블록브릿지 서버

단계: `claim`

허용. 이 기기가 그 마인크래프트 서버를 기억하고 바로 연결한다.

| 필드 | 타입 | 필수 | 한도 | 설명 |
| --- | --- | --- | --- | --- |
| `stok` | 글 (`string`) | 필수 | 최대 32자 | claim 의 stok |

예시:

```json
{"t":"allow","stok":"WqcxlNsBlKQF7YchJDVdJePJ"}
```

### `deny` — 클라이언트 → 블록브릿지 서버

단계: `claim`

거절. 목록으로 돌아간다.

| 필드 | 타입 | 필수 | 한도 | 설명 |
| --- | --- | --- | --- | --- |
| `stok` | 글 (`string`) | 필수 | 최대 32자 | claim 의 stok |

예시:

```json
{"t":"deny","stok":"WqcxlNsBlKQF7YchJDVdJePJ"}
```

### `approved` — 블록브릿지 서버 → 클라이언트

단계: `claim`

허용을 받았다. 곧 hello 가 온다.

필드 없음

예시:

```json
{"t":"approved"}
```

### `denied` — 블록브릿지 서버 → 클라이언트

단계: `idle` `claim`

거절됐거나 시간이 지났다(또는 같은 사람의 다른 기기가 그 마인크래프트 서버를 확인 중). 목록으로 돌아간다.

필드 없음

예시:

```json
{"t":"denied"}
```

### `hello` — 블록브릿지 서버 → 클라이언트

단계: `idle` `claim` `live`

마인크래프트 서버 음성에 연결됐다.

| 필드 | 타입 | 필수 | 한도 | 설명 |
| --- | --- | --- | --- | --- |
| `sid` | 정수 (`int`) | 필수 | 1~65000 | 내 연결 번호 |
| `server` | 글 (`string`) | 필수 | 최대 40자 | 마인크래프트 서버 이름 |
| `name` | 글 (`string`) | 필수 | 최대 24자 | 내 플레이어 이름 |
| `role` | 값 중 하나 (`enum`) | 필수 | `both` · `talk` · `listen` · `none` | 이 기기의 역할 |
| `multi` | 참/거짓 (`bool`) | 필수 | — | true = 같은 사람의 다른 기기가 이미 붙어 있어서, 그 기기가 맡지 않은 역할만 받았다 |

예시:

```json
{"t":"hello","sid":12,"server":"Cozy Fox","name":"Steve","role":"both","multi":false}
```

### `me` — 블록브릿지 서버 → 클라이언트

단계: `live`

내 상태(바뀔 때만).

| 필드 | 타입 | 필수 | 한도 | 설명 |
| --- | --- | --- | --- | --- |
| `online` | 참/거짓 (`bool`) | 필수 | — | 게임에 접속해 있는가. 게임에서 나가면 false 가 오고 이 연결은 그대로 열려 있다(다음에 다시 연결하면 목록부터) |
| `name` | 글 (`string`) | 필수 | 최대 24자 | 플레이어 이름 |
| `kind` | 값 중 하나 (`enum`) | 필수 | `web` · `mod` | 이 기기의 클라이언트 종류 |
| `role` | 값 중 하나 (`enum`) | 필수 | `both` · `talk` · `listen` · `none` | 이 기기의 역할 |
| `speak` | 참/거짓 (`bool`) | 필수 | — | 지금 말할 수 있는가 |
| `listen` | 참/거짓 (`bool`) | 필수 | — | 지금 들을 수 있는가 |
| `why` | 글 (`string`) | 필수 | 최대 60자 | 못 하는 까닭(코드 no-use·perm-speak·perm-listen·muted 또는 안내 글, 없으면 빈 글) |
| `cast` | 목록 (`array`) | 필수 | 최대 20개 / 항목 채널 이름 | 말하는 채널 |
| `hear` | 목록 (`array`) | 필수 | 최대 20개 / 항목 채널 이름 | 듣는 채널 |
| `room` | 글 (`string`) | 필수 | 최대 24자 | 채널 안 사람끼리만 들리는 채널(없으면 빈 글) |
| `range` | 정수 (`int`) | 필수 | 0~128 | 마인크래프트 서버의 기본 거리(블록) |
| `earphones` | 참/거짓 (`bool`) | 필수 | — | 마인크래프트 서버 주인이 '이어폰 필수'를 켰는가. true 면 클라이언트는 연결할 때마다 이어폰을 꼈는지 사용자에게 확인받은 뒤에 마이크 소리를 보낸다(확인 전에도 듣기는 된다, 확인 결과는 저장하지 않는다) |

예시:

```json
{"t":"me","online":true,"name":"Steve","kind":"mod","role":"both","speak":true,"listen":true,"why":"","cast":[],"hear":["team"],"room":"","range":48,"earphones":false}
```

### `who` — 블록브릿지 서버 → 클라이언트

단계: `live`

같은 마인크래프트 서버 음성에 붙은 사람. 연결하면 이미 붙어 있는 사람마다 하나씩, 그 뒤에는 들어올 때마다 온다. 이 기기 자신도 한 번 온다(sid 가 hello 의 sid 와 같음).

| 필드 | 타입 | 필수 | 한도 | 설명 |
| --- | --- | --- | --- | --- |
| `sid` | 정수 (`int`) | 필수 | 1~65000 | 연결 번호 |
| `name` | 글 (`string`) | 필수 | 최대 24자 | 플레이어 이름 |
| `same` | 참/거짓 (`bool`) | 필수 | — | true = 이 기기 자신이거나 나의 다른 기기(목록에 보이지 않게) |
| `dev` | 글 (`string`) | 선택 | 최대 40자 | 나의 다른 기기일 때만: 그 기기 이름('웹' 또는 '모드(이름)') |

예시:

```json
{"t":"who","sid":13,"name":"Alex","same":false}
```

### `gone` — 블록브릿지 서버 → 클라이언트

단계: `live`

그 연결이 나갔다.

| 필드 | 타입 | 필수 | 한도 | 설명 |
| --- | --- | --- | --- | --- |
| `sid` | 정수 (`int`) | 필수 | 1~65000 | 연결 번호 |

예시:

```json
{"t":"gone","sid":13}
```

### `talk` — 블록브릿지 서버 → 클라이언트

단계: `live`

지금 말하는 사람 중 내가 실제로 듣는 사람만(바뀔 때만).

| 필드 | 타입 | 필수 | 한도 | 설명 |
| --- | --- | --- | --- | --- |
| `s` | 목록 (`array`) | 필수 | 최대 500개 / 항목 { i: sid, n: 이름, b: 1=채널로만 들림 } | 말하는 사람 |

예시:

```json
{"t":"talk","s":[{"i":13,"n":"Alex","b":0}]}
```

### `pvs` — 블록브릿지 서버 → 클라이언트

단계: `live`

사람별 음량(내가 정한 값, 바뀔 때만).

| 필드 | 타입 | 필수 | 한도 | 설명 |
| --- | --- | --- | --- | --- |
| `m` | 객체 (`object`) | 필수 | 항목 { sid: 0~200 } | 연결 번호별 음량(%) |

예시:

```json
{"t":"pvs","m":{"13":80}}
```

### `pv` — 클라이언트 → 블록브릿지 서버

단계: `live`

사람별 음량 바꾸기(플러그인에 전해져 게임 설정과 같은 값이 된다). 단계: 0·20·40·60·80·100·125·150·200 에 맞춘다.

| 필드 | 타입 | 필수 | 한도 | 설명 |
| --- | --- | --- | --- | --- |
| `id` | 정수 (`int`) | 필수 | 1~65000 | 대상 sid |
| `v` | 정수 (`int`) | 필수 | 0~200 | 음량(%) |

예시:

```json
{"t":"pv","id":13,"v":80}
```

### `role` — 클라이언트 → 블록브릿지 서버

단계: `live`

이 기기의 역할. 같은 사람의 두 기기는 역할이 겹치지 않는다(나중에 정한 기기가 이긴다).

| 필드 | 타입 | 필수 | 한도 | 설명 |
| --- | --- | --- | --- | --- |
| `role` | 값 중 하나 (`enum`) | 필수 | `both` · `talk` · `listen` · `none` | both 말하고 듣기 · talk 말하기만 · listen 듣기만 · none 둘 다 끔 |

예시:

```json
{"t":"role","role":"listen"}
```

### `role` — 블록브릿지 서버 → 클라이언트

단계: `live`

다른 기기가 역할을 가져가서 이 기기의 역할이 바뀌었다.

| 필드 | 타입 | 필수 | 한도 | 설명 |
| --- | --- | --- | --- | --- |
| `role` | 값 중 하나 (`enum`) | 필수 | `both` · `talk` · `listen` · `none` | 바뀐 역할 |

예시:

```json
{"t":"role","role":"talk"}
```

### `leave` — 클라이언트 → 블록브릿지 서버

단계: `live`

마인크래프트 서버 음성에서 나와 목록으로(4418 로 닫힌다, 인증은 그대로). 다시 붙을 때 fresh:true.

필드 없음

예시:

```json
{"t":"leave"}
```

### `hud` — 클라이언트 → 블록브릿지 서버

단계: `live`

게임 화면 마이크 표시(마이크 HUD)를 보일지와 자리. 블록브릿지 서버는 저장하지 않고 메모리에만 두어 마인크래프트 서버 플러그인에 전한다. 연결할 때마다 다시 보낸다.

| 필드 | 타입 | 필수 | 한도 | 설명 |
| --- | --- | --- | --- | --- |
| `show` | 참/거짓 (`bool`) | 필수 | — | true 보이기 · false 숨기기 |
| `pos` | 값 중 하나 (`enum`) | 필수 | `tl` · `tr` · `bl` · `br` · `tc` | 자리: tl 왼쪽 위 · tr 오른쪽 위 · bl 왼쪽 아래 · br 오른쪽 아래 · tc 위 가운데 (셰이더를 쓸 수 없는 화면에서는 늘 보스바 자리) |

예시:

```json
{"t":"hud","show":true,"pos":"tr"}
```

### `lvl` — 클라이언트 → 블록브릿지 서버

단계: `live`

마이크 입력 크기 단계(게임 화면 마이크 HUD 의 막대 미터). 바뀔 때만 보내고(같은 값 반복 금지) 초당 4번 정도까지. 말하기 역할 기기 것만 쓴다. 블록브릿지 서버는 저장·기록하지 않고 메모리에서 마인크래프트 서버 플러그인에 전하기만 한다. 마이크를 끄거나 못 쓰면 0.

| 필드 | 타입 | 필수 | 한도 | 설명 |
| --- | --- | --- | --- | --- |
| `v` | 정수 (`int`) | 필수 | 0~8 | 단계: 0 소리 없음 ~ 8 가장 큼 |

예시:

```json
{"t":"lvl","v":5}
```

### `unlink` — 클라이언트 → 블록브릿지 서버

단계: `idle` `claim` `live` `ptt`

이 기기 등록 취소(4416 으로 닫힌다). 클라이언트도 개인키를 지운다. 말하기 키 기기가 스스로 짝을 풀 때도 이것이다.

필드 없음

예시:

```json
{"t":"unlink"}
```

### `pttlink` — 블록브릿지 서버 → 클라이언트

단계: `live`

음성 웹: 이 플레이어의 말하기 키 기기 상태와 설정. 마인크래프트 서버 음성에 붙을 때와 바뀔 때 온다.

| 필드 | 타입 | 필수 | 한도 | 설명 |
| --- | --- | --- | --- | --- |
| `paired` | 참/거짓 (`bool`) | 필수 | — | 말하기 키 기기가 등록돼 있는가 |
| `linked` | 참/거짓 (`bool`) | 필수 | — | 말하기 키 기기가 지금 블록브릿지 서버에 연결돼 있는가(false 가 오면 말하기 키는 끔으로 본다) |
| `vk` | 정수 (`int`) | 필수 | 0~255 | 기기가 지켜보는 키(윈도우 가상 키 코드). 0 = 모름(연결 안 됨) |
| `auto` | 참/거짓 (`bool`) | 선택 | — | 윈도우를 켤 때 같이 켜지는가(말하기 키 도우미만. PC 앱이면 없음) |
| `src` | 값 중 하나 (`enum`) | 선택 | `helper` · `pc` | 연결된 기기 종류(연결 안 됨이면 없음) |

예시:

```json
{"t":"pttlink","paired":true,"linked":true,"vk":86,"auto":true,"src":"helper"}
```

### `pttreq` — 클라이언트 → 블록브릿지 서버

단계: `idle` `live`

음성 웹만(인증된 뒤): 주소의 ?ptt= 로 받은 짝 요청이 살아 있는지 묻는다. 처음 물은 플레이어에게 묶인다(다른 플레이어는 확인할 수 없다). 연결당 pttReqPerConn 번까지.

| 필드 | 타입 | 필수 | 한도 | 설명 |
| --- | --- | --- | --- | --- |
| `tok` | 글 (`string`) | 필수 | 최대 109자 / 모양 `^[A-Za-z0-9_-]{22}\.[A-Za-z0-9_-]{86}$` | \<rid>.\<sig> |

예시:

```json
{"t":"pttreq","tok":"3CrUZL5uLdXU5BRZeLfsxA.OU7WnyFnu_K2idl65wpgje37spHYw9I7_Th6ir04Uv-BSQKuIPOg7_0sjIr0gU56aSOA_ww_lbKC_HF05xH0sQ"}
```

### `pttreq` — 블록브릿지 서버 → 클라이언트

단계: `idle` `live`

짝 요청 확인 결과. ok:false 면 없음·만료·이미 쓰임·다른 플레이어·다른 인터넷 연결을 가르지 않는다.

| 필드 | 타입 | 필수 | 한도 | 설명 |
| --- | --- | --- | --- | --- |
| `ok` | 참/거짓 (`bool`) | 필수 | — | 확인할 수 있는 요청인가 |
| `near` | 참/거짓 (`bool`) | 필수 | — | true = 기기와 이 화면이 같은 인터넷 연결(같은 공인 IP, IPv6 는 /64)에서 왔다. ok:true 이면 항상 true(같은 인터넷 연결로 확인된 요청만 찾아 줌). 다르거나 IPv4·IPv6 가 섞여 확인할 수 없으면 ok:false |
| `src` | 값 중 하나 (`enum`) | 선택 | `helper` · `pc` | 요청한 기기 종류(ok 일 때) |

예시:

```json
{"t":"pttreq","ok":true,"near":true,"src":"helper"}
```

### `pttpair` — 클라이언트 → 블록브릿지 서버

단계: `idle` `live`

음성 웹만: 짝 요청에 답한다. allow:true 면 그 기기 공개키를 이 연결의 검증된 플레이어에 등록하고, false 면 요청을 지운다(기기 연결은 4416).

| 필드 | 타입 | 필수 | 한도 | 설명 |
| --- | --- | --- | --- | --- |
| `tok` | 글 (`string`) | 필수 | 최대 109자 / 모양 `^[A-Za-z0-9_-]{22}\.[A-Za-z0-9_-]{86}$` | \<rid>.\<sig> |
| `allow` | 참/거짓 (`bool`) | 필수 | — | true = 연결 · false = 거절 |

예시:

```json
{"t":"pttpair","tok":"3CrUZL5uLdXU5BRZeLfsxA.OU7WnyFnu_K2idl65wpgje37spHYw9I7_Th6ir04Uv-BSQKuIPOg7_0sjIr0gU56aSOA_ww_lbKC_HF05xH0sQ","allow":true}
```

### `pttpaired` — 블록브릿지 서버 → 클라이언트

단계: `idle` `live`

pttpair 결과.

| 필드 | 타입 | 필수 | 한도 | 설명 |
| --- | --- | --- | --- | --- |
| `ok` | 참/거짓 (`bool`) | 필수 | — | true = 짝을 맺었다 |

예시:

```json
{"t":"pttpaired","ok":true}
```

### `pttset` — 클라이언트 → 블록브릿지 서버

단계: `live`

음성 웹만: 이 플레이어의 말하기 키 기기 설정을 바꾼다. 기기가 연결돼 있을 때만 전해지고, 기기가 적용한 값은 pttlink 로 돌아온다.

| 필드 | 타입 | 필수 | 한도 | 설명 |
| --- | --- | --- | --- | --- |
| `vk` | 정수 (`int`) | 선택 | 1~255 | 윈도우 가상 키 코드. 쓸 수 있는 키: A~Z(65~90)·0~9(48~57)·F1~F24(112~135)·숫자판 0~9(96~105)·마우스 가운데 단추(4)·옆 단추 4(5)·옆 단추 5(6). 기기는 그 밖의 값을 받지 않는다 |
| `auto` | 참/거짓 (`bool`) | 선택 | — | 윈도우를 켤 때 같이 켜기(말하기 키 도우미만) |

예시:

```json
{"t":"pttset","vk":86,"auto":false}
```

### `pttunlink` — 클라이언트 → 블록브릿지 서버

단계: `live`

음성 웹만: 이 플레이어의 말하기 키 기기 짝을 푼다(기기가 연결돼 있으면 4416 으로 끊긴다). 연결돼 있지 않아도 등록은 지워진다.

필드 없음

예시:

```json
{"t":"pttunlink"}
```

### `ptt` — 블록브릿지 서버 → 클라이언트

단계: `live`

음성 웹: 짝 맺은 도우미의 말하기 키 상태를 그대로 전한다. 도우미가 끊기거나 pttStaleMs 동안 소식이 없으면 on:false 가 온다.

| 필드 | 타입 | 필수 | 한도 | 설명 |
| --- | --- | --- | --- | --- |
| `on` | 참/거짓 (`bool`) | 필수 | — | true = 키를 누르고 있다 |

예시:

```json
{"t":"ptt","on":true}
```

### `pairneed` — 블록브릿지 서버 → 클라이언트

단계: `pair`

말하기 키 기기: 새 열쇠를 확인했다. 기기가 만든 1회용 요청 id 와 그 서명을 pairreq 로 보낸다(게임 주소 인증은 하지 않는다).

필드 없음

예시:

```json
{"t":"pairneed"}
```

### `pairreq` — 클라이언트 → 블록브릿지 서버

단계: `pair`

말하기 키 기기: 짝 요청. rid 는 기기가 만든 무작위 16바이트(base64url 22자), sig 는 pairPayload 서명. 연결 하나에 한 번. 받으면 pairwait 가 온다.

| 필드 | 타입 | 필수 | 한도 | 설명 |
| --- | --- | --- | --- | --- |
| `rid` | 글 (`string`) | 필수 | 최대 22자 / 모양 `^[A-Za-z0-9_-]{22}$` | 기기가 만든 1회용 요청 id |
| `sig` | 글 (`string`) | 필수 | 최대 86자 / 모양 `^[A-Za-z0-9_-]{86}$` | pairPayload(bb-voice-v1-pair\|host\|rid) 의 P1363 서명(base64url) |
| `src` | 값 중 하나 (`enum`) | 필수 | `helper` · `pc` | helper = 말하기 키 도우미 · pc = 블록브릿지 PC 앱 |

예시:

```json
{"t":"pairreq","rid":"3CrUZL5uLdXU5BRZeLfsxA","sig":"OU7WnyFnu_K2idl65wpgje37spHYw9I7_Th6ir04Uv-BSQKuIPOg7_0sjIr0gU56aSOA_ww_lbKC_HF05xH0sQ","src":"helper"}
```

### `pairwait` — 블록브릿지 서버 → 클라이언트

단계: `pair`

짝 요청을 받았다. 기기는 이 PC 의 기본 브라우저로 음성 웹 주소에 ?ptt=\<rid>.\<sig> 를 붙여 연다. 플레이어가 음성 웹에서 확인하면 paired, 거절하면 4416, 수명이 지나면 4412 로 닫힌다.

| 필드 | 타입 | 필수 | 한도 | 설명 |
| --- | --- | --- | --- | --- |
| `ttl` | 정수 (`int`) | 필수 | 1~3600 | 남은 수명(초) |

예시:

```json
{"t":"pairwait","ttl":600}
```

### `paired` — 블록브릿지 서버 → 클라이언트

단계: `pair`

짝을 맺었다. 이 열쇠가 그 플레이어의 말하기 키 기기로 등록됐다(한 사람에 pttPerPlayer 개: 앞 기기는 등록 취소). 이어서 pttok 이 온다.

| 필드 | 타입 | 필수 | 한도 | 설명 |
| --- | --- | --- | --- | --- |
| `name` | 글 (`string`) | 필수 | 최대 24자 | 짝 맺은 플레이어 닉네임 |

예시:

```json
{"t":"paired","name":"Steve"}
```

### `pttok` — 블록브릿지 서버 → 클라이언트

단계: `ptt`

말하기 키 도우미로 연결됐다. 그 플레이어의 음성 웹 연결 상태가 바뀔 때마다 다시 온다.

| 필드 | 타입 | 필수 | 한도 | 설명 |
| --- | --- | --- | --- | --- |
| `name` | 글 (`string`) | 필수 | 최대 24자 | 짝 맺은 플레이어 닉네임 |
| `web` | 참/거짓 (`bool`) | 필수 | — | 그 플레이어의 음성 웹이 지금 마인크래프트 서버 음성에 연결돼 있는가 |

예시:

```json
{"t":"pttok","name":"Steve","web":true}
```

### `pttcfg` — 클라이언트 → 블록브릿지 서버

단계: `ptt`

말하기 키 기기: 지금 설정을 알린다. pttok 을 받은 뒤 한 번, 설정이 바뀔 때마다. 블록브릿지 서버는 저장하지 않고 음성 웹에 pttlink 로 전한다.

| 필드 | 타입 | 필수 | 한도 | 설명 |
| --- | --- | --- | --- | --- |
| `vk` | 정수 (`int`) | 필수 | 1~255 | 지켜보는 키(윈도우 가상 키 코드) |
| `auto` | 참/거짓 (`bool`) | 선택 | — | 윈도우를 켤 때 같이 켜지는가(바꿀 수 있는 기기만 보낸다) |
| `src` | 값 중 하나 (`enum`) | 필수 | `helper` · `pc` | helper = 말하기 키 도우미 · pc = 블록브릿지 PC 앱 |

예시:

```json
{"t":"pttcfg","vk":86,"auto":true,"src":"helper"}
```

### `pttset` — 블록브릿지 서버 → 클라이언트

단계: `ptt`

말하기 키 기기: 음성 웹에서 바꾼 설정. 기기는 쓸 수 있는 값만 적용하고 pttcfg 로 지금 설정을 다시 알린다.

| 필드 | 타입 | 필수 | 한도 | 설명 |
| --- | --- | --- | --- | --- |
| `vk` | 정수 (`int`) | 선택 | 1~255 | 윈도우 가상 키 코드. 쓸 수 있는 키: A~Z(65~90)·0~9(48~57)·F1~F24(112~135)·숫자판 0~9(96~105)·마우스 가운데 단추(4)·옆 단추 4(5)·옆 단추 5(6). 기기는 그 밖의 값을 받지 않는다 |
| `auto` | 참/거짓 (`bool`) | 선택 | — | 윈도우를 켤 때 같이 켜기 |

예시:

```json
{"t":"pttset","vk":86,"auto":false}
```

### `ptt` — 클라이언트 → 블록브릿지 서버

단계: `ptt`

말하기 키 상태. 누르면 on:true, 떼면 on:false. 누르고 있는 동안 pttRefreshMs 마다 on:true 를 다시 보낸다. 블록브릿지 서버는 같은 플레이어의 음성 웹 연결에 그대로 전한다. 이 연결은 소리 조각을 보낼 수도 받을 수도 없다.

| 필드 | 타입 | 필수 | 한도 | 설명 |
| --- | --- | --- | --- | --- |
| `on` | 참/거짓 (`bool`) | 필수 | — | true = 키를 누르고 있다 |

예시:

```json
{"t":"ptt","on":true}
```

## 소리 형식

| 항목 | 값 |
| --- | --- |
| 표본 빈도 | 16000 Hz |
| 채널 | 모노(1) |
| 부호화 | G.711 μ-law |
| 조각 길이 | 20ms (320표본) |
| 조각 크기 | 320바이트 |

말할 때만 조각을 보내요. 말할 수 없는 상태(`me` 의 `speak` 가 `false` 이고 `cast` 도 비어 있음, 역할이 `listen`·`none`, 플러그인이 상태를 알리지 않는 동안)에 보낸 조각은 아무 답 없이 버려요. 받은 조각에는 거리·채널·사람별 음량이 이미 반영돼 있어서 그대로 재생하면 돼요.

### 이진 메시지 종류 1 — 클라이언트 → 블록브릿지 서버 (323바이트)

내 목소리 한 조각. 말할 때만 보낸다.

| 순서 | 이름 | 바이트 | 설명 |
| --- | --- | --- | --- |
| 1 | `type` | 1 | 항상 1 |
| 2 | `seq` | 2 | 순번(부호 없는 16비트, 빅엔디언, 0~65535 순환) |
| 3 | `audio` | 320 | μ-law 320바이트(16kHz 모노 20ms) |

### 이진 메시지 종류 2 — 블록브릿지 서버 → 클라이언트 (326바이트)

다른 사람 목소리 한 조각. 거리·채널·사람별 음량은 블록브릿지 서버가 이미 소리에 반영했다.

| 순서 | 이름 | 바이트 | 설명 |
| --- | --- | --- | --- |
| 1 | `type` | 1 | 항상 2 |
| 2 | `sid` | 2 | 말한 사람의 연결 번호(who 의 sid, 빅엔디언) |
| 3 | `flags` | 1 | 128 비트 = 채널로만 들리는 소리, 낮은 7비트 = 재생 음량(0~127, 지금은 늘 127) |
| 4 | `seq` | 2 | 말한 사람이 붙인 순번(빅엔디언) |
| 5 | `audio` | 320 | μ-law 320바이트 |

## 오류

연결을 받지 않으면 HTTP 상태로, 연결한 뒤의 실패는 웹소켓 닫힘 코드로 알려 줘요(`nickbad`·`vauthoff`·`denied` 처럼 연결을 닫지 않고 글 메시지로 알려 주는 것은 메시지 레퍼런스에 있어요). 닫힘 이유(reason) 글은 사람이 읽는 참고용이라 바뀔 수 있으니 코드로 판단하세요. '다시 연결' 칸이 '하지 않음'이거나 '새 열쇠로'인 코드에서 같은 열쇠로 곧바로 다시 붙지 마세요.

### 웹소켓 닫힘 코드

| 코드 | 이름 | 뜻 | 다시 연결 |
| --- | --- | --- | --- |
| 4400 | `bad` | 첫 메시지가 틀렸다(형식·필드·Origin 과 client 불일치) | 고친 뒤 |
| 4401 | `auth-timeout` | auth 가 authWaitMs 안에 오지 않았다 | 바로 |
| 4408 | `auth-failed` | 기기 확인 실패(서명 틀림·도전값 만료·모르는 기기·다른 공개키·기기 종류가 등록 때와 다름·짝 요청 서명 틀림). 등록을 취소했거나 오래 쓰지 않아 등록이 지워진 기기도 모르는 기기다. 모르는 기기면 열쇠를 지우고 새로 등록한다 | 새 열쇠로 |
| 4409 | `replaced` | 같은 기기 열쇠의 새 연결이 이 연결을 대신했다(같은 IP 에서 다시 붙음) | 하지 않음 |
| 4410 | `server-off` | 마인크래프트 서버가 꺼졌다 | 마인크래프트 서버가 켜진 뒤 |
| 4412 | `code-expired` | 인증 주소·말하기 키 짝 요청이 만료됐다. keyok 뒤 vauthWaitMs 안에 vauth 를 보내지 않았을 때도 | 바로(새 코드) |
| 4414 | `busy` | 연결 요청·서명 실패·인증을 기다리는 새 기기가 너무 많다 | 잠시 뒤 |
| 4416 | `unlinked` | 이 기기 등록을 취소했다(말하기 키 기기는 음성 웹에서 짝을 풀었거나 짝 요청을 거절했거나 같은 사람이 새 기기와 짝을 맺었을 때도) | 새 열쇠로 |
| 4417 | `cloned` | 같은 기기 열쇠가 서로 다른 IP 에서 동시에 쓰였다: 둘 다 끊고 그 기기 등록을 취소했다 | 새 열쇠로, 다시 인증 |
| 4418 | `left` | 마인크래프트 서버 음성에서 나왔다(목록으로). leave 를 보냈거나 그 플레이어가 게임에서 /bb voice unlink 를 입력했다 | 바로(fresh:true) |
| 4419 | `too-many-devices` | 이 계정은 이 마인크래프트 서버에 이미 기기가 한도(devicesPerPlayer)만큼 붙어 있다 | 다른 기기를 끊은 뒤 |
| 4420 | `maintenance` | 블록브릿지 점검·휴업 중 | 점검이 끝난 뒤 |
| 4426 | `version` | 지원하지 않는 프로토콜 버전 | 클라이언트를 업데이트한 뒤 |

### 연결 요청 거절 (HTTP)

| 상태 | 뜻 |
| --- | --- |
| 403 | Origin 이 음성 웹 주소가 아니다(브라우저의 다른 사이트). Origin 이 없는 연결(모드)은 허용 |
| 404 | 주소가 /voice/v1/ws 가 아니다 |
| 429 | 같은 IP 의 연결 요청이 분당 한도를 넘었다 |

## 속도 제한과 크기 제한

| 이름 | 값 | 설명 |
| --- | --- | --- |
| `authWaitMs` | 5000 | 연결 뒤 첫 메시지(auth)를 기다리는 시간 |
| `nonceTtlMs` | 30000 | 도전값(nonce) 수명 — 이 안에 sign 을 보내야 한다(1회용) |
| `signFailMax` | 5 | 같은 기기 열쇠(kid)로 서명 실패를 허용하는 횟수(아래 시간 창 안) |
| `signFailIpMax` | 20 | 같은 IP 에서 서명 실패를 허용하는 횟수(아래 시간 창 안) |
| `signFailWindowMs` | 600000 | 서명 실패를 세는 시간 창 |
| `upgradesPerIpPerMin` | 60 | 같은 IP 의 웹소켓 연결 요청(분당) |
| `sessionsPerIpPerMin` | 20 | 같은 IP 가 새 기기 열쇠로 인증을 시작하는 횟수(분당, 넘으면 4414). 등록된 기기의 다시 연결은 세지 않는다 |
| `unverifiedPerNet` | 5 | 같은 인터넷 연결(IPv4 주소 하나, IPv6 는 /48)에서 동시에 게임 주소 인증을 기다릴 수 있는 새 기기 연결 수(넘으면 4414) |
| `firstMsgMaxBytes` | 400 | auth·sign 메시지 크기 상한 |
| `textMaxBytes` | 300 | 그 밖의 글(JSON) 메시지 크기 상한 |
| `cmdPer10s` | 20 | 연결 뒤 명령 수(10초당, role·hud·leave·unlink 와 말하기 키 기기 관련 메시지를 합쳐서). 넘으면 버린다 |
| `pvPerSec` | 12 | 사람별 음량 변경(pv) 수(초당) |
| `lvlPerSec` | 6 | 마이크 입력 미터 단계(lvl) 수(초당, 넘으면 버린다. 바뀔 때만 초당 4번 정도가 정상) |
| `framesPerSec` | 60 | 보내는 소리 조각 수(초당, 넘으면 버린다. 20ms 조각이면 50개가 정상) |
| `devicesPerPlayer` | 2 | 한 사람(마인크래프트 계정)이 한 마인크래프트 서버에 동시에 붙일 수 있는 기기 수(웹·모드 합쳐서). 넘는 기기는 4419 로 거절 |
| `vauthWaitMs` | 60000 | keyok 뒤 vauth 를 기다리는 시간(지나면 4412) |
| `vauthTtlMs` | 120000 | 게임 주소 인증 코드 수명 |
| `claimTtlMs` | 20000 | 처음 보는 마인크래프트 서버 허용 확인을 기다리는 시간 |
| `probeMs` | 3000 | 같은 기기 열쇠가 다른 IP 에서 붙을 때 앞 연결이 살아 있는지 확인하는 시간 |
| `pingMs` | 25000 | 블록브릿지 서버가 보내는 웹소켓 ping 간격(답이 없으면 끊는다) |
| `pttPerPlayer` | 1 | 한 사람(마인크래프트 계정)이 등록해 둘 수 있는 말하기 키 기기 수(말하기 키 도우미·PC 앱 합쳐서). 소리 기기가 아니라서 devicesPerPlayer(소리 기기 한도)에는 세지 않는다. 새 기기와 짝을 맺으면 앞 기기는 등록 취소(4416) |
| `pttPairTtlMs` | 600000 | 말하기 키 기기의 짝 요청 수명(1회용). 이 안에 음성 웹에서 확인해야 한다(인증부터 하는 시간 포함). 지나면 기기 연결은 4412 |
| `pttReqPerConn` | 10 | 음성 웹 연결 하나가 짝 요청을 확인(pttreq·pttpair)할 수 있는 횟수 |
| `pttPerSec` | 20 | 도우미가 보내는 ptt 메시지 수(초당, 넘으면 버린다) |
| `pttRefreshMs` | 1000 | 도우미가 키를 누르고 있는 동안 {"t":"ptt","on":true} 를 다시 보내는 간격 |
| `pttStaleMs` | 3000 | on 뒤에 이 시간 동안 소식이 없으면 블록브릿지 서버와 음성 웹이 끔으로 본다(켜진 채로 남지 않게) |

한도를 넘으면 이렇게 돼요.

- `auth`·`sign` 이 `firstMsgMaxBytes` 를 넘거나 정의에 맞지 않으면 4400 으로 닫혀요. `auth` 가 `authWaitMs` 안에 오지 않으면 4401, `sign` 이 도전값 수명 안에 오지 않으면 4408 이에요.
- 그 밖의 글 메시지가 `textMaxBytes` 를 넘거나, 정의에 없는 종류·필드·값이거나, 지금 단계의 메시지가 아니면 아무 답 없이 버려요.
- `cmdPer10s`·`pvPerSec`·`lvlPerSec`·`framesPerSec`·`pttPerSec` 를 넘은 메시지와 소리 조각도 아무 답 없이 버려요.
- 서명 실패가 `signFailMax`(같은 기기 열쇠)·`signFailIpMax`(같은 IP)를 넘으면 `signFailWindowMs` 가 지날 때까지 4414 로 닫혀요. 같은 IP 가 새 기기 인증을 `sessionsPerIpPerMin` 넘게 시작하거나, 같은 인터넷 연결에서 인증을 기다리는 새 기기가 `unverifiedPerNet` 개를 넘어도 4414 예요.
- `keyok` 뒤 `vauthWaitMs` 안에 `vauth` 를 보내지 않으면 4412 로 닫혀요. `vauth` 를 보낸 뒤에는 답에 있는 `ttl` 초가 지나면 4412 예요.
- 같은 IP 의 웹소켓 연결 요청이 `upgradesPerIpPerMin` 을 넘으면 HTTP 429 예요.
- 다시 연결할 때는 바로 붙지 말고 1초 정도부터 시작해 기다리는 시간을 늘려 가세요(지수 백오프).

## 보안 주의

- **개인키는 기기 밖으로 보내지 않아요.** 블록브릿지 서버도 개인키를 묻지 않아요. 로그·오류 보고·설정 파일 공유에 섞이지 않게 해 주세요.
- **개인키는 운영체제의 보안 저장소에 두세요.** Windows 자격 증명 관리자(DPAPI), macOS 키체인, Linux Secret Service(GNOME 키링·KWallet) 같은 곳이에요. 어쩔 수 없이 파일로 둔다면 그 사용자만 읽을 수 있게 권한을 좁혀 주세요.
- **공용 PC** 에서는 `remember:false` 로 등록하고 열쇠를 저장하지 마세요. 블록브릿지 서버도 그 기기를 저장하지 않아요.
- **같은 열쇠를 두 곳에서 쓰지 마세요.** 같은 기기 열쇠가 서로 다른 IP 에서 동시에 연결되면 둘 다 끊고 그 기기 등록을 취소해요(4417). 같은 IP 에서 다시 붙으면 앞 연결을 바꿔요(4409).
- **등록 취소**(`unlink`, 4416)나 4417 을 받으면 저장한 열쇠를 지우세요. 다음에는 새 열쇠로 처음부터 인증해요.
- 모드는 Origin 을 보내지 않고, 사용자가 고른 마인크래프트 서버만 허용하게 해 주세요. 허용 확인(`claim`)을 자동으로 넘기지 마세요.
- 게임 채팅에 모르는 기기 연결 안내가 보이면 `/bb voice unlink` 로 그 마인크래프트 서버에 연결된 내 음성 기기를 모두 끊을 수 있어요(4418). 다음에 그 마인크래프트 서버를 고르면 `claim` 부터 다시 확인해요.
- **기기 열쇠로는 이 규격의 서명할 글(`bb-voice-v1|…`, `bb-voice-v1-pair|…`)에만 서명하세요.** 다른 용도에 같은 열쇠를 쓰거나, 다른 프로그램·모드와 열쇠를 나눠 쓰지 마세요. 모드(프로그램)마다, 설치한 기기마다 열쇠를 따로 만들어요.
- **서명할 글의 호스트는 내가 접속한 주소에서 계산해요.** 블록브릿지 서버나 다른 곳에서 받은 값을 넣지 마세요.
- 공개 주소는 늘 `wss://`(TLS)로 붙어요. `ws://` 는 자기 PC 의 시험용 블록브릿지 서버에만 쓰세요.

## Java 조각 (Fabric, Forge 공통)

모드에 넣을 때 필요한 부분만 모은 조각이에요(그대로 컴파일되는 전체 프로그램은 아니에요. 전체 흐름은 [빠른 시작](#빠른-시작)을 보세요). Java 17 이상의 표준 라이브러리만 써요. Fabric·Forge 어디서든 같은 코드로 돌아가요. 네트워크와 서명은 게임 스레드가 아닌 곳에서 하세요.

```java
// 1) 기기 열쇠 만들기 (처음 한 번)
KeyPairGenerator g = KeyPairGenerator.getInstance("EC");
g.initialize(new ECGenParameterSpec("secp256r1"));
KeyPair kp = g.generateKeyPair();
byte[] spki = kp.getPublic().getEncoded();             // X.509 SubjectPublicKeyInfo(DER) = SPKI
String pub = b64u(spki);
String kid = b64u(MessageDigest.getInstance("SHA-256").digest(spki));
// kp.getPrivate() 는 운영체제 보안 저장소에 둔다

// 2) 도전값 서명 (연결마다)
String host = uri.getHost().toLowerCase(Locale.ROOT) + (uri.getPort() == -1 || uri.getPort() == 443 ? "" : ":" + uri.getPort());
Signature s = Signature.getInstance("SHA256withECDSAinP1363Format"); // r‖s 64바이트 (DER 아님)
s.initSign(privateKey);
s.update(("bb-voice-v1|" + host + "|" + nonce).getBytes(StandardCharsets.UTF_8));
String sig = b64u(s.sign());

static String b64u(byte[] b) { return Base64.getUrlEncoder().withoutPadding().encodeToString(b); }

// 3) 연결 (java.net.http, Origin 헤더를 보내지 않는다)
URI uri = URI.create("wss://voice.blockbrg.com/voice/v1/ws");
WebSocket ws = HttpClient.newHttpClient().newWebSocketBuilder()
    .buildAsync(uri, listener).join();
ws.sendText("{\"t\":\"auth\",\"v\":1,\"client\":\"mod\",\"mod\":\"MyVoice\",\"ver\":\"1.0.0\",\"kid\":\"" + kid + "\",\"fresh\":true}", true);
// listener: challenge 를 받으면 sign 을 보내고(pub 도 함께: 처음 쓰는 열쇠면 필수), 그 뒤 글 메시지는 표대로 처리, 이진 조각(종류 2)은 재생
// onText·onBinary 는 메시지 하나를 여러 번에 나눠 줄 수 있다: last 가 true 일 때까지 모으고, 매번 ws.request(1) 을 부른다
```

`SHA256withECDSA`(DER 형식)를 쓰면 블록브릿지 서버가 서명을 받지 않아요(4400). 반드시 P1363 형식(64바이트)으로 보내 주세요.

## 버전 정책

- 정식 시작 전 준비 기간에는 v1 을 제자리에서 고칠 수 있어요. 바뀐 내용은 이 문서에 바로 반영돼요.
- 정식 시작 뒤에는 기존 클라이언트가 깨지는 변경을 v1 에 넣지 않아요. 그런 변경은 새 경로(`/voice/v2/ws`)의 v2 로 내요.
- v2 가 나와도 v1 은 v2 가 나온 날부터 정해진 기간 동안 더 유지해요. 그 기간과 끝나는 날은 v2 를 낼 때 이 저장소에 함께 알려요. 기간이 끝나면 v1 연결은 4426 으로 닫혀요.
- 필드를 더하는 것처럼 기존 클라이언트가 깨지지 않는 변경은 같은 버전 안에서 해요. 모르는 메시지 종류와 모르는 필드는 무시하도록 만들어 주세요.
- 바뀐 내용은 [CHANGELOG.ko.md](CHANGELOG.ko.md) 에 날짜와 함께 적어요.
