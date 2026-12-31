# BlockBridge plugin

**English** · [한국어](README.ko.md)

The same plugin file that the BlockBridge PC app puts into a Minecraft server.

## Free for everyone

- This plugin is free. Anyone may download it and use it on their own Minecraft server, without a BlockBridge account and independently of the BlockBridge service.
- Features that need the BlockBridge service (such as web voice chat, which goes through the BlockBridge server) work only on Minecraft servers opened with BlockBridge.
- In the BlockBridge PC app, this plugin is optional too. When it is turned off, the PC app does not put this file into the Minecraft server.
- The source code is not published.

## Files

| File | Contents |
| --- | --- |
| [BlockBridge.jar](BlockBridge.jar) | The plugin file. Put it in the `plugins` folder of a Paper, Purpur or Folia Minecraft server |
| [BlockBridge.jar.sha256](BlockBridge.jar.sha256) | SHA-256 value for checking the file |

SHA-256: `ba177f21a5d2ed8e933845057dc0f2bdbc73d327e25b02ccc57a61a56b0b52ea`

To check that your download is the same file:

- Windows: `certutil -hashfile BlockBridge.jar SHA256`
- Linux and macOS: `sha256sum BlockBridge.jar` or `shasum -a 256 BlockBridge.jar`

## Open source inside

This jar contains Rhino (Mozilla Public License 2.0, source: <https://github.com/mozilla/rhino>) and Gson (Apache License 2.0, source: <https://github.com/google/gson>). The full license texts are in `META-INF/` inside the jar.

## Disclaimer

NOT AN OFFICIAL MINECRAFT SERVICE. NOT APPROVED BY OR ASSOCIATED WITH MOJANG OR MICROSOFT.

## Contact

For questions, use 문의하기 (Inquiry) at <https://blockbrg.com>.
