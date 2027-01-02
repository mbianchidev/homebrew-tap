# Homebrew tap

[Documentation](docs/README.md) | [Maintainer guide](docs/maintaining.md)

Homebrew formulas and casks for [mbianchidev](https://github.com/mbianchidev)
projects.

> [!IMPORTANT]
> This tap is moving to [`synctune-io/tap`](https://github.com/synctune-io/homebrew-tap).
> Both taps work for now, but this one will stop updating.
>
> - **New installs:** use the new tap, for example
>   `brew install --cask synctune-io/tap/moguri`.
> - **Already installed from here:** run `brew tap synctune-io/tap`, then trust
>   each package you have with `brew trust --cask synctune-io/tap/<name>` or
>   `brew trust --formula synctune-io/tap/<name>`. Packages move by themselves
>   when this tap closes, with no reinstall.
>
> Follow the [migration guide](https://github.com/synctune-io/homebrew-tap/blob/main/docs/migrating-from-mbianchidev-tap.md)
> for the full steps and cleanup.

[Quickstart](#quickstart) | [Packages](#packages) | [Documentation](#documentation) |
[AI policy](#ai-policy) | [Contributing](#contributing) | [License](#license)

## Quickstart

With [Homebrew](https://brew.sh) installed:

```bash
brew tap mbianchidev/tap
brew trust mbianchidev/tap
brew search mbianchidev/tap/
```

Packages use checksummed upstream releases, without building their applications
from source. Installation does not launch apps, services, VMs, or agents.
Check each package guide for supported platforms and any separate runtime setup.

## Packages

| Package | Purpose | Install |
| --- | --- | --- |
| [Sendbox](docs/sendbox.md) | CLI for policy-controlled coding-agent VMs | `brew install mbianchidev/tap/sendbox` |
| [sql-not-so-lite](docs/sql-not-so-lite.md) | SQLite daemon with an embedded web GUI | `brew install mbianchidev/tap/sql-not-so-lite` |
| [KillSwitch](docs/killswitch.md) | macOS process-management app and CLI | `brew install --cask mbianchidev/tap/killswitch` |
| [Porto](docs/porto.md) | Desktop orchestrator for containers, apps and homelabs | `brew install --cask mbianchidev/tap/porto` |
| [Denote](docs/denote.md) | Native desktop notebook | `brew install --cask mbianchidev/tap/denote` |
| [Shipwatch](docs/shipwatch.md) | Menu bar app for GitHub releases, Actions and open work | `brew install --cask mbianchidev/tap/shipwatch` |
| [Stainless](docs/stainless.md) | Preview Chromium-based browser without Google's built-in services | `brew install --cask mbianchidev/tap/stainless` |
| [Fire Tools](docs/fire-tools.md) | Local-first personal finance and early-retirement planner | `brew install --cask mbianchidev/tap/fire-tools` |
| [Moguri](docs/moguri.md) | Prerelease local-first AI coding workspace app for macOS and Linux, with its `moguri` command | `brew install --cask mbianchidev/tap/moguri` |
| [Moguri TUI](docs/moguri-tui.md) | Prerelease Moguri terminal UI and CLI without the desktop app | `brew install mbianchidev/tap/moguri-tui` |

KillSwitch, Porto, Denote, Shipwatch, Stainless, Fire Tools and Moguri are not
notarized, so macOS blocks their first launch. Follow the
[first launch steps](docs/macos-security.md): click **Open Anyway** in System Settings, or run the one-line `xattr` command each
cask prints after installation. The casks themselves preserve quarantine.

## Documentation

- [Package guides](docs/README.md): platforms, configuration, upgrades and removal.
- [Maintainer guide](docs/maintaining.md): package definitions, checks and release updates.

## AI policy

You are responsible for everything you contribute, including AI-assisted work.
Review and test it, and be able to explain what it does and why it is needed.

## Contributing

See the [package change workflow](docs/maintaining.md#package-changes).

## License

Tap metadata is [MIT licensed](LICENSE). Packages retain their upstream licenses.
