cask "adbpull" do
  version "1.0"

  on_arm do
    sha256 "7a2ea83c4b9699a5aec746292447bbeb73b948741e1559b8a6dd3113bd8b24da"

    url "https://github.com/Unnidentified/adbpull/releases/download/#{version}/adbpull-#{version}-arm64.dmg"
  end
  on_intel do
    sha256 "a27bab7252f9838b7936c9866ba8955140a7edbb2ca8bd6de6a13651e6769865"

    url "https://github.com/Unnidentified/adbpull/releases/download/#{version}/adbpull-#{version}-intel.dmg"
  end

  name "adbpull"
  desc "Pull folders and files from Android over adb with SHA-256 verification"
  homepage "https://github.com/Unnidentified/adbpull"

  depends_on macos: :big_sur

  app "adbpull.app"

  uninstall quit: "com.gefaass.adbpull"

  zap trash: "~/Library/Preferences/com.gefaass.adbpull.plist"

  caveats <<~EOS
    adbpull is ad-hoc signed (not notarized). If macOS blocks the first launch, run:
      xattr -cr /Applications/adbpull.app

    Install Android Platform Tools if you do not have adb yet:
      brew install --cask android-platform-tools

    Note: adbpull is also bundled inside the unified pathp app:
      brew tap Unnidentified/pathp https://github.com/Unnidentified/pathp.git
      brew install --cask Unnidentified/pathp/pathp
  EOS
end
