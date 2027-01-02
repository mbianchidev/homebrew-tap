cask "shipwatch" do
  version "0.0.29"
  sha256 "3785dee147fcebe9b1c6e9e1e171934b7382d960e271a959e8635755fb819d2a"

  url "https://github.com/mbianchidev/shipwatch/releases/download/v#{version}/Shipwatch.dmg"
  name "Shipwatch"
  desc "Menu bar app for GitHub releases, Actions status, issues and pull requests"
  homepage "https://github.com/mbianchidev/shipwatch"

  livecheck do
    url :url
    strategy :github_latest
  end

  auto_updates true
  depends_on macos: :sonoma

  app "Shipwatch.app"

  caveats do
    <<~EOS
      mbianchidev/tap is moving to synctune-io/tap and will stop updating.
      Run this once to keep getting updates, with no reinstall:
        brew tap synctune-io/tap
        brew trust --cask synctune-io/tap/shipwatch
      Guide:
        https://github.com/synctune-io/homebrew-tap/blob/main/docs/migrating-from-mbianchidev-tap.md

      Shipwatch is ad-hoc signed, not Developer ID signed or notarized.
      This cask keeps quarantine, so macOS blocks the first launch.
      If you trust this tap, open Shipwatch once:
        1. Double-click Shipwatch in Applications, then click Done.
        2. Open System Settings > Privacy & Security.
        3. Under Security, click Open Anyway, then click Open.
      Or run this once in Terminal. It removes quarantine from this app
      only and skips macOS's first-launch malware check:
        xattr -d -r com.apple.quarantine "#{appdir}/Shipwatch.app"
      Repeat after each upgrade.
      Installation does not start Shipwatch. Guide:
        https://github.com/mbianchidev/homebrew-tap/blob/main/docs/macos-security.md

      Leave Shipwatch's "Install automatically" setting off for Homebrew version
      tracking. To update with Homebrew:
        brew upgrade --cask --greedy mbianchidev/tap/shipwatch
    EOS
  end
end
