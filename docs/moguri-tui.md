# Moguri TUI

[Package guides](README.md) | [Upstream](https://github.com/moguri-dev/moguri-tui)

[Moguri TUI](https://github.com/moguri-dev/moguri-tui) is the terminal UI and
`moguri` command-line interface of [Moguri](https://moguri.synctune.it/), for
terminal-only use without the desktop app. Upstream publishes stable releases and
alpha, beta and release-candidate prereleases for macOS on Apple silicon, so the formula
supports Apple silicon Macs only.

For the desktop app, which also bundles this command, use the
[Moguri cask](moguri.md) instead.

## How it is installed

Upstream publishes `@moguri-dev/tui` and its `@moguri-dev/sdk` dependency to
GitHub Packages, which needs a token even for public packages. The formula does
not use that registry. It installs:

- the `moguri-dev-tui-<version>.tgz` tarball from the
  [moguri-tui release](https://github.com/moguri-dev/moguri-tui/releases), and
- the exact `moguri-dev-sdk-<version>.tgz` that tarball's `package.json` pins,
  from the [moguri-sdk release](https://github.com/moguri-dev/moguri-sdk/releases).

npm fetches the remaining dependencies from the public npm registry during
installation, without running their install scripts. Like every Homebrew npm
install, it skips versions published in the last day. The SDK ships the local
service, workers and native modules, so the installation takes about 550 MB.

The command runs on Homebrew's `node`, which must satisfy the TUI's Node.js 26
requirement (`>=26.4.0 <27`). Installation fails npm's engine check rather than
running on an unsupported Node.js.

## Install

```bash
brew install mbianchidev/tap/moguri-tui
moguri --help
moguri tui --project /absolute/path/to/project
```

Installation does not start the Moguri service, read credentials or create
state. In the TUI, `/connect` signs in, `/models` selects a model and `/help`
lists commands. `moguri desktop` works only from a Moguri desktop source
checkout; install the [cask](moguri.md) for the app. See the upstream
[README](https://github.com/moguri-dev/moguri-tui#readme) and the
[setup guide](https://github.com/moguri-dev/moguri/blob/main/docs/setup.md).

The [Moguri cask](moguri.md) installs the same `moguri` command. Install only one
of them; Homebrew cannot declare a conflict between a formula and a cask, and
the second one cannot link `moguri`.

## Updates

The tap checks Moguri TUI prereleases hourly. Before publishing a CI-gated
update it verifies the TUI tarball against its GitHub asset digest and the
release's `SHA512SUMS`, reads the SDK version the tarball pins, and verifies
that SDK tarball the same way against the SDK release. Both move together in one
update. See [release automation](maintaining.md#release-updates).

```bash
brew update
brew upgrade mbianchidev/tap/moguri-tui
```

Moguri migrates its state forward on first start and refuses state written by
a newer version, so you cannot downgrade after upgrading.

## Removal

```bash
brew uninstall mbianchidev/tap/moguri-tui
```

Uninstall removes the command and its installed packages. It keeps your
sessions, artifacts and settings in `~/Library/Application Support/Moguri`
(shared with the desktop app) and the credentials Moguri saved in the macOS
Keychain. Delete them yourself only if you intend to discard that state.
