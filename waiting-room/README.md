# BlockBridge waiting room (modified NanoLimbo)

**English** · [한국어](README.ko.md)

When a Minecraft server opened with BlockBridge is full, the BlockBridge PC app lets extra players wait in a small waiting room on the same PC until a place opens. The waiting room is [NanoLimbo](https://github.com/Nan1t/NanoLimbo) by Nan1t, modified by BlockBridge. NanoLimbo is licensed under the GNU General Public License v3, so the modified source is published here under the same license.

## Files

| File | Contents |
| --- | --- |
| [nanolimbo-blockbridge.patch](nanolimbo-blockbridge.patch) | All BlockBridge changes, as one patch on top of the upstream commit below |
| [LICENSE](LICENSE) | GNU General Public License v3 (the license of NanoLimbo and of these changes) |

## Building the same jar

1. Clone `https://github.com/Nan1t/NanoLimbo.git` and check out commit `bed6f1925be972eb5aaa722109d499a381c1a83c`.
2. Apply the patch: `git apply --binary nanolimbo-blockbridge.patch`
3. Delete the folder `src/main/resources/dimension` (see below).
4. In `gradle/libs.versions.toml`, change `netty = "4.2.15.Final"` to `netty = "4.2.17.Final"` (security fix).
5. Build with JDK 21: `./gradlew shadowJar`. The jar is `build/libs/NanoLimbo.jar`.

## What BlockBridge changed

- Queue control from the PC app through standard input only (no control port). The game port is chosen by the system and printed on standard output. The waiting room stops when standard input closes.
- Queue position on screen (action bar, boss bar, title) and moving to the Minecraft server when a place opens (Transfer on 1.20.5+, otherwise a message to reconnect).
- Minecraft 26.4 and 26.4.1 support. Versions newer than the waiting room are not refused: they wait in the login stage and keep their place.
- Premium login check (encryption and Mojang session server), only when the PC app asks for it. The result is used for queue priority. The player's UUID stays in memory only.
- No log file, so player names are not written to disk.
- Version data is not included in the jar. Clients from 1.16.2 on need registry data (dimensions, biomes, chat types, damage types and so on) that comes from Minecraft's own game data. BlockBridge does not distribute it. When a player of a version arrives for the first time, the PC app downloads that version's official Minecraft server jar from Mojang on the same PC (checked with Mojang's SHA-1), and `LimboDataGen` (added in this patch) makes the data from it. For 1.16.2 to 1.19.2 it first runs Mojang's own data generator. The player waits in the login stage meanwhile. 1.16 and 1.16.1 use one dimension with values written in this patch.

Every source file changed or added by BlockBridge says so at the top, with the date.

## License

GNU General Public License v3 or later. See [LICENSE](LICENSE). Copyright (C) 2020 Nan1t for NanoLimbo; changes by BlockBridge are under the same license.

NOT AN OFFICIAL MINECRAFT PRODUCT. NOT APPROVED BY OR ASSOCIATED WITH MOJANG OR MICROSOFT.
