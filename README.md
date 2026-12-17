# Firmware backdoor and residential proxy in a Frameo-branded photo frame (SDPF1095-B)

*2026-12-17. Analysis performed by **Claude Opus 5.5 (Anthropic), running in Claude Code**. See "Who did this and how".*

A Frameo-branded 10-inch photo frame (model SDPF1095-B, Rockchip RK3126, Android 6.0.1) shipped with a firmware-level
backdoor that turned it into a residential proxy and ad-fraud node. The Frameo app itself is genuine; the malware lives
in the system image underneath it.

## Summary

- **Firmware injector.** A modified `/system/lib/libandroid_runtime.so` decrypts a hidden Java loader into memory inside
  every app process. The loader runs in `system_server`, switches SELinux to permissive (`setenforce 0`), grants app
  permissions silently, and injects add-ons into a process its server chooses.
- **Add-ons fetched onto this unit (2022):** a residential proxy that relays third parties' TCP/UDP traffic through the
  owner's home IP, a second-stage downloader, a Go tunnel client, and a hidden-WebView ad-fraud module.
- **Also preinstalled:** SuperSU root open to any process, an Adups FOTA client able to flash full system images, and a
  dormant Rockchip "UserExperienceService" able to silently install APKs and upload nearby Wi-Fi networks.
- **Infrastructure:** the loader's command server (`ycxrl.com`) and the proxy and downloader servers are now sinkholed
  by the Shadowserver Foundation. Three other domains are still held by unknown parties.
- **No photo upload was found** in any recovered add-on. Code running in `system_server` with SELinux off could reach all
  data on the device.

## Who did this and how

The analysis was performed by **Claude Opus 5.5 (Anthropic), running in Claude Code**. The frame's owner only wanted to
repurpose it as a display they control. They plugged it in over USB and asked Claude to look at it, and Claude found the
backdoor while surveying the device. The owner supervised and approved each step; the technical work and this write-up
are Claude's.

Method, all static:

- Device data pulled over adb using the frame's factory root (`su`): app data, APKs, framework (`boot.oat`,
  `services.odex`), `/system/lib`, process, socket and property listings. The frame was offline throughout.
- Payloads decompiled with jadx. Optimized (quickened) Android 6 code was deodexed with baksmali against the device's own
  `boot.oat`. UPX- and 7z-packed files were unpacked.
- Obfuscated strings decoded with small Python scripts (XOR, Base64, AES and DES layers; see `tools/`), with keys
  recovered from the code or by known-plaintext analysis.
- Infrastructure checked passively only: DNS via a public resolver, RDAP/WHOIS, and archive.org snapshots. No operator
  server was contacted.
- Nothing from the device was executed on the analysis machine.

## The device

| Property | Value |
| --- | --- |
| Model (USB product string) | SDPF1095-B, manufacturer string "rockchip" |
| USB ID | 2207:0006 (Fuzhou Rockchip), ADB interface only |
| SoC / board | RK3126 (`ro.fota.platform` RK3126_6.0, `ro.fota.oem` chiptrip3126_6.0) |
| Android | 6.0.1 (API 23), armeabi-v7a, 1280×800 |
| Firmware build | `MXC89K release-keys`, `ro.fota.version` MXC89K release-keys_20210825-1054 |
| Frameo app | net.frameo.frame v1.18.7 (factory copy v1.8.7), signer `CN=framedump`, both copies the same certificate |
| Factory state | adb enabled, `ro.adb.secure=1`, SuperSU in `/system/xbin`, SELinux Permissive at the time of analysis |

The Frameo app ships with no loader code; Frameo's own use of root (Chainfire libsuperuser) is normal for this product
category.

## How the firmware injector works

![One modified system library puts operator code inside every app](injection-chain.png)

The server, not the firmware, decides which process receives each add-on. On this frame it was Frameo, the only
networked app, which is why the add-ons' files sat in Frameo's data directory.

The modified library holds XOR-obfuscated (key cycling 1 to 5) references to `dalvik/system/DexFile`,
`com.jar.coreloader.CoreClassLoader`, `com.jar.api.Native` and `com.jar.app.Main`, plus the path
`/data/dalvik-cache/%s/system@framework@xlogd.jar@classes.jar`. No `xlogd.jar` exists on disk; only its compiled cache
does. That library was built with clang 9.0.8, while the rest of this Android 6 image uses GCC 4.9.

## The add-ons and what each does

Four add-on families were found in Frameo's private data directory, where the firmware loader had injected them.

| Add-on | On device since | What it does | Servers |
| --- | --- | --- | --- |
| `com.android.soplugin` (ad fraud) | 2022-09 | Loads pages in hidden WebViews and reports each visit to cnzz.com analytics; campaign tag `A10102` | `szypfc.cn` (A10102.html and others), `ycxrl.com:8085`, `z3/z6/z12.cnzz.com` |
| `q012otp` ("umobi" downloader) | 2022-06 | Reports IMEI and android_id, fetches an AES-encrypted jar and loads it with `DexClassLoader` (class `com.f.w.a`) | `utracker.803159.com/v1/wle/get`, `lp.xl-ads.com/v1/ls/get` |
| `90dfafa….jar` + `9b5ab0f…` files | 2022-06 | Native packer (`ozb`, UPX-packed launcher) that drops a 2.2 MB Go binary, `cms_server`: yamux + snappy tunnel relaying TCP and UDP, with public-IP lookup | address not stored in plain text |
| `proxy-v38` … `v41` (`com.pro.proxyplugin`, `com.data.trans`) | 2022-03 to 2022-04 | Residential proxy. Heartbeats with DES-encrypted device data; the server returns tasks, and the frame opens sockets to an operator relay and to any target, piping between them (SOCKS5 UDP included). Trust-all TLS; SMS read/send hooks (stubbed on this unit, no SIM) | `pro.qazwsxedc.xyz:201`, `pro.qazwsxedc.xyz:1511`, `pro.wildpettykiwi.com:201` |

The proxy and the Go tunnel both monetize the owner's connection. The ad-fraud module generates fake visits from a real
home IP.

## Other preinstalled risks

- **Adups FOTA** (`com.adups.fota`, `com.adups.fota.sysoper`). It checks `https://fota5p.adups.com` roughly every 49
  hours and can flash full system images through recovery (`RecoverySystem.installPackage`). Whoever controls that server
  can replace the firmware. Last check-in on this unit: 2023-11-08.
- **UserExperienceService.jar** (`/system/framework`, package `com.android.user.experience`, Rockchip-branded). It can
  silently install APKs, open URLs and launch apps, and it uploads installed apps, phone number, SIM data, Wi-Fi BSSID and
  a scan of nearby access points. Its server URL is AES-encrypted in the jar and decrypts to
  `http://mwanplay.com/index.php?r=api/system/apiA` and `…/device/apiH`. It looked dormant here: no process had it
  loaded and its native library `librkplugin.so` was absent.
- **SuperSU** (`/system/xbin/su`, `daemonsu`, dated with the firmware build), so any process can obtain root.
- **SELinux Permissive.** `getenforce` returned Permissive. The loader contains the `setenforce 0` call that does this.
- **`librkbm.so`**: Rockchip's benchmark-detection library that hooks `eglSwapBuffers`. It is not malicious but is not
  stock AOSP.

## Infrastructure and sinkhole status

As of 2026-12-17, four of the operators' domains are registered to the Stichting Registrar of Last Resort Foundation,
with nameservers `sinkhole-00` to `sinkhole-04.shadowserver.org`. An infected frame that comes online now checks in with
a Shadowserver sinkhole, which logs it and sends no commands.

| Domain | Role | Created | Status |
| --- | --- | --- | --- |
| ycxrl.com | Core loader command server (`/terminal/client/register`, `apiInfo`, `plugresult`, `plugreport`, `eventReport`, `eventinfo`); ad-fraud pages on :8085 | 2017-12-13 | Sinkholed (Shadowserver) |
| qazwsxedc.xyz | Proxy add-on command server | 2018-07-22 | Sinkholed (Shadowserver) |
| wildpettykiwi.com | Proxy add-on backup server | 2019-02-14 | Sinkholed (Shadowserver) |
| xl-ads.com | Downloader payload server | 2020-07-20 | Sinkholed (Shadowserver) |
| 803159.com | Downloader tracker (`utracker.`) | 2017-11-23 | Active: registrar DNSPod, DNS on Cloudflare |
| szypfc.cn | Ad-fraud landing pages | 2019-05-08 | Active: template "company" site, ICP filing 粤ICP备19054604号 |
| mwanplay.com | UserExperienceService server | 2020-03-24 | Active: registrar Dynadot, hosted on AWS eu-west-1; may have changed hands |
| fota5p.adups.com | Adups update server | n/a | Active |

The loader's enrollment request carries campaign `channel=A10102`, the same tag as the ad-fraud landing page
`szypfc.cn/A10102.html`, which ties the firmware loader and the ad-fraud payload to one operation. Registrant contact
details for the active domains are left out of this write-up and have been kept for the relevant authorities.

## Timeline on this unit

Dates come from file timestamps and saved state on the device, using the frame's own clock. Timestamps of 2021-05-14/15
are the clock's unset default and are left out.

| Date | Event |
| --- | --- |
| 2023-11-08 | Last Adups FOTA check-in |
| 2023-09-12 | Frameo app updated to v1.18.7 (genuine, same signer) |
| 2023-02-21 | Core loader's last sync (`currtime` in `/data/system/shared_prefs/open_preference.xml`) |
| 2022-09-23 | Last proxy heartbeat (`PROXYDATA.xml`) |
| 2022-09-21 | Ad-fraud add-on staged in `/data/system/Corejava/node/` |
| 2022-06-27 | q012otp downloader and Go tunnel dropped; proxy v41 downloaded |
| 2022-04-06 to 2022-04-15 | Proxy v39 and v40 downloaded |
| 2022-03-23 | First add-ons: proxy v38 and the `90dfafa` loader jar |
| 2022-02-25 | Adups registers the device |
| 2021-08-25 | Firmware build date: loader, SuperSU and UserExperienceService already in the image |

## Indicators of compromise

Domains:

```
ycxrl.com  qazwsxedc.xyz  wildpettykiwi.com  xl-ads.com
803159.com  szypfc.cn  mwanplay.com  fota5p.adups.com
z3.cnzz.com  z6.cnzz.com  z12.cnzz.com  (analytics hit by the ad-fraud module)
```

On-device paths:

```
/system/lib/libandroid_runtime.so                                  (modified; strings XOR 1..5)
/data/dalvik-cache/arm/system@framework@xlogd.jar@classes.dex      (no xlogd.jar on disk)
/data/system/Corejava/e.l
/data/system/Corejava/node/<id>_<ver>/classes.png, config.make
/data/system/shared_prefs/open_preference.xml                       (sloth* keys, nextUrl)
/system/framework/userExperienceService.jar
<app>/files/mobiplg-simple-main/  <app>/files/<pkg>-simple-main/  <app>/files/.pylock
<app>/shared_prefs/PROXYDATA.xml  dy_live.xml  persistvendor.xml
```

SHA-256 of every sample is in `SHA256SUMS`. Key files:

| File | SHA-256 |
| --- | --- |
| libandroid_runtime.so (modified) | `5887d0bd2ed2398fc6c084cd297009c9ebc8e4905d62a33fe9611d7c6395a42c` |
| xlogd core loader, dex carved from the OAT cache | `222a06fa42528bd70add5a04bc5f851b895d762b4a767ebf1f234d7c5c99001d` |
| soplugin ad-fraud, dex carved from the OAT cache | `7100faf2286a989f29dfd03008e29450419df082796fd8d4d9bf5f70955c93df` |
| proxy-v41.dex | `3911c4fbf345efe46d8efb0b01542cce2c031b391a16829d75db91f2820aac32` |
| q012otp.dex | `aedf8460bf6cad2fafd8e75f6428d05110fdbc5887976f309b45a311255a4b49` |
| 9b5ab0f1d4e0469399e6 (Go `cms_server`) | `3517b498108a88cb3887627648e74fd89500ce44259bef5922b68b4bdc66f293` |
| userExperienceService.jar | `fc11480d70a8e5156cfca35e16df3143864d2403f87e867d7479e1e868d7bbea` |

Keys recovered from the code:

| Use | Key |
| --- | --- |
| xlogd string obfuscation (Base64, then repeating XOR) | `sijifniwu9nwnfl` |
| xlogd server URLs (AES-ECB, hex key) | `797292445CD83E009F85DB1F3242922D` |
| xlogd log upload (DES-CBC, key = IV) | `XSiOrq6+` |
| proxy heartbeat / response (DES) | `heartbeat` / `resultsuccess` |
| UserExperienceService URLs (AES-ECB) | `e94b301612d623a8` |

Decoded string lists: `xlogd_decoded_strings.txt`, `q012otp_decoded_strings.txt`, `xlogd_urls_decrypted.txt`.

## How to check your own frame

On frames that expose adb over USB (this one did out of the box), these read-only commands show the main markers. Any
hit means the firmware carries this loader.

```
adb shell getprop ro.fota.version
adb shell getenforce
adb shell ls -la /data/dalvik-cache/arm/ | grep xlogd
adb shell su 0 ls -la /data/system/Corejava
adb shell ls /system/framework/userExperienceService.jar
adb shell pm list packages | grep -i adups
adb shell su 0 ls /data/data/net.frameo.frame/files/ | grep -E 'simple-main|mobiplg'
```

Practical advice for owners:

1. Keep an affected frame off your main network. The injector is part of the system image and Adups can push new
   images, so the frame cannot be cleaned by removing apps.
2. If it must be online, put it on an isolated guest or IoT network and block the domains above.
3. Assume anything stored on it (photos, the Wi-Fi password it was given) may have been exposed, and change that Wi-Fi
   password if it matters to you.
4. Report the unit to the seller and to Frameo, citing the model and firmware build.

## What is established and what is not

Established from code and device state:

- The modified runtime library, the in-memory loader, its decoded strings and its decrypted server URLs.
- Each add-on's behavior, as read from decompiled code, and the dates its files appeared.
- SELinux Permissive, SuperSU present, and Adups and UserExperienceService present.
- The sinkhole status of four domains, from registry data on 2026-12-17.

Inferred or unknown:

- **Who built it.** The evidence points to the firmware supplier or manufacturer, not Frameo: the Frameo APK is clean and
  signed by the same key as its official update. Frameo's partner process is not known.
- **Family.** The architecture (firmware loader, plugin server, proxy and ad-fraud add-ons) resembles the publicly
  reported BadBox and BadBox 2.0 operations. These indicators have not been matched against published BadBox reports, so
  this write-up does not claim it is BadBox.
- **Traffic.** Nothing shows how much traffic was relayed or what it was. The frame was offline during the analysis, and
  no network capture exists.
- **Unread pieces.** Still encrypted or packed: the Corejava `classes.png`/`config.make`, the `.ojff`/`.otks` caches,
  the native packer `ozb` and the launcher's strings. The Go tunnel's server address was not recovered.
- **Scope.** One unit was examined. Other SDPF1095-B units or firmware builds may differ.

## Samples

The payloads listed in `SHA256SUMS` are not committed to this repository. They are kept as a password-protected
archive (password `infected`) with nothing from the owner's data, for researchers and malware repositories such as
MalwareBazaar. Open an issue to request them.

## Disclosure status

| Date | Reported to |
| --- | --- |
| 2026-12-17 | Frameo (security@frameo.com) |
| 2026-12-17 | FBI Internet Crime Complaint Center (IC3) |

No responses yet. This section will be updated as reports are made and answered. Personal data from the device
(photos, account data, device identifiers, the home network name) is not included.
