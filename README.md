# Redmi 13 HyperOS Debloater

**Version:** 7.2\
**Platforms:** Linux distributions and Windows 10/11 (with Python 3 and ADB installed)\
**Device connection:** Android Debug Bridge (ADB)\
**Root required:** No

A Python/ADB toolkit for inspecting packages, disabling selected
optional apps, keeping APK backups, restoring recorded changes, and
collecting device diagnostics on Xiaomi Redmi 13 / HyperOS.

> **Important:** This project uses Android's standard `pm disable-user`
> command. It does not uninstall APKs, erase app data, unlock the
> bootloader, or require root. HyperOS may refuse to disable protected
> system packages. Compatibility and available packages vary by device
> and firmware.

The Python application is intended to run on multiple desktop operating systems. The code is not tied to one Linux distribution or package manager. Version 7.2 also includes Windows ADB executable detection and an x64 Windows Platform Tools download path; Windows still needs real-device testing.

---

## Contents

-   [Features](#features)
-   [Requirements](#requirements)
-   [Setup and launch](#setup-and-launch)
-   [Main menu: every action
    explained](#main-menu-every-action-explained)
-   [Backup manager submenu](#backup-manager-submenu)
-   [What gets backed up](#what-gets-backed-up)
-   [Safety and limitations](#safety-and-limitations)
-   [Project data and generated
    reports](#project-data-and-generated-reports)
-   [Troubleshooting](#troubleshooting)

---

## Features

-   Conservative one-step debloat profile.
-   Custom selection of optional packages.
-   Read-only package scanner and dry-run preview.
-   Package information reports.
-   APK backup creation and integrity verification.
-   Restore of app states and settings recorded by the toolkit.
-   Best-effort recovery of currently disabled packages.
-   CPU, memory, storage, battery and process diagnostics.
-   Package inventory export.
-   Reversible animation-scale profile.
-   Optional Android standby-bucket restrictions for selected user apps.
-   Local logs and timestamped reports.

## Platform support

The toolkit is written in Python and uses ADB for all Android-device operations. It does not depend on a Linux distribution-specific package manager or Linux desktop environment.

| Host operating system | Support | ADB requirement |
|---|---|---|
| Linux (any distribution) | Supported when Python 3 and ADB are available | Install the Android Platform Tools package for your distribution or put `adb` on `PATH`. |
| Windows 10 / Windows 11 (x64) | Supported; Windows execution still needs community/maintainer verification | The v7.2 script can download Google's Windows Platform Tools automatically, or use `adb.exe` on `PATH`. |
| macOS | Not currently documented or tested | A compatible ADB installation may work, but is not part of the documented support matrix. |

**ADB bootstrap note:** Version 7.2 can automatically download Google's official Platform Tools archive on x86-64 Linux and x64 Windows. On other Linux CPU architectures, install the matching architecture's ADB package and make `adb` available on `PATH`. Existing system ADB installations are preferred on every supported platform.

## Requirements

- Python 3.9 or newer recommended.
- Android SDK Platform Tools (ADB).
- USB debugging enabled on the Android device.
- The device authorized for USB debugging on the computer.
- A USB cable capable of data transfer.
- A terminal (Linux) or PowerShell / Windows Terminal (Windows).

The script first looks for `adb` in the system `PATH`, then for a script-local ADB executable (`adb` on Linux or `adb.exe` on Windows). If neither is available, v7.2 can download the official x86-64 Linux or x64 Windows Platform Tools archive. Other Linux architectures should use their distribution's ADB package.

## Setup and launch

### Linux

Install Python 3 and Android Platform Tools using your distribution's package manager. Package names differ between distributions. If ADB is already installed and available on `PATH`, no additional ADB setup is needed. On x86-64 Linux, v7.2 can also download Google's official Platform Tools automatically when ADB is missing.

From the project directory:

```bash
cd ~/Projects/XiaomiDebloatTool
python3 Redmi_13_HyperOS_Debloat_v7.2.py
```

### Windows 10 / Windows 11

1. Install Python 3 from [python.org](https://www.python.org/downloads/windows/). During setup, enable **Add Python to PATH**.
2. Download Google's [Android SDK Platform Tools for Windows](https://developer.android.com/tools/releases/platform-tools).
3. Extract the ZIP, for example to `C:\platform-tools`.
4. Add that folder to your Windows `PATH`, or open PowerShell in the extracted folder.
5. Verify that both commands work:

```powershell
python --version
adb version
```

6. Open PowerShell in the cloned project directory and run:

```powershell
py .\Redmi_13_HyperOS_Debloat_v7.2.py
```

If the `py` launcher is unavailable, use:

```powershell
python .\Redmi_13_HyperOS_Debloat_v7.2.py
```

### Authorize the Android device

On the phone, enable **Developer options** and **USB debugging**, connect the USB cable, then run:

```bash
adb devices
```

Unlock the phone and accept the **Allow USB debugging** prompt. The device should appear with the status `device`, not `unauthorized`.

At startup, the toolkit checks ADB connectivity and displays the status of required APK backups before opening the menu.

## Tested devices

The following device has been exercised during development. This is a maintainer-reported successful-use entry, not a guarantee that every menu function works on every firmware revision.

| Device | Software | Test status |
|---|---|---|
| Xiaomi Redmi 13 | HyperOS; exact model variant, region and build number not recorded in this README | Successfully used during development for ADB connection, package inventory and package-management workflow |

No other phone model is currently listed as successfully tested. Reports from additional devices are welcome; include the exact model number, region, Android version and HyperOS build when submitting compatibility feedback.

---

## Main menu: every action explained

The following descriptions match the numbered menu in v7.2.

### DEBLOAT & PACKAGE INTELLIGENCE

#### `[1] Instant Debloat`

Runs the conservative preset.

It: 1. Checks whether the required Xiaomi and other non-system APK
backups are complete and valid; creates or updates them if needed. 2.
Lists the optional Xiaomi and explicitly selected third-party apps found
by the preset. 3. Excludes protected packages and unknown downloaded
apps. 4. Requests the exact confirmation word `INSTANT` before
proceeding. 5. Attempts to disable selected packages with standard
`pm disable-user`. 6. Clears Android's saved default digital-assistant
and voice-interaction selections. 7. Sets the HyperOS leftmost `-1` page
setting (`system/open_personal_assistant`) to `0`. 8. Runs Android ART
`speed-profile` compilation for installed apps.

The assistant and `-1` page changes are settings changes, not app
uninstalls. HyperOS may reject, ignore, or recreate some settings; the
script checks whether changes were applied.

ART compilation can take several minutes and temporarily increase CPU
usage, battery use and device temperature. It does not install,
uninstall, enable or disable apps.

#### `[2] Custom Debloat`

Shows eligible optional apps detected on the connected phone. The list
can include:

-   Apps the toolkit recognizes as optional personal/user apps.
-   Optional Xiaomi apps.
-   Additional non-system apps discovered from the device.
-   A small explicitly allowlisted set of optional Google system
    components, where present.

Choose package numbers separated by commas, for example:

``` text
1,3,5
```

The toolkit displays the selected apps and requires the exact
confirmation word `DEBLOAT`.

It uses standard `pm disable-user` and verifies the resulting package
state. It does not uninstall apps or erase their data. Protected apps
and most Android system packages are excluded. HyperOS may refuse some
otherwise selectable packages.

#### `[3] Smart Package Scanner`

Performs a read-only scan of installed packages and groups them into:

-   Protected / critical.
-   Google optional system components.
-   Xiaomi / OEM components.
-   Third-party / user apps.
-   Other Android system components.

It reports enabled/disabled state and saves a timestamped text report.
It does not change package states.

Classification is heuristic. Android's `-s` and `-3` package-list flags
and package naming do not always prove an app's purpose or origin.

#### `[4] Dry Run / Preview`

Previews which optional packages would be considered for disabling.

-   Select package numbers or press Enter to preview all candidates.
-   Shows whether each package would be considered for standard disable,
    skipped by the system-package guard, or blocked by the
    protected-package list.
-   Checks whether required APK backups are ready.

**No package state or Android setting is changed by this action.**

#### `[5] Package Information`

Enter an exact installed package name, such as:

``` text
com.android.chrome
```

The toolkit collects: - APK installation paths. - Installer
information. - The package's `dumpsys package` output.

It prints a bounded excerpt and saves the full package report. This is a
read-only inspection.

### RESTORE & BACKUPS

#### `[6] Restore`

Restores changes recorded by this toolkit. It asks for the exact
confirmation word `RESTORE`.

The restore pass attempts to:

1.  Re-enable packages recorded as disabled by this toolkit.
2.  Restore saved animation scales.
3.  Restore saved standby buckets.
4.  Restore saved digital-assistant and voice-interaction settings.
5.  Restore the original saved HyperOS `-1` page setting.

Failed app or setting restores remain available for another attempt
where supported.

**Restore does not reinstall uninstalled apps, restore private app data,
recover deleted files, or factory-reset the phone.**

#### `[7] Advanced Restore Manager`

Compares: - Packages recorded in the toolkit's `backup.json`. - Packages
currently reported as disabled by Android. - Whether an APK backup is
present for a package.

It distinguishes packages disabled by this toolkit from packages that
are disabled but were not recorded by it. It can retry the normal
restore operation for toolkit-recorded packages after the user types
`RESTORE`.

APK backup presence is informational; an installed package does not need
an APK backup merely to be enabled again.

#### `[8] Revert Bloat`

Runs a broader, best-effort recovery operation.

After the exact confirmation word `REVERT ALL`, it: - Queries **all
packages currently reported disabled** on the phone. - Attempts to
enable those packages for Android user 0. - Reports successes and
failures. - Cleans stale toolkit restore records. - Restores saved
digital-assistant settings. - Restores the saved HyperOS `-1` page
setting. - Runs ART speed-profile compilation again.

**Important distinction:** Unlike the normal Restore action, Revert
Bloat considers every currently disabled package it can see, including
packages that may have been disabled manually or by another tool. Review
the list carefully before confirming. HyperOS may refuse to enable
protected components. This is best-effort recovery, not a guarantee that
every package can be restored.

#### `[9] APK Backup Manager`

Opens a submenu with these choices:

  --------------------
  Submenu option                                        Action
  ----------------------------------------------------- -----------------------------------
  `[1] Verify required APK backups`                     Checks Xiaomi and other non-system
                                                        APK backup coverage.

  `[2] Verify all backups`                              Also checks optional
                                                        personal/downloaded app backups.

  `[3] Create/update required APK backups`              Creates or updates required APK
                                                        backups after confirmation.

  `[4] Create/update backups including personal apps`   Includes optional
                                                        personal/downloaded app APKs after
                                                        confirmation.

  `[0] Return`                                          Returns to the main menu without
                                                        making a backup change.
  --------------------

Backup creation requires typing `BACKUP`. Existing backup files are not
intentionally deleted or overwritten by the manager. Backup verification
checks file presence and integrity, including cached SHA-256
verification.

### DEVICE & PERFORMANCE

#### `[10] Performance Analyzer`

Collects a read-only, point-in-time snapshot of: - Device model and
Android version. - CPU process snapshot (`top`). - Memory information. -
`/data` storage usage. - Battery information. - Power information.

It prints selected memory, storage and battery summaries and saves a
timestamped report under the reports directory.

This is a snapshot, not a continuous monitor, benchmark, or guaranteed
battery-health test.

#### `[11] Full Diagnostics`

Collects a more detailed report containing: - Device model, device
codename, Android version and build. - Memory and storage information. -
CPU and top processes. - App memory summary. - Battery information. -
Display refresh-rate setting.

The report is saved with a timestamp. A short memory summary is also
printed.

#### `[12] Package Inventory`

Exports three package lists to the inventory text file:

-   All installed packages.
-   Packages returned by `pm list packages -3`.
-   Packages returned by `pm list packages -s`.

Android's `-3` classification does not necessarily mean the user
manually installed an app; some OEM-preloaded apps may be classified
this way.

#### `[13] Show Optional Apps`

Dynamically discovers and lists non-system / third-party app candidates
on the connected device. It shows package names and whether each
candidate is detected as installed.

This is an inspection action; it does not disable apps.

#### `[14] Animation Profile`

Saves the original animation-scale values if they have not already been
saved, then sets these Android global settings to `0.5`:

-   `window_animation_scale`
-   `transition_animation_scale`
-   `animator_duration_scale`

This makes interface animations shorter. It does not increase the
phone's hardware performance.

#### `[15] Restore Animations`

Restores the original animation-scale values saved by the toolkit. If no
original values were recorded, it leaves the settings unchanged.

#### `[16] Standby Bucket`

Lists eligible optional user apps and lets the user select apps to place
in Android's `restricted` standby bucket.

A restricted bucket can delay background work and notifications. Use it
only for apps where delayed background activity is acceptable. The
original bucket is saved before changing it.

#### `[17] Restore Standby Buckets`

Attempts to restore the saved standby bucket for each package changed
through the standby-bucket feature. Protected packages are skipped.

### `[0] Exit`

Closes the toolkit.

---

## What gets backed up

Before a real debloat operation, the toolkit requires verified APK
backups for:

-   Xiaomi factory / preinstalled apps it discovers.
-   Other eligible non-system apps it discovers.

Backing up personal/downloaded app APKs is optional and is offered
separately.

The backup contains APK files, not private app data. It does **not**
contain: - Accounts or passwords. - Login sessions. - Messages or
contacts stored inside apps. - Private app databases or settings. - A
complete phone image or firmware.

The toolkit's restore records and saved settings are stored separately
from APK files.

## Safety and limitations

-   No root access is required.
-   The toolkit uses standard ADB and Android Package Manager commands.
-   It does not use `pm uninstall`, forced component-state changes, or
    update rollback as part of its normal disable flow.
-   Protected packages are excluded.
-   Most Android system packages are skipped rather than force-disabled.
-   A package that HyperOS protects may remain enabled; the toolkit
    reports that instead of forcing the operation.
-   Disabling an app can affect features that depend on it. Review
    package names and descriptions before confirming.
-   APK backups are not a substitute for a full device backup.
-   Restore and Revert Bloat are best-effort. They cannot guarantee
    recovery from firmware restrictions or changes made outside the
    toolkit.
-   ART compilation may temporarily increase CPU load and temperature.

**Always review the selected package list before confirming a debloat or
recovery operation. Keep a separate copy of important personal data.**

## Project data and generated reports

The toolkit stores its local backup state, APK archives, logs, inventory
and reports in project-local data paths defined by the script. Keep
these files private and do not commit personal backups, device-specific
reports, or logs to a public repository.

Typical project data includes: - `backup.json` --- recorded disabled
packages and original settings. - APK backup directories --- copies of
application APK files. - `optimizer.log` --- toolkit operation log. -
Package inventory text file. - Timestamped diagnostic, performance and
package reports.

The exact directory names are defined by the script's path constants and
may differ between releases.

## Troubleshooting

### ADB reports `unauthorized`

1.  Unlock the phone.
2.  Accept the USB debugging authorization prompt.
3.  Run:

``` bash
adb kill-server
adb start-server
adb devices
```

### No device is detected

-   Check that the USB cable supports data.
-   Try another USB port.
-   Confirm USB debugging is enabled.
-   Check Linux distribution's USB device permissions and ADB installation.

### HyperOS refuses to disable a package

The toolkit may report a system-package skip or a HyperOS
`SecurityException`. This is intentional safety behavior. Do not bypass
the protection with force-disable or update rollback commands.

### A package remains disabled after Restore

Check its status with:

``` bash
adb shell pm list packages -d
```

Some protected packages may reject re-enabling through the shell. The
toolkit keeps failed recorded restores available for another attempt.

---

### Host compatibility status

- Linux: the Python code is distribution-independent. It can run on Linux distributions and CPU architectures that provide Python 3 and a compatible ADB executable on `PATH`; automatic ADB download is provided for x86-64 Linux.
- Windows: v7.2 recognizes `adb.exe` and can download Google's official Windows Platform Tools on x64 systems. Windows runtime testing is still needed.
- Existing system ADB installations are preferred over downloading a local copy.

## Contributing

Bug reports and improvements are welcome. When reporting an issue,
include: - Device model. - HyperOS / Android version. - Toolkit
version. - The exact menu action used. - Relevant sanitized log output.

Remove serial numbers, account information, personal paths and other
identifying details before posting logs publicly.

## Disclaimer

This is an independent community utility and is not affiliated with
Xiaomi, Google, or Android. Use it at your own risk. Package
availability, behavior and HyperOS restrictions vary by firmware version
and region.
