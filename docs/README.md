# Documentation

[Tap README](../README.md)

This tap packages independent projects using published release artifacts.
Start with the [tap quickstart](../README.md#quickstart), then choose a package
guide. Installing a package does not start its application or runtime.

## Packages

| Guide | Purpose | Supported platforms |
| --- | --- | --- |
| [Sendbox](sendbox.md) | CLI and signed payload for policy-controlled coding-agent VMs | CLI: Apple silicon, macOS 15+; Linux x86_64/aarch64. VM runtime requirements are separate. |
| [sql-not-so-lite](sql-not-so-lite.md) | SQLite daemon with gRPC and an embedded web GUI | Intel/Apple silicon Macs; Linux x86_64/aarch64. |
| [KillSwitch](killswitch.md) | Menu bar app and `killswitchctl` process-management CLI | Intel/Apple silicon Macs, macOS 13+. |
| [Porto](porto.md) | Desktop orchestrator for containers, apps and homelabs | Intel/Apple silicon Macs, macOS 13+. |
| [Denote](denote.md) | Native desktop notebook | Intel/Apple silicon Macs. See the package guide for macOS requirements. |
| [Shipwatch](shipwatch.md) | Menu bar app for GitHub releases, Actions status, issues and pull requests | Intel/Apple silicon Macs, macOS 14+. |
| [Stainless](stainless.md) | Preview Chromium-based browser without Google's built-in services | Apple silicon Macs, macOS 13+ deployment target. See the package guide for tested versions. |
| [Fire Tools](fire-tools.md) | Local-first personal finance and early-retirement planner | Intel/Apple silicon Macs, macOS 13+. |
| [Moguri](moguri.md) | Prerelease AI coding workspace app, with its bundled `moguri` command | Apple silicon Macs, macOS 13+; Linux x86_64/aarch64. |
| [Moguri TUI](moguri-tui.md) | Prerelease Moguri terminal UI and `moguri` CLI, without the desktop app | Apple silicon Macs, with Homebrew's Node.js 26. |

Each guide covers installation, first use, relevant configuration, upgrades,
removal and upstream documentation. Package versions and checksums are defined
in [`Formula/`](../Formula) and [`Casks/`](../Casks).

The desktop apps are not notarized; see [First launch on macOS](macos-security.md)
for the **Open Anyway** steps and the one-line Terminal alternative.

## Maintainers and contributors

The [maintainer guide](maintaining.md) covers repository layout, safe local
checks, hosted lifecycle tests, package changes and release automation.
