# Icon Design and Archive

The `pathp` app icon pair comes from a procedural Bauhaus and risograph hardware design study built around nested rounded frames (representing copying from one place and placing in another: "path, paste").

## Selected final pair

| Mode | Design | 1024px PNG | Bundled ICNS |
|---|---|---|---|
| Dark (default) | `04 Slate Minimal` | [icon_dark_slate_minimal_1024.png](../assets/icons/final/icon_dark_slate_minimal_1024.png) | `Resources/AppIcon.icns`, `Resources/AppIconDark.icns` |
| Light | `08 03 slate screen` | [icon_light_slate_screen_1024.png](../assets/icons/final/icon_light_slate_screen_1024.png) | `Resources/AppIconLight.icns` |

<p>
  <img src="../assets/icons/final/icon_dark_slate_minimal_1024.png" width="160" alt="pathp dark icon (04 Slate Minimal)" />
  <img src="../assets/icons/final/icon_light_slate_screen_1024.png" width="160" alt="pathp light icon (08 03 slate screen)" />
</p>

## Palette and surface texture

Every procedural icon in the final family shares a five-color matte hardware palette with tactile film grain (`strength=5.4`):

| Swatch | Hex | Role |
|---|---|---|
| Slate | `#3D5462` | Dark icon outer chassis, light icon middle screen |
| Cream | `#F2E8D6` | Light icon outer chassis, dark icon outer nested frame and pill indicator |
| Espresso | `#2E2019` | Light icon outer recessed frame and pill indicator |
| Deep Ink | `#24211F` | Dark icon middle frame and dark status dot |
| Apricot | `#DA7248` | Inner focal block and accent status dot |

## Runtime dark and light switching

`pathp.app` bundles `AppIcon.icns` (dark default), `AppIconDark.icns`, `AppIconLight.icns`, and a compiled Light+Dark asset catalog (`Resources/Assets.car`) in `Contents/Resources/`.

- Default mode is **Auto**: `Sources/App/Modules/Config/ConfigModule.swift` observes `AppleInterfaceThemeChangedNotification`, `AppleIconAppearanceThemeChangedNotification`, and `NSApp.effectiveAppearance` KVO, updating both `NSApp.applicationIconImage` and `NSApp.dockTile.contentView` so macOS Dock dark-icon mode preserves the exact `#3D5462` Slate icon without auto-darkening it to black.
- The **App icon** segmented control (`Auto`, `Dark`, `Light`) lives in the standalone **Config** window (opened from the menu bar right above **Quit both**, alongside **Start on login**) and persists in `UserDefaults` (`appIconMode`).

## Archive of all exploration rounds

All generated icons, comparison sheets, `.icns` builds, and scripts are preserved under `assets/icons/`:

| Round | Folder | Contents | Contact sheet |
|---|---|---|---|
| Early AI risograph studies | [assets/icons/risograph_ai/](../assets/icons/risograph_ai/) | Initial AI-generated Bauhaus and risograph JPG explorations (`iter_01`, `iter_05`, `iter_13`, `macos_risograph`, `risograph_macos_app_icon`) | Individual JPGs |
| Procedural risograph trio | [assets/icons/risograph_trio/](../assets/icons/risograph_trio/) | First Python procedural trio (`riso_1_orbit`, `riso_2_overprint`, `riso_3_framed`) and previews | [riso_1_orbit_preview.png](../assets/icons/risograph_trio/riso_1_orbit_preview.png) |
| Round 1: 20-icon geometric grid | [assets/icons/gallery20/](../assets/icons/gallery20/) | 20 Bauhaus and Braun-inspired geometric icons (`icon_01.png` to `icon_20.png`) | [gallery_20.png](../assets/icons/gallery20/gallery_20.png) |
| Round 2: 8 refined hardware icons | [assets/icons/round3_8/](../assets/icons/round3_8/) | 8 refined TV/radio chassis and favorite compositions (`r3_01.png` to `r3_08.png`) | [round3_8.png](../assets/icons/round3_8/round3_8.png) |
| Round 3: 12 remix variations | [assets/icons/remix_12/](../assets/icons/remix_12/) | 12 color and geometry remixes (`remix_01.png` to `remix_12.png`) | [remix_12.png](../assets/icons/remix_12/remix_12.png) |
| Round 4: 12 pure 04 + 03 combos | [assets/icons/pure_combos_12/](../assets/icons/pure_combos_12/) | 12 strict combinations of `04` and `03` (`pure_01.png` to `pure_12.png`), yielding `04 Slate Minimal` | [pure_combos_12.png](../assets/icons/pure_combos_12/pure_combos_12.png) |
| Round 5: 16 position variations | [assets/icons/positions_16/](../assets/icons/positions_16/) | 2 originals plus 14 inner-frame position and palette shifts (`pos_01.png` to `pos_16.png`), yielding `08 03 slate screen` | [positions_16.png](../assets/icons/positions_16/positions_16.png) |
| Round 6: 3D hardware lighting | [assets/icons/dark_3d/](../assets/icons/dark_3d/) | Subtle, sculpted, and deep lighting tests on `04` (PNGs and `.icns`) | [dark_04_3d_compare.png](../assets/icons/dark_3d/dark_04_3d_compare.png) |
| Round 7: Stepped-well depth | [assets/icons/dark_3d_deepwell/](../assets/icons/dark_3d_deepwell/) | Deeper stepped-well lighting tests on `04` (PNGs and `.icns`) | [dark_04_deepwell_compare.png](../assets/icons/dark_3d_deepwell/dark_04_deepwell_compare.png) |
| Final deliverables | [assets/icons/final/](../assets/icons/final/) | Selected dark and light 1024px PNGs, `.icns` files, full-bleed `AppIcon.icon` source bundle, cream pocket alternate, and preview | [dark_and_light_preview.png](../assets/icons/final/dark_and_light_preview.png) |
| Native menu bar glyph | [assets/icons/menubar/](../assets/icons/menubar/) | Simplified Bauhaus nested-square template icon (`18x18` 1x, `36x36` 2x, `512x512` source) and preview | [menubar_preview.png](../assets/icons/menubar/menubar_preview.png) |

## Contact sheet previews

### Round 4: Pure combinations (`pure_combos_12`)

![Pure combinations contact sheet](../assets/icons/pure_combos_12/pure_combos_12.png)

### Round 5: Position variations (`positions_16`)

![Position variations contact sheet](../assets/icons/positions_16/positions_16.png)

### Round 6 and 7: 3D lighting explorations

![3D hardware lighting comparison](../assets/icons/dark_3d/dark_04_3d_compare.png)

![Deep stepped-well comparison](../assets/icons/dark_3d_deepwell/dark_04_deepwell_compare.png)

## Generator scripts

All procedural scripts live under [assets/icons/scripts/](../assets/icons/scripts/) and require Python 3 with `Pillow` and `numpy`:

| Script | Output folder |
|---|---|
| `make_riso_icons.py` | `assets/icons/risograph_trio/` |
| `make_20_icons.py` | `assets/icons/gallery20/` |
| `make_round3_8.py` | `assets/icons/round3_8/` |
| `make_remix_12.py` | `assets/icons/remix_12/` |
| `make_pure_combos_12.py` | `assets/icons/pure_combos_12/` |
| `make_positions_16.py` | `assets/icons/positions_16/` |
| `make_3d_dark.py` | `assets/icons/dark_3d/` |
| `make_3d_deepwell.py` | `assets/icons/dark_3d_deepwell/` |
| `make_app_icon_bundle.py` | `assets/icons/final/AppIcon.icon/` and `Resources/Assets.car` |
| `make_menubar_icon.py` | `assets/icons/menubar/` and `Resources/MenuBarIcon*.png` |
