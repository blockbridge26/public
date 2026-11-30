# Security policy

**English** · [한국어](SECURITY.ko.md)

## Supported versions

| Component | Version | Supported |
| --- | --- | --- |
| Voice public API | v1 (`/voice/v1/ws`) | Yes (current) |

When a new major version ships, the previous one stays supported until the end date announced with the new version (see [Versions and support](README.md#versions-and-support)).

## Reporting a vulnerability

Please report security problems **privately**. Do not put details in a public issue, pull request or any other public place until the problem is fixed.

1. Sign in at <https://blockbrg.com> and leave an inquiry with 문의하기 (Inquiry). Start the title with `[Security]`.
2. Include what is affected (for example: voice API v1, the website, the BlockBridge plugin, the PC app, or these documents and examples), the steps to reproduce, the impact you expect, and whether it is already public.
3. The reply comes in the same inquiry.

When testing:

- Use only your own accounts, devices and Minecraft servers. Do not access, change or delete other people's data.
- Do not run denial-of-service or load tests against the public service, and stay within the [rate limits](voice-api/v1/README.md#rate-limits-and-size-limits).
- Never include private keys, passwords or other people's personal information in a report.

## For client developers

How to store device keys, why a key must not be reused, and other client-side rules are in the [security notes](voice-api/v1/README.md#security-notes) of the voice API document.
