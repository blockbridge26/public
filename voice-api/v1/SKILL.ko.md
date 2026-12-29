---
name: blockbridge-voice-api-v1
description: 블록브릿지 음성 공개 API v1 로 마인크래프트(자바) 음성 모드·클라이언트를 만들 때 쓴다. 웹소켓 연결, ECDSA P-256 기기 열쇠 등록과 도전값 서명, 게임 주소 인증, 메시지·소리 조각 형식, 한도와 닫힘 코드를 다룬다.
---
# 블록브릿지 음성 API v1 (모드·클라이언트 만드는 사람용)

이 파일은 두 부분이에요. **안내**(사람이 쓴 글)와 **규격**(정의 파일에서 자동으로 만든 표). 둘이 다르면 규격이 맞아요.
사람이 읽는 문서는 같은 폴더의 README.ko.md 예요(<https://github.com/blockbridge26/public/tree/main/voice-api/v1>). 이 파일의 영어판은 SKILL.md 예요.

## 안내 (사람이 쓴 글)

### 용어

- **블록브릿지 서버**: 인증·도전값·공개키 저장·소리 중계를 맡는 곳. 웹소켓이 붙는 상대.
- **마인크래프트 서버**: 게임과 블록브릿지 플러그인이 도는 곳. 위치·권한·채널을 계산해 블록브릿지 서버에 알린다.
- 맨말로 쓰지 말고 늘 '블록브릿지 서버' 또는 '마인크래프트 서버'로 부른다.

### 할 것

- 설치마다 ECDSA P-256 열쇠를 하나 만들고 개인키는 운영체제 보안 저장소(Windows 자격 증명 관리자/DPAPI, macOS 키체인, Linux Secret Service)에 둔다.
- `wss://voice.blockbrg.com/voice/v1/ws` 에 **Origin 헤더 없이** 연결하고, 열리자마자(`authWaitMs` 안) `auth` 를 보낸다.
- 서명할 호스트는 내가 접속한 주소에서 계산한다: 소문자, 기본 포트가 아니면 `:포트`.
- `bb-voice-v1|<호스트>|<nonce>` 를 SHA-256 ECDSA **P1363 형식(64바이트)** 으로 서명해 채움 문자 없는 base64url 로 보낸다.
- 인증 주소(`vauth.host`)를 사용자에게 보여 주고, `claim` 도 사용자에게 보여 준 뒤 사용자가 고른 대로 답한다.
- 소리 조각은 말할 때만 보내고, 받은 조각은 말한 사람(`sid`)별로 그대로 재생한다.
- 다시 연결은 닫힘 코드(표의 '다시 연결' 칸)를 보고, 기다리는 시간을 늘려 가며 한다. 4416·4417 이면 저장한 열쇠를 지우고 처음부터.
- `sign` 에는 `pub` 을 늘 함께 보낸다. 등록이 지워진 열쇠면 4408 대신 `keyok` 이 와서 바로 다시 인증할 수 있다.
- 받은 메시지 중 모르는 종류와 모르는 필드는 무시한다.
- 네트워크와 서명은 게임 스레드 밖에서 한다.
- 사용자에게 보이는 글은 정중한 해요체로 쓴다.

### 하지 말 것

- 모드에서 Origin 을 보내지 않는다(HTTP 403, 또는 `client` 불일치로 4400).
- DER 서명(Java 의 `SHA256withECDSA`, 대부분 라이브러리의 기본 출력)을 쓰지 않는다. `sig` 모양에 맞지 않아 4400 으로 닫힌다.
- 블록브릿지 서버나 다른 곳에서 받은 호스트를 서명할 글에 넣지 않는다.
- 정의에 없는 필드를 보내지 않는다. `client:"web"` 에 `mod` 를 넣거나 `client:"mod"` 에서 `mod` 를 빼지 않는다.
- 개인키를 보내거나 로그에 남기지 않는다. 한 열쇠를 두 기기·두 프로그램에서 쓰지 않는다(4417 이면 등록 취소).
- `claim` 을 자동으로 허용하지 않는다. 사용자가 고르지 않은 마인크래프트 서버에 붙지 않는다.
- 받은 조각에 거리·음량 처리를 또 하지 않는다. 이미 반영돼 있다.
- `client:"ptt"` 로 붙지 않는다. 블록브릿지의 말하기 키 도우미와 PC 앱 전용이다.

### 만들 때 점검표

1. 열쇠: P-256 한 번 만들고 개인키는 운영체제 보안 저장소에. `pub` = SPKI DER base64url, `kid` = base64url(SHA-256(SPKI DER)).
2. `wss://voice.blockbrg.com/voice/v1/ws` 에 Origin 없이 연결.
3. `authWaitMs` 안에 첫 메시지: `{"t":"auth","v":1,"client":"mod","mod":"<모드 이름>","ver":"<모드 버전>","kid":"<저장해 둔 것이 있으면>","fresh":true}`
4. `challenge` 를 받으면 `bb-voice-v1|<호스트>|<nonce>` 를 서명(P1363, base64url)해 `pub` 과 함께 `sign` 으로(새 기기면 `pub` 필수).
5. 새 기기: `keyok` → `vauthWaitMs` 안에 `vauth {nick}` → 사용자에게 `host` 를 보여 주기(두 번 접속: 첫 접속 뒤 `vseen`) → `verified` → `acct` → `servers`. `verified` 뒤 열쇠 저장(`remember:true`).
6. 아는 기기: `acct`·`servers` 또는 바로 `hello`. `fresh` 를 빼도 `acct`·`servers` 가 올 수 있으니 둘 다 처리.
7. `servers` 에서 사용자가 고른 항목으로 `pick`. 처음 고르는 마인크래프트 서버면 `claim` 을 보여 주고 사용자가 고른 대로 `allow`/`deny`.
8. `hello` 뒤: 말할 때만 종류 1 이진 조각(323바이트)을 20ms 마다 보내고, 종류 2 조각(326바이트)은 `sid` 별로 재생.
9. 닫힘 코드는 표대로 처리하고, 다시 연결 전에 기다린다.

### 가장 작은 예제 (Node.js 22 이상, 시험함)

같은 파일이 `examples/quickstart.mjs` 에 있고, Python 판은 `examples/quickstart.py` 예요. 임시 열쇠(`remember:false`)로 등록하고 게임 주소 인증을 거쳐 마인크래프트 서버 목록을 보여 줘요.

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

### 흔한 실수

| 증상 | 까닭 | 고치기 |
| --- | --- | --- |
| 연결할 때 HTTP 403 | Origin 헤더를 보냈다 | 모드는 Origin 을 보내지 않는다 |
| `auth` 바로 뒤 4400 | `client:"mod"` 인데 `mod` 가 없음, `ver`·`mod` 가 모양에 안 맞음, 모르는 필드, Origin 이 있는데 `client:"mod"` | `auth` 표 그대로 |
| `sign` 바로 뒤 4400 | DER 서명, 표준 base64·채움 문자, 모르는 필드 | P1363 64바이트, `=` 없는 base64url |
| `sign` 뒤 4408 | 호스트가 틀림(블록브릿지 서버가 준 값, 대문자, 기본 포트를 붙임, 포트를 빠뜨림), 도전값 만료, `kid` 가 `pub` 과 안 맞음, 아는 `kid` 에 다른 `pub`, 등록이 지워진 `kid` 를 `pub` 없이 보냄 | 호스트는 내 주소에서 계산, `nonceTtlMs` 안에 서명, 모르는 열쇠면 지우고 새로 등록 |
| 4401 | `authWaitMs` 안에 `auth` 를 안 보냄(예: 먼저 인사 메시지를 기다림) | 열리자마자 `auth` |
| `keyok` 뒤 4412 | `vauthWaitMs` 안에 `vauth` 를 안 보냈거나, 인증 주소의 `ttl` 이 지남 | 사용자에게 닉네임을 먼저 받아 두고 연결, 만료되면 다시 연결해 새 주소를 받기 |
| 4414 | 서명 실패가 너무 많음, 한 IP 에서 새 기기 인증을 너무 자주 시작함, 인증을 기다리는 연결이 `unverifiedPerNet` 개를 넘음 | 안 쓰는 연결은 닫고 잠시 뒤 다시 |
| 4426 | 지원하지 않는 `v` | `/voice/v1/ws` 에는 `"v":1` |
| 4417 | 같은 열쇠를 두 네트워크에서 동시에 씀(설정 복사, 두 개 실행) | 설치마다 열쇠 하나, 지우고 새로 등록 |
| 4419 | 같은 계정·같은 마인크래프트 서버에 `devicesPerPlayer` 를 넘는 기기 | 다른 기기를 먼저 끊기 |
| 메시지에 아무 답이 없음 | `textMaxBytes` 초과, 모르는 필드·값, 맞지 않는 단계, 속도 제한 초과 | 단계와 표 확인, 한도 지키기 |
| 소리가 깨짐 | 조각 모양이 틀림 | `seq` 는 빅엔디언, μ-law 320바이트·16kHz 모노·20ms |

### 말하기 키 기기 (`client:"ptt"`)

- 블록브릿지가 내주는 윈도우 프로그램(말하기 키 도우미)과 블록브릿지 PC 앱이 쓰는 종류다. 모드는 이 종류로 붙지 않는다.
- 소리 없이 키 상태(`ptt`)만 보낸다. 같은 플레이어의 음성 웹 연결 전부에 `ptt` 로 전해진다.
- 짝 맺기는 창 없이: 기기의 `pairreq`(1회용 rid + 같은 열쇠의 서명) → `pairwait` → 기기가 브라우저로 음성 웹 `?ptt=<rid>.<sig>` 를 연다 → 인증된 음성 웹의 `pttreq`·`pttpair`. 설정은 음성 웹의 `pttset`·`pttunlink`, 기기는 `pttcfg` 로 지금 설정을 알린다.

### 버전

- 지금은 정식 시작 전이라 v1 이 제자리에서 바뀔 수 있다. 정식 시작 뒤 깨지는 변경은 `/voice/v2/ws` 로 나오고, v1 은 v2 가 나온 날부터 정해진 기간 동안 유지된다(기간과 끝나는 날은 v2 를 낼 때 이 저장소에 알린다). 바뀐 내용은 CHANGELOG.ko.md 에 적는다.

## 규격 (voice-protocol-v1.json 에서 자동 생성 — 손으로 고치지 않는다)

### 연결

- 주소: `wss://voice.blockbrg.com/voice/v1/ws` (프로토콜 `blockbridge-voice` 버전 1)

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

### 클라이언트 종류

- client: `web` · `mod` · `ptt`
- 모드 이름 모양: `^[A-Za-z0-9][A-Za-z0-9 ._-]{0,31}$` (최대 32자)
- ver 모양: `^[0-9A-Za-z.+_-]{1,24}$`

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

### 메시지 (JSON 글 메시지, 모든 메시지에 `t` 가 있다. 정의에 없는 종류·필드·값은 버려지고, 첫 메시지 auth·sign 이 틀리면 연결이 닫힌다)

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

#### `auth` — 클라이언트 → 블록브릿지 서버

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

#### `challenge` — 블록브릿지 서버 → 클라이언트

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

#### `sign` — 클라이언트 → 블록브릿지 서버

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

#### `keyok` — 블록브릿지 서버 → 클라이언트

단계: `unverified`

새 기기 열쇠를 받았다. 이제 vauth 로 게임 닉네임을 알려 인증 주소를 받는다.

필드 없음

예시:

```json
{"t":"keyok"}
```

#### `vauth` — 클라이언트 → 블록브릿지 서버

단계: `unverified`

게임 닉네임을 알리고 일회용 인증 주소를 받는다(다시 보내면 앞 코드는 무효, 연결당 10번까지).

| 필드 | 타입 | 필수 | 한도 | 설명 |
| --- | --- | --- | --- | --- |
| `nick` | 글 (`string`) | 필수 | 최대 16자 / 모양 `^[A-Za-z0-9_]{3,16}$` | 마인크래프트(자바) 닉네임 |

예시:

```json
{"t":"vauth","nick":"Steve"}
```

#### `msauth` — 클라이언트 → 블록브릿지 서버

단계: `unverified`

닉네임 없이 마이크로소프트 계정 확인 전용 일회용 코드를 받는다(답은 vauth, nick 은 빈 값). 이 코드는 게임 접속으로는 확인되지 않고 msdone 으로만 끝나며, 이름은 확인한 마이크로소프트 계정의 것이다. 마이크로소프트 계정 확인이 꺼져 있으면 vauthoff. vauth 와 합쳐 연결당 10번까지.

필드 없음

예시:

```json
{"t":"msauth"}
```

#### `nickbad` — 블록브릿지 서버 → 클라이언트

단계: `unverified`

닉네임 형식이 틀렸다.

필드 없음

예시:

```json
{"t":"nickbad"}
```

#### `vauthoff` — 블록브릿지 서버 → 클라이언트

단계: `unverified`

지금은 게임 주소 인증을 쓸 수 없다(잠시 뒤 다시).

필드 없음

예시:

```json
{"t":"vauthoff"}
```

#### `vauth` — 블록브릿지 서버 → 클라이언트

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

#### `vseen` — 블록브릿지 서버 → 클라이언트

단계: `unverified`

첫 접속을 받았다: 같은 주소로 한 번 더 접속하면 확인이 끝난다(사기 방지 두 번 접속).

| 필드 | 타입 | 필수 | 한도 | 설명 |
| --- | --- | --- | --- | --- |
| `ttl` | 정수 (`int`) | 필수 | 1~3600 | 두 번째 접속까지 남은 시간(초) |

예시:

```json
{"t":"vseen","ttl":104}
```

#### `msdone` — 클라이언트 → 블록브릿지 서버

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

#### `verified` — 블록브릿지 서버 → 클라이언트

단계: `unverified`

정품 확인 끝. 이 기기 열쇠가 그 계정(UUID)에 등록됐다(remember:false 면 저장하지 않고 블록브릿지 서버 메모리에만 잠시 둔다).

| 필드 | 타입 | 필수 | 한도 | 설명 |
| --- | --- | --- | --- | --- |
| `name` | 글 (`string`) | 필수 | 최대 16자 | 모장이 확인한 닉네임 |

예시:

```json
{"t":"verified","name":"Steve"}
```

#### `acct` — 블록브릿지 서버 → 클라이언트

단계: `idle`

인증된 계정. 이어서 servers 가 온다.

| 필드 | 타입 | 필수 | 한도 | 설명 |
| --- | --- | --- | --- | --- |
| `name` | 글 (`string`) | 필수 | 최대 24자 | 닉네임 |

예시:

```json
{"t":"acct","name":"Steve"}
```

#### `servers` — 블록브릿지 서버 → 클라이언트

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

#### `pick` — 클라이언트 → 블록브릿지 서버

단계: `idle`

마인크래프트 서버를 고른다. 허용한 적 있으면 바로 hello, 처음이면 claim. 그사이 목록에서 빠진 항목이면 바뀐 servers 가 온다.

| 필드 | 타입 | 필수 | 한도 | 설명 |
| --- | --- | --- | --- | --- |
| `i` | 글 (`string`) | 필수 | 최대 16자 | servers 의 항목 번호 |

예시:

```json
{"t":"pick","i":"AD4lObFbRB"}
```

#### `claim` — 블록브릿지 서버 → 클라이언트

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

#### `allow` — 클라이언트 → 블록브릿지 서버

단계: `claim`

허용. 이 기기가 그 마인크래프트 서버를 기억하고 바로 연결한다.

| 필드 | 타입 | 필수 | 한도 | 설명 |
| --- | --- | --- | --- | --- |
| `stok` | 글 (`string`) | 필수 | 최대 32자 | claim 의 stok |

예시:

```json
{"t":"allow","stok":"WqcxlNsBlKQF7YchJDVdJePJ"}
```

#### `deny` — 클라이언트 → 블록브릿지 서버

단계: `claim`

거절. 목록으로 돌아간다.

| 필드 | 타입 | 필수 | 한도 | 설명 |
| --- | --- | --- | --- | --- |
| `stok` | 글 (`string`) | 필수 | 최대 32자 | claim 의 stok |

예시:

```json
{"t":"deny","stok":"WqcxlNsBlKQF7YchJDVdJePJ"}
```

#### `approved` — 블록브릿지 서버 → 클라이언트

단계: `claim`

허용을 받았다. 곧 hello 가 온다.

필드 없음

예시:

```json
{"t":"approved"}
```

#### `denied` — 블록브릿지 서버 → 클라이언트

단계: `idle` `claim`

거절됐거나 시간이 지났다(또는 같은 사람의 다른 기기가 그 마인크래프트 서버를 확인 중). 목록으로 돌아간다.

필드 없음

예시:

```json
{"t":"denied"}
```

#### `hello` — 블록브릿지 서버 → 클라이언트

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

#### `me` — 블록브릿지 서버 → 클라이언트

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

#### `who` — 블록브릿지 서버 → 클라이언트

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

#### `gone` — 블록브릿지 서버 → 클라이언트

단계: `live`

그 연결이 나갔다.

| 필드 | 타입 | 필수 | 한도 | 설명 |
| --- | --- | --- | --- | --- |
| `sid` | 정수 (`int`) | 필수 | 1~65000 | 연결 번호 |

예시:

```json
{"t":"gone","sid":13}
```

#### `talk` — 블록브릿지 서버 → 클라이언트

단계: `live`

지금 말하는 사람 중 내가 실제로 듣는 사람만(바뀔 때만).

| 필드 | 타입 | 필수 | 한도 | 설명 |
| --- | --- | --- | --- | --- |
| `s` | 목록 (`array`) | 필수 | 최대 500개 / 항목 { i: sid, n: 이름, b: 1=채널로만 들림 } | 말하는 사람 |

예시:

```json
{"t":"talk","s":[{"i":13,"n":"Alex","b":0}]}
```

#### `pvs` — 블록브릿지 서버 → 클라이언트

단계: `live`

사람별 음량(내가 정한 값, 바뀔 때만).

| 필드 | 타입 | 필수 | 한도 | 설명 |
| --- | --- | --- | --- | --- |
| `m` | 객체 (`object`) | 필수 | 항목 { sid: 0~200 } | 연결 번호별 음량(%) |

예시:

```json
{"t":"pvs","m":{"13":80}}
```

#### `pv` — 클라이언트 → 블록브릿지 서버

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

#### `role` — 클라이언트 → 블록브릿지 서버

단계: `live`

이 기기의 역할. 같은 사람의 두 기기는 역할이 겹치지 않는다(나중에 정한 기기가 이긴다).

| 필드 | 타입 | 필수 | 한도 | 설명 |
| --- | --- | --- | --- | --- |
| `role` | 값 중 하나 (`enum`) | 필수 | `both` · `talk` · `listen` · `none` | both 말하고 듣기 · talk 말하기만 · listen 듣기만 · none 둘 다 끔 |

예시:

```json
{"t":"role","role":"listen"}
```

#### `role` — 블록브릿지 서버 → 클라이언트

단계: `live`

다른 기기가 역할을 가져가서 이 기기의 역할이 바뀌었다.

| 필드 | 타입 | 필수 | 한도 | 설명 |
| --- | --- | --- | --- | --- |
| `role` | 값 중 하나 (`enum`) | 필수 | `both` · `talk` · `listen` · `none` | 바뀐 역할 |

예시:

```json
{"t":"role","role":"talk"}
```

#### `leave` — 클라이언트 → 블록브릿지 서버

단계: `live`

마인크래프트 서버 음성에서 나와 목록으로(4418 로 닫힌다, 인증은 그대로). 다시 붙을 때 fresh:true.

필드 없음

예시:

```json
{"t":"leave"}
```

#### `hud` — 클라이언트 → 블록브릿지 서버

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

#### `lvl` — 클라이언트 → 블록브릿지 서버

단계: `live`

마이크 입력 크기 단계(게임 화면 마이크 HUD 의 막대 미터). 바뀔 때만 보내고(같은 값 반복 금지) 초당 4번 정도까지. 말하기 역할 기기 것만 쓴다. 블록브릿지 서버는 저장·기록하지 않고 메모리에서 마인크래프트 서버 플러그인에 전하기만 한다. 마이크를 끄거나 못 쓰면 0.

| 필드 | 타입 | 필수 | 한도 | 설명 |
| --- | --- | --- | --- | --- |
| `v` | 정수 (`int`) | 필수 | 0~8 | 단계: 0 소리 없음 ~ 8 가장 큼 |

예시:

```json
{"t":"lvl","v":5}
```

#### `unlink` — 클라이언트 → 블록브릿지 서버

단계: `idle` `claim` `live` `ptt`

이 기기 등록 취소(4416 으로 닫힌다). 클라이언트도 개인키를 지운다. 말하기 키 기기가 스스로 짝을 풀 때도 이것이다.

필드 없음

예시:

```json
{"t":"unlink"}
```

#### `pttlink` — 블록브릿지 서버 → 클라이언트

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

#### `pttreq` — 클라이언트 → 블록브릿지 서버

단계: `idle` `live`

음성 웹만(인증된 뒤): 주소의 ?ptt= 로 받은 짝 요청이 살아 있는지 묻는다. 처음 물은 플레이어에게 묶인다(다른 플레이어는 확인할 수 없다). 연결당 pttReqPerConn 번까지.

| 필드 | 타입 | 필수 | 한도 | 설명 |
| --- | --- | --- | --- | --- |
| `tok` | 글 (`string`) | 필수 | 최대 109자 / 모양 `^[A-Za-z0-9_-]{22}\.[A-Za-z0-9_-]{86}$` | \<rid>.\<sig> |

예시:

```json
{"t":"pttreq","tok":"3CrUZL5uLdXU5BRZeLfsxA.OU7WnyFnu_K2idl65wpgje37spHYw9I7_Th6ir04Uv-BSQKuIPOg7_0sjIr0gU56aSOA_ww_lbKC_HF05xH0sQ"}
```

#### `pttreq` — 블록브릿지 서버 → 클라이언트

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

#### `pttpair` — 클라이언트 → 블록브릿지 서버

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

#### `pttpaired` — 블록브릿지 서버 → 클라이언트

단계: `idle` `live`

pttpair 결과.

| 필드 | 타입 | 필수 | 한도 | 설명 |
| --- | --- | --- | --- | --- |
| `ok` | 참/거짓 (`bool`) | 필수 | — | true = 짝을 맺었다 |

예시:

```json
{"t":"pttpaired","ok":true}
```

#### `pttset` — 클라이언트 → 블록브릿지 서버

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

#### `pttunlink` — 클라이언트 → 블록브릿지 서버

단계: `live`

음성 웹만: 이 플레이어의 말하기 키 기기 짝을 푼다(기기가 연결돼 있으면 4416 으로 끊긴다). 연결돼 있지 않아도 등록은 지워진다.

필드 없음

예시:

```json
{"t":"pttunlink"}
```

#### `ptt` — 블록브릿지 서버 → 클라이언트

단계: `live`

음성 웹: 짝 맺은 도우미의 말하기 키 상태를 그대로 전한다. 도우미가 끊기거나 pttStaleMs 동안 소식이 없으면 on:false 가 온다.

| 필드 | 타입 | 필수 | 한도 | 설명 |
| --- | --- | --- | --- | --- |
| `on` | 참/거짓 (`bool`) | 필수 | — | true = 키를 누르고 있다 |

예시:

```json
{"t":"ptt","on":true}
```

#### `pairneed` — 블록브릿지 서버 → 클라이언트

단계: `pair`

말하기 키 기기: 새 열쇠를 확인했다. 기기가 만든 1회용 요청 id 와 그 서명을 pairreq 로 보낸다(게임 주소 인증은 하지 않는다).

필드 없음

예시:

```json
{"t":"pairneed"}
```

#### `pairreq` — 클라이언트 → 블록브릿지 서버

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

#### `pairwait` — 블록브릿지 서버 → 클라이언트

단계: `pair`

짝 요청을 받았다. 기기는 이 PC 의 기본 브라우저로 음성 웹 주소에 ?ptt=\<rid>.\<sig> 를 붙여 연다. 플레이어가 음성 웹에서 확인하면 paired, 거절하면 4416, 수명이 지나면 4412 로 닫힌다.

| 필드 | 타입 | 필수 | 한도 | 설명 |
| --- | --- | --- | --- | --- |
| `ttl` | 정수 (`int`) | 필수 | 1~3600 | 남은 수명(초) |

예시:

```json
{"t":"pairwait","ttl":600}
```

#### `paired` — 블록브릿지 서버 → 클라이언트

단계: `pair`

짝을 맺었다. 이 열쇠가 그 플레이어의 말하기 키 기기로 등록됐다(한 사람에 pttPerPlayer 개: 앞 기기는 등록 취소). 이어서 pttok 이 온다.

| 필드 | 타입 | 필수 | 한도 | 설명 |
| --- | --- | --- | --- | --- |
| `name` | 글 (`string`) | 필수 | 최대 24자 | 짝 맺은 플레이어 닉네임 |

예시:

```json
{"t":"paired","name":"Steve"}
```

#### `pttok` — 블록브릿지 서버 → 클라이언트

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

#### `pttcfg` — 클라이언트 → 블록브릿지 서버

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

#### `pttset` — 블록브릿지 서버 → 클라이언트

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

#### `ptt` — 클라이언트 → 블록브릿지 서버

단계: `ptt`

말하기 키 상태. 누르면 on:true, 떼면 on:false. 누르고 있는 동안 pttRefreshMs 마다 on:true 를 다시 보낸다. 블록브릿지 서버는 같은 플레이어의 음성 웹 연결에 그대로 전한다. 이 연결은 소리 조각을 보낼 수도 받을 수도 없다.

| 필드 | 타입 | 필수 | 한도 | 설명 |
| --- | --- | --- | --- | --- |
| `on` | 참/거짓 (`bool`) | 필수 | — | true = 키를 누르고 있다 |

예시:

```json
{"t":"ptt","on":true}
```

### 소리

| 항목 | 값 |
| --- | --- |
| 표본 빈도 | 16000 Hz |
| 채널 | 모노(1) |
| 부호화 | G.711 μ-law |
| 조각 길이 | 20ms (320표본) |
| 조각 크기 | 320바이트 |

#### 이진 메시지 종류 1 — 클라이언트 → 블록브릿지 서버 (323바이트)

내 목소리 한 조각. 말할 때만 보낸다.

| 순서 | 이름 | 바이트 | 설명 |
| --- | --- | --- | --- |
| 1 | `type` | 1 | 항상 1 |
| 2 | `seq` | 2 | 순번(부호 없는 16비트, 빅엔디언, 0~65535 순환) |
| 3 | `audio` | 320 | μ-law 320바이트(16kHz 모노 20ms) |

#### 이진 메시지 종류 2 — 블록브릿지 서버 → 클라이언트 (326바이트)

다른 사람 목소리 한 조각. 거리·채널·사람별 음량은 블록브릿지 서버가 이미 소리에 반영했다.

| 순서 | 이름 | 바이트 | 설명 |
| --- | --- | --- | --- |
| 1 | `type` | 1 | 항상 2 |
| 2 | `sid` | 2 | 말한 사람의 연결 번호(who 의 sid, 빅엔디언) |
| 3 | `flags` | 1 | 128 비트 = 채널로만 들리는 소리, 낮은 7비트 = 재생 음량(0~127, 지금은 늘 127) |
| 4 | `seq` | 2 | 말한 사람이 붙인 순번(빅엔디언) |
| 5 | `audio` | 320 | μ-law 320바이트 |

### 한도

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

### 닫힘 코드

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

### HTTP 거절 (웹소켓 연결 요청 단계)

| 상태 | 뜻 |
| --- | --- |
| 403 | Origin 이 음성 웹 주소가 아니다(브라우저의 다른 사이트). Origin 이 없는 연결(모드)은 허용 |
| 404 | 주소가 /voice/v1/ws 가 아니다 |
| 429 | 같은 IP 의 연결 요청이 분당 한도를 넘었다 |
