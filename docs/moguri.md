# Moguri

[Package guides](README.md) | [Upstream](https://github.com/moguri-dev/moguri)

[Moguri](https://moguri.synctune.it/) is a local-first AI coding workspace. Its
desktop app, terminal UI and `moguri` command share one local service and the
same sessions. Upstream publishes stable releases and alpha, beta and
release-candidate prereleases. The cask installs the newest checksummed release:

| System | File | Requirements |
| --- | --- | --- |
| macOS | `Moguri-<version>-macos-arm64.dmg` | Apple silicon, macOS 13 Ventura or newer |
| Linux | `Moguri-<version>-linux-x64.AppImage` or `-linux-arm64.AppImage` | x86_64 or aarch64; see [Linux](#linux) |

Intel Mac builds are not published.

For the terminal UI and CLI without the desktop app, use the
[Moguri TUI formula](moguri-tui.md) instead.

## Install

```bash
brew install --cask mbianchidev/tap/moguri
```

On a Mac this installs `Moguri.app` and links the `moguri` command to the
launcher bundled in the app. On Linux it installs the AppImage with a menu entry,
and a `moguri` command that runs the CLI inside it. Installation does not start Moguri or its service, and it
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

## Linux

The AppImage needs `fusermount3` (package `fuse3`), an unlocked Secret Service
keyring such as GNOME Keyring or KWallet, `git` and ripgrep, and unprivileged
user namespaces. Ubuntu 23.10 and newer restrict those namespaces, so the app
does not start there without a system change; use the `.deb` from the
[Moguri release](https://github.com/moguri-dev/moguri/releases) on Ubuntu
instead. The upstream
[Linux guide](https://github.com/moguri-dev/moguri/blob/main/docs/installation.md#linux)
lists every requirement and what differs from macOS.

## macOS security

**Moguri is ad-hoc signed, not Developer ID signed or notarized.** Gatekeeper
blocks the first launch. The cask preserves quarantine and does not change macOS
security settings. Follow the [first launch steps](macos-security.md)
(System Settings or one Terminal command); do not disable Gatekeeper globally.
The `moguri` command runs the Node runtime bundled in the app, so approve the
app before using the command.

## Updates

The tap checks Moguri releases hourly and verifies the DMG and both AppImages
against their GitHub asset digests and the release's checksum files before
publishing a CI-gated update. Upstream attaches the Linux files some time after
the DMG; the tap waits until all of them are there.
See [release automation](maintaining.md#release-updates).

Moguri updates itself on both systems: it checks its GitHub releases, verifies
the download and installs it after you confirm. The cask therefore declares
`auto_updates true`. Homebrew's links point to the installed app, so the
`moguri` command and `brew uninstall` keep working after such an update.

On a Mac, `brew upgrade` compares the version of the installed app with the tap
and upgrades it only when it is older. On Linux Homebrew cannot read the
AppImage's version, so it needs `--greedy`, which also downloads a version that
Moguri already installed itself. To update with Homebrew, quit Moguri first:

```bash
brew update
brew upgrade --cask --greedy mbianchidev/tap/moguri
```

On a Mac, Homebrew asks an open Moguri to quit before it upgrades or uninstalls
the app, and opens the new version after an upgrade. It waits 10 seconds and
then replaces the app anyway, and it cannot quit a Moguri whose own terminal runs
`brew`. An upgrade uses the rules of the version it replaces, so the first one to
a version with this step still needs you to quit Moguri yourself.

Moguri 0.36.1 and older do not update a Homebrew install themselves. Run those
commands once to leave them.

Moguri migrates its state forward on first start and refuses state written by
a newer version, so you cannot downgrade after upgrading.

## Removal

```bash
brew uninstall --cask mbianchidev/tap/moguri
```

Uninstall removes the app and its `moguri` link. It keeps your sessions,
artifacts and settings in `~/Library/Application Support/Moguri`, or
`~/.local/state/moguri` on Linux, and the credentials Moguri saved in the macOS
Keychain or the Linux keyring, so a reinstall picks up where you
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
| `~/Library/Application Support/Moguri` (macOS) | Encrypted sessions, artifacts and settings, shared with the TUI |
| `~/.local/state/moguri` (Linux) | The same on Linux |

`--zap` does not touch a state directory you selected with `MOGURI_STATE_DIR` or
`XDG_STATE_HOME`, your projects, or Moguri's Keychain or keyring items; remove those yourself once you no
longer need them.
