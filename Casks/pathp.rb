cask "pathp" do
  version "2.2"

  on_arm do
    sha256 "3321f9c2b283ea9a8ec9df1fd55721787d81036c8e23fba696d266c20f15d719"

    url "https://github.com/Unnidentified/pathp/releases/download/#{version}/pathp-#{version}-arm64.dmg"
  end
  on_intel do
    sha256 "5484162273d6c35adfd0741df4a7801aa06cea4527e2f5075167e6f6376fbf3c"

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
