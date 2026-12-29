# Changelog — BlockBridge Voice API v1

**English** · [한국어](CHANGELOG.ko.md)

Notable changes to Voice API v1, newest first. Until the official launch, v1 may change in place (see [Versioning](README.md#versioning)).

| Version | Released | Path |
| --- | --- | --- |
| v1 | 2026-11-29 | `/voice/v1/ws` |

## 2026-12-24

### Fixed

- The BlockBridge server now also sends WebSocket pings while waiting for game-address verification (`unverified`) and for a push-to-talk pair request (`pair`). Before, these phases had no pings, so a quiet connection could be dropped on the way.

- Quick start examples: when the connection was refused, the Node.js example ended silently with exit code 0 and the Python example printed a long traceback. Both now print the reason on one line and exit with 1.

### Documentation

- Added two limits that already existed to the limits table: `unverifiedPerNet` (4414 beyond it) and `vauthWaitMs` (4412 after it). The values are unchanged.
- Corrected to match the actual behavior: when `acct` and `servers` arrive even without `fresh`, removal of registrations after long disuse and why `sign` should always carry `pub`, the `who` for this device itself, `me` after the player leaves the game, audio frames dropped without a reply, and what `/bb voice unlink` disconnects.

## 2026-12-23

### Changed

- `msdone` now requires `k`: the `#msk=` value from the address you return to after the Microsoft check. Only the browser that finished the check can claim the result.

## 2026-12-20

### Changed

- `msdone` (client → BlockBridge server, unverified phase): the Microsoft-account check no longer opens a pop-up window. The voice web page moves its own tab to the check and comes back. Before leaving, the page makes the proof itself and keeps it in sessionStorage (the check address gets only its SHA-256); when the check ends, the BlockBridge server holds the checked account under that hash for 3 minutes, and the new connection sends the proof as before. No `msauth` code is needed for this path. The message shape is unchanged. Nothing else changed.

## 2026-12-03

### Added

- `msauth` (client → BlockBridge server, before authentication): gets a one-time code for the Microsoft-account check only, without a nickname. The reply is `vauth` with an empty `nick`. This code cannot be completed by joining the game, only by `msdone`. If the Microsoft-account check is off, `vauthoff` follows. Nothing else changed.

## 2026-12-02

### Added

- `msdone` (client → BlockBridge server, unverified phase): the BlockBridge voice web page can now finish account verification with a Microsoft account instead of joining the game address twice. Only the BlockBridge web page can create the one-time proof it carries, so other clients do not need it. Nothing else changed.

## 2026-12-01

### Added

- `me` has a new required field `earphones` (bool): the Minecraft server owner turned on "earphones required". When it is `true`, ask the user to confirm they are wearing earphones on every connection before sending microphone audio. Listening works before confirming. Do not store the answer.

## 2026-11-30

### Documentation

- The documentation moved to this public repository: English documents (README.md, SKILL.md, CHANGELOG.md) alongside the Korean ones (*.ko.md).
- Added a quick start with runnable Node.js and Python examples ([examples/](examples/)), sequence diagrams of the authentication flow, an example JSON for every message, and sections on errors, rate and size limits, and security.
- No protocol change.

## 2026-11-29

### Added

- Push-to-talk devices (`client:"ptt"`): pairing without a window (`pairreq`, `pairwait`, `paired`, `pttok`), key settings from the voice web page (`pttlink`, `pttreq`, `pttpair`, `pttpaired`, `pttset`, `pttunlink`, `pttcfg`) and key state forwarding (`ptt`).
- v1 released at `/voice/v1/ws`: device key (ECDSA P-256) registration and challenge signing, game-address verification, Minecraft server selection and approval, text messages and audio frames as described in [README.md](README.md).
