cask "pathp" do
  version "2.3"

  on_arm do
    sha256 "7cfb0a94283292a818f2d5c30b73565d77cf621d8f7167f041ad6b4361dfafd1"

    url "https://github.com/Unnidentified/pathp/releases/download/#{version}/pathp-#{version}-arm64.dmg"
  end
  on_intel do
    sha256 "eb9008ad8258fcea2b7aee90108b4667cc7f55a1f700334d62fab68cab1447b5"

    url "https://github.com/Unnidentified/pathp/releases/download/#{version}/pathp-#{version}-intel.dmg"
  end

  name "pathp"
  desc "Finder context menu utility (pathcop) bundled with adbpull Android transfer"
  homepage "https://github.com/Unnidentified/pathp"

  depends_on macos: :big_sur

  app "pathp.app"

  uninstall quit: "com.gefaass.pathp"

  zap trash: [
    "~/Library/Application Support/pathp",
    "~/Library/Preferences/com.gefaass.pathp.plist",
  ]

  caveats <<~EOS
    pathp is ad-hoc signed (not notarized). If macOS blocks the first launch, run:
      xattr -cr /Applications/pathp.app

    To enable the Finder right-click menu:
      System Settings > General > Login Items & Extensions > Finder Extensions > pathp

    For the bundled adbpull window, install Android Platform Tools if you do not have adb yet:
      brew install --cask android-platform-tools
  EOS
end
