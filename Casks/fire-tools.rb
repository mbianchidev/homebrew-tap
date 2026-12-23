cask "fire-tools" do
  version "2.5.19"

  on_arm do
    sha256 "3e9dcf0ac87056bbe57ddea3427ea839a7395126fd0af873e1b3d57e35f5354b"

    url "https://github.com/fire-tools-inc/app/releases/download/v#{version}/Fire.Tools-#{version}-arm64-mac.dmg"
  end
  on_intel do
    sha256 "b8d93c1bcd3e6c1b998ca661b7a4a61bbe3bf91b21cc7328c9a19540e20cdf50"

    url "https://github.com/fire-tools-inc/app/releases/download/v#{version}/Fire.Tools-#{version}-x64-mac.dmg"
  end

  name "Fire Tools"
  desc "Local-first personal finance and early-retirement planner"
  homepage "https://fire-tools-inc.synctune.it/"

  livecheck do
    url :url
    strategy :github_latest
  end

  auto_updates true
  depends_on macos: :ventura

  app "Fire Tools.app"

  caveats do
    <<~EOS
      Fire Tools is ad-hoc signed, not Developer ID signed or notarized.
      This cask keeps quarantine, so macOS blocks the first launch.
      If you trust this tap, open Fire Tools once:
        1. Double-click Fire Tools in Applications, then click Done.
        2. Open System Settings > Privacy & Security.
        3. Under Security, click Open Anyway, then click Open.
      Or run this once in Terminal. It removes quarantine from this app
      only and skips macOS's first-launch malware check:
        xattr -d -r com.apple.quarantine "#{appdir}/Fire Tools.app"
      Repeat after each upgrade.
      Installation does not start Fire Tools or change its data. Guide:
        https://github.com/mbianchidev/homebrew-tap/blob/main/docs/macos-security.md

      Turn on Fire Tools' "Notify only (do not download)" setting for
      Homebrew version tracking. Homebrew does not back up your data: use
      "Create backup now" in Settings and quit Fire Tools, then update:
        brew upgrade --cask --greedy mbianchidev/tap/fire-tools
    EOS
  end
end
