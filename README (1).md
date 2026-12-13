# EV app screen art (HKMC_TAppEV3.apk), 1.4.1

Pipeline (Python 3, numpy, Pillow). Set `EV6_WORK` to a work folder (default `work/`).

1. Extract the stock layers from your own `HKMC_TAppEV3.apk` into `$EV6_WORK/stock_layers/`:
   `unzip HKMC_TAppEV3.apk 'res/drawable-nodpi/ev_*' 'res/drawable-night-nodpi/ev_*' -d $EV6_WORK/stock_layers`
2. `python3 build_layers.py`: the 6 car layers (450x255, lossless RGBA WebP) from `../gen_d1_try3.jpg`, written to
   `$EV6_WORK/ev6_layers/{day,night}/` (`ev_ic_battery_bg_hatch_nor`, `_bg_hatch_war`, `_cover_hatch`).
   Uniform scale 0.46, rotation 2.36 deg, no non-uniform warp. `f2.py` is the matte/tint code shared with `../frames.py`.
3. `python3 build_preview.py`: `$EV6_WORK/ev6_ev_screen_preview.png`.
4. `python3 build_ev_files.py HKMC_TAppEV3.apk $EV6_WORK/ev6_layers files/ev`: the 220 package files. Every stock
   `ev_etc_battery_*` slab / bolt overlay gets the same transform (`slab_adjust.py`: 0.83x about the slab's near-rear corner,
   34 px along the -7.1 deg sill; the 348x99 `s_` frames in their 240x75 display box).
5. After patching: `python3 verify_ev_apk.py stock.apk patched.apk <package dir>` and
   `python3 render_from_apk.py patched.apk check.png` (renders only from the bytes inside the patched APK).

## 1.4.1: generic and other body styles
The 21 extra entries need no new art: `bin/lp-ev6ev` maps `ev_ic_battery_bg_nor` / `_bg_war` / `ev_ic_battery_cover` and the
suv / ce_sedan / sedan / 1ttruck bg `_nor` / `_war` and cover entries to the six car files already in `files/ev`
(`day/` art for the `drawable-nodpi` entries, `night/` art for the `drawable-night-nodpi` suv and ce_sedan ones).
`python3 render_generic_from_apk.py stock.apk patched.apk out.png` renders the EV main screen from the generic layers.
