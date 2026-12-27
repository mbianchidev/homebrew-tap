class MoguriTui < Formula
  include Language::Node::Shebang

  desc "Terminal UI and command-line interface for the Moguri AI harness"
  homepage "https://moguri.synctune.it/"
  url "https://github.com/moguri-dev/moguri-tui/releases/download/v0.36.4/moguri-dev-tui-0.36.4.tgz"
  sha256 "48253a0e4ccc401fa2f00f46d5276822b146f85ad786f4c216b3304edbc72140"
  license "MIT"

  # Moguri publishes GitHub prereleases besides stable releases, and the default strategies skip prereleases.
  livecheck do
    url :stable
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
  depends_on :macos
  depends_on "node"

  # Prebuilt npm dylibs, such as OpenTUI's, lack header space for absolute dylib IDs.
  preserve_rpath

  # GitHub Packages serves @moguri-dev/sdk only with a token, so install the exact
  # SDK tarball this release pins from the SDK's public GitHub release instead.
  resource "moguri-sdk" do
    url "https://github.com/moguri-dev/moguri-sdk/releases/download/v0.36.12/moguri-dev-sdk-0.36.12.tgz"
    sha256 "a302df752d144b5de216041a1ddb0a27861b14b5083459e2ff929a0175227447"
  end

  def install
    tui = buildpath/Language::Node.pack_for_installation
    sdk = resource("moguri-sdk").cached_download
    libexec.mkpath
    cd libexec do
      system "npm", "install", *std_npm_args(prefix: false), "--engine-strict", sdk, tui
    end
    rm [libexec/"package.json", libexec/"package-lock.json"]

    # Keep only this platform's PTY prebuild; the others include x86_64 Mach-O files.
    node_pty = libexec/"node_modules/node-pty"
    rm_r node_pty.glob("prebuilds/*").reject { |path| path.basename.to_s == "darwin-arm64" }
    rm_r node_pty/"third_party"

    launcher = libexec/"node_modules/@moguri-dev/tui/bin/moguri.mjs"
    rewrite_shebang detected_node_shebang, launcher
    bin.install_symlink launcher => "moguri"
  end

  test do
    assert_match "Moguri CLI", shell_output("#{bin}/moguri --help")
    # The SDK's remote worker bridge rejects an invalid bootstrap before touching any state.
    output = pipe_output("#{bin}/moguri worker --stdio 2>&1", "{\"kind\":\"mock\"}\n", 1)
    assert_match '"kind":"error"', output
    system formula_opt_bin("node")/"node", "-e", "require(process.argv[1])", libexec/"node_modules/node-pty"
  end
end
