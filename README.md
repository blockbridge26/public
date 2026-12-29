# BlockBridge public files

**English** · [한국어](README.ko.md)

Public specifications and default files of BlockBridge (<https://blockbrg.com>) — start here if you are building a voice chat client for BlockBridge.

Everything in this repository is generated automatically from the BlockBridge source repository and published from there. Please do not send changes to files here; they would be overwritten by the next publication.

## Contents

- [What is here](#what-is-here)
- [Versions and support](#versions-and-support)
- [Reporting security issues](#reporting-security-issues)
- [License](#license)
- [Disclaimer](#disclaimer)
- [Contact](#contact)

## What is here

| Folder | Contents | License |
| --- | --- | --- |
| [voice-api/](voice-api/) | Voice public API: per-version documentation, AI skill file, changelog and runnable examples. Current version: [v1](voice-api/v1/) | CC BY 4.0 (examples: MIT) |
| [resourcepack/](resourcepack/) | Default resource pack files (coming soon) | MIT |
| [shaders/](shaders/) | Default shader files (coming soon) | MIT |
| [plugin/](plugin/) | The BlockBridge plugin for Minecraft servers (BlockBridge.jar) and its SHA-256 — free for anyone, source not published | Free to use (see plugin/README.md) |
| [waiting-room/](waiting-room/) | Source of the BlockBridge waiting room: our changes to NanoLimbo as one patch, and how to build it | GPL-3.0 |

For the voice API, read in this order:

1. [voice-api/v1/README.md](voice-api/v1/README.md) — overview, quick start, authentication flow, message reference, errors, limits and security notes.
2. [voice-api/v1/SKILL.md](voice-api/v1/SKILL.md) — give this to an AI that writes your client code.
3. [voice-api/v1/CHANGELOG.md](voice-api/v1/CHANGELOG.md) — what changed and when.

## Versions and support

- The current voice API version is **v1**, at `/voice/v1/ws`.
- Until BlockBridge's official launch, v1 may be changed in place; every change is recorded in the changelog.
- After the official launch, changes that do not break existing clients (such as new fields) are made within v1. Breaking changes ship as v2 at a new path, `/voice/v2/ws`.
- When v2 ships, v1 stays available for a set period counted from the v2 release date. That period and its end date are announced in this repository together with v2. After it ends, v1 connections are closed with close code 4426 (unsupported version).

## Reporting security issues

Please report vulnerabilities privately, not in public issues. See [SECURITY.md](SECURITY.md).

## License

- Documentation (voice-api/ documents and this README): [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/). You may share and adapt it, including commercially, with attribution to BlockBridge.
- Code (example programs in voice-api/*/examples/, resource pack and shader default files): MIT. You may use it in your own mods and programs, open or closed source, keeping the copyright notice.
- Plugin (plugin/BlockBridge.jar): free for anyone to download and use; it is not open source. The open-source parts inside it keep their own licenses (see plugin/README.md).
- Waiting room (waiting-room/): GNU General Public License v3, the license of NanoLimbo it is based on. Its full text is in [waiting-room/LICENSE](waiting-room/LICENSE).
- The full text is in [LICENSE](LICENSE).

## Disclaimer

NOT AN OFFICIAL MINECRAFT SERVICE. NOT APPROVED BY OR ASSOCIATED WITH MOJANG OR MICROSOFT.

## Contact

For questions, use 문의하기 (Inquiry) at <https://blockbrg.com>. Sign in to leave an inquiry and see the reply.
