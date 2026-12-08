# JetBrains Icons Universal

An unofficial icon theme for Orca built from the file and folder icons of the JetBrains New UI. JetBrains does not make or support this pack.

The pack is universal: one set of icons reads well on both light and dark backgrounds. Orca keeps the selected icon theme when you switch the app theme, so you never have to change packs. In Settings → Appearance it appears as **JetBrains Icons Universal**.

## How it works

`icons/theme.json` maps file names, extensions and folder names to SVGs. The `file` and `folder` slots are the fallbacks. There is no separate icon for an open folder, since the New UI folder looks the same when expanded. The `test`, `tests` and `__tests__` folders have their own icon.

Icons from JetBrains IDE plugins (Go, Rust, Ruby, JavaScript tooling, .NET, C/C++, Unity, Unreal and others) live in `extra-icons/`. A file with a `*_dark.svg` twin is merged into universal colors the same way; one without is copied as-is.

`scripts/build.py` downloads the SVGs from GitHub and rewrites the map. After you change the map, run:

```sh
python3 scripts/build.py
orca plugin validate .
orca plugin dev reload .
```

## Install

In Orca open Settings → Plugins, find JetBrains Icons Universal and install it. Then open Settings → Appearance → Icon theme and pick JetBrains Icons Universal.

To try a local checkout instead:

```sh
orca plugin dev load .
```

## License

The icons are copied from intellij-community under the Apache License 2.0. `LICENSE` holds the license text, and `NOTICE` holds the upstream notice and the list of changes; `scripts/build.py` updates both on every build. The JetBrains copyright headers stay in the SVG files, and every modified file carries a `Modified` comment. JetBrains and other third-party names and logos belong to their owners.
