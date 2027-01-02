cask "fire-tools" do
  version "2.5.28"

  on_arm do
    sha256 "29528fc091b56f2cb52e1451a60f105a7f5eedd1e57a79dd54dc3110e334c422"

    url "https://github.com/fire-tools-inc/app/releases/download/v#{version}/Fire.Tools-#{version}-arm64-mac.dmg"
  end
  on_intel do
    sha256 "d5c73fe4f397da4f88e1841122e003c60e80fe3b2f6603354ecda50ad61d2cfb"

    url "https://github.com/fire-tools-inc/app/releases/download/v#{version}/Fire.Tools-#{version}-x64-mac.dmg"
  end

  name "Fire Tools"
  desc "Local-first personal finance and early-retirement planner"
  homepage "https://fire-tools.synctune.it/"

  livecheck do
    url :url
    strategy :github_latest
  end

  auto_updates true
  depends_on macos: :ventura

  app "Fire Tools.app"

  caveats do
    <<~EOS
      mbianchidev/tap is moving to synctune-io/tap and will stop updating.
      Run this once to keep getting updates, with no reinstall:
        brew tap synctune-io/tap
        brew trust --cask synctune-io/tap/fire-tools
      Guide:
        https://github.com/synctune-io/homebrew-tap/blob/main/docs/migrating-from-mbianchidev-tap.md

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
