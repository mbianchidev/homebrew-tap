cask "moguri" do
  version "0.32.1"
  sha256 "0bee8dfa5aeef751d47e000bc17233673b0c7b1af8801f86661ce5e2824bbe0e"

  url "https://github.com/moguri-dev/moguri/releases/download/v#{version}/Moguri-#{version}-macos-arm64.dmg"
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

  depends_on arch: :arm64
  depends_on macos: :ventura

  app "Moguri.app"
  binary "#{appdir}/Moguri.app/Contents/Resources/app/dist/moguri"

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
      Repeat after each upgrade.
      Approve the app before using the moguri command. Installation does
      not start Moguri or change its state. Guide:
        https://github.com/mbianchidev/homebrew-tap/blob/main/docs/macos-security.md

      Moguri is a prerelease. Its built-in updater recognizes this
      Homebrew install, reports new releases and leaves the app alone.
      Quit Moguri, then update with Homebrew:
        brew upgrade --cask mbianchidev/tap/moguri

      The mbianchidev/tap/moguri-tui formula installs the same moguri
      command; install only one of them.
    EOS
  end
end
