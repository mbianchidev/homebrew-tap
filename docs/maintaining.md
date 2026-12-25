# Maintainer guide

[Documentation](README.md)

## Repository layout

| Path | Purpose |
| --- | --- |
| [`Formula/`](../Formula) | Sendbox, sql-not-so-lite and Moguri TUI package definitions |
| [`Casks/`](../Casks) | KillSwitch, Porto, Denote, Shipwatch, Stainless, Fire Tools and Moguri desktop apps |
| [`audit_exceptions/`](../audit_exceptions) | Homebrew audit exceptions, such as allowed GitHub prereleases |
| [`scripts/ci/`](../scripts/ci) | Package lifecycle checks and verified release updates |
| [`tests/`](../tests) | Mock-data regression tests |
| [`AGENTS.md`](../AGENTS.md) | Formula and cask conventions for agents and contributors |
| [Package workflow](../.github/workflows/ci.yml) | Definition checks and native lifecycle matrix |
| [Update workflow](../.github/workflows/update-packages.yml) | Hourly/manual verified stable-release update batches |
| [Merge workflow](../.github/workflows/merge-package-updates.yml) | Trusted-main, CI-gated merges of release-only updates |

The tap consumes upstream release artifacts; it does not build or publish the
upstream applications. Keep their release tooling in their source repositories.

## Package changes

Keep changes focused on the affected package, its tests and its documentation.
Follow the formula and cask checklist in [`AGENTS.md`](../AGENTS.md), including
loading packages by their qualified `mbianchidev/tap/<name>` name: Homebrew
7.0.14 and newer refuse formula and cask file paths.
Use published, versioned artifact URLs and verified SHA-256 checksums; never
commit placeholders for unpublished assets. Preserve supported platforms,
signed payload bytes and existing user data.

Run the relevant checks below, update the package guide, and open a draft pull
request for human review. Read and address CI failures and review feedback.
Do not push updates directly to `main` or merge implementation PRs automatically.
Only the verified release-only automation described below merges without a human.

Contributor responsibility, including AI-assisted work, is described in the
[README policy](../README.md#ai-policy).

## Local checks

Use Ruby with Minitest, Python 3.11+ and Homebrew. The isolated KillSwitch lifecycle
check also needs macOS and authenticated GitHub CLI access to release metadata.
Homebrew manages its locked style and audit dependencies.

CI explicitly selects [Python 3.15.1](https://www.python.org/downloads/release/python-3151/)
for regression tests, Sendbox lifecycle checks and both package-update workflows.
Use that interpreter as `python3` to match CI locally; Python 3.11+ remains supported
for local checks. The Python tools use only the standard library, with no Python
packages to install.
Hosted jobs preload that exact interpreter through GitHub's release-asset API
using pinned official archive IDs and SHA-256 digests, then let `setup-python`
select the verified tool-cache entry. This avoids the browser download route's
observed HTTP 504 failures without changing the interpreter or weakening checks.
The bootstrap refuses non-hosted environments. Update its pinned asset map when
changing Python or supported Ubuntu runner releases.
Native CI also prepares Homebrew's own download-cache entry through GitHub's
release API. The evaluated architecture-specific recipe URL, repository, tag,
asset name, published byte size and GitHub SHA-256 must agree before verified
bytes are stored atomically in that cache. Recipe URLs and checksums remain
unchanged, and Homebrew still performs its normal fetch/install checks.
This hosted-only transport avoids release-browser-route HTTP 504 failures;
it never accepts a mirror, different asset, unchecked bytes or an invalid
existing cache entry. Strict online homepage/release audits remain enabled.

From the repository root:

```bash
ruby -c scripts/ci/test-packages.rb
ruby -c scripts/ci/killswitch.rb
ruby -c scripts/ci/livecheck.rb
ruby tests/test_killswitch_cask.rb
ruby tests/test_livecheck.rb
PYTHONDONTWRITEBYTECODE=1 python3 -m unittest discover -s tests -p 'test_*.py'
brew style --except-cops=FormulaAuditStrict,FormulaAudit/ComponentsOrder Formula/sendbox.rb
brew style Formula/sql-not-so-lite.rb Casks/killswitch.rb
```

Sendbox needs its explicit version before the interpolated default URL so
metadata remains loadable on unsupported Intel Macs. The CI style exception
preserves this ordering; the remaining checks stay enabled.

On macOS, the KillSwitch lifecycle check is safe to run locally:

```bash
ruby scripts/ci/killswitch.rb Casks/killswitch.rb
```

It verifies the DMG against GitHub's asset digest and the adjacent published
checksum, then uses the real Homebrew installer with disposable HOME, Homebrew
configuration, cache, Caskroom, binary and custom application directories.
Homebrew no longer loads casks from file paths, so the check trusts only
`mbianchidev/tap/killswitch` in that disposable configuration, loads it by name
and refuses to continue unless the installed tap's definition is byte-identical
to the file passed on the command line. The disposable cache starts with a copy
of Homebrew's already downloaded API data, so a slow `formulae.brew.sh` response
cannot fail the check; Homebrew still verifies its signature. It checks universal
architectures, the CLI link, code signature, retained quarantine, uninstall and
mocked application-data preservation. Neither the GUI nor CLI is executed.

**Do not run `scripts/ci/test-packages.rb` or the Sendbox lifecycle command on
your laptop.** Those checks require disposable GitHub-hosted runners. Do not
spoof their runner-environment guards to run them locally.

Qualified `brew` commands use the installed tap, which may differ from your
working checkout. CI explicitly points Homebrew at the checked-out event
revision and verifies that relationship before checking definitions.

## Hosted validation

CI discovers `Formula/` and `Casks/`, accepts an empty tap, checks Ruby syntax,
style and regression tests, and evaluates all platform definitions with
`brew readall --os=all --arch=all --aliases mbianchidev/tap`.

Pull requests, including generated update batches, run lifecycle checks only for
the packages they change. [`changed_packages.py`](../scripts/ci/changed_packages.py)
compares the revision with its base and selects changed definitions, packages
whose audit exception changed, and the package behind a changed
`scripts/ci/killswitch.rb` or `scripts/ci/sendbox.py`. Changes to the shared
lifecycle harness (`ci.yml`, `test-packages.rb`, `livecheck.rb`,
`setup-python.sh`, and `package_updates.py`, which prefetches the downloads)
select every package. When nothing is selected, the lifecycle
jobs are skipped. Definition checks always cover the whole tap, and runs on
`main` or manually dispatched on other branches exercise every package.

Compatible packages are installed and removed on ARM Macs and Linux
x86_64/aarch64 runners. A cask gets its strict online audit on each platform it
supports; DMGs are audited on macOS only because they need `hdiutil`. Packages
remain independent; an unavailable platform is reported as skipped rather than
blocking unrelated packages. Installing an AppImage runs only its
`--appimage-extract` option, which Homebrew uses to read the menu entry; the app
is not started.

Cask audits skip only `livecheck_version`, which compares the definition with
the newest upstream release at that moment. Upstream projects release often, so
that check failed unrelated PRs and pushes until the updater landed each
release, and update CI whenever a newer release appeared while it ran. A
separate `brew livecheck` step still fails when livecheck cannot resolve a
version or the cask is newer than upstream, and only warns when an update is
pending. A failed `brew livecheck` command is retried twice, after 20 and 40
seconds, because GitHub's API occasionally answers with an HTML error page;
it fails once the third attempt also fails. The hourly updater owns freshness, and the merger refuses outdated
batches.

Ubuntu x86_64 jobs follow `ubuntu-latest`. GitHub provides only versioned
[Ubuntu ARM runner labels](https://docs.github.com/en/actions/reference/runners/github-hosted-runners),
so native ARM coverage uses `ubuntu-24.04-arm`, not an unsupported
`ubuntu-latest-arm` alias.

ARM macOS follows `macos-latest`. Homebrew no longer supports Intel macOS, so CI
has no Intel lifecycle job. Intel cask variants still pass `brew readall` and
release checksum verification but are not installed in CI.

Sendbox checks release checksums and tag-bound provenance, a real
previous-stable-to-current `brew upgrade`, version/help/configuration/completions,
Linux linkage, signed guest-byte preservation, uninstall and mocked user/project
data preservation. No VM or agent is started. Init/policy fixture writes run
outside Homebrew's restrictive test sandbox; `brew test` uses read-only commands.

sql-not-so-lite serves its embedded GUI on localhost, creates a mock SQLite
database, stops the temporary daemon and checks uninstall/data preservation.
Its home and scan root are temporary fixtures, not the runner's actual data.
No browser is opened.

Moguri TUI's formula test runs `moguri --help`, sends the SDK's remote worker
bridge an invalid bootstrap and expects its JSON refusal, and loads the native
PTY module the formula keeps. It starts no service and reads no credentials.

KillSwitch uses the same isolated lifecycle check available locally. Its strict
online audit also excepts `token_conflicts`: the explicitly qualified cask
shares a token with an unrelated core VPN formula. Normal token syntax and all
other audit checks remain enabled.

Stainless publishes only GitHub prereleases, which the strict online audit
rejects by default. [`github_prerelease_allowlist.json`](../audit_exceptions/github_prerelease_allowlist.json)
lists it as `all`: its prereleases pass, and a Stainless version published as a
regular release fails the audit until the cask moves to a stable channel. Every
other audit check stays enabled. Its livecheck reads GitHub releases with a block
that accepts only published `stainless-preview-v` prereleases, because
`:github_latest` skips prereleases.

Moguri publishes GitHub prereleases besides stable releases and is listed as
`any` in the same allowlist, so both pass the audit (`all` rejects stable
releases). The Moguri cask and Moguri TUI formula livechecks
accept published stable `vX.Y.Z` releases and `vX.Y.Z-alpha.N`, `-beta.N` and
`-rc.N` prereleases, each only when GitHub's prerelease flag matches its tag.

The Moguri cask and the Moguri TUI formula both install a `moguri` command.
Homebrew 7 accepts only casks in a cask's `conflicts_with` and ignores casks in a
formula's, so neither can declare the conflict; their caveats and guides say to
install only one. Lifecycle CI installs and removes each package in turn, so the
second never finds the first's link.

Draft pull requests run package CI. Obsolete runs are canceled, matrices fail
fast, and package downloads are cached by OS/architecture. Validation and
lifecycle jobs reuse Homebrew's locked Ruby dependencies from the same
OS/architecture/lockfile-keyed cache, including native audit and formula-test
dependencies. A cache miss still installs the locked dependencies normally.
Standard style checks run in one batch; Sendbox keeps its separate, narrowly
scoped exception. Build workers are limited to two where available; upstream
application binaries are reused rather than rebuilt. Credentials are not cached.

Linux hosted kernels can expose an older Landlock ABI than the ABI 10 required
for complete network denial. Homebrew reports that limitation and applies the
restrictions the host supports. Surface these warnings rather than claiming
full network isolation.

## Release updates

### Scheduled updates for all packages

The **Package updates** workflow checks Sendbox, sql-not-so-lite, KillSwitch,
Porto, Denote, Shipwatch, Stainless, Fire Tools, Moguri and Moguri TUI
hourly at **17 minutes past the hour UTC**. It can also run manually from the
Actions tab on `main`; manual runs default to a dry run. Clear the dry-run option
to publish updates.
Scheduled and merge workflows become active only after the implementation PR is
merged into the default branch. GitHub schedules can be delayed; publication is
not guaranteed to finish within an hour.

Sendbox releases come from [`sendbox-dev/sendbox`](https://github.com/sendbox-dev/sendbox).
For each newer stable `vX.Y.Z` release, the updater verifies every supported
platform artifact against its GitHub SHA-256 digest and the adjacent published
checksum or checksum manifest. Sendbox archives also require the existing
tag-bound release-workflow attestations. Releases signed before the transfer
keep the `mbianchidev/sendbox` signer identity and owner-scoped attestation
storage, so verification tries the current identity, then that original one,
and accepts either only when the certificate's source repository ID matches the
pinned ID of `sendbox-dev/sendbox`. Missing platform artifacts, ambiguous
assets, mismatched hashes and prereleases of stable packages fail explicitly
rather than producing partial package updates. No application, service, VM or
agent is launched.
KillSwitch and Shipwatch publish one universal DMG with an adjacent
bare-digest `.sha256` file (`single_dmg` in the package registry).
Stainless releases come from [`stainless-browser/stainless`](https://github.com/stainless-browser/stainless)
and publish one Apple silicon DMG listed in `SHA256SUMS` (`single_dmg`
with a manifest).
Porto releases come from [`porto-containers/porto`](https://github.com/porto-containers/porto)
and use its `SHA256SUMS` manifest; Denote uses both macOS architecture
manifests. Identical shared entries across separate manifests are accepted;
duplicate entries within a manifest or conflicting shared digests fail.
Fire Tools releases come from [`fire-tools-inc/app`](https://github.com/fire-tools-inc/app)
and list both DMGs in electron-builder's `latest-mac.yml`
(`electron_manifest=True` with `checksum="sha512"`). The updater requires that
manifest to name the release's version, decodes its base64 SHA-512 digests and
rejects malformed or duplicate entries.
Both architecture-specific DMGs must be present and verified before a cask
update is published.

Packages registered with `prerelease` labels follow a preview channel.
Stainless publishes only `stainless-preview-vX.Y.Z-preview.N` GitHub
prereleases. Moguri, Moguri TUI and its SDK resource are also registered with
`stable=True`: they publish `vX.Y.Z-alpha.N`, `-beta.N` and `-rc.N` prereleases
as well as stable `vX.Y.Z` releases, ordered alpha before beta before rc before
the stable `X.Y.Z`. GitHub's latest release excludes prereleases, so the updater
takes the highest published version among the repository's 100 most recent
releases. Drafts are ignored; a release under that tag prefix whose prerelease
flag disagrees with its tag, or that uses another version format, fails
explicitly. The same
digest and checksum verification, batching, CI and merge rules apply. When one
of these projects publishes stable releases, change its registry entry,
livecheck and audit exception in one PR.

A preview-channel project registered with `late_assets=True` publishes its
release first and attaches some assets later, such as Linux packages built on
other runners. Until every registered asset and checksum file is there, the
updater and the merger treat the previous complete release as the latest one and
print a warning naming what is missing. The other packages keep updating. A
release that never gets its assets keeps warning until a newer complete one.

Moguri releases come from [`moguri-dev/moguri`](https://github.com/moguri-dev/moguri)
and publish one Apple silicon DMG listed in `SHA256SUMS`, then an AppImage per
Linux architecture with its own checksum file (`late_assets`). Moguri TUI releases come from
[`moguri-dev/moguri-tui`](https://github.com/moguri-dev/moguri-tui) and publish
an npm tarball listed in `SHA512SUMS` (`checksum="sha512"`): the updater checks
each file's SHA-256 against GitHub's digest and its SHA-512 against the
manifest. The tarball depends on `@moguri-dev/sdk`, which GitHub Packages serves
only with a token, so the formula installs the SDK tarball as a resource from
[`moguri-dev/moguri-sdk`](https://github.com/moguri-dev/moguri-sdk) releases.
The updater reads the exact SDK version from the verified TUI tarball's
`package.json`, refuses ranges, tags and missing pins, requires that SDK
release to be published with a matching prerelease flag, and verifies its
tarball against GitHub's digest and its own `SHA512SUMS` before it rewrites
the formula's URL, checksum and resource together.

The updater changes only versions, versioned release URLs where necessary and
checksums. All pending releases are verified before any definition is written and
published together in one ready PR on `automation/package-updates-<digest>`.
Batching gives simultaneous releases one native CI run and one merge, since the
merger accepts only batches matching every latest release. An incomplete or
invalid candidate fails the batch explicitly.
The branch identity binds the exact main revision and definition bytes. Matching
branches and PRs are reused after interrupted publication or CI dispatch; closed
or merged PRs are not duplicated, and unexpected branch edits are never replaced
or force-pushed. Each non-dry update check closes older bot-generated,
release-only PRs without merging them once their versions are already on
`main`, as soon as any of their packages has a newer stable release, or when
another package's release or a new `main` revision replaces their batch, since
the merger accepts only the batch with every latest release on current `main`.
The same check then publishes the replacement batch, so at most one generated PR
normally stays open. Modified or unrelated PRs, and PRs with unresolved review
feedback, are preserved with an explicit warning.

The workflow uses the repository-scoped `GITHUB_TOKEN`, not a new personal token
or deploy key. Write permissions are limited to the update, merge-request and
merge jobs. GitHub does not run push CI for token-created commits, and
token-created PR workflows wait for approval, so the updater explicitly
dispatches the existing **Packages** workflow on the exact update branch. The
PR's own approval-pending run is redundant: do not approve it, since a second
in-progress check set only delays the merge. It never starts jobs, and GitHub
reports it as failed once the PR closes, so the merger and updater delete it
just before merging or closing a generated update. They delete only jobless,
approval-pending `ci.yml` runs from `github-actions[bot]` on that exact update
branch and head; a cleanup error is a warning and never blocks the update. Native
lifecycle checks and strict cask audits cover every package in the batch. Existing failed current-head CI is reported
for attention, not silently retried or accepted. The full tap keeps its ARM
macOS and x86_64/aarch64 Linux lifecycle coverage in the post-merge run on
`main`.

Token-dispatched runs cannot trigger `workflow_run`, so once every definition
and native job passes, the dispatched **Packages** run's final job dispatches
the **Merge verified package updates** workflow on `main` with its own run ID.
Updates therefore merge minutes after CI passes instead of waiting for the next
hourly check, which keeps fast-moving upstream releases from superseding a
pending PR before it lands.

The merge workflow uses only code from its trusted main-branch event revision.
It waits briefly for the requesting CI run to finish, then never checks out PR
code or consumes PR-produced executable artifacts with its write token. It
requires one unchanged, ready, same-repository GitHub Actions bot
PR whose single update commit is based on current `main`. Every candidate byte
must match an independently reconstructed latest-stable update; artifacts,
checksums and Sendbox's tag-bound attestations are reverified before merging.
All four definition/native jobs must pass; additional head checks must be
successful or report a completed neutral/no-work result. Unresolved threads,
pending reviews or requested changes block the merge. The exact head SHA guards
the squash merge. Main, the PR, release metadata, checks and reviews are rechecked
immediately beforehand. GitHub enforces repository
merge restrictions. No branch protection or repository-wide auto-merge setting
is weakened or enabled.

Token-created merges do not trigger normal push CI, so the merger explicitly
dispatches full post-merge package CI on `main`. If the immediate hand-off is
interrupted or blocked by pending checks or reviews, a successful existing
update CI run redispatches the trusted merger on the next hourly update check
without repeating native CI. A PR superseded by a newer release or batch is not
merged; the next check closes it and publishes a fresh batch. Maintainers can
also run the merge workflow manually on `main` with its successful native CI run
ID; manual merge validation defaults to a dry run.

Preview releases locally with authenticated `gh`, without editing definitions,
creating branches or opening PRs:

```bash
PYTHONDONTWRITEBYTECODE=1 python3 -m scripts.ci.package_updates --dry-run
PYTHONDONTWRITEBYTECODE=1 python3 -m scripts.ci.package_updates --package killswitch --dry-run
```

Downloads use automatically cleaned temporary directories. Actual publishing is
restricted to this tap's GitHub-hosted `main` workflow and a clean event-revision
checkout. Do not bypass that guard on a laptop. When adding a package or changing
its upstream asset layout, update the package registry and mock-data tests in
`scripts/ci/package_updates.py` and `tests/test_package_updates.py`.

### Upstream integration and permissions

This tap owns Homebrew publication for all registered upstream projects.
Sendbox and sql-not-so-lite source workflows should publish release artifacts,
not push competing formula branches or write directly to this tap's `main`.
Their separate migration PRs remove those writers and tap-write credential
requirements. Retire obsolete source-repository tap deploy keys only after this
central automation and the upstream migration PRs are merged and verified.
KillSwitch and Shipwatch already publish versioned artifacts without writing to
the tap and need no additional source-repository integration.
Porto and Denote already publish versioned Intel/ARM DMGs and checksum manifests
from their release workflows, so the central updater needs no new tap-write
credentials or source-driven tap branches. Their separate macOS packaging PRs
correct app sealing while preserving release checksums and provenance.
Fire Tools publishes both DMGs and `latest-mac.yml` from its own release workflow
and does not write to this tap.
Stainless publishes its versioned preview DMG and `SHA256SUMS` from its own
release tooling without writing to this tap, so it needs no tap credential
either. Moguri, Moguri TUI and the Moguri SDK publish their DMG, AppImages, npm tarballs
and checksum manifests from their own release tooling and do not write to
this tap.
Ad-hoc signatures are not Developer ID signing or notarization; casks retain
quarantine and never re-sign downloaded apps or start runtimes.

Only Sendbox stable versions newer than v0.2.2 may be activated; the update must
advance the version and match the latest published stable release. This floor
excludes releases affected by
[RUSTSEC-2026-0382](https://rustsec.org/advisories/RUSTSEC-2026-0382.html) and
[RUSTSEC-2026-0383](https://rustsec.org/advisories/RUSTSEC-2026-0383.html).
Prereleases cannot replace the stable package. Sendbox's three supported archives
retain their checksum and tag-bound, GitHub-hosted-runner provenance checks.

For automated PR creation, enable **Allow GitHub Actions to create and approve
pull requests** in the tap's Settings > Actions > General > Workflow permissions.
If permission is missing, automation fails explicitly rather than publishing
without validation. Write permissions are job-scoped: the update and merge jobs
have `contents: write`, `pull-requests: write` and `actions: write`; the
**Packages** merge-request job has only `actions: write` and `contents: read`,
and runs only for dispatched `automation/package-updates-*` branches. Both
update and merge jobs have `attestations: read`;
the trusted merger also needs `checks: read` and `statuses: read` to inspect all
head checks. Ordinary PR validation remains read-only, and repository-wide
auto-merge is not required.

KillSwitch and Shipwatch also keep GitHub latest livecheck for independent
stable-release auditing. Automated or manual updates verify the actual versioned
DMG, its GitHub digest and the published checksum before changing the cask's
version and SHA-256. Keep `auto_updates true` and the documented greedy-upgrade
behavior on the KillSwitch, Porto, Denote, Shipwatch, Fire Tools and Moguri casks while their
built-in updaters exist.

Stainless's built-in updater is opt-in, needs a user-provided GitHub token 
and is still being verified upstream,so its cask omits `auto_updates` 
and a plain `brew upgrade` updates it.

Upstream projects retain their own release tooling and credentials. The scheduled
tap updater reads public releases and does not reuse their publishing credentials.
