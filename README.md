# EV6 GT Home Graphic (NEMESIS package `ev6.gt.graphic`) 1.4.1

Replaces the generic hatchback on the stock Hyundai/Kia Gen5W (S5W_M) EV graphics with a translucent 2023 Kia EV6 GT
with a floor-pan battery between the axles:

| Screen | APK | Entries |
|---|---|---|
| Home screen EV widget | `Launcher_WP3.apk` | 128 (126 frames day/night x normal/low/critical x 21 levels + 2 charging bolts), 798x318 |
| Electric Vehicle app main screen | `HKMC_TAppEV3.apk` | car body / warning body / cover layers (450x255) + `ev_etc_battery_{,y_,r_}00..20` + charging bolt (240x75) |
| Electricity Use screen | `HKMC_TAppEV3.apk` | same car layers + `ev_etc_battery_{s_,s_r_}00..20` + `ev_etc_battery_s_charging` (348x99) |

241 entries in `HKMC_TAppEV3.apk` in total: 220 core (110 day in `res/drawable-nodpi`, 110 night in `res/drawable-night-nodpi`:
hatch layers, slabs and bolts) + 21 optional car layers (1.4.1). The car the EV screen of a US EV6 really draws is the **generic**
`ev_ic_battery_bg_nor` / `_bg_war` / `ev_ic_battery_cover` (day-only entries in `res/drawable-nodpi`, used in night mode too);
the other 18 are the suv / ce_sedan (day + night) and sedan / 1ttruck (day) body layers, patched with the same art as a safety net.

![Home screen](preview.png)

![EV app screen (generic car, as drawn on the EV6)](preview-ev-screen.png)

## Requirements
- NEMESIS 1.17.2 or later (LivePatch, `usb-handler@>=1.17.2`).
- A `Launcher_WP3.apk` with the EV home-widget frames. `HKMC_TAppEV3.apk` is optional (see Compatibility).

## Install
- **Package Store:** install `ev6.gt.graphic` from NEMESIS Manager, then reboot the head unit.
- **USB:** copy the contents of `ev6-gt-graphic-install-stick-v1.4.1.zip` to the root of a FAT32 USB stick
  (`NEMESIS.data` + `packages/ev6-gt-graphic-v1.4.1.zip`), insert it and confirm in Manager. Updates 1.0.0 - 1.4.0 in place (same id).
  If the `ev6.gt.canary` diagnostic package is installed, uninstall it first. Reboot afterwards.
- Nothing is written to /system. NEMESIS builds patched copies of the unit's own `Launcher_WP3.apk` and
  `HKMC_TAppEV3.apk` on /data and bind-mounts them over the stock files at the next boot.

## Uninstall
Manager > Package Manager > EV6 GT Home Graphic > Uninstall, or `nemesis uninstall ev6.gt.graphic`, then reboot. Both stock APKs are back.

## Compatibility
- `os=any`, `models=any`. No firmware or APK checksum pin.
- `bin/ev6patch` refuses an APK unless it is a valid APK (AndroidManifest.xml, resources.arsc, META-INF/MANIFEST.MF)
  that holds **every** entry it replaces:
  - `--set home` (Launcher_WP3.apk): all 128 entries, STORED. Otherwise exit 1, no output, the install fails and the unit stays stock.
  - `--set ev` (HKMC_TAppEV3.apk): all 220 core entries (the 21 body layers are optional: replaced if present, skipped if not), STORED or DEFLATED (the stock app keeps night `ev_etc_battery_y_16..20`
    deflated). Every replaced entry is written STORED and 4-byte aligned. Otherwise exit 3; `bin/lp-ev6ev` then lets the stock
    file pass through (LivePatch exit 10) so the Home screen part still installs.
- `[patch.2]` has `optional=1`: a unit without `HKMC_TAppEV3.apk` simply skips it.
- AndroidManifest.xml, resources.arsc, META-INF (MANIFEST.MF, CERT.SF, CERT.RSA) and every other entry are copied byte for byte.
- Tested against the Launcher_WP3.apk (2,413 entries) and HKMC_TAppEV3.apk (2,143 entries, `com.hkmc.daudio.app.ev3`) of one 2023 EV6 GT Gen5W unit.
  The EV screen of that car draws the generic car (`ev_ic_battery_bg_nor` / `_bg_war` / `ev_ic_battery_cover`); 1.4.0 only patched the
  `_hatch` layers, which that car does not use (see CHANGELOG 1.4.1). The battery slab overlays are shared by all body types.

## Repository layout
- `NEMESIS.data`, `src/ev6patch.c`, `bin/ev6patch` (static ARMv7), `bin/lp-ev6gt` (Home screen tool), `bin/lp-ev6ev` (EV app tool).
- `art/`: Home screen frames (`build_frames.py`, `frames.py`, `verify_ev6gt.py`, `gen_d1_try3.jpg`).
- `art/ev/`: EV app screen pipeline, see `art/ev/README.md`.
- `files/` (the 128 + 220 images, about 18 MB; the 21 body layers reuse the six car files of `files/ev`) is not in the repo; it is in the release zip.

## Build
- `zig cc -target arm-linux-musleabi -mcpu=cortex_a9 -static -Os -s -o bin/ev6patch src/ev6patch.c`
  (PC test build: `gcc -O2 -o ev6patch src/ev6patch.c`, or run `bin/ev6patch` under `qemu-arm`).
- Package zip = `NEMESIS.data`, `README.txt`, `bin/`, `src/`, `files/` at the zip root.

See [CHANGELOG.md](CHANGELOG.md).
