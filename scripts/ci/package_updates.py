"""Verify published releases and automate CI-gated, release-only package updates."""

import argparse
import base64
from dataclasses import dataclass
import hashlib
import json
import os
from pathlib import Path
import re
import subprocess
import sys
import tarfile
import tempfile
import time

from . import sendbox


ROOT = Path(__file__).resolve().parents[2]
REPOSITORY = "mbianchidev/homebrew-tap"
run = sendbox.run
DIGEST = re.compile(r"[0-9a-f]{64}")
COMMIT = re.compile(r"[0-9a-f]{40}")
UPDATE_BRANCH = re.compile(r"automation/package-updates-[0-9a-f]{16}")
PRERELEASE = r"(0|[1-9][0-9]*)\.(0|[1-9][0-9]*)\.(0|[1-9][0-9]*)-({labels})\.([1-9][0-9]*)"
CI_JOBS = {
    "validate",
    "Package lifecycle (macos-latest)",
    "Package lifecycle (ubuntu-latest)",
    "Package lifecycle (ubuntu-24.04-arm)",
}
RUN_COMPLETION_POLLS = 30
RUN_COMPLETION_INTERVAL = 10


def versioned_pattern(text, placeholder="@VERSION@"):
    """Escape a literal containing version placeholders; the first captures the version, later ones repeat it."""
    parts = re.escape(text).split(placeholder)
    if len(parts) < 2:
        raise ValueError("Expected a versioned literal.")
    return parts[0] + r'(?P<version>[^/"]+)' + "(?P=version)".join(parts[1:])


@dataclass(frozen=True)
class Dependency:
    """A formula resource whose exact version the main npm tarball pins in its `package.json`."""
    resource: str
    npm_name: str
    # Release source and asset layout; its `path` is the dependent formula.
    package: "Package"

    def check_version(self, version):
        stable = isinstance(version, str) and sendbox.STABLE.fullmatch(version)
        try:
            prerelease = self.package.parse_prerelease(version)
        except ValueError:
            prerelease = None
        if not stable and not prerelease:
            raise ValueError(f"{self.npm_name} must be pinned to one exact release version, not {version!r}.")
        return version

    def version_from(self, names):
        pattern = versioned_pattern(self.package.templates[0].format(version="@VERSION@"))
        versions = {match["version"] for name in names if (match := re.fullmatch(pattern, name))}
        if len(versions) != 1:
            raise ValueError(f"Expected one verified {self.resource} release asset.")
        return self.check_version(versions.pop())


@dataclass(frozen=True)
class Package:
    name: str
    path: str
    repository: str
    templates: tuple[str, ...]
    manifest: str | tuple[str, ...] | None = None
    # One DMG with a top-level cask checksum; without a manifest, a bare-digest `.sha256`.
    single_dmg: bool = False
    tag_prefix: str = "v"
    # Preview projects publish `X.Y.Z-<label>.N` GitHub prereleases; see `stable` for mixed channels.
    # Labels are listed from lowest to highest precedence.
    prerelease: tuple[str, ...] = ()
    # Preview channels that also publish stable `X.Y.Z` releases, which outrank their own prereleases.
    stable: bool = False
    # Algorithm of the published checksum manifest; GitHub asset digests are always SHA-256.
    checksum: str = "sha256"
    # The manifest is electron-builder's `latest-mac.yml`, which lists base64 SHA-512 digests.
    electron_manifest: bool = False
    # Preview channels that attach some assets after publishing a release. Until every registered
    # asset is there, the previous complete release stays the latest one.
    late_assets: bool = False
    # npm formulae take their version from the literal URL, which Homebrew scans, and install exact
    # dependency resources pinned by the main tarball.
    dependencies: tuple[Dependency, ...] = ()

    @property
    def preview(self):
        return bool(self.prerelease)

    @property
    def scanned_version(self):
        return bool(self.dependencies)

    @property
    def channel(self):
        if self.preview and self.stable:
            return "stable or preview"
        return "preview" if self.preview else "stable"

    @property
    def tag_format(self):
        if not self.preview:
            return self.tag("X.Y.Z")
        labels = self.prerelease[0] if len(self.prerelease) == 1 else f"({'|'.join(self.prerelease)})"
        return self.tag(f"X.Y.Z[-{labels}.N]" if self.stable else f"X.Y.Z-{labels}.N")

    def is_prerelease(self, version):
        return self.preview and not (self.stable and sendbox.STABLE.fullmatch(version))

    def tag(self, version):
        return f"{self.tag_prefix}{version}"

    def release_url(self, version, name):
        return f"https://github.com/{self.repository}/releases/download/{self.tag(version)}/{name}"

    def parse_prerelease(self, version):
        labels = "|".join(map(re.escape, self.prerelease))
        match = re.fullmatch(PRERELEASE.format(labels=labels), version) if labels and isinstance(version, str) else None
        if not match:
            raise ValueError(f"Not a {self.name} preview version: {version}")
        major, minor, patch, label, number = match.groups()
        return int(major), int(minor), int(patch), self.prerelease.index(label), int(number)

    def parse_version(self, version):
        if not self.preview:
            return sendbox.stable_version(version)
        if self.stable and isinstance(version, str) and sendbox.STABLE.fullmatch(version):
            return (*sendbox.stable_version(version), len(self.prerelease), 0)
        return self.parse_prerelease(version)

    def asset_names(self, version):
        return tuple(template.format(version=version) for template in self.templates)

    def checksum_names(self, version):
        manifests = (self.manifest,) if isinstance(self.manifest, str) else self.manifest
        if manifests:
            return tuple(manifest.format(version=version) for manifest in manifests)
        return tuple(f"{name}.sha256" for name in self.asset_names(version))

    def missing_assets(self, release):
        published = {asset.get("name") for asset in release.get("assets") or []}
        version = release_version(self, release)
        return [name for name in self.asset_names(version) + self.checksum_names(version) if name not in published]


# GitHub Packages serves Moguri's npm packages only with a token, so the TUI formula installs the
# exact SDK tarball its own `package.json` pins from the SDK's public GitHub release instead.
MOGURI_PRERELEASES = ("alpha", "beta", "rc")
PACKAGES = {
    "sendbox": Package(
        "sendbox", "Formula/sendbox.rb", sendbox.REPOSITORY,
        tuple(f"sendbox-{{version}}-{target}.tar.gz" for target in sendbox.PLATFORMS),
    ),
    "sql-not-so-lite": Package(
        "sql-not-so-lite", "Formula/sql-not-so-lite.rb", "synctune-open/sql-not-so-lite",
        tuple(
            f"sql-not-so-lite_{{version}}_{target}.tar.gz"
            for target in ("darwin_arm64", "darwin_amd64", "linux_arm64", "linux_amd64")
        ),
        "checksums.txt",
    ),
    "killswitch": Package(
        "killswitch", "Casks/killswitch.rb", "mbianchidev/kill-switch", ("KillSwitch.dmg",),
        single_dmg=True,
    ),
    "porto": Package(
        "porto", "Casks/porto.rb", "porto-containers/porto",
        tuple(f"porto-desktop_{{version}}_darwin_{arch}.dmg" for arch in ("arm64", "amd64")),
        "SHA256SUMS",
    ),
    "denote": Package(
        "denote", "Casks/denote.rb", "denote-io/denote",
        tuple(f"Denote_{{version}}_{arch}.dmg" for arch in ("aarch64", "x64")),
        ("denote-macos-aarch64-SHA256SUMS.txt", "denote-macos-x64-SHA256SUMS.txt"),
    ),
    "shipwatch": Package(
        "shipwatch", "Casks/shipwatch.rb", "mbianchidev/shipwatch", ("Shipwatch.dmg",),
        single_dmg=True,
    ),
    "stainless": Package(
        "stainless", "Casks/stainless.rb", "stainless-browser/stainless",
        ("Stainless-{version}-macos-arm64.dmg",), "SHA256SUMS",
        single_dmg=True, tag_prefix="stainless-preview-v", prerelease=("preview",),
    ),
    "fire-tools": Package(
        "fire-tools", "Casks/fire-tools.rb", "fire-tools-inc/app",
        tuple(f"Fire.Tools-{{version}}-{arch}-mac.dmg" for arch in ("arm64", "x64")),
        "latest-mac.yml", checksum="sha512", electron_manifest=True,
    ),
    "moguri": Package(
        "moguri", "Casks/moguri.rb", "moguri-dev/moguri",
        (
            "Moguri-{version}-macos-arm64.dmg", "Moguri-{version}-linux-arm64.AppImage",
            "Moguri-{version}-linux-x64.AppImage",
        ),
        ("SHA256SUMS", "Moguri-{version}-linux-arm64.SHA256SUMS", "Moguri-{version}-linux-x64.SHA256SUMS"),
        prerelease=MOGURI_PRERELEASES, stable=True, late_assets=True,
    ),
    "moguri-tui": Package(
        "moguri-tui", "Formula/moguri-tui.rb", "moguri-dev/moguri-tui",
        ("moguri-dev-tui-{version}.tgz",), "SHA512SUMS",
        prerelease=MOGURI_PRERELEASES, stable=True, checksum="sha512",
        dependencies=(Dependency("moguri-sdk", "@moguri-dev/sdk", Package(
            "moguri-sdk", "Formula/moguri-tui.rb", "moguri-dev/moguri-sdk",
            ("moguri-dev-sdk-{version}.tgz",), "SHA512SUMS",
            prerelease=MOGURI_PRERELEASES, stable=True, checksum="sha512",
        )),),
    ),
}


def current_version(package, text):
    versions = sendbox.VERSION_LINE.findall(text)
    if package.scanned_version:
        # Homebrew scans this formula's version from its literal URL; a `version` line would be redundant.
        url = versioned_pattern(package.release_url("@VERSION@", package.templates[0].format(version="@VERSION@")))
        urls = re.findall(r'^  url "' + url + '"$', text, re.MULTILINE)
        if versions or len(urls) != 1:
            raise ValueError(f"Expected exactly one canonical {package.channel} package URL and no version line.")
        versions = urls
    if len(versions) != 1:
        raise ValueError(f"Expected exactly one {package.channel} package version.")
    package.parse_version(versions[0])
    return versions[0]


def release_version(package, release):
    if not isinstance(release, dict):
        raise ValueError("Expected GitHub release metadata.")
    tag = release.get("tag_name")
    error = ValueError(f"Expected a published {package.channel} {package.tag_format} release.")
    if not isinstance(tag, str) or not tag.startswith(package.tag_prefix) or release.get("draft") is not False:
        raise error
    version = tag.removeprefix(package.tag_prefix)
    package.parse_version(version)
    if release.get("prerelease") is not package.is_prerelease(version):
        raise error
    return version


def latest_release(package):
    if not package.preview:
        return sendbox.api(f"repos/{package.repository}/releases/latest")
    # GitHub's latest release excludes prereleases, so take the highest published preview.
    releases = sendbox.api(f"repos/{package.repository}/releases?per_page=100")
    if not isinstance(releases, list) or any(not isinstance(release, dict) for release in releases):
        raise ValueError("Expected GitHub release metadata.")
    candidates = [
        release for release in releases
        if release.get("draft") is False and str(release.get("tag_name")).startswith(package.tag_prefix)
    ]
    if not candidates:
        raise ValueError(f"{package.repository} has no published {package.tag_format} release.")
    candidates.sort(key=lambda release: package.parse_version(release_version(package, release)), reverse=True)
    if not package.late_assets:
        return candidates[0]
    for release in candidates:
        missing = package.missing_assets(release)
        if not missing:
            return release
        print(f"::warning::{package.name} {release_version(package, release)} is not complete yet; missing {', '.join(missing)}.")
    raise ValueError(f"{package.repository} has no release with every registered asset.")


def npm_manifest(path):
    with tarfile.open(path, "r:gz") as archive:
        members = [member for member in archive.getmembers() if member.name == "package/package.json"]
        if len(members) != 1 or not members[0].isfile():
            raise ValueError(f"Expected one package/package.json in {path.name}")
        manifest = json.load(archive.extractfile(members[0]))
    if not isinstance(manifest, dict):
        raise ValueError(f"Expected an npm package manifest in {path.name}")
    return manifest


def npm_dependencies(package, release, digests):
    """Read exact dependency pins from the verified main npm tarball and fetch their releases."""
    if not package.dependencies:
        return []
    version = release_version(package, release)
    name = package.asset_names(version)[0]
    with tempfile.TemporaryDirectory(prefix="tap-npm-manifest-") as directory:
        path = Path(directory) / name
        run(
            "gh", "release", "download", package.tag(version), "--repo", package.repository,
            "--pattern", name, "--output", path,
        )
        with path.open("rb") as artifact:
            if hashlib.file_digest(artifact, "sha256").hexdigest() != digests[name]:
                raise ValueError(f"Downloaded bytes disagree with GitHub digest for {name}")
        manifest = npm_manifest(path)
    pins = manifest.get("dependencies")
    if manifest.get("version") != version or not isinstance(pins, dict):
        raise ValueError(f"{name} does not declare version {version} and its dependencies.")
    resolved = []
    for dependency in package.dependencies:
        pinned = dependency.check_version(pins.get(dependency.npm_name))
        source = dependency.package
        resolved.append((
            dependency, pinned,
            sendbox.api(f"repos/{source.repository}/releases/tags/{source.tag(pinned)}"),
        ))
    return resolved


def asset_digests(package, version, release):
    assets = release.get("assets")
    if not isinstance(assets, list) or any(not isinstance(asset, dict) for asset in assets):
        raise ValueError("Expected published release assets.")
    digests = {}
    for name in package.asset_names(version) + package.checksum_names(version):
        matches = [asset for asset in assets if asset.get("name") == name]
        if len(matches) != 1:
            raise ValueError(f"Expected one published asset: {name}")
        asset = matches[0]
        expected_url = package.release_url(version, name)
        digest = asset.get("digest")
        if asset.get("browser_download_url") != expected_url:
            raise ValueError(f"Expected a canonical versioned URL for {name}")
        if not isinstance(digest, str) or not re.fullmatch(r"sha256:[0-9a-f]{64}", digest):
            raise ValueError(f"Missing GitHub SHA-256 digest for {name}")
        digests[name] = digest.removeprefix("sha256:")
    return digests


def release_digests(package, release):
    """Map main asset names, and `<resource>/<name>` for dependency assets, to GitHub SHA-256 digests."""
    digests = asset_digests(package, release_version(package, release), release)
    for dependency, version, dependency_release in npm_dependencies(package, release, digests):
        source = dependency.package
        if (
            not isinstance(dependency_release, dict) or dependency_release.get("tag_name") != source.tag(version)
            or dependency_release.get("draft") is not False
            or dependency_release.get("prerelease") is not ("-" in version)
        ):
            raise ValueError(f"Expected the published {dependency.npm_name} {version} release.")
        for name, digest in asset_digests(source, version, dependency_release).items():
            digests[f"{dependency.resource}/{name}"] = digest
    return digests


def dependency_digests(dependency, digests):
    prefix = f"{dependency.resource}/"
    own = {name.removeprefix(prefix): digest for name, digest in digests.items() if name.startswith(prefix)}
    return dependency.version_from(own), own


def resource_pattern(dependency):
    source = dependency.package
    url = versioned_pattern(source.release_url("@VERSION@", source.templates[0].format(version="@VERSION@")))
    return re.compile(
        rf'^  resource "{re.escape(dependency.resource)}" do\n    url "{url}"\n'
        r'    sha256 "(?P<digest>[0-9a-f]{64})"\n  end$', re.MULTILINE,
    )


def update_resource(dependency, text, digests):
    pattern = resource_pattern(dependency)
    if len(pattern.findall(text)) != 1:
        raise ValueError(f"Expected one canonical {dependency.resource} resource URL/checksum.")
    version, own = dependency_digests(dependency, digests)
    name = dependency.package.asset_names(version)[0]
    if not DIGEST.fullmatch(own[name]):
        raise ValueError(f"Invalid digest for {name}")
    replacement = (
        f'  resource "{dependency.resource}" do\n    url "{dependency.package.release_url(version, name)}"\n'
        f'    sha256 "{own[name]}"\n  end'
    )
    return pattern.sub(lambda match: replacement, text)


def definition_pattern(package, version, name):
    if package.single_dmg:
        return re.compile(r'^  sha256 "(?P<digest>[0-9a-f]{64})"$', re.MULTILINE)
    if package.path.startswith("Casks/"):
        url = package.release_url("#{version}", name.replace(version, "#{version}"))
        return re.compile(
            r'^(?P<indent>[ \t]*)sha256 "(?P<digest>[0-9a-f]{64})"\n\n[ \t]*url "'
            + re.escape(url) + r'"$', re.MULTILINE,
        )
    url = package.release_url(version, name)
    return re.compile(
        r'^(?P<indent>[ \t]*)url "' + re.escape(url)
        + r'"\n[ \t]*sha256 "(?P<digest>[0-9a-f]{64})"$',
        re.MULTILINE,
    )


def update_text(package, text, version, digests):
    current = current_version(package, text)
    package.parse_version(version)
    if package.name == "sendbox":
        return sendbox.with_release(text, version, {
            target: digests[f"sendbox-{version}-{target}.tar.gz"]
            for target in sendbox.PLATFORMS
        })
    if package.single_dmg:
        expected = package.release_url("#{version}", package.templates[0].format(version="#{version}"))
        if re.findall(r'^  url "([^"]+)"$', text, re.MULTILINE) != [expected]:
            raise ValueError(f"Expected one canonical versioned {package.name} cask URL.")
    for old_name, name in zip(package.asset_names(current), package.asset_names(version)):
        pattern = definition_pattern(package, current, old_name)
        if len(list(pattern.finditer(text))) != 1:
            raise ValueError(f"Expected one canonical package URL/checksum for {old_name}")
        digest = digests[name]
        if not DIGEST.fullmatch(digest):
            raise ValueError(f"Invalid digest for {name}")
        if package.single_dmg:
            replacement = f'  sha256 "{digest}"'
        else:
            if package.path.startswith("Casks/"):
                url = package.release_url("#{version}", name.replace(version, "#{version}"))
            else:
                url = package.release_url(version, name)
            indent = pattern.search(text).group("indent")
            replacement = (
                f'{indent}sha256 "{digest}"\n\n{indent}url "{url}"'
                if package.path.startswith("Casks/")
                else f'{indent}url "{url}"\n{indent}sha256 "{digest}"'
            )
        text = pattern.sub(lambda match: replacement, text)
    for dependency in package.dependencies:
        text = update_resource(dependency, text, digests)
    return sendbox.VERSION_LINE.sub(f'  version "{version}"', text)


def prepare_update(package, original, release):
    version = release_version(package, release)
    current = current_version(package, original)
    if package.parse_version(version) <= package.parse_version(current):
        print(f"{package.name}: latest {version} is not newer than {current}; no update.")
        return None
    updated = update_text(package, original, version, release_digests(package, release))
    if package.name == "sendbox":
        sendbox.validate_update(
            original, updated, f"automation/sendbox-v{version}", [package.path]
        )
    return version, updated


def published_checksums(text, single_asset=None, algorithm="sha256"):
    digest = re.compile(rf"[0-9a-f]{{{2 * hashlib.new(algorithm).digest_size}}}")
    lines = text.splitlines()
    if single_asset and len(lines) == 1 and digest.fullmatch(lines[0]):
        return {single_asset: lines[0]}
    checksums = {}
    for line in lines:
        fields = line.split()
        if len(fields) != 2 or not digest.fullmatch(fields[0]):
            raise ValueError("Invalid published checksum entry.")
        name = fields[1].removeprefix("*")
        if name in checksums:
            raise ValueError(f"Duplicate published checksum for {name}")
        checksums[name] = fields[0]
    return checksums


def electron_checksums(text, version):
    """Read the hex SHA-512 digests an electron-builder update manifest lists for one version."""
    if re.findall(r"^version: (.+)$", text, re.MULTILINE) != [version]:
        raise ValueError(f"Expected an electron-builder manifest for version {version}.")
    entries = re.findall(r"^ *- url: (\S+)\n +sha512: ([A-Za-z0-9+/]{86}==)$", text, re.MULTILINE)
    checksums = {name: base64.b64decode(digest, validate=True).hex() for name, digest in entries}
    if not entries or len(entries) != len(re.findall(r"^ *- ", text, re.MULTILINE)):
        raise ValueError("Invalid electron-builder manifest entry.")
    if len(checksums) != len(entries):
        raise ValueError("Duplicate electron-builder manifest entry.")
    return checksums


def verify_assets(package, version, digests):
    with tempfile.TemporaryDirectory(prefix="tap-release-verification-") as directory:
        root = Path(directory)
        local = {}
        for name, expected in digests.items():
            path = root / name
            run(
                "gh", "release", "download", package.tag(version), "--repo", package.repository,
                "--pattern", name, "--output", path,
            )
            with path.open("rb") as artifact:
                actual = hashlib.file_digest(artifact, "sha256").hexdigest()
            if actual != expected:
                raise ValueError(f"Downloaded bytes disagree with GitHub digest for {name}")
            with path.open("rb") as artifact:
                local[name] = hashlib.file_digest(artifact, package.checksum).hexdigest()
        published = {}
        for name in package.checksum_names(version):
            single = package.asset_names(version)[0] if package.single_dmg and not package.manifest else None
            text = (root / name).read_text()
            checksums = (
                electron_checksums(text, version) if package.electron_manifest
                else published_checksums(text, single, package.checksum)
            )
            if not package.manifest and set(checksums) != {name.removesuffix(".sha256")}:
                raise ValueError(f"Unexpected published checksum names in {name}")
            if any(published[name] != checksums[name] for name in published.keys() & checksums.keys()):
                raise ValueError("Conflicting checksums across published manifests.")
            published.update(checksums)
        for name in package.asset_names(version):
            if published.get(name) != local[name]:
                raise ValueError(f"Published checksum and GitHub digest disagree for {name}")
            if package.name == "sendbox":
                sendbox.verify_attestation(root / name, version)


def verify_release(package, release):
    version = release_version(package, release)
    digests = release_digests(package, release)
    verify_assets(package, version, {name: digest for name, digest in digests.items() if "/" not in name})
    for dependency in package.dependencies:
        verify_assets(dependency.package, *dependency_digests(dependency, digests))
    print(f"Verified all {package.name} {version} artifacts, dependencies and published checksums.")


def prefetch(package):
    if (
        os.environ.get("GITHUB_ACTIONS") != "true"
        or os.environ.get("TAP_CI_RUNNER_ENVIRONMENT") != "github-hosted"
        or os.environ.get("GITHUB_REPOSITORY") != REPOSITORY
    ):
        raise ValueError("Cache preparation requires this tap's GitHub-hosted CI.")
    kind = "--cask" if package.path.startswith("Casks/") else "--formula"
    qualified = f"mbianchidev/tap/{package.name}"
    info = json.loads(run("brew", "info", "--json=v2", kind, qualified, capture=True))
    entries = info["casks" if kind == "--cask" else "formulae"]
    if len(entries) != 1:
        raise ValueError("Expected exactly one package definition for cache preparation.")
    entry = entries[0]
    if kind == "--cask":
        name, version, url, expected = entry["token"], entry["version"], entry["url"], entry["sha256"]
    else:
        stable = entry["urls"]["stable"]
        name, version = entry["name"], entry["versions"]["stable"]
        url, expected = stable["url"], stable["checksum"]
    if name != package.name or not isinstance(expected, str) or not DIGEST.fullmatch(expected):
        raise ValueError("Expected the registered package and a pinned SHA-256 checksum.")
    package.parse_version(version)
    names = [
        asset for asset in package.asset_names(version)
        if url == package.release_url(version, asset)
    ]
    if len(names) != 1:
        raise ValueError("The package URL must identify one canonical registered release asset.")
    release = sendbox.api(f"repos/{package.repository}/releases/tags/{package.tag(version)}")
    if release_version(package, release) != version or release_digests(package, release)[names[0]] != expected:
        raise ValueError("Package checksum and published GitHub asset digest disagree.")
    asset = next(asset for asset in release["assets"] if asset["name"] == names[0])
    size = asset.get("size")
    if type(size) is not int or size <= 0:
        raise ValueError("Expected the published asset's positive byte size.")
    root = Path(run("brew", "--cache", capture=True)).resolve() / "downloads"
    target = Path(run("brew", "--cache", kind, qualified, capture=True))
    if not target.is_absolute() or target.is_symlink() or target.parent.resolve() != root.resolve():
        raise ValueError("Refusing to prepare an asset outside Homebrew's download cache.")
    if target.exists():
        with target.open("rb") as stream:
            actual = hashlib.file_digest(stream, "sha256").hexdigest()
        if target.stat().st_size != size or actual != expected:
            raise ValueError("Existing cached bytes do not match the pinned published asset.")
        print(f"Verified existing Homebrew cache for {package.name} {version}.")
        return
    root.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(prefix="tap-verified-download-", dir=root) as directory:
        temporary = Path(directory) / names[0]
        run(
            "gh", "release", "download", package.tag(version), "--repo", package.repository,
            "--pattern", names[0], "--output", temporary,
        )
        with temporary.open("rb") as stream:
            actual = hashlib.file_digest(stream, "sha256").hexdigest()
        if temporary.stat().st_size != size or actual != expected:
            raise ValueError("API-downloaded bytes do not match the pinned asset size and SHA-256.")
        os.replace(temporary, target)
    print(f"Prepared verified Homebrew cache for {package.name} {version}; recipe URL unchanged.")


def git(*arguments):
    return run("git", "-C", ROOT, *arguments, capture=True)


def require_hosted_main():
    if (
        os.environ.get("GITHUB_ACTIONS") != "true"
        or os.environ.get("TAP_CI_RUNNER_ENVIRONMENT") != "github-hosted"
        or os.environ.get("GITHUB_REPOSITORY") != REPOSITORY
        or os.environ.get("GITHUB_REF") != "refs/heads/main"
    ):
        raise ValueError("Publishing updates requires this tap's GitHub-hosted main workflow.")
    if git("rev-parse", "HEAD") != os.environ.get("GITHUB_SHA"):
        raise ValueError("The update checkout must match the workflow event revision.")
    if git("status", "--porcelain"):
        raise ValueError("Package updates require a clean checkout.")


def ensure_ci(branch, head):
    runs = json.loads(run(
        "gh", "run", "list", "--repo", REPOSITORY, "--workflow", "ci.yml",
        "--branch", branch, "--limit", "100",
        "--json", "databaseId,headSha,event,status,conclusion,url", capture=True,
    ))
    matching = [
        item for item in runs
        if item["headSha"] == head and item["event"] == "workflow_dispatch"
    ]
    if matching:
        latest = matching[0]
        if latest["status"] == "completed" and latest["conclusion"] != "success":
            raise ValueError(f"Existing current-head package CI needs attention: {latest['url']}")
        print(f"Existing current-head package CI: {latest['url']}")
        if latest["status"] == "completed":
            run(
                "gh", "workflow", "run", "merge-package-updates.yml",
                "--repo", REPOSITORY, "--ref", "main",
                "-f", f"run-id={latest['databaseId']}", "-f", "dry-run=false",
            )
        return
    run("gh", "workflow", "run", "ci.yml", "--repo", REPOSITORY, "--ref", branch)
    print(f"Dispatched full package CI for {branch} at {head}.")


def update_branch(updates, base):
    definitions = {package.path: updated for package, _, updated in updates}
    if not updates or len(definitions) != len(updates) or not COMMIT.fullmatch(base):
        raise ValueError("An update batch requires unique package definitions and an exact base commit.")
    identity = json.dumps({"base": base, "definitions": definitions}, sort_keys=True).encode()
    return f"automation/package-updates-{hashlib.sha256(identity).hexdigest()[:16]}"


def publish_updates(updates, base):
    branch = update_branch(updates, base)
    definitions = {package.path: updated for package, _, updated in updates}
    existing = json.loads(run(
        "gh", "pr", "list", "--repo", REPOSITORY, "--head", branch, "--base", "main",
        "--state", "all", "--limit", "100", "--json", "url,state,isDraft,headRefOid",
        capture=True,
    ))
    if len(existing) > 1:
        raise ValueError("Multiple PRs use this generated update branch; inspect them before publishing.")
    if existing and existing[0]["state"] != "OPEN":
        print(f"Existing {existing[0]['state']} PR: {existing[0]['url']}; not duplicating.")
        return
    remote = git("ls-remote", "--heads", "origin", f"refs/heads/{branch}")
    if remote:
        git("fetch", "--no-tags", "origin", f"refs/heads/{branch}")
        head = git("rev-parse", "FETCH_HEAD")
        paths = git("diff", "--name-only", f"{base}...{head}").splitlines()
        if remote.split()[0] != head or paths != sorted(definitions) or any(
            git("show", f"{head}:{path}") != updated.strip()
            for path, updated in definitions.items()
        ):
            raise ValueError(f"Refusing to overwrite unexpected changes on existing branch {branch}")
    else:
        if existing:
            raise ValueError(f"Existing PR has no update branch: {branch}")
        name = os.environ.get("UPDATE_GIT_NAME")
        email = os.environ.get("UPDATE_GIT_EMAIL")
        if not name or not email or any("\n" in value or "\r" in value for value in (name, email)):
            raise ValueError("Package updates require an explicit commit author name and email.")
        for package, release, _ in updates:
            verify_release(package, release)
        git("switch", "--detach", base)
        git("switch", "--create", branch)
        for path, updated in definitions.items():
            (ROOT / path).write_text(updated)
        git("add", "--", *sorted(definitions))
        git(
            "-c", f"user.name={name}", "-c", f"user.email={email}",
            "commit", "--no-gpg-sign", "-m", "Update verified package releases",
        )
        git("push", "origin", f"HEAD:refs/heads/{branch}")
        head = git("rev-parse", "HEAD")
    if existing:
        if existing[0]["headRefOid"] != head:
            raise ValueError("Existing update PR head changed; review it before continuing.")
        print(f"Existing package update PR: {existing[0]['url']}")
    else:
        if remote:
            for package, release, _ in updates:
                verify_release(package, release)
        versions = ", ".join(
            f"{package.name} {release_version(package, release)}" for package, release, _ in updates
        )
        url = run(
            "gh", "pr", "create", "--repo", REPOSITORY, "--head", branch,
            "--base", "main", "--title", f"Update packages: {versions}",
            "--body", (
                f"Update published releases from each package's registered channel: {versions}.\n\n"
                "All supported release artifacts match GitHub asset digests and published "
                "checksums. Native CI for the updated packages is explicitly dispatched for this revision; "
                "the token-created PR run awaiting approval is redundant and needs no action. "
                "When native CI passes, it hands off to a trusted main-branch workflow that "
                "merges only verified release-field changes with no unresolved review feedback."
            ),
            capture=True,
        )
        print(url)
    ensure_ci(branch, head)


def definition_at(path, head):
    if not COMMIT.fullmatch(head):
        raise ValueError("Package definitions must be read at an exact commit.")
    content = sendbox.api(f"repos/{REPOSITORY}/contents/{path}?ref={head}")
    if content.get("encoding") != "base64" or not isinstance(content.get("content"), str):
        raise ValueError(f"Expected a base64-encoded package definition: {path}")
    return base64.b64decode(content["content"].replace("\n", ""), validate=True).decode()


def check_reviews(number):
    query = """
      query($number: Int!) {
        repository(owner: "mbianchidev", name: "homebrew-tap") {
          pullRequest(number: $number) {
            reviewThreads(first: 100) {
              nodes { isResolved }
              pageInfo { hasNextPage }
            }
            reviews(first: 100) {
              nodes { state author { login } }
              pageInfo { hasNextPage }
            }
          }
        }
      }
    """
    response = json.loads(run(
        "gh", "api", "graphql", "-f", f"query={query}", "-F", f"number={number}", capture=True,
    ))
    if response.get("errors"):
        raise ValueError(f"Could not read PR review state: {response['errors']}")
    reviews = response["data"]["repository"]["pullRequest"]
    if any(reviews[key]["pageInfo"]["hasNextPage"] for key in ("reviewThreads", "reviews")):
        raise ValueError("Incomplete review data requires human review before merging.")
    if any(not thread["isResolved"] for thread in reviews["reviewThreads"]["nodes"]):
        raise ValueError("Unresolved review threads prevent automatic merging.")
    states = {}
    for review in reviews["reviews"]["nodes"]:
        if review["state"] == "PENDING":
            raise ValueError("A pending review prevents automatic merging.")
        if review["state"] != "COMMENTED":
            author = review["author"]
            states[author["login"] if author else None] = review["state"]
    if "CHANGES_REQUESTED" in states.values():
        raise ValueError("Requested review changes prevent automatic merging.")


def validate_pull_request(pull, branch, head, base):
    head_repository = pull["head"].get("repo")
    base_repository = pull["base"].get("repo")
    if (
        pull["state"] != "open" or pull["draft"] is not False
        or pull["user"].get("login") != "github-actions[bot]" or pull["user"].get("type") != "Bot"
        or pull["head"]["ref"] != branch or pull["head"]["sha"] != head
        or not head_repository or head_repository.get("full_name") != REPOSITORY
        or not base_repository or base_repository.get("full_name") != REPOSITORY
        or pull["base"]["ref"] != "main" or pull["base"]["sha"] != base
    ):
        raise ValueError("Automatic merges require an unchanged, ready, same-repository bot update PR.")


def check_ci(run_id, head):
    prefix = f"repos/{REPOSITORY}"
    jobs = sendbox.api(f"{prefix}/actions/runs/{run_id}/jobs?per_page=100")
    results = {job["name"]: job for job in jobs["jobs"]}
    if (
        len(results) != jobs["total_count"] or not CI_JOBS <= results.keys()
        or any(
            results[name]["status"] != "completed" or results[name]["conclusion"] != "success"
            for name in CI_JOBS
        )
    ):
        raise ValueError("All definition checks and all three native lifecycle jobs must pass.")
    checks = sendbox.api(f"{prefix}/commits/{head}/check-runs?per_page=100")
    if len(checks["check_runs"]) != checks["total_count"] or any(
        check["status"] != "completed" or check["conclusion"] not in ("success", "neutral", "skipped")
        for check in checks["check_runs"]
    ):
        raise ValueError("Incomplete, pending or failed current-head checks prevent automatic merging.")
    statuses = sendbox.api(f"{prefix}/commits/{head}/status")
    if statuses["total_count"] and statuses["state"] != "success":
        raise ValueError("Pending or failed current-head commit statuses prevent automatic merging.")


def finished_run(run_id):
    # Package CI requests its merge from a final job, so the run may still be finishing.
    for poll in range(RUN_COMPLETION_POLLS):
        workflow = sendbox.api(f"repos/{REPOSITORY}/actions/runs/{run_id}")
        if workflow.get("status") == "completed" or poll == RUN_COMPLETION_POLLS - 1:
            return workflow
        time.sleep(RUN_COMPLETION_INTERVAL)


def discard_approval_runs(branch, head):
    """Delete the redundant token-created PR run before its update PR merges or closes.

    It never starts jobs, and GitHub reports it as failed once the PR closes; the
    explicitly dispatched Packages run is the real check. Cleanup never blocks updates.
    """
    prefix = f"repos/{REPOSITORY}"
    try:
        runs = sendbox.api(
            f"{prefix}/actions/runs?event=pull_request&status=action_required&head_sha={head}&per_page=100"
        )
        for item in runs["workflow_runs"]:
            if (
                item.get("event") != "pull_request" or item.get("conclusion") != "action_required"
                or item.get("head_branch") != branch or item.get("head_sha") != head
                or item.get("path", "").split("@")[0] != ".github/workflows/ci.yml"
                or (item.get("actor") or {}).get("login") != "github-actions[bot]"
                or (item.get("head_repository") or {}).get("full_name") != REPOSITORY
                or sendbox.api(f"{prefix}/actions/runs/{item['id']}/jobs?per_page=1")["total_count"] != 0
            ):
                continue
            run("gh", "api", "--method", "DELETE", f"{prefix}/actions/runs/{item['id']}")
            print(f"Deleted redundant approval-pending PR run {item['id']} for {branch}.")
    except (ValueError, KeyError, TypeError, subprocess.CalledProcessError) as error:
        print(f"::warning::Could not delete redundant approval-pending PR runs for {branch}: {error}")


def merge_update(run_id, dry_run=False):
    if not str(run_id).isdigit() or int(run_id) <= 0:
        raise ValueError("An exact successful package workflow run ID is required.")
    prefix = f"repos/{REPOSITORY}"
    workflow = finished_run(run_id)
    branch = workflow["head_branch"]
    head = workflow["head_sha"]
    repository = workflow.get("head_repository") or {}
    if (
        workflow["id"] != int(run_id) or workflow["path"].split("@")[0] != ".github/workflows/ci.yml"
        or workflow["event"] != "workflow_dispatch" or workflow["status"] != "completed"
        or workflow["conclusion"] != "success"
        or repository.get("full_name") != REPOSITORY
        or not isinstance(branch, str) or not UPDATE_BRANCH.fullmatch(branch)
        or not isinstance(head, str) or not COMMIT.fullmatch(head)
    ):
        raise ValueError("Only successful, exact-head native package CI for generated update branches may merge.")
    pulls = json.loads(run(
        "gh", "pr", "list", "--repo", REPOSITORY, "--head", branch, "--base", "main",
        "--state", "open", "--json", "number", capture=True,
    ))
    if not pulls:
        print(f"No open update PR for {branch}; nothing to merge.")
        return
    if len(pulls) != 1:
        raise ValueError("Expected exactly one open generated update PR.")
    number = pulls[0]["number"]
    if type(number) is not int or number <= 0:
        raise ValueError("Expected a valid GitHub pull request number.")
    pull = sendbox.api(f"{prefix}/pulls/{number}")
    base = git("rev-parse", "HEAD")
    validate_pull_request(pull, branch, head, base)
    if sendbox.api(f"{prefix}/commits/main")["sha"] != base:
        raise ValueError("Main changed; generate and validate a fresh update batch.")
    comparison = sendbox.api(f"{prefix}/compare/{base}...{head}")
    if (
        comparison["merge_base_commit"]["sha"] != base
        or comparison["total_commits"] != 1 or comparison["status"] != "ahead"
    ):
        raise ValueError("Package CI must cover one generated update commit on the current main revision.")
    files = sendbox.api(f"{prefix}/pulls/{number}/files?per_page=100")
    paths = [file["filename"] for file in files]
    known = {package.path: package for package in PACKAGES.values()}
    if (
        not paths or len(paths) != pull["changed_files"] or len(paths) != len(set(paths))
        or not set(paths) <= known.keys()
        or any(file["status"] != "modified" for file in files)
    ):
        raise ValueError("Automatic updates may modify only existing registered package definitions.")
    updates, releases = [], []
    for package in PACKAGES.values():
        path = ROOT / package.path
        if not path.is_file():
            if package.path in paths:
                raise ValueError("Automatic release updates cannot introduce new packages.")
            continue
        original = path.read_text()
        latest = latest_release(package)
        releases.append((package, latest))
        candidate = definition_at(package.path, head) if package.path in paths else original
        if current_version(package, candidate) != release_version(package, latest):
            raise ValueError(f"{package.name} no longer matches its latest release; prepare a fresh batch.")
        if update_text(
            package, candidate, release_version(package, latest), release_digests(package, latest),
        ) != candidate:
            raise ValueError(f"{package.path} no longer matches the latest published artifact digests.")
        if package.path in paths:
            update = prepare_update(package, original, latest)
            if update is None or update[1] != candidate:
                raise ValueError(f"{package.path} contains changes beyond verified release fields.")
            updates.append((package, latest, candidate))
    if update_branch(updates, base) != branch:
        raise ValueError("The update branch identity does not match its verified definitions and base.")
    check_ci(run_id, head)
    check_reviews(number)
    for package, release, _ in updates:
        verify_release(package, release)
    validate_pull_request(sendbox.api(f"{prefix}/pulls/{number}"), branch, head, base)
    if sendbox.api(f"{prefix}/commits/main")["sha"] != base:
        raise ValueError("Main changed during verification; no merge performed.")
    for package, release in releases:
        latest = latest_release(package)
        if release_version(package, latest) != release_version(package, release) or (
            release_digests(package, latest) != release_digests(package, release)
        ):
            raise ValueError(f"{package.name} release changed during verification; no merge performed.")
    check_ci(run_id, head)
    check_reviews(number)
    if dry_run:
        print(f"Would merge verified package update PR #{number} at {head}; no writes.")
        return
    discard_approval_runs(branch, head)
    response = json.loads(run(
        "gh", "api", "--method", "PUT", f"{prefix}/pulls/{number}/merge",
        "-f", f"sha={head}", "-f", "merge_method=squash",
        "-f", "commit_title=Update verified package releases", capture=True,
    ))
    if response.get("merged") is not True:
        raise ValueError(f"GitHub refused the package update merge: {response.get('message')}")
    print(f"Merged verified package update PR #{number}: {response['sha']}")
    run("gh", "workflow", "run", "ci.yml", "--repo", REPOSITORY, "--ref", "main")


def retire_updates(current_branch=None):
    pages = json.loads(run(
        "gh", "api", "--paginate", "--slurp",
        f"repos/{REPOSITORY}/pulls?state=open&base=main&per_page=100", capture=True,
    ))
    if not isinstance(pages, list) or any(not isinstance(page, list) for page in pages):
        raise ValueError("Expected complete paginated pull request data.")
    pulls = [pull for page in pages for pull in page]
    for pull in pulls:
        branch = pull["head"]["ref"]
        legacy = next((
            package for package in PACKAGES.values()
            if branch.startswith(f"automation/{package.name}-v")
            and sendbox.STABLE.fullmatch(branch.removeprefix(f"automation/{package.name}-v"))
        ), None)
        if (
            not (legacy or UPDATE_BRANCH.fullmatch(branch))
            or pull["user"].get("login") != "github-actions[bot]" or pull["user"].get("type") != "Bot"
            or not pull["head"].get("repo") or pull["head"]["repo"].get("full_name") != REPOSITORY
        ):
            continue
        number, head = pull["number"], pull["head"]["sha"]
        files = sendbox.api(f"repos/{REPOSITORY}/pulls/{number}/files?per_page=100")
        known = {package.path: package for package in PACKAGES.values()}
        paths = [file["filename"] for file in files]
        if (
            not paths or len(paths) > len(known) or len(paths) != len(set(paths))
            or not set(paths) <= known.keys() or any(file["status"] != "modified" for file in files)
            or (legacy and paths != [legacy.path])
        ):
            print(f"::warning::Keeping PR #{number}: it is not a release-only generated update.")
            continue
        candidates = {path: definition_at(path, head) for path in paths}
        if any(not (ROOT / path).is_file() for path in candidates):
            continue
        proposed = {
            path: known[path].parse_version(current_version(known[path], candidate))
            for path, candidate in candidates.items()
        }
        pending = [
            path for path in candidates
            if known[path].parse_version(current_version(known[path], (ROOT / path).read_text())) < proposed[path]
        ]
        latest = {
            path: known[path].parse_version(release_version(known[path], latest_release(known[path])))
            for path in pending
        }
        # The merger only accepts the current batch: every latest release, based on current main.
        outdated = any(proposed[path] < latest[path] for path in pending)
        withdrawn = any(proposed[path] > latest[path] for path in pending)
        if pending and not outdated and (withdrawn or current_branch in (None, branch)):
            continue
        comparison = sendbox.api(f"repos/{REPOSITORY}/compare/main...{head}")
        base = comparison["merge_base_commit"]["sha"]
        updates = []
        for path, candidate in candidates.items():
            package = known[path]
            version = current_version(package, candidate)
            original = definition_at(path, base)
            release = sendbox.api(f"repos/{package.repository}/releases/tags/{package.tag(version)}")
            expected = prepare_update(package, original, release)
            if expected is None or expected[1] != candidate:
                print(f"::warning::Keeping PR #{number}: {path} has unexpected changes.")
                break
            updates.append((package, release, candidate))
        else:
            if (
                (legacy and branch != f"automation/{legacy.name}-v{current_version(legacy, candidates[legacy.path])}")
                or (not legacy and update_branch(updates, base) != branch)
            ):
                print(f"::warning::Keeping PR #{number}: its generated update identity does not match.")
                continue
            current = sendbox.api(f"repos/{REPOSITORY}/pulls/{number}")
            if (
                current["state"] != "open" or current["head"]["sha"] != head
                or current["head"]["ref"] != branch
                or sendbox.api(f"repos/{REPOSITORY}/commits/main")["sha"] != git("rev-parse", "HEAD")
            ):
                print(f"::warning::Keeping PR #{number}: its head or main changed during inspection.")
                continue
            try:
                check_reviews(number)
            except ValueError as error:
                print(f"::warning::Keeping superseded PR #{number}: {error}")
                continue
            discard_approval_runs(branch, head)
            run(
                "gh", "pr", "close", str(number), "--repo", REPOSITORY,
                "--comment", (
                    "Superseded by newer verified upstream releases; the updater publishes "
                    "a fresh batch. " if outdated else
                    "Superseded by a newer update batch covering every pending release on current main. "
                    if pending else
                    "Superseded by verified package releases already on main. "
                ) + "Closing this release-only update without merging it.",
            )


def main(arguments=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--package", choices=PACKAGES)
    parser.add_argument("--dry-run", action="store_true", help="Verify without writing files, branches or PRs.")
    parser.add_argument("--merge-run", help="Verify and merge the update covered by this native CI run.")
    parser.add_argument("--prefetch", choices=PACKAGES, help="Prepare the current CI package's verified download cache.")
    arguments = parser.parse_args(arguments)
    if arguments.prefetch:
        if arguments.package or arguments.merge_run or arguments.dry_run:
            raise ValueError("Cache preparation is a separate hosted-CI operation.")
        prefetch(PACKAGES[arguments.prefetch])
        return
    if arguments.merge_run:
        if arguments.package:
            raise ValueError("Merge validation always covers every registered package.")
        require_hosted_main()
        merge_update(arguments.merge_run, dry_run=arguments.dry_run)
        return
    if not arguments.dry_run:
        require_hosted_main()
        if arguments.package:
            raise ValueError("Publishing must batch all packages; --package is for dry runs only.")
    base = git("rev-parse", "HEAD") if not arguments.dry_run else None
    packages = [PACKAGES[arguments.package]] if arguments.package else PACKAGES.values()
    updates = []
    for package in packages:
        path = ROOT / package.path
        if not path.is_file():
            print(f"{package.path} is absent; skipping {package.name}.")
            continue
        release = latest_release(package)
        original = path.read_text()
        update = prepare_update(package, original, release)
        if not update:
            continue
        version, updated = update
        if arguments.dry_run:
            verify_release(package, release)
            print(f"Would update {package.path}: {current_version(package, original)} -> {version}; no writes.")
        else:
            updates.append((package, release, updated))
    if not arguments.dry_run:
        retire_updates(update_branch(updates, base) if updates else None)
    if updates:
        publish_updates(updates, base)


if __name__ == "__main__":
    try:
        main()
    except (ValueError, OSError, subprocess.CalledProcessError) as error:
        print(f"::error::{error}", file=sys.stderr)
        raise SystemExit(1) from error
