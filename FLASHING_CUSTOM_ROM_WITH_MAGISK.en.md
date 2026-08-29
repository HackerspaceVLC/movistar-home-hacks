# Flashing the Custom ROM with Magisk — Stock to Rooted (RG3205W)

[🇪🇸 Versión en español](./FLASHING_CUSTOM_ROM_WITH_MAGISK.es.md)

An end-to-end, verified guide to take a **stock** Movistar Home `RG3205W` to the community
custom ROM with **Magisk** root, including how to build the improvised JST-USB wire needed on
`Rev5` units (the ones without a soldered USB connector).

> [!CAUTION]
> Everything here **voids your warranty**, may violate your service agreement, and carries a
> small risk of bricking the device. Proceed entirely at your own risk.
>
> You should only ever touch the `boot`, `recovery`, `system`, and `vendor` partitions, plus
> `userdata`/`cache` wipes. **DO NOT EVER** flash, erase, or write the other partitions,
> especially `persist`, `oem`, `modemst1`, `modemst2`, `fsg` — they hold device-specific data
> (MAC addresses, IMEI, RF calibration) and destroying them is not recoverable.

---

## 1. Identify your device and hardware revision

Check the adhesive label on the bottom. Only the **`RG3205W`** (Qualcomm Snapdragon 625,
Android 8.1.0, kernel 3.18.71-perf, **32-bit armv7l userspace**) is covered here. The
`IGW-5000A2BKMP-I v2` (Intel x86) is a completely different machine.

There are two RG3205W PCB revisions, and **the only reliable way to tell them apart is to open
the device** and look at the board:

| Revision | USB connector | What you need |
| --- | --- | --- |
| **Rev4** | Female USB Type-C **soldered on the PCB** | A normal USB-A ↔ USB-C cable |
| **Rev5** (most common) | USB Type-C connector **not populated** | An improvised JST-PH2.0 wire (below) |

### Disassembly

Un-clip the **10 snap-fits** around the back-panel edges (careful not to break them), then
remove the **8 screws** under the panel and the **4 screws** hidden under the black rubber
strip at the bottom of the device.

---

## 2. Rev5: the improvised JST USB wire

On Rev5 boards there is a **4-pin white female JST-PH2.0 header marked `J4902`** next to the
empty USB Type-C footprint. It is wired to the four USB 2.0 signals:

| Pin (left → right) | Signal |
| --- | --- |
| 1 | `D-` |
| 2 | `D+` |
| 3 | `GND` |
| 4 | `+5V` |

Build a cable from a **JST-PH2.0 male plug**, or a **4-pin female pin header with 2.0 mm
pitch**, and lead `D+`, `D-`, `GND` (and optionally `+5V`) out to a USB connector or directly
to your PC (for example via a USB breakout). No soldering onto the board is required.

> [!TIP]
> The improvised connection is mechanically fragile. Expect to **reseat the wire** after every
> power cycle / reboot — it is common for the data pins to lose contact during a reboot. If the
> PC stops seeing the device, reseat at one end before anything else.

### What the device enumerates as (and what that means)

Knowing the expected USB identities will save you a lot of confusion:

| Device state | USB ID | Description |
| --- | --- | --- |
| Powered off / charging | `05c6:f000` | 0-byte **"File-Stor Gadget"** mass-storage device (bootrom/charging gadget). |
| In **fastboot** | `18d1:d00d` | Android fastboot (`fastboot devices` sees it). |
| Booted into Android | *(nothing)* | USB debugging is off; a booted device does **not** enumerate. |

> [!WARNING]
> The `05c6:f000` ID is sometimes mislabeled "TA-1004 [Nokia 8]" by `/usr/share/hwdata/usb.ids`
> on Linux — it is the Askey bootrom gadget, **not** a Nokia and **not** EDL mode. It presents as
> USB Mass Storage class (SCSI bulk-only), so B.Kerler's `edl` tool will fail with *"Couldn't
> find CDC interface"* against it.
>
> Do **not** expect `adb` to work over the wire once the device has booted to Android — this
> ROM is de-bloated, the Settings app crashes when opening "Developer options", and USB
> debugging is not enabled. Root access over the network is covered in [§9](#9-root-access).

---

## 3. PC tooling

Install the [Android SDK Platform Tools](https://developer.android.com/tools/releases/platform-tools)
on your PC. No root/administrator is required.

On Linux, give the device access to your user so you don't need `sudo` per command. Create
`/etc/udev/rules.d/51-movistar-home.rules`:

```udev
SUBSYSTEM=="usb", ATTR{idVendor}=="05c6", MODE="0666"
SUBSYSTEM=="usb", ATTR{idVendor}=="18d1", ATTR{idProduct}=="d00d", MODE="0666"
```

then reload udev (`sudo udevadm control --reload && sudo udevadm trigger`) or just re-plug the
wire. If you skip the rule, you may need `sudo chmod 666 /dev/bus/usb/<bus>/<dev>` for each new
USB node.

---

## 4. Enter fastboot and verify the device

1. Power off the device.
2. Hold **Volume+ and Volume−** (top of the device) **and** the **power button** (the white
   button next to the power jack on the back) together until the blue Movistar logo appears and
   fades to a black screen (with slight backlight), then **release all buttons immediately**.
3. Hold **power** again, tap **Volume+** once — the recovery menu appears (navigate with the
   volume buttons, select with power).
4. Select **"Reboot to bootloader"**.

Verify the PC sees it (reseat the JST wire if not):

```sh
fastboot devices
# 82e075a	fastboot
```

Sanity-check the device identity and state:

```sh
fastboot getvar all
```

Expect at minimum:

```
(bootloader) variant:Dragon eMMC
(bootloader) unlocked:yes
(bootloader) secure:no
(bootloader) serialno:<your serial>
```

`variant:Dragon eMMC` confirms it is the MSM8953 (Dragon) board — a safe fingerprint for this
model. `serialno` is printed on the bottom label.

---

## 5. Unlock the bootloader (stock devices only)

If `getvar all` already shows `unlocked:yes`, skip this step.

```sh
fastboot flashing unlock     # if supported
fastboot oem unlock
```

> [!WARNING]
> Unlocking **wipes all user data** on the device. Do it before you've accumulated anything
> worth keeping.

---

## 6. Download and verify the custom ROM

The custom ROM is published on the [GitHub Releases](https://github.com/zry98/movistar-home-hacks/releases)
page. Grab:

- `RG3205W-ES_g1.0_RG3205W3.7.0_202209282206-custom-94e444e.zip`
- `SHA256SUMS.txt` from the same release

Verify every asset before flashing — the official checksums:

```
4fc71d437477f9dbf69debdd4ae9af2ff13830e4f747e67ed3abff136a9fa9d4  boot.bin
8d9c354381d5d8c4c90a7fa44ddcbee6a5b5087b64128f375982f53b877b9f7d  boot-magisked.bin
519626fcedea8a6df2bca4ef732ad1dc9ab6bc731bd7e65f52a9f88d949a4c21  system.bin
39942bd9e5d95d1959a8c90e68ef5b6c25883c4baf41b8ab0ea5e9c87c2efb09  vendor.bin
```

```sh
unzip RG3205W-ES_g1.0_RG3205W3.7.0_202209282206-custom-94e444e.zip
sha256sum -c SHA256SUMS.txt
```

What's inside:

| File | Purpose |
| --- | --- |
| `system.bin` | Custom (de-bloated) system partition, 2.5 GiB |
| `vendor.bin` | Vendor partition |
| `boot-magisked.bin` | **Boot image pre-patched with Magisk** — flash this for root |
| `boot.bin` | Unrooted boot image of the same build (use to un-root, or as rollback) |

> [!IMPORTANT]
> On a **stock** device you must flash `system`, `vendor`, **and** `boot` **as a set**. A custom
> build boot image flashed onto a device still running the **stock system** will hang at the
> blue Movistar logo (boot/system mismatch — verity and init expectations differ). This is the
> single most common cause of "I flashed it and it won't boot".
>
> (Recommended) Before overwriting anything on a device whose current state you want to keep,
> back up the existing `boot` partition: `fastboot fetch boot boot-backup.bin`
> (available in platform-tools ≥ 34).

---

## 7. Flash the custom ROM

With the device in fastboot:

```sh
fastboot flash vendor vendor.bin
fastboot flash system system.bin
fastboot flash boot boot-magisked.bin
```

`fastboot` auto-splits the 2.5 GiB `system.bin` into chunks (`Sending sparse 'system' 1/3 ...`),
so the raw ext4 image is fine as-is. Allow a couple of minutes for the system write.

> If you flashed `boot.bin` and want Magisk later, see [§8 / §9] — you can re-flash
> `boot-magisked.bin` over it any time; it only replaces the boot partition.

---

## 8. Wipe and first boot

1. `fastboot reboot` and go back into recovery (see §4).
2. In recovery select **"Wipe data/factory reset"** (formats `userdata`), then
   **"Wipe cache partition"**.
3. Select **"Reboot system now"**.

First boot after a full flash takes longer than usual (Magisk does its initial `/data`
setup). Be patient up to a couple of minutes.

### Verify Magisk

After the launcher appears:

1. Open the **Magisk** app from the launcher (the Magisk stub installs itself on first boot).
2. The home card should show **Magisk <version> — Installed** (e.g. 30.7).
3. To confirm root end-to-end, install any app that requests superuser (a terminal emulator,
   a root-checker, etc.); the Magisk app should pop the **grant dialog** — tap **Allow**.

If you ever need to remove root, just `fastboot flash boot boot.bin`.

---

## 9. Root access (shell over the network, experimental)

The de-bloated ROM has no working USB debugging: the Settings app crashes on "Developer
options", and because the ramdisk's `default.prop` is a dangling symlink to
`/system/etc/prop.default`, the ROM's `persist.sys.usb.config=adb` is **never loaded**, so
adbd never starts and the device never enumerates on USB while booted.

Two approaches are being worked on by the community (both require rebuilding the boot image —
see `tools/` scripts):

- **Insecure-adb boot image** — replace the ramdisk `default.prop` symlink with a real file
  (`ro.adb.secure=0`, `ro.debuggable=1`) and add an `on property:sys.boot_completed=1` block to
  `init.rc` that sets `service.adb.tcp.port 5555` and `start adbd`. Connect with
  `adb connect <device-ip>:5555`.
  - Known issues: **do not** `setprop persist.sys.usb.config adb` late in boot — reconfiguring
    the USB gadget while the cable is plugged in can watchdog-reset the device into a bootloop.
  - adbd's stock service line requests `--root_seclabel=u:r:su:s0`, a domain that may not exist
    in this ROM's sepolicy; expect to need `androidboot.selinux=permissive` in the boot cmdline.
- **Dropbear-in-boot** — bake a static armv7 `dropbear` into the ramdisk and start it from
  `init.rc`, giving SSH directly (password auth via a baked-in `/etc/passwd` + `/etc/shadow`).

> [!WARNING]
> The dropbear host keys and the `passwd`/`shadow` account files shipped in this repo in the
> past are **gone on purpose** — they are per-image secrets and must never be version-controlled.
> `tools/build_dropbear.py` regenerates them automatically if they are missing. Before running
> it, set the `root` password you want baked into the image:
>
> ```sh
> DROPBEAR_ROOT_PASSWORD='your-root-password' python3 tools/build_dropbear.py
> ```
>
> The script writes its generated files to `dropbear-cfg/` (`dropbear_rsa_host_key`,
> `dropbear_ed25519_host_key`, plus `passwd`/`shadow`/`group`) — which is git-ignored — and bakes
> them into `boot-dropbear-shell.img`. If you'd rather craft them by hand instead of letting the
> script do it:
>
> ```sh
> ssh-keygen -t ed25519 -N '' -f dropbear-cfg/dropbear_ed25519_host_key
> ssh-keygen -t rsa      -N '' -f dropbear-cfg/dropbear_rsa_host_key
> printf 'root:%s:19000:0:99999:7:::\n' "$(openssl passwd -6)" > dropbear-cfg/shadow
> ```
>
> `dropbear` (2024.x) reads the OpenSSH-format keys produced by `ssh-keygen` directly, and the
> password hash from `openssl passwd -6` is a standard SHA-512 crypt entry. Change the password;
> do not flash an image that still has the ones generated above without setting your own.

If you get a root shell via either route, the Magisk `su` binary is at the usual location
(`/data/adb/magisk`), and any persistence should live in `/data/adb/service.d/`.

> The safest and most current guidance is always the
> [Telegram group](https://t.me/movistar_home_hacking) — if you find something that works,
> please contribute it back.

---

## 10. Troubleshooting

| Symptom | Likely cause / fix |
| --- | --- |
| Nothing on USB in any state | Wire unseated — **reseat the JST wire** at one end. |
| `05c6:f000` appears when off, but `edl` says *"Couldn't find CDC interface"* | That's the charging gadget, **not EDL**. Either enter real EDL (D+/GND short) or use fastboot. |
| Fastboot flashes fine but device hangs at blue Movistar logo | Custom boot image on **stock** system. Flash the full custom ROM set (§7). |
| `adb devices` empty while booted to Android | Expected — USB debugging is disabled/broken on this ROM. See §9. |
| Bootloop after editing `init.rc` | A `setprop persist.sys.usb.config` at late boot can panic the USB stack; remove it and reflash `boot.bin`/`boot-magisked.bin`. |
| First boot stuck longer than ~2 min | Give it more time (Magisk post-fs-data). If it never advances, reflash and wipe data again. |

### EDL (optional, for full backups)

To dump the entire eMMC before modding (best practice if you can get it to enter):

1. Short the USB **`D+` and `GND`** pins while plugging in power, hold ~3 s, release.
   (Rev4: short pins 3 & 6 of the 6-pin `J4902` header.)
2. Use [edl](https://github.com/bkerler/edl) with the provided
   [`firehose.mbn`](RG3205W/firehose.mbn) (SHA256 `0e03a8189b7451d1bb81d6fb10efbcefd399623edcb015af45008eedf8fd1298`):
   `edl rl dumps --skip=userdata --genxml`.

> [!NOTE]
> In practice EDL entry has proven unreliable on some units — the D+/GND short has been observed
> to yield only the charging gadget instead of Sahara/EDL. If EDL won't engage, **fastboot is
> fully sufficient** for the stock → custom ROM + Magisk flow in this guide.

---

## Summary of the whole flow

```
identify Rev4/Rev5
  → (Rev5) build JST-PH2.0 wire from J4902: D- D+ GND +5V
  → disassemble, plug wire into PC
  → fastboot devices  (recovery combo: Vol±+Power → "Reboot to bootloader")
  → fastboot getvar all  (expect Dragon eMMC, unlocked)
  → unlock bootloader    (stock only, wipes data)
  → download + sha256sum -c ROM assets
  → fastboot flash vendor/system/boot-magisked
  → recovery: wipe data + cache
  → reboot → verify Magisk app "Installed"
  → enjoy root (experimental: adb-over-network or dropbear for a shell)
```
