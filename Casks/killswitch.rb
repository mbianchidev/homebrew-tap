cask "killswitch" do
  version "1.1.53"
  sha256 "35da76e7d0be017430199ab80eb76f5312225a4821d330441fb516be0cf71839"

  url "https://github.com/mbianchidev/kill-switch/releases/download/v#{version}/KillSwitch.dmg"
  name "KillSwitch"
  desc "Menu bar utility for managing processes and developer cleanup"
  homepage "https://github.com/mbianchidev/kill-switch"

  livecheck do
    url :url
    strategy :github_latest
  end

  auto_updates true
  depends_on macos: :ventura

  app "KillSwitch.app"
  binary "#{appdir}/KillSwitch.app/Contents/MacOS/KillSwitch", target: "killswitchctl"

  caveats do
    <<~EOS
      mbianchidev/tap is moving to synctune-io/tap and will stop updating.
      Run this once to keep getting updates, with no reinstall:
        brew tap synctune-io/tap
        brew trust --cask synctune-io/tap/killswitch
      Guide:
        https://github.com/synctune-io/homebrew-tap/blob/main/docs/migrating-from-mbianchidev-tap.md

      KillSwitch is ad-hoc signed, not Developer ID signed or notarized.
      This cask keeps quarantine, so macOS blocks the first launch.
      If you trust this tap, open KillSwitch once:
        1. Double-click KillSwitch in Applications, then click Done.
        2. Open System Settings > Privacy & Security.
        3. Under Security, click Open Anyway, then click Open.
      Or run this once in Terminal. It removes quarantine from this app
      only and skips macOS's first-launch malware check:
        xattr -d -r com.apple.quarantine "#{appdir}/KillSwitch.app"
      Repeat after each upgrade.
      Approve the app before using killswitchctl. Neither the app nor the
      CLI is started at install. Guide:
        https://github.com/mbianchidev/homebrew-tap/blob/main/docs/macos-security.md

      Leave the opt-in built-in auto-installer off for Homebrew version tracking.
      To update with Homebrew:
        brew upgrade --cask --greedy mbianchidev/tap/killswitch
    EOS
  end
end
