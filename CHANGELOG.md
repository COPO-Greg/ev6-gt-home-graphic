# Changelog

## 1.4.1
- **Fix: the Electric Vehicle screen stayed stock in 1.4.0.** A canary test on a 2023 US EV6 GT (magenta in the hatch layers and the
  slab) showed the screen drew a stock car under our slab: the app draws the **generic** car `ev_ic_battery_bg_nor` /
  `ev_ic_battery_bg_war` / `ev_ic_battery_cover` (450x255, day-only entries in `res/drawable-nodpi`; night mode falls back
  to them), not the `_hatch` layers. 1.4.1 replaces those three with the EV6 GT art.
- The EV6 GT art in the generic layers is the **day** set: its light glass reads well on both the dark and the light theme
  (the night set leaves a dark halo on the light theme). Same geometry as 1.4.0: uniform 0.46x, rotated 2.36 deg CW, no warping;
  battery slab 0.83x shifted 34 px.
- 21 optional car layers in total, so whichever body style the app picks shows the EV6 GT: the three generic ones, plus `suv`
  and `ce_sedan` (day + night, the matching art) and `sedan` and `1ttruck` (day only), each bg `_nor`, bg `_war` and cover.
  `ev6patch --set ev` still requires the 220 core entries of 1.4.0; the 21 body layers are optional and an app without one skips it.
  The plain `ev_ic_battery_bg` (414x183 battery cylinder) is a different image and is not touched.
- Home screen (`Launcher_WP3.apk`): unchanged. The patched launcher is byte-identical to 1.3.0 / 1.4.0.
- Updating: uninstall the `ev6.gt.canary` test package if installed, then install 1.4.1 over 1.4.0 (same id) and reboot.

## 1.4.0
- **New: Electric Vehicle app screens** (`HKMC_TAppEV3.apk`). The EV main screen battery widget and the Electricity Use
  screen now show the same translucent 2023 EV6 GT as the Home screen, with true, undistorted proportions (uniform 0.46x scale,
  rotated 2.36 deg so the sill is parallel to the battery's -7.1 deg near edge).
- The battery sits in the cabin floor between the wheels, rear end tucked behind the rear tire like stock. Every battery overlay
  (normal, low/yellow, critical/red, the Electricity Use `s_` set and both charging bolts) uses the same 0.83x scale + 34 px shift
  along the sill, so no state or the charging bolt jumps out of line.
- Day and night, normal (teal) and warning (amber) bodies; opaque wheels with green GT calipers drawn over the battery.
- `ev6patch --set ev` checks all 220 entries before writing anything. `[patch.2]` is optional, and an EV app without the
  entries passes through stock, so the Home screen graphic still installs.
- Home screen (`Launcher_WP3.apk`): unchanged from 1.3.0. The patched launcher is byte-identical to 1.3.0's.

## 1.3.0
- No APK MD5 pin: checks the 128 widget entries instead.

## 1.2.0 and earlier
- Home screen EV widget art, floor-pan battery, charging bolt.
