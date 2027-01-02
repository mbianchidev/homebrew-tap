class SqlNotSoLite < Formula
  desc "Lightweight SQLite-as-a-service daemon with an embedded web GUI"
  homepage "https://github.com/synctune-open/sql-not-so-lite"
  version "0.2.0"
  license "MIT"

  on_macos do
    on_arm do
      url "https://github.com/synctune-open/sql-not-so-lite/releases/download/v0.2.0/sql-not-so-lite_0.2.0_darwin_arm64.tar.gz"
      sha256 "0ed2a9b123b69e761e750eb0182de8282f6a438d2d9dbd90920c0d9e18b59488"
    end
    on_intel do
      url "https://github.com/synctune-open/sql-not-so-lite/releases/download/v0.2.0/sql-not-so-lite_0.2.0_darwin_amd64.tar.gz"
      sha256 "7cc584867f86c0b16c1a55d17636728dc60be4759c0101ce98bd33a0a5367f8d"
    end
  end

  on_linux do
    on_arm do
      url "https://github.com/synctune-open/sql-not-so-lite/releases/download/v0.2.0/sql-not-so-lite_0.2.0_linux_arm64.tar.gz"
      sha256 "b6f5e97b52219eb270c5a8d7a1544a8211605de6c23ca7184be06f2d95d068cf"
    end
    on_intel do
      url "https://github.com/synctune-open/sql-not-so-lite/releases/download/v0.2.0/sql-not-so-lite_0.2.0_linux_amd64.tar.gz"
      sha256 "172cbaedb6079e7a979e4e2c1714a0c35e9b70063983bbbb0e0fc735b3e55449"
    end
  end

  def install
    bin.install "sqnsl"
  end

  def caveats
    <<~EOS
      mbianchidev/tap is moving to synctune-io/tap and will stop updating.
      Run this once to keep getting updates, with no reinstall:
        brew tap synctune-io/tap
        brew trust --formula synctune-io/tap/sql-not-so-lite
      Guide:
        https://github.com/synctune-io/homebrew-tap/blob/main/docs/migrating-from-mbianchidev-tap.md
    EOS
  end

  service do
    run [opt_bin/"sqnsl", "start"]
    keep_alive true
    working_dir Dir.home
    log_path var/"log/sqnsl.log"
    error_log_path var/"log/sqnsl.log"
  end

  test do
    assert_match "sql-not-so-lite #{version}", shell_output("#{bin}/sqnsl version")
  end
end
