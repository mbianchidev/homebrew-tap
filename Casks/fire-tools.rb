cask "fire-tools" do
  version "2.5.18"

  on_arm do
    sha256 "adff12d87686f7eb634c933697c2547d0714776ff47fa96f28ff18d54f32efd4"

    url "https://github.com/fire-tools-inc/app/releases/download/v#{version}/Fire.Tools-#{version}-arm64-mac.dmg"
  end
  on_intel do
    sha256 "0ed38a4adfba044605309cf568786a9096429126eeb2b2d2cca6dc5127cdfa0d"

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
