---
name: blockbridge-voice-api-v1
description: Use when building a Minecraft (Java Edition) voice mod or client for BlockBridge Voice API v1. Covers the WebSocket connection, ECDSA P-256 device key registration and challenge signing, game-address verification, message and audio frame formats, limits and close codes.
---
# BlockBridge Voice API v1 (for building mods and clients)

This file has two parts: a **Guide** (written by hand) and a **Specification** (tables generated from the definition file). If they ever disagree, the Specification is right.
The human-readable document is README.md in the same folder (<https://github.com/blockbridge26/public/tree/main/voice-api/v1>). Korean version of this file: SKILL.ko.md.

## Guide (written by hand)

### Terms

- **BlockBridge server**: handles authentication, challenges, public key storage and audio relay. The WebSocket peer.
- **Minecraft server**: runs the game and the BlockBridge plugin. It calculates position, permissions and channels and reports them to the BlockBridge server.
- Always name which of the two you mean: "BlockBridge server" or "Minecraft server".

### Do

- Create one ECDSA P-256 key per installation and keep the private key in the OS secure storage (Windows Credential Manager/DPAPI, macOS Keychain, Linux Secret Service).
- Connect to `wss://voice.blockbrg.com/voice/v1/ws` **without an Origin header** and send `auth` as soon as the socket opens (within `authWaitMs`).
- Compute the signed host from the URL you connected to: lowercase, `:port` only when it is not the default port.
- Sign `bb-voice-v1|<host>|<nonce>` with SHA-256 ECDSA in **P1363 format (64 bytes)** and encode it as base64url without padding.
- Show the verification address (`vauth.host`) to the user, and show `claim` to the user and answer with what the user chose.
- Send audio frames only while talking; play received frames per speaker (`sid`) as they are.
- Decide reconnects by close code (Reconnect column), with backoff. On 4416 or 4417, delete the stored key and start over.
- Always send `pub` in `sign`. If the registration of the key is gone, you get `keyok` instead of 4408 and can verify again right away.
- Ignore unknown message types and unknown fields in received messages.
- Do networking and signing off the game thread.
- Write user-facing text politely (in Korean, use the polite 해요체 style).

### Don't

- Don't send Origin from a mod (HTTP 403, or 4400 because `client` does not match).
- Don't use a DER signature (`SHA256withECDSA` in Java, default output of most libraries): it fails the `sig` pattern and closes with 4400.
- Don't use a host received from the BlockBridge server or anywhere else in the signed text.
- Don't send fields that are not in the definition, and don't send `mod` with `client:"web"` or omit it with `client:"mod"`.
- Don't send or log the private key; don't reuse one key on two machines or in two programs (4417 unregisters it).
- Don't auto-allow `claim`; don't connect to Minecraft servers the user did not choose.
- Don't apply your own distance or volume processing to received frames; it is already applied.
- Don't connect as `client:"ptt"`; that kind is only for BlockBridge's push-to-talk helper and PC app.

### Build checklist

1. Key: P-256 generated once, private key in OS secure storage; `pub` = SPKI DER base64url; `kid` = base64url(SHA-256(SPKI DER)).
2. Connect to `wss://voice.blockbrg.com/voice/v1/ws` without Origin.
3. First message within `authWaitMs`: `{"t":"auth","v":1,"client":"mod","mod":"<mod name>","ver":"<mod version>","kid":"<if stored>","fresh":true}`.
4. On `challenge`: sign `bb-voice-v1|<host>|<nonce>` (P1363, base64url) and send `sign` with `pub` (required for a new device).
5. New device: `keyok` → send `vauth {nick}` within `vauthWaitMs` → show `host` to the user (two joins: `vseen` after the first) → `verified` → `acct` → `servers`. Store the key (`remember:true`) after `verified`.
6. Known device: `acct` and `servers`, or `hello` directly. `acct` and `servers` can arrive even without `fresh`, so handle both.
7. `pick` the entry the user chose from `servers`; for a first-time Minecraft server show `claim` and send `allow`/`deny` per the user's choice.
8. After `hello`: send binary type 1 frames (323 bytes) every 20 ms only while talking; play binary type 2 frames (326 bytes) per `sid`.
9. Handle close codes per the table; back off before reconnecting.

### Minimal example (Node.js 22+, tested)

The same file is at `examples/quickstart.mjs`; a Python version is at `examples/quickstart.py`. It registers a temporary key (`remember:false`), runs game-address verification and prints the Minecraft server list.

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

### Common mistakes

| Symptom | Cause | Fix |
| --- | --- | --- |
| HTTP 403 on connect | An Origin header was sent | Send no Origin from a mod |
| 4400 right after `auth` | `mod` missing with `client:"mod"`, `ver`/`mod` not matching the pattern, unknown field, or Origin present with `client:"mod"` | Follow the `auth` table exactly |
| 4400 right after `sign` | DER signature, standard base64 or padding, or unknown field | P1363 64 bytes, base64url without `=` |
| 4408 after `sign` | Wrong host (from the BlockBridge server, uppercase, default port included, port missing), challenge expired, `kid` not matching `pub`, a different `pub` for a known `kid`, or a `kid` whose registration is gone sent without `pub` | Compute the host from your URL; sign within `nonceTtlMs`; for an unknown key, delete it and register again |
| 4401 | `auth` not sent within `authWaitMs` (for example, waiting for a greeting first) | Send `auth` as soon as the socket opens |
| 4412 after `keyok` | `vauth` not sent within `vauthWaitMs`, or the `ttl` of the verification address passed | Ask the user for the nickname before connecting; after expiry, reconnect to get a new address |
| 4414 | Too many signature failures, new-device verification started too often from one IP, or more than `unverifiedPerNet` connections waiting for verification | Close connections you do not use and try again later |
| 4426 | `v` is not a supported version | Send `"v":1` on `/voice/v1/ws` |
| 4417 | The same key used from two networks at once (copied settings, two instances) | One key per installation; delete it and register again |
| 4419 | More than `devicesPerPlayer` devices for the same account and Minecraft server | Disconnect another device first |
| A message gets no reply | Over `textMaxBytes`, unknown field or value, wrong phase, or over a rate limit | Check the phase and the tables; respect the limits |
| Garbled audio | Wrong frame layout | Big-endian `seq`; 320 bytes of μ-law, 16 kHz mono, 20 ms |

### Push-to-talk devices (`client:"ptt"`)

- Used by the Windows program BlockBridge ships (push-to-talk helper) and the BlockBridge PC app. Mods do not connect as this kind.
- It sends only the key state (`ptt`), no audio. It is forwarded as `ptt` to all voice web connections of the same player.
- Pairing has no window: the device's `pairreq` (single-use rid + signature with the same key) → `pairwait` → the device opens the voice web page `?ptt=<rid>.<sig>` in a browser → `pttreq` and `pttpair` from the authenticated voice web page. Settings come from the voice web page's `pttset` and `pttunlink`; the device reports its current settings with `pttcfg`.

### Versioning

- Until the official launch, v1 may change in place. After the official launch, breaking changes ship at `/voice/v2/ws`, and v1 stays available for a set period counted from the v2 release date (the period and end date are announced in this repository with v2). Changes are listed in CHANGELOG.md.

## Specification (generated from voice-protocol-v1.json — do not edit by hand)

### Connection

- Endpoint: `wss://voice.blockbrg.com/voice/v1/ws` (protocol `blockbridge-voice`, version 1)

### Signature

| Item | Value |
| --- | --- |
| Curve | P-256 (secp256r1, prime256v1) |
| Hash | SHA-256 |
| Signature format | P1363 — raw r‖s, 64 bytes (not DER) |
| Signed text | `bb-voice-v1\|{host}\|{nonce}` |
| Host | Host of the WebSocket URL the client actually connected to (lowercase; append :port only when it is not the default port). Never use a value sent by the BlockBridge server |
| Public key | SPKI (DER), base64url without padding |
| Device key fingerprint (kid) | base64url(SHA-256(SPKI DER)), 43 chars |
| Pair request signed text | `bb-voice-v1-pair\|{host}\|{rid}` — Signature carried in a push-to-talk device pair request (pairreq). Same device key, same format (P1363). host is the same as for the challenge signature; rid is the request id created by the device |

### Client kinds

- client: `web` · `mod` · `ptt`
- Mod name pattern: `^[A-Za-z0-9][A-Za-z0-9 ._-]{0,31}$` (max 32 chars)
- ver pattern: `^[0-9A-Za-z.+_-]{1,24}$`

### Phases

| Phase | Meaning |
| --- | --- |
| `auth` | Right after connecting — only the first message, auth, is accepted |
| `sign` | After the challenge — only sign is accepted |
| `unverified` | A new device key was accepted; game-address verification is not done yet |
| `idle` | Authenticated — Minecraft server list |
| `claim` | Waiting for the user to approve a Minecraft server seen for the first time |
| `live` | Connected to a Minecraft server's voice |
| `pair` | Push-to-talk device: new key accepted; the pair request has not been confirmed in the voice web page yet |
| `ptt` | Push-to-talk device: connected to the paired player (sends and receives no audio) |

### Messages (JSON text messages; every message has `t`. Unknown types, fields and values are dropped; an invalid first message, auth or sign, closes the connection)

| Type | Direction | Phases | Description |
| --- | --- | --- | --- |
| `auth` | Client → BlockBridge server | `auth` | First message, sent within authWaitMs of connecting. Tells the client kind and version and, if there is one, the device key fingerprint. |
| `challenge` | BlockBridge server → client | `sign` | Single-use challenge, new for every connection. The client signs 'bb-voice-v1\|'+host+'\|'+nonce with its private key and sends it as sign. |
| `sign` | Client → BlockBridge server | `sign` | Challenge signature. A known device is verified with its registered public key; a new device with the public key sent here (which also proves possession of that key). |
| `keyok` | BlockBridge server → client | `unverified` | The new device key was accepted. Next, send the game nickname with vauth to get a verification address. |
| `vauth` | Client → BlockBridge server | `unverified` | Sends the game nickname and receives a one-time verification address (sending again invalidates the previous code; up to 10 times per connection). |
| `msauth` | Client → BlockBridge server | `unverified` | Gets a one-time code for the Microsoft-account check only, without a nickname (the reply is vauth with an empty nick). This code cannot be completed by joining the game, only by msdone, and the name comes from the checked Microsoft account. If the Microsoft-account check is off, vauthoff follows. Up to 10 times per connection together with vauth. |
| `nickbad` | BlockBridge server → client | `unverified` | The nickname format is wrong. |
| `vauthoff` | BlockBridge server → client | `unverified` | Game-address verification is unavailable right now (try again later). |
| `vauth` | BlockBridge server → client | `unverified` | Verification address. When the user joins this address (host) in Minecraft, the BlockBridge server checks the account with Mojang's session check (hasJoined). Closes with 4412 when it expires. |
| `vseen` | BlockBridge server → client | `unverified` | First join received: joining the same address once more completes the check (two joins, to prevent fraud). |
| `msdone` | Client → BlockBridge server | `unverified` | Sent by the web page after it returns to the same tab from the Microsoft-account check. The page makes the proof itself before leaving, keeps it in sessionStorage, and gives the check address only its SHA-256; when the check ends, the BlockBridge server gives a one-time value (k) only to the browser that finished the check, after the # of the return address, and holds the checked account for 3 minutes under the hash combined with k. A new connection that sends both the proof and k gets verified if it matches (no code from msauth is needed); if it does not match or nothing is held, there is no reply (up to 10 times per connection). External clients have no use for it. |
| `verified` | BlockBridge server → client | `unverified` | Genuine account confirmed. This device key is now registered to that account (UUID) (with remember:false it is not stored, only kept in BlockBridge server memory for a while). |
| `acct` | BlockBridge server → client | `idle` | Authenticated account. `servers` follows. |
| `servers` | BlockBridge server → client | `idle` `claim` | The Minecraft server the plugin reports this account is currently on (the most recently joined one if there are several). Sent when you enter the list and when it changes. |
| `pick` | Client → BlockBridge server | `idle` | Choose a Minecraft server. hello follows directly if it was approved before; claim if it is the first time. If the entry is no longer in the list, the updated `servers` arrives. |
| `claim` | BlockBridge server → client | `claim` | Minecraft server seen for the first time: show the Minecraft server name and the player name and ask the user to allow or deny (whether the microphone may be handed to it). Without an answer within claimTtlMs, denied arrives. |
| `allow` | Client → BlockBridge server | `claim` | Allow. This device remembers the Minecraft server and connects right away. |
| `deny` | Client → BlockBridge server | `claim` | Deny. Back to the list. |
| `approved` | BlockBridge server → client | `claim` | Approval received. hello follows shortly. |
| `denied` | BlockBridge server → client | `idle` `claim` | Denied or timed out (or another device of the same person is confirming that Minecraft server). Back to the list. |
| `hello` | BlockBridge server → client | `idle` `claim` `live` | Connected to the voice of the Minecraft server. |
| `me` | BlockBridge server → client | `live` | My state (only when it changes). |
| `who` | BlockBridge server → client | `live` | A person connected to the voice of the same Minecraft server. On connecting you get one for everyone already there, then one each time someone joins. This device itself also arrives once (its sid equals the sid in hello). |
| `gone` | BlockBridge server → client | `live` | That connection left. |
| `talk` | BlockBridge server → client | `live` | People currently talking whom I actually hear (only when it changes). |
| `pvs` | BlockBridge server → client | `live` | Per-person volume (values I set; only when it changes). |
| `pv` | Client → BlockBridge server | `live` | Change a per-person volume (passed to the plugin so it matches the in-game setting). Snapped to the steps 0, 20, 40, 60, 80, 100, 125, 150, 200. |
| `role` | Client → BlockBridge server | `live` | Role of this device. Two devices of the same person never share a role (the device that sets it last wins). |
| `role` | BlockBridge server → client | `live` | Another device took a role, so this device's role changed. |
| `leave` | Client → BlockBridge server | `live` | Leave the voice of the Minecraft server and go back to the list (closes with 4418; authentication is kept). Reconnect with fresh:true. |
| `hud` | Client → BlockBridge server | `live` | Whether to show the in-game microphone indicator (mic HUD) and where. The BlockBridge server does not store it; it keeps it in memory only and passes it to the Minecraft server plugin. Send it again on every connection. |
| `lvl` | Client → BlockBridge server | `live` | Microphone input level step (the bar meter in the in-game microphone indicator). Send it only when it changes (never repeat the same value), up to about 4 times per second. Only the device with the speaking role is used. The BlockBridge server does not store or log it; it only passes it in memory to the Minecraft server plugin. Send 0 when the microphone is off or unavailable. |
| `unlink` | Client → BlockBridge server | `idle` `claim` `live` `ptt` | Unregister this device (closes with 4416). The client deletes its private key too. A push-to-talk device also uses this to remove its own pairing. |
| `pttlink` | BlockBridge server → client | `live` | Voice web page: state and settings of this player's push-to-talk device. Sent on joining a Minecraft server's voice and whenever it changes. |
| `pttreq` | Client → BlockBridge server | `idle` `live` | Voice web page only (after authentication): asks whether the pair request received via ?ptt= in the URL is still valid. Bound to the first player who asks (other players cannot check it). Up to pttReqPerConn times per connection. |
| `pttreq` | BlockBridge server → client | `idle` `live` | Result of the pair request check. ok:false does not distinguish missing, expired, already used, another player, or a different internet connection. |
| `pttpair` | Client → BlockBridge server | `idle` `live` | Voice web page only: answers a pair request. allow:true registers that device's public key to the verified player of this connection; false deletes the request (the device connection gets 4416). |
| `pttpaired` | BlockBridge server → client | `idle` `live` | Result of pttpair. |
| `pttset` | Client → BlockBridge server | `live` | Voice web page only: changes this player's push-to-talk device settings. Delivered only while the device is connected; the values the device applied come back as pttlink. |
| `pttunlink` | Client → BlockBridge server | `live` | Voice web page only: removes this player's push-to-talk pairing (a connected device is disconnected with 4416). The registration is deleted even if the device is not connected. |
| `ptt` | BlockBridge server → client | `live` | Voice web page: forwards the key state of the paired helper as is. If the helper disconnects or nothing arrives for pttStaleMs, on:false is sent. |
| `pairneed` | BlockBridge server → client | `pair` | Push-to-talk device: the new key was accepted. Send a single-use request id created by the device and its signature in pairreq (no game-address verification). |
| `pairreq` | Client → BlockBridge server | `pair` | Push-to-talk device: pair request. rid is 16 random bytes created by the device (base64url, 22 chars); sig is the pairPayload signature. Once per connection. pairwait follows. |
| `pairwait` | BlockBridge server → client | `pair` | Pair request received. The device opens the voice web address with ?ptt=\<rid>.\<sig> in this PC's default browser. When the player confirms in the voice web page, paired arrives; rejection closes the connection with 4416 and expiry with 4412. |
| `paired` | BlockBridge server → client | `pair` | Paired. This key is now registered as the player's push-to-talk device (pttPerPlayer per person: the previous device is unregistered). pttok follows. |
| `pttok` | BlockBridge server → client | `ptt` | Connected as a push-to-talk helper. Sent again whenever the player's voice web connection state changes. |
| `pttcfg` | Client → BlockBridge server | `ptt` | Push-to-talk device: reports its current settings. Once after receiving pttok and whenever a setting changes. The BlockBridge server does not store it and forwards it to the voice web page as pttlink. |
| `pttset` | BlockBridge server → client | `ptt` | Push-to-talk device: settings changed in the voice web page. The device applies only allowed values and reports its current settings again with pttcfg. |
| `ptt` | Client → BlockBridge server | `ptt` | Push-to-talk key state. on:true when pressed, on:false when released. While held, re-send on:true every pttRefreshMs. The BlockBridge server forwards it to the same player's voice web connections. This connection can neither send nor receive audio frames. |

#### `auth` — Client → BlockBridge server

Phases: `auth`

First message, sent within authWaitMs of connecting. Tells the client kind and version and, if there is one, the device key fingerprint.

| Field | Type | Required | Constraints | Description |
| --- | --- | --- | --- | --- |
| `v` | integer (`int`) | Required | 1–99 | Protocol version (currently 1). An unsupported version closes with 4426 |
| `client` | enum (`enum`) | Required | `web` · `mod` · `ptt` | web = voice web page (browser, has Origin) · mod = mod (no Origin) · ptt = push-to-talk device (push-to-talk helper or PC app, no Origin, sends only the key state, no audio). Must match the connection's Origin |
| `mod` | string (`string`) | Optional | max 32 chars / pattern `^[A-Za-z0-9][A-Za-z0-9 ._-]{0,31}$` | Mod name (required when client is mod; not sent for web). Shown in game chat and in the device list |
| `ver` | string (`string`) | Required | max 24 chars / pattern `^[0-9A-Za-z.+_-]{1,24}$` | The client's own version (e.g. 1.0.3) |
| `kid` | string (`string`) | Optional | max 43 chars / pattern `^[A-Za-z0-9_-]{43}$` | Fingerprint of the stored device key. Omit for a new device |
| `fresh` | boolean (`bool`) | Optional | — | true = the screen or game was newly opened (start from the list of Minecraft servers). false/absent = the same screen coming back right after a disconnect (straight to hello on the same Minecraft server). If the player left the game meanwhile, or the Minecraft server or the BlockBridge server restarted, `acct` and `servers` arrive even with false |

Example:

```json
{"t":"auth","v":1,"client":"mod","mod":"MyVoice","ver":"1.0.0","kid":"yKTV9mJKezxnQTwJIFRAucbV3A4Qr0UzXHKXsGUlXwE","fresh":true}
```

#### `challenge` — BlockBridge server → client

Phases: `sign`

Single-use challenge, new for every connection. The client signs 'bb-voice-v1|'+host+'|'+nonce with its private key and sends it as sign.

| Field | Type | Required | Constraints | Description |
| --- | --- | --- | --- | --- |
| `nonce` | string (`string`) | Required | max 43 chars | Random 32 bytes (base64url) |
| `ttl` | integer (`int`) | Required | 1–600 | Remaining lifetime (seconds) |

Example:

```json
{"t":"challenge","nonce":"O1X9sUKHiPBL0UuwNnmaQTymJr_IcBFwFw83_QLh_mM","ttl":30}
```

#### `sign` — Client → BlockBridge server

Phases: `sign`

Challenge signature. A known device is verified with its registered public key; a new device with the public key sent here (which also proves possession of that key).

| Field | Type | Required | Constraints | Description |
| --- | --- | --- | --- | --- |
| `sig` | string (`string`) | Required | max 86 chars / pattern `^[A-Za-z0-9_-]{86}$` | ECDSA P-256 / SHA-256 signature in P1363 format (r‖s, 64 bytes), base64url |
| `pub` | string (`string`) | Optional | max 200 chars / pattern `^[A-Za-z0-9_-]{60,200}$` | Public key, SPKI (DER) in base64url. Required for a new device (no kid or an unknown kid). A known device leaves it out or sends the registered public key (a different one fails). If you always send it along with kid, a key whose registration is gone gets keyok instead of 4408 and can be verified again right away |
| `remember` | boolean (`bool`) | Optional | — | false = shared PC: the BlockBridge server does not store this device (kept in memory only, for 6 hours after a disconnect so the device can reconnect, then forgotten). Meaningful only for a new device. The push-to-talk helper is always stored regardless of this value |

Example:

```json
{"t":"sign","sig":"zxRAa0FLywkxYNmsEp5hXHb12YnE-60_hF6_1Mo_EKWOobMWtiLNstZZx3a3m_1Me42UAPKJZm2nMMCJgv3Lvg","pub":"MFkwEwYHKoZIzj0CAQYIKoZIzj0DAQcDQgAEKdBr3hWqgMtM4syrc4Z1GgwBcOpMrkObUsdmHvVYs4aou3csqGaQELKMULgNgoDTibqHz4cmagVogzz27lc_Vw","remember":true}
```

#### `keyok` — BlockBridge server → client

Phases: `unverified`

The new device key was accepted. Next, send the game nickname with vauth to get a verification address.

No fields

Example:

```json
{"t":"keyok"}
```

#### `vauth` — Client → BlockBridge server

Phases: `unverified`

Sends the game nickname and receives a one-time verification address (sending again invalidates the previous code; up to 10 times per connection).

| Field | Type | Required | Constraints | Description |
| --- | --- | --- | --- | --- |
| `nick` | string (`string`) | Required | max 16 chars / pattern `^[A-Za-z0-9_]{3,16}$` | Minecraft (Java Edition) nickname |

Example:

```json
{"t":"vauth","nick":"Steve"}
```

#### `msauth` — Client → BlockBridge server

Phases: `unverified`

Gets a one-time code for the Microsoft-account check only, without a nickname (the reply is vauth with an empty nick). This code cannot be completed by joining the game, only by msdone, and the name comes from the checked Microsoft account. If the Microsoft-account check is off, vauthoff follows. Up to 10 times per connection together with vauth.

No fields

Example:

```json
{"t":"msauth"}
```

#### `nickbad` — BlockBridge server → client

Phases: `unverified`

The nickname format is wrong.

No fields

Example:

```json
{"t":"nickbad"}
```

#### `vauthoff` — BlockBridge server → client

Phases: `unverified`

Game-address verification is unavailable right now (try again later).

No fields

Example:

```json
{"t":"vauthoff"}
```

#### `vauth` — BlockBridge server → client

Phases: `unverified`

Verification address. When the user joins this address (host) in Minecraft, the BlockBridge server checks the account with Mojang's session check (hasJoined). Closes with 4412 when it expires.

| Field | Type | Required | Constraints | Description |
| --- | --- | --- | --- | --- |
| `code` | string (`string`) | Required | max 6 chars | 6 digits |
| `host` | string (`string`) | Required | max 80 chars | Address to join, v######.\<domain> |
| `ttl` | integer (`int`) | Required | 1–3600 | Remaining lifetime (seconds) |
| `nick` | string (`string`) | Required | max 16 chars | Nickname the code is bound to (empty for a code from msauth) |

Example:

```json
{"t":"vauth","code":"123456","host":"v123456.blockbrg.com","ttl":120,"nick":"Steve"}
```

#### `vseen` — BlockBridge server → client

Phases: `unverified`

First join received: joining the same address once more completes the check (two joins, to prevent fraud).

| Field | Type | Required | Constraints | Description |
| --- | --- | --- | --- | --- |
| `ttl` | integer (`int`) | Required | 1–3600 | Time left for the second join (seconds) |

Example:

```json
{"t":"vseen","ttl":104}
```

#### `msdone` — Client → BlockBridge server

Phases: `unverified`

Sent by the web page after it returns to the same tab from the Microsoft-account check. The page makes the proof itself before leaving, keeps it in sessionStorage, and gives the check address only its SHA-256; when the check ends, the BlockBridge server gives a one-time value (k) only to the browser that finished the check, after the # of the return address, and holds the checked account for 3 minutes under the hash combined with k. A new connection that sends both the proof and k gets verified if it matches (no code from msauth is needed); if it does not match or nothing is held, there is no reply (up to 10 times per connection). External clients have no use for it.

| Field | Type | Required | Constraints | Description |
| --- | --- | --- | --- | --- |
| `r` | string (`string`) | Required | max 43 chars / pattern `^[A-Za-z0-9_-]{43}$` | One-time proof (43 base64url characters) |
| `k` | string (`string`) | Required | max 43 chars / pattern `^[A-Za-z0-9_-]{43}$` | One-time value given only to the browser that finished the check (43 base64url characters) |

Example:

```json
{"t":"msdone","r":"q8xY2mN0pL4tR7vW1zA3cE5gI9kO6sU-bD_fH2jK4lM","k":"Zt5rB8nV1cX4mK7jH0gF3dS6aQ9wE2yU-oP_iL5kJ8h"}
```

#### `verified` — BlockBridge server → client

Phases: `unverified`

Genuine account confirmed. This device key is now registered to that account (UUID) (with remember:false it is not stored, only kept in BlockBridge server memory for a while).

| Field | Type | Required | Constraints | Description |
| --- | --- | --- | --- | --- |
| `name` | string (`string`) | Required | max 16 chars | Nickname confirmed by Mojang |

Example:

```json
{"t":"verified","name":"Steve"}
```

#### `acct` — BlockBridge server → client

Phases: `idle`

Authenticated account. `servers` follows.

| Field | Type | Required | Constraints | Description |
| --- | --- | --- | --- | --- |
| `name` | string (`string`) | Required | max 24 chars | Nickname |

Example:

```json
{"t":"acct","name":"Steve"}
```

#### `servers` — BlockBridge server → client

Phases: `idle` `claim`

The Minecraft server the plugin reports this account is currently on (the most recently joined one if there are several). Sent when you enter the list and when it changes.

| Field | Type | Required | Constraints | Description |
| --- | --- | --- | --- | --- |
| `s` | array (`array`) | Required | max 100 items / items: { i: entry id (opaque, differs per connection), n: Minecraft server name, c: players online, k: 1 = approved before / 0 = first time } | List of Minecraft servers |
| `sel` | string (`string`) | Required | max 16 chars | Entry id of the Minecraft server used last (empty string if none) |

Example:

```json
{"t":"servers","s":[{"i":"AD4lObFbRB","n":"Cozy Fox","c":4,"k":1}],"sel":"AD4lObFbRB"}
```

#### `pick` — Client → BlockBridge server

Phases: `idle`

Choose a Minecraft server. hello follows directly if it was approved before; claim if it is the first time. If the entry is no longer in the list, the updated `servers` arrives.

| Field | Type | Required | Constraints | Description |
| --- | --- | --- | --- | --- |
| `i` | string (`string`) | Required | max 16 chars | Entry id from `servers` |

Example:

```json
{"t":"pick","i":"AD4lObFbRB"}
```

#### `claim` — BlockBridge server → client

Phases: `claim`

Minecraft server seen for the first time: show the Minecraft server name and the player name and ask the user to allow or deny (whether the microphone may be handed to it). Without an answer within claimTtlMs, denied arrives.

| Field | Type | Required | Constraints | Description |
| --- | --- | --- | --- | --- |
| `server` | string (`string`) | Required | max 40 chars | Minecraft server name |
| `player` | string (`string`) | Required | max 24 chars | Player name on that Minecraft server |
| `stok` | string (`string`) | Required | max 32 chars | Confirmation token of this connection — send it back unchanged in allow/deny |

Example:

```json
{"t":"claim","server":"Cozy Fox","player":"Steve","stok":"WqcxlNsBlKQF7YchJDVdJePJ"}
```

#### `allow` — Client → BlockBridge server

Phases: `claim`

Allow. This device remembers the Minecraft server and connects right away.

| Field | Type | Required | Constraints | Description |
| --- | --- | --- | --- | --- |
| `stok` | string (`string`) | Required | max 32 chars | stok from claim |

Example:

```json
{"t":"allow","stok":"WqcxlNsBlKQF7YchJDVdJePJ"}
```

#### `deny` — Client → BlockBridge server

Phases: `claim`

Deny. Back to the list.

| Field | Type | Required | Constraints | Description |
| --- | --- | --- | --- | --- |
| `stok` | string (`string`) | Required | max 32 chars | stok from claim |

Example:

```json
{"t":"deny","stok":"WqcxlNsBlKQF7YchJDVdJePJ"}
```

#### `approved` — BlockBridge server → client

Phases: `claim`

Approval received. hello follows shortly.

No fields

Example:

```json
{"t":"approved"}
```

#### `denied` — BlockBridge server → client

Phases: `idle` `claim`

Denied or timed out (or another device of the same person is confirming that Minecraft server). Back to the list.

No fields

Example:

```json
{"t":"denied"}
```

#### `hello` — BlockBridge server → client

Phases: `idle` `claim` `live`

Connected to the voice of the Minecraft server.

| Field | Type | Required | Constraints | Description |
| --- | --- | --- | --- | --- |
| `sid` | integer (`int`) | Required | 1–65000 | My connection number |
| `server` | string (`string`) | Required | max 40 chars | Minecraft server name |
| `name` | string (`string`) | Required | max 24 chars | My player name |
| `role` | enum (`enum`) | Required | `both` · `talk` · `listen` · `none` | Role of this device |
| `multi` | boolean (`bool`) | Required | — | true = another device of the same person is already connected, so this one only got the roles that device does not hold |

Example:

```json
{"t":"hello","sid":12,"server":"Cozy Fox","name":"Steve","role":"both","multi":false}
```

#### `me` — BlockBridge server → client

Phases: `live`

My state (only when it changes).

| Field | Type | Required | Constraints | Description |
| --- | --- | --- | --- | --- |
| `online` | boolean (`bool`) | Required | — | Whether the player is in the game. When the player leaves the game this becomes false and the connection stays open (the next reconnect starts from the list) |
| `name` | string (`string`) | Required | max 24 chars | Player name |
| `kind` | enum (`enum`) | Required | `web` · `mod` | Client kind of this device |
| `role` | enum (`enum`) | Required | `both` · `talk` · `listen` · `none` | Role of this device |
| `speak` | boolean (`bool`) | Required | — | Whether I can talk now |
| `listen` | boolean (`bool`) | Required | — | Whether I can listen now |
| `why` | string (`string`) | Required | max 60 chars | Why not (code no-use, perm-speak, perm-listen, muted, or a notice text; empty string if none) |
| `cast` | array (`array`) | Required | max 20 items / items: channel name | Channels I talk to |
| `hear` | array (`array`) | Required | max 20 items / items: channel name | Channels I listen to |
| `room` | string (`string`) | Required | max 24 chars | Channel audible only among people in it (empty string if none) |
| `range` | integer (`int`) | Required | 0–128 | Default distance of the Minecraft server (blocks) |
| `earphones` | boolean (`bool`) | Required | — | Whether the Minecraft server owner turned on "earphones required". If true, the client asks the user to confirm they are wearing earphones on every connection before sending microphone audio (listening works before confirming; the answer is not stored) |

Example:

```json
{"t":"me","online":true,"name":"Steve","kind":"mod","role":"both","speak":true,"listen":true,"why":"","cast":[],"hear":["team"],"room":"","range":48,"earphones":false}
```

#### `who` — BlockBridge server → client

Phases: `live`

A person connected to the voice of the same Minecraft server. On connecting you get one for everyone already there, then one each time someone joins. This device itself also arrives once (its sid equals the sid in hello).

| Field | Type | Required | Constraints | Description |
| --- | --- | --- | --- | --- |
| `sid` | integer (`int`) | Required | 1–65000 | Connection number |
| `name` | string (`string`) | Required | max 24 chars | Player name |
| `same` | boolean (`bool`) | Required | — | true = this device itself or another device of mine (keep it out of the list) |
| `dev` | string (`string`) | Optional | max 40 chars | Only for another device of mine: its label ('웹' for web, or '모드(name)' for a mod) |

Example:

```json
{"t":"who","sid":13,"name":"Alex","same":false}
```

#### `gone` — BlockBridge server → client

Phases: `live`

That connection left.

| Field | Type | Required | Constraints | Description |
| --- | --- | --- | --- | --- |
| `sid` | integer (`int`) | Required | 1–65000 | Connection number |

Example:

```json
{"t":"gone","sid":13}
```

#### `talk` — BlockBridge server → client

Phases: `live`

People currently talking whom I actually hear (only when it changes).

| Field | Type | Required | Constraints | Description |
| --- | --- | --- | --- | --- |
| `s` | array (`array`) | Required | max 500 items / items: { i: sid, n: name, b: 1 = heard only through a channel } | People talking |

Example:

```json
{"t":"talk","s":[{"i":13,"n":"Alex","b":0}]}
```

#### `pvs` — BlockBridge server → client

Phases: `live`

Per-person volume (values I set; only when it changes).

| Field | Type | Required | Constraints | Description |
| --- | --- | --- | --- | --- |
| `m` | object (`object`) | Required | items: { sid: 0–200 } | Volume (%) per connection number |

Example:

```json
{"t":"pvs","m":{"13":80}}
```

#### `pv` — Client → BlockBridge server

Phases: `live`

Change a per-person volume (passed to the plugin so it matches the in-game setting). Snapped to the steps 0, 20, 40, 60, 80, 100, 125, 150, 200.

| Field | Type | Required | Constraints | Description |
| --- | --- | --- | --- | --- |
| `id` | integer (`int`) | Required | 1–65000 | Target sid |
| `v` | integer (`int`) | Required | 0–200 | Volume (%) |

Example:

```json
{"t":"pv","id":13,"v":80}
```

#### `role` — Client → BlockBridge server

Phases: `live`

Role of this device. Two devices of the same person never share a role (the device that sets it last wins).

| Field | Type | Required | Constraints | Description |
| --- | --- | --- | --- | --- |
| `role` | enum (`enum`) | Required | `both` · `talk` · `listen` · `none` | both = talk and listen · talk = talk only · listen = listen only · none = both off |

Example:

```json
{"t":"role","role":"listen"}
```

#### `role` — BlockBridge server → client

Phases: `live`

Another device took a role, so this device's role changed.

| Field | Type | Required | Constraints | Description |
| --- | --- | --- | --- | --- |
| `role` | enum (`enum`) | Required | `both` · `talk` · `listen` · `none` | New role |

Example:

```json
{"t":"role","role":"talk"}
```

#### `leave` — Client → BlockBridge server

Phases: `live`

Leave the voice of the Minecraft server and go back to the list (closes with 4418; authentication is kept). Reconnect with fresh:true.

No fields

Example:

```json
{"t":"leave"}
```

#### `hud` — Client → BlockBridge server

Phases: `live`

Whether to show the in-game microphone indicator (mic HUD) and where. The BlockBridge server does not store it; it keeps it in memory only and passes it to the Minecraft server plugin. Send it again on every connection.

| Field | Type | Required | Constraints | Description |
| --- | --- | --- | --- | --- |
| `show` | boolean (`bool`) | Required | — | true show · false hide |
| `pos` | enum (`enum`) | Required | `tl` · `tr` · `bl` · `br` · `tc` | Position: tl top left · tr top right · bl bottom left · br bottom right · tc top center (where shaders cannot run, it always stays at the boss bar) |

Example:

```json
{"t":"hud","show":true,"pos":"tr"}
```

#### `lvl` — Client → BlockBridge server

Phases: `live`

Microphone input level step (the bar meter in the in-game microphone indicator). Send it only when it changes (never repeat the same value), up to about 4 times per second. Only the device with the speaking role is used. The BlockBridge server does not store or log it; it only passes it in memory to the Minecraft server plugin. Send 0 when the microphone is off or unavailable.

| Field | Type | Required | Constraints | Description |
| --- | --- | --- | --- | --- |
| `v` | integer (`int`) | Required | 0–8 | Step: 0 silent to 8 loudest |

Example:

```json
{"t":"lvl","v":5}
```

#### `unlink` — Client → BlockBridge server

Phases: `idle` `claim` `live` `ptt`

Unregister this device (closes with 4416). The client deletes its private key too. A push-to-talk device also uses this to remove its own pairing.

No fields

Example:

```json
{"t":"unlink"}
```

#### `pttlink` — BlockBridge server → client

Phases: `live`

Voice web page: state and settings of this player's push-to-talk device. Sent on joining a Minecraft server's voice and whenever it changes.

| Field | Type | Required | Constraints | Description |
| --- | --- | --- | --- | --- |
| `paired` | boolean (`bool`) | Required | — | Whether a push-to-talk device is registered |
| `linked` | boolean (`bool`) | Required | — | Whether the push-to-talk device is connected to the BlockBridge server now (when false arrives, treat push-to-talk as off) |
| `vk` | integer (`int`) | Required | 0–255 | Key the device watches (Windows virtual-key code). 0 = unknown (not connected) |
| `auto` | boolean (`bool`) | Optional | — | Whether it starts with Windows (push-to-talk helper only; absent for the PC app) |
| `src` | enum (`enum`) | Optional | `helper` · `pc` | Kind of the connected device (absent when not connected) |

Example:

```json
{"t":"pttlink","paired":true,"linked":true,"vk":86,"auto":true,"src":"helper"}
```

#### `pttreq` — Client → BlockBridge server

Phases: `idle` `live`

Voice web page only (after authentication): asks whether the pair request received via ?ptt= in the URL is still valid. Bound to the first player who asks (other players cannot check it). Up to pttReqPerConn times per connection.

| Field | Type | Required | Constraints | Description |
| --- | --- | --- | --- | --- |
| `tok` | string (`string`) | Required | max 109 chars / pattern `^[A-Za-z0-9_-]{22}\.[A-Za-z0-9_-]{86}$` | \<rid>.\<sig> |

Example:

```json
{"t":"pttreq","tok":"3CrUZL5uLdXU5BRZeLfsxA.OU7WnyFnu_K2idl65wpgje37spHYw9I7_Th6ir04Uv-BSQKuIPOg7_0sjIr0gU56aSOA_ww_lbKC_HF05xH0sQ"}
```

#### `pttreq` — BlockBridge server → client

Phases: `idle` `live`

Result of the pair request check. ok:false does not distinguish missing, expired, already used, another player, or a different internet connection.

| Field | Type | Required | Constraints | Description |
| --- | --- | --- | --- | --- |
| `ok` | boolean (`bool`) | Required | — | Whether the request can be confirmed |
| `near` | boolean (`bool`) | Required | — | true = the device and this page came from the same internet connection (same public IP; /64 for IPv6). Always true when ok is true (only requests confirmed to come from the same connection are found). If they differ, or IPv4 and IPv6 are mixed and cannot be confirmed, ok is false |
| `src` | enum (`enum`) | Optional | `helper` · `pc` | Kind of the requesting device (when ok) |

Example:

```json
{"t":"pttreq","ok":true,"near":true,"src":"helper"}
```

#### `pttpair` — Client → BlockBridge server

Phases: `idle` `live`

Voice web page only: answers a pair request. allow:true registers that device's public key to the verified player of this connection; false deletes the request (the device connection gets 4416).

| Field | Type | Required | Constraints | Description |
| --- | --- | --- | --- | --- |
| `tok` | string (`string`) | Required | max 109 chars / pattern `^[A-Za-z0-9_-]{22}\.[A-Za-z0-9_-]{86}$` | \<rid>.\<sig> |
| `allow` | boolean (`bool`) | Required | — | true = pair · false = reject |

Example:

```json
{"t":"pttpair","tok":"3CrUZL5uLdXU5BRZeLfsxA.OU7WnyFnu_K2idl65wpgje37spHYw9I7_Th6ir04Uv-BSQKuIPOg7_0sjIr0gU56aSOA_ww_lbKC_HF05xH0sQ","allow":true}
```

#### `pttpaired` — BlockBridge server → client

Phases: `idle` `live`

Result of pttpair.

| Field | Type | Required | Constraints | Description |
| --- | --- | --- | --- | --- |
| `ok` | boolean (`bool`) | Required | — | true = paired |

Example:

```json
{"t":"pttpaired","ok":true}
```

#### `pttset` — Client → BlockBridge server

Phases: `live`

Voice web page only: changes this player's push-to-talk device settings. Delivered only while the device is connected; the values the device applied come back as pttlink.

| Field | Type | Required | Constraints | Description |
| --- | --- | --- | --- | --- |
| `vk` | integer (`int`) | Optional | 1–255 | Windows virtual-key code. Allowed keys: A–Z (65–90), 0–9 (48–57), F1–F24 (112–135), numpad 0–9 (96–105), middle mouse button (4), side button 4 (5), side button 5 (6). The device accepts no other values |
| `auto` | boolean (`bool`) | Optional | — | Start with Windows (push-to-talk helper only) |

Example:

```json
{"t":"pttset","vk":86,"auto":false}
```

#### `pttunlink` — Client → BlockBridge server

Phases: `live`

Voice web page only: removes this player's push-to-talk pairing (a connected device is disconnected with 4416). The registration is deleted even if the device is not connected.

No fields

Example:

```json
{"t":"pttunlink"}
```

#### `ptt` — BlockBridge server → client

Phases: `live`

Voice web page: forwards the key state of the paired helper as is. If the helper disconnects or nothing arrives for pttStaleMs, on:false is sent.

| Field | Type | Required | Constraints | Description |
| --- | --- | --- | --- | --- |
| `on` | boolean (`bool`) | Required | — | true = the key is held |

Example:

```json
{"t":"ptt","on":true}
```

#### `pairneed` — BlockBridge server → client

Phases: `pair`

Push-to-talk device: the new key was accepted. Send a single-use request id created by the device and its signature in pairreq (no game-address verification).

No fields

Example:

```json
{"t":"pairneed"}
```

#### `pairreq` — Client → BlockBridge server

Phases: `pair`

Push-to-talk device: pair request. rid is 16 random bytes created by the device (base64url, 22 chars); sig is the pairPayload signature. Once per connection. pairwait follows.

| Field | Type | Required | Constraints | Description |
| --- | --- | --- | --- | --- |
| `rid` | string (`string`) | Required | max 22 chars / pattern `^[A-Za-z0-9_-]{22}$` | Single-use request id created by the device |
| `sig` | string (`string`) | Required | max 86 chars / pattern `^[A-Za-z0-9_-]{86}$` | P1363 signature of pairPayload (bb-voice-v1-pair\|host\|rid), base64url |
| `src` | enum (`enum`) | Required | `helper` · `pc` | helper = push-to-talk helper · pc = BlockBridge PC app |

Example:

```json
{"t":"pairreq","rid":"3CrUZL5uLdXU5BRZeLfsxA","sig":"OU7WnyFnu_K2idl65wpgje37spHYw9I7_Th6ir04Uv-BSQKuIPOg7_0sjIr0gU56aSOA_ww_lbKC_HF05xH0sQ","src":"helper"}
```

#### `pairwait` — BlockBridge server → client

Phases: `pair`

Pair request received. The device opens the voice web address with ?ptt=\<rid>.\<sig> in this PC's default browser. When the player confirms in the voice web page, paired arrives; rejection closes the connection with 4416 and expiry with 4412.

| Field | Type | Required | Constraints | Description |
| --- | --- | --- | --- | --- |
| `ttl` | integer (`int`) | Required | 1–3600 | Remaining lifetime (seconds) |

Example:

```json
{"t":"pairwait","ttl":600}
```

#### `paired` — BlockBridge server → client

Phases: `pair`

Paired. This key is now registered as the player's push-to-talk device (pttPerPlayer per person: the previous device is unregistered). pttok follows.

| Field | Type | Required | Constraints | Description |
| --- | --- | --- | --- | --- |
| `name` | string (`string`) | Required | max 24 chars | Nickname of the paired player |

Example:

```json
{"t":"paired","name":"Steve"}
```

#### `pttok` — BlockBridge server → client

Phases: `ptt`

Connected as a push-to-talk helper. Sent again whenever the player's voice web connection state changes.

| Field | Type | Required | Constraints | Description |
| --- | --- | --- | --- | --- |
| `name` | string (`string`) | Required | max 24 chars | Nickname of the paired player |
| `web` | boolean (`bool`) | Required | — | Whether the player's voice web page is connected to a Minecraft server's voice now |

Example:

```json
{"t":"pttok","name":"Steve","web":true}
```

#### `pttcfg` — Client → BlockBridge server

Phases: `ptt`

Push-to-talk device: reports its current settings. Once after receiving pttok and whenever a setting changes. The BlockBridge server does not store it and forwards it to the voice web page as pttlink.

| Field | Type | Required | Constraints | Description |
| --- | --- | --- | --- | --- |
| `vk` | integer (`int`) | Required | 1–255 | Watched key (Windows virtual-key code) |
| `auto` | boolean (`bool`) | Optional | — | Whether it starts with Windows (sent only by devices that can change it) |
| `src` | enum (`enum`) | Required | `helper` · `pc` | helper = push-to-talk helper · pc = BlockBridge PC app |

Example:

```json
{"t":"pttcfg","vk":86,"auto":true,"src":"helper"}
```

#### `pttset` — BlockBridge server → client

Phases: `ptt`

Push-to-talk device: settings changed in the voice web page. The device applies only allowed values and reports its current settings again with pttcfg.

| Field | Type | Required | Constraints | Description |
| --- | --- | --- | --- | --- |
| `vk` | integer (`int`) | Optional | 1–255 | Windows virtual-key code. Allowed keys: A–Z (65–90), 0–9 (48–57), F1–F24 (112–135), numpad 0–9 (96–105), middle mouse button (4), side button 4 (5), side button 5 (6). The device accepts no other values |
| `auto` | boolean (`bool`) | Optional | — | Start with Windows |

Example:

```json
{"t":"pttset","vk":86,"auto":false}
```

#### `ptt` — Client → BlockBridge server

Phases: `ptt`

Push-to-talk key state. on:true when pressed, on:false when released. While held, re-send on:true every pttRefreshMs. The BlockBridge server forwards it to the same player's voice web connections. This connection can neither send nor receive audio frames.

| Field | Type | Required | Constraints | Description |
| --- | --- | --- | --- | --- |
| `on` | boolean (`bool`) | Required | — | true = the key is held |

Example:

```json
{"t":"ptt","on":true}
```

### Audio

| Item | Value |
| --- | --- |
| Sample rate | 16000 Hz |
| Channels | mono (1) |
| Encoding | G.711 μ-law |
| Frame duration | 20 ms (320 samples) |
| Frame size | 320 bytes |

#### Binary message type 1 — Client → BlockBridge server (323 bytes)

One frame of my voice. Sent only while talking.

| # | Name | Bytes | Description |
| --- | --- | --- | --- |
| 1 | `type` | 1 | Always 1 |
| 2 | `seq` | 2 | Sequence number (unsigned 16-bit, big-endian, wraps 0–65535) |
| 3 | `audio` | 320 | 320 bytes of μ-law (16 kHz mono, 20 ms) |

#### Binary message type 2 — BlockBridge server → client (326 bytes)

One frame of someone else's voice. Distance, channel and per-person volume are already applied by the BlockBridge server.

| # | Name | Bytes | Description |
| --- | --- | --- | --- |
| 1 | `type` | 1 | Always 2 |
| 2 | `sid` | 2 | Connection number of the speaker (sid from who, big-endian) |
| 3 | `flags` | 1 | Bit 128 = heard only through a channel; low 7 bits = playback volume (0–127, currently always 127) |
| 4 | `seq` | 2 | Sequence number set by the speaker (big-endian) |
| 5 | `audio` | 320 | 320 bytes of μ-law |

### Limits

| Name | Value | Description |
| --- | --- | --- |
| `authWaitMs` | 5000 | Time to wait for the first message (auth) after connecting |
| `nonceTtlMs` | 30000 | Lifetime of the challenge (nonce) — sign must arrive within it (single use) |
| `signFailMax` | 5 | Signature failures allowed for the same device key (kid) within the window below |
| `signFailIpMax` | 20 | Signature failures allowed from the same IP within the window below |
| `signFailWindowMs` | 600000 | Window in which signature failures are counted |
| `upgradesPerIpPerMin` | 60 | WebSocket connection requests from the same IP (per minute) |
| `sessionsPerIpPerMin` | 20 | How often one IP may start verification with a new device key (per minute; 4414 beyond that). Reconnects of registered devices are not counted |
| `unverifiedPerNet` | 5 | New device connections that may wait for game-address verification at the same time from one internet connection (one IPv4 address, /48 for IPv6; 4414 beyond that) |
| `firstMsgMaxBytes` | 400 | Maximum size of the auth and sign messages |
| `textMaxBytes` | 300 | Maximum size of any other text (JSON) message |
| `cmdPer10s` | 20 | Commands after connecting (per 10 seconds; role, hud, leave, unlink and the push-to-talk device messages combined). Extra ones are dropped |
| `pvPerSec` | 12 | Per-person volume changes (pv) per second |
| `lvlPerSec` | 6 | Microphone input meter level messages (lvl) per second (extra ones are dropped; about 4 per second, only on change, is normal) |
| `framesPerSec` | 60 | Audio frames sent per second (extra frames are dropped; 50 is normal for 20 ms frames) |
| `devicesPerPlayer` | 2 | Devices one person (Minecraft account) can connect to one Minecraft server at the same time (web and mods combined). Any further device is refused with 4419 |
| `vauthWaitMs` | 60000 | How long the BlockBridge server waits for vauth after keyok (4412 after that) |
| `vauthTtlMs` | 120000 | Lifetime of a game-address verification code |
| `claimTtlMs` | 20000 | Time to wait for the user to approve a Minecraft server seen for the first time |
| `probeMs` | 3000 | When the same device key connects from another IP, time spent checking whether the earlier connection is still alive |
| `pingMs` | 25000 | Interval of WebSocket pings sent by the BlockBridge server (no answer = disconnect) |
| `pttPerPlayer` | 1 | Push-to-talk devices one person (Minecraft account) can register (push-to-talk helper and PC app combined). They are not audio devices, so they do not count toward devicesPerPlayer (the audio device limit). Pairing a new one unregisters the previous one (4416) |
| `pttPairTtlMs` | 600000 | Lifetime of a push-to-talk pair request (single use). It must be confirmed in the voice web page within this time (including time spent signing in). After that the device connection gets 4412 |
| `pttReqPerConn` | 10 | Pair requests one voice web connection can check (pttreq, pttpair) |
| `pttPerSec` | 20 | ptt messages a helper can send per second (extra messages are dropped) |
| `pttRefreshMs` | 1000 | While the key is held, interval at which the helper re-sends {"t":"ptt","on":true} |
| `pttStaleMs` | 3000 | If nothing arrives for this long after on, the BlockBridge server and the voice web page treat the key as released (so it never stays stuck on) |

### Close codes

| Code | Name | Meaning | Reconnect |
| --- | --- | --- | --- |
| 4400 | `bad` | The first message was invalid (format, fields, or Origin does not match client) | After fixing it |
| 4401 | `auth-timeout` | auth did not arrive within authWaitMs | Immediately |
| 4408 | `auth-failed` | Device check failed (wrong signature, expired challenge, unknown device, different public key, device kind differs from registration, wrong pair request signature). A device that was unregistered, or whose registration was removed after long disuse, is also unknown. If the device is unknown, delete the key and register again | With a new key |
| 4409 | `replaced` | A new connection with the same device key replaced this one (reconnected from the same IP) | No |
| 4410 | `server-off` | The Minecraft server shut down | After the Minecraft server is back |
| 4412 | `code-expired` | The verification address or the push-to-talk pair request expired. Also when vauth was not sent within vauthWaitMs after keyok | Immediately (new code) |
| 4414 | `busy` | Too many connection requests, signature failures or new devices waiting for verification | After a while |
| 4416 | `unlinked` | This device was unregistered (for push-to-talk devices also when the pairing was removed or the pair request was rejected in the voice web page, or the same person paired a new device) | With a new key |
| 4417 | `cloned` | The same device key was used from two different IPs at the same time: both were disconnected and the device was unregistered | With a new key, verify again |
| 4418 | `left` | Left the voice of the Minecraft server (back to the list): leave was sent, or the player entered /bb voice unlink in the game | Immediately (fresh:true) |
| 4419 | `too-many-devices` | This account already has as many devices as allowed (devicesPerPlayer) connected to this Minecraft server | After disconnecting another device |
| 4420 | `maintenance` | BlockBridge is under maintenance or temporarily closed | After maintenance ends |
| 4426 | `version` | Unsupported protocol version | After updating the client |

### HTTP rejections (WebSocket handshake)

| Status | Meaning |
| --- | --- |
| 403 | Origin is not the voice web address (another site in a browser). Connections without Origin (mods) are allowed |
| 404 | The path is not /voice/v1/ws |
| 429 | Connection requests from the same IP exceeded the per-minute limit |
