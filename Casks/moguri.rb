cask "moguri" do
  arch arm: "arm64", intel: "x64"

  version "0.36.5"

  on_macos do
    sha256 "3ef829ba936d851e3db7bbc3b1108172ef38e37c20dd9c6ada0a3a26c7fff974"

    url "https://github.com/moguri-dev/moguri/releases/download/v#{version}/Moguri-#{version}-macos-arm64.dmg"

    depends_on arch: :arm64
    depends_on macos: :ventura

    app "Moguri.app"
    binary "#{appdir}/Moguri.app/Contents/Resources/app/dist/moguri"

    uninstall quit: "dev.moguri.app"

    zap trash: "~/Library/Application Support/Moguri"

    caveats do
      <<~EOS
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
      sha256 "2d510fa4c4c17e8ac3978e10e6a2520f842f6c8c4306c601daa37ea3e9a9de7d"

      url "https://github.com/moguri-dev/moguri/releases/download/v#{version}/Moguri-#{version}-linux-arm64.AppImage"
    end
    on_intel do
      sha256 "493d06f292204e109e4cfcb7cb179753672365c2a17de2930c036747273ef96a"

      url "https://github.com/moguri-dev/moguri/releases/download/v#{version}/Moguri-#{version}-linux-x64.AppImage"
    end

    app_image "Moguri-#{version}-linux-#{arch}.AppImage", target: "Moguri.AppImage"
    command_wrapper "moguri",
                    executable: "#{staged_path}/Moguri-#{version}-linux-#{arch}.AppImage",
                    args:       ["moguri"]

    zap trash: "~/.local/state/moguri"

    caveats <<~EOS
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
