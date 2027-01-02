cask "moguri" do
  arch arm: "arm64", intel: "x64"

  version "0.38.4"

  on_macos do
    sha256 "68541a9761f04c811b817a9deca2302666c22a056e11560ad93ed4018b2b8a20"

    url "https://github.com/moguri-dev/moguri/releases/download/v#{version}/Moguri-#{version}-macos-arm64.dmg"

    depends_on arch: :arm64
    depends_on macos: :ventura

    app "Moguri.app"
    binary "#{appdir}/Moguri.app/Contents/Resources/app/dist/moguri"

    uninstall quit: "dev.moguri.app"

    zap trash: "~/Library/Application Support/Moguri"

    caveats do
      <<~EOS
        mbianchidev/tap is moving to synctune-io/tap and will stop updating.
        Run this once to keep getting updates, with no reinstall:
          brew tap synctune-io/tap
          brew trust --cask synctune-io/tap/moguri
        Guide:
          https://github.com/synctune-io/homebrew-tap/blob/main/docs/migrating-from-mbianchidev-tap.md

        Moguri is ad-hoc signed, not Developer ID signed or notarized.
        This cask keeps quarantine, so macOS blocks the first launch.
        If you trust this tap, open Moguri once:
          1. Double-click Moguri in Applications, then click Done.
          2. Open System Settings > Privacy & Security.
          3. Under Security, click Open Anyway, then click Open.
        Or run this once in Terminal. It removes quarantine from this app
        only and skips macOS's first-launch malware check:
          xattr -d -r com.apple.quarantine "#{appdir}/Moguri.app"
        Repeat after each Homebrew upgrade.
        Approve the app before using the moguri command. Installation does
        not start Moguri or change its state. Guide:
          https://github.com/mbianchidev/homebrew-tap/blob/main/docs/macos-security.md

        Moguri updates itself: it downloads and verifies new releases, and
        installs them after you confirm. To update with Homebrew instead,
        quit Moguri, then run:
          brew upgrade --cask --greedy mbianchidev/tap/moguri

        The mbianchidev/tap/moguri-tui formula installs the same moguri
        command; install only one of them.
      EOS
    end
  end
  on_linux do
    on_arm do
      sha256 "c2f6c9c38b7d7d32e9731a8ba331bcf06565da56e35d994dac85d72693e2846e"

      url "https://github.com/moguri-dev/moguri/releases/download/v#{version}/Moguri-#{version}-linux-arm64.AppImage"
    end
    on_intel do
      sha256 "31b771bc86b26e8bee90b039307758ee317e2ee07eb8dff92b015849057cb2e4"

      url "https://github.com/moguri-dev/moguri/releases/download/v#{version}/Moguri-#{version}-linux-x64.AppImage"
    end

    app_image "Moguri-#{version}-linux-#{arch}.AppImage", target: "Moguri.AppImage"
    command_wrapper "moguri",
                    executable: "#{staged_path}/Moguri-#{version}-linux-#{arch}.AppImage",
                    args:       ["moguri"]

    zap trash: "~/.local/state/moguri"

    caveats <<~EOS
      mbianchidev/tap is moving to synctune-io/tap and will stop updating.
      Run this once to keep getting updates, with no reinstall:
        brew tap synctune-io/tap
        brew trust --cask synctune-io/tap/moguri
      Guide:
        https://github.com/synctune-io/homebrew-tap/blob/main/docs/migrating-from-mbianchidev-tap.md

      Moguri needs fusermount3 (package fuse3), a Secret Service keyring and
      unprivileged user namespaces. Ubuntu 23.10 and newer restrict those; see
        https://github.com/moguri-dev/moguri/blob/main/docs/installation.md#linux

      Moguri updates itself: it downloads and verifies new releases, and
      installs them after you confirm. To update with Homebrew instead, run
      this, then quit Moguri and open it again:
        brew upgrade --cask --greedy mbianchidev/tap/moguri

      The mbianchidev/tap/moguri-tui formula installs the same moguri
      command; install only one of them.
    EOS
  end

  name "Moguri"
  desc "Local-first AI coding workspace for terminal and desktop"
  homepage "https://moguri.synctune.it/"

  # Moguri publishes GitHub prereleases besides stable releases, and `:github_latest` skips prereleases.
  livecheck do
    url :url
    regex(/^v(\d+(?:\.\d+)+(-(?:alpha|beta|rc)\.\d+)?)$/i)
    strategy :github_releases do |json, regex|
      json.map do |release|
        next if release["draft"]

        match = release["tag_name"]&.match(regex)
        next if match.blank? || release["prerelease"] != match[2].present?

        match[1]
      end
    end
  end

  auto_updates true
end
