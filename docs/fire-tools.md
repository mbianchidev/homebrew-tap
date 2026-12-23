# Fire Tools

[Package guides](README.md) | [Upstream](https://github.com/fire-tools-inc/app)

## Install

Fire Tools supports Intel and Apple silicon Macs with macOS 13 or later. The
cask selects the matching published desktop DMG:

```bash
brew install --cask mbianchidev/tap/fire-tools
```

This installs `Fire Tools.app` with its embedded local backend. It does not
launch the app or change existing data. If you already installed Fire Tools
from a DMG, move that `Fire Tools.app` to the Trash first; your data is stored
outside the app and is kept.

## First use and macOS security

Release bundles are ad-hoc signed, not Developer ID signed or notarized. The
cask retains quarantine and does not re-sign the app, so macOS blocks the first
launch; follow the [first launch steps](macos-security.md) (System Settings or
one Terminal command). Then see the
[upstream user guide](https://github.com/fire-tools-inc/app/blob/main/docs/user/README.md).

## Updates and removal

The tap checks new stable releases hourly and verifies both architecture-specific
DMGs against GitHub asset digests and the SHA-512 entries in the release's
`latest-mac.yml` before publishing a CI-gated update. See
[release automation](maintaining.md#release-updates).

Homebrew does not back up your financial data. Before upgrading, use **Create
backup now** in Fire Tools' Settings and quit the app:

```bash
brew update
brew upgrade --cask --greedy mbianchidev/tap/fire-tools
```

Fire Tools also has a built-in updater, which takes a backup before installing,
so the cask declares `auto_updates true` and `--greedy` is needed to always
upgrade it with Homebrew. Turn on **Notify only (do not download)** in Settings
to keep the installed version and Homebrew's record aligned.

```bash
brew uninstall --cask mbianchidev/tap/fire-tools
```

Uninstall removes the app, not your data in
`~/Library/Application Support/Fire Tools`, which holds the database and its
backups. The cask has no `zap`, so `--zap` does not delete financial data either.
