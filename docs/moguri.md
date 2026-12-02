# Moguri

[Package guides](README.md) | [Upstream](https://github.com/moguri-dev/moguri)

[Moguri](https://moguri.synctune.it/) is a local-first AI coding workspace. Its
desktop app, terminal UI and `moguri` command share one local service and the
same sessions. Upstream publishes stable releases and alpha, beta and
release-candidate prereleases. The cask installs the newest checksummed
`Moguri-<version>-macos-arm64.dmg` on Apple silicon Macs running macOS 13
Ventura or newer, the app's minimum. Intel and Linux builds are not published.

For the terminal UI and CLI without the desktop app, use the
[Moguri TUI formula](moguri-tui.md) instead.

## Install

```bash
brew install --cask mbianchidev/tap/moguri
```

This installs `Moguri.app` and links the `moguri` command to the launcher
bundled in the app. Installation does not start Moguri or its service, and it
does not change existing state. With the cask you do not need the app's
**Settings > General > Command line > Install `moguri` command** action.

The [Moguri TUI formula](moguri-tui.md) installs the same `moguri` command.
Install only one of them. Homebrew cannot declare a conflict between a cask and
a formula: with the formula installed, the cask warns and skips its `moguri`
link; with the cask installed, the formula installs but cannot link `moguri`.

Moguri ships stable releases and alpha, beta and release-candidate
prereleases; the cask follows both. Read the upstream
[installation guide](https://github.com/moguri-dev/moguri/blob/main/docs/installation.md)
and [setup guide](https://github.com/moguri-dev/moguri/blob/main/docs/setup.md)
for first use: sign in to a model provider or configure a local model, then add
a project or start a chat.

## macOS security

**Moguri is ad-hoc signed, not Developer ID signed or notarized.** Gatekeeper
blocks the first launch. The cask preserves quarantine and does not change macOS
security settings. Follow the [first launch steps](macos-security.md)
(System Settings or one Terminal command); do not disable Gatekeeper globally.
The `moguri` command runs the Node runtime bundled in the app, so approve the
app before using the command.

## Updates

The tap checks Moguri prereleases hourly and verifies the DMG against its GitHub
asset digest and the release's `SHA256SUMS` before publishing a CI-gated update.
See [release automation](maintaining.md#release-updates).

Moguri's built-in updater recognizes a Homebrew-managed app (a `Caskroom/moguri`
directory). It still reports newer releases, but downloads nothing and never
replaces the app, so the cask does not declare `auto_updates` and a plain
`brew upgrade` updates it. Quit Moguri before upgrading, since Homebrew replaces
the app bundle:

```bash
brew update
brew upgrade --cask mbianchidev/tap/moguri
```

Moguri migrates its state forward on first start and refuses state written by
a newer version, so you cannot downgrade after upgrading.

## Removal

```bash
brew uninstall --cask mbianchidev/tap/moguri
```

Uninstall removes the app and its `moguri` link. It keeps your sessions,
artifacts and settings in `~/Library/Application Support/Moguri` and the
credentials Moguri saved in the macOS Keychain, so a reinstall picks up where you
left off. If you installed the command from the app's Settings, remove it there
first; that command lives in `~/.local/bin/moguri`.

To also move the state directory named in the upstream
[installation guide](https://github.com/moguri-dev/moguri/blob/main/docs/installation.md#where-your-data-lives)
to the Trash, use `--zap`:

```bash
brew uninstall --cask --zap mbianchidev/tap/moguri
```

| Path | Contents |
| --- | --- |
| `~/Library/Application Support/Moguri` | Encrypted sessions, artifacts and settings, shared with the TUI |

`--zap` does not touch a state directory you selected with `MOGURI_STATE_DIR`,
your projects, or Moguri's Keychain items; remove those yourself once you no
longer need them.
