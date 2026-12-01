#!/usr/bin/env python3
"""
REDMI 13 HYPEROS DEBLOAT v7.2
Linux / Windows | ADB | No root

Conservative, reversible tools:
- Smart package scanner and package information viewer
- dry-run debloat preview (read-only)
- reversible app disable/restore, animation and standby-bucket profiles
- concise performance analyzer and full diagnostics
- APK backup verification and backup manager
- reports, logs and package inventory

No root, no APK uninstall, no bulk removal of Android system services.
"""

import json
import hashlib
import os
import platform
import shutil
import subprocess
import sys
import tempfile
import urllib.request
import zipfile
from datetime import datetime
from pathlib import Path


def ensure_adb_installed():
    """Find ADB on PATH, reuse a local copy, or download official tools.

    Existing ADB installations work across Linux and Windows. The optional
    downloader supports x86-64 Linux and Windows; other Linux architectures
    should use their distribution's ADB package.
    """
    global ADB_BIN

    system_adb = shutil.which("adb")
    if system_adb:
        ADB_BIN = Path(system_adb)
        print(f"[ADB] Using existing installation: {ADB_BIN}")
        return _verify_adb_binary()

    is_windows = platform.system().lower() == "windows"
    adb_name = "adb.exe" if is_windows else "adb"

    # Reuse a previously downloaded local copy first.
    local_adb = SCRIPT_DIR / "adb" / adb_name
    if local_adb.is_file():
        if not is_windows:
            try:
                local_adb.chmod(local_adb.stat().st_mode | 0o111)
            except OSError:
                pass
        ADB_BIN = local_adb
        print(f"[ADB] Using script-local Platform Tools: {ADB_BIN}")
        return _verify_adb_binary()

    system_name = platform.system().lower()
    machine = platform.machine().lower()
    if machine not in {"x86_64", "amd64"}:
        print(f"[ADB] Automatic Platform Tools download supports x86-64 Linux/Windows, not {machine}.")
        print("Install ADB for your operating system and CPU architecture, then add it to PATH.")
        return False

    if system_name == "windows":
        url = "https://dl.google.com/android/repository/platform-tools-latest-windows.zip"
        platform_label = "Windows"
    elif system_name == "linux":
        url = "https://dl.google.com/android/repository/platform-tools-latest-linux.zip"
        platform_label = "Linux"
    else:
        print(f"[ADB] Automatic download is not configured for {platform.system()}.")
        print("Install Android Platform Tools and make `adb` available on PATH.")
        return False

    zip_path = None
    extract_dir = SCRIPT_DIR / ".adb_extract_tmp"
    final_dir = SCRIPT_DIR / "adb"

    print("[ADB] ADB was not found.")
    print(f"[ADB] Downloading Google's official Android Platform Tools for {platform_label}...")

    try:
        fd, zip_name = tempfile.mkstemp(prefix="platform-tools-", suffix=".zip", dir=str(SCRIPT_DIR))
        os.close(fd)
        zip_path = Path(zip_name)

        request = urllib.request.Request(
            url,
            headers={"User-Agent": "Redmi13-HyperOS-Toolkit/7.2"}
        )
        with urllib.request.urlopen(request, timeout=45) as response, zip_path.open("wb") as target:
            total = response.headers.get("Content-Length")
            total = int(total) if total and total.isdigit() else None
            downloaded = 0
            while True:
                chunk = response.read(1024 * 1024)
                if not chunk:
                    break
                target.write(chunk)
                downloaded += len(chunk)
                if total:
                    percent = min(100, int(downloaded * 100 / total))
                    print(f"\r[ADB] Downloaded {downloaded / 1048576:.1f} MB ({percent}%)", end="", flush=True)
                else:
                    print(f"\r[ADB] Downloaded {downloaded / 1048576:.1f} MB", end="", flush=True)
        print()

        if not zipfile.is_zipfile(zip_path):
            raise RuntimeError("The downloaded file is not a valid ZIP archive.")

        if extract_dir.exists():
            shutil.rmtree(extract_dir)
        extract_dir.mkdir(parents=True)

        with zipfile.ZipFile(zip_path, "r") as archive:
            for member in archive.infolist():
                member_path = Path(member.filename)
                if member_path.is_absolute() or ".." in member_path.parts:
                    raise RuntimeError("Unsafe path found inside the Platform Tools archive.")
            archive.extractall(extract_dir)

        extracted_platform_tools = extract_dir / "platform-tools"
        downloaded_adb = extracted_platform_tools / adb_name
        if not downloaded_adb.is_file():
            raise RuntimeError(f"The ZIP did not contain platform-tools/{adb_name}.")

        if not is_windows:
            downloaded_adb.chmod(downloaded_adb.stat().st_mode | 0o111)

        # Replace an incomplete prior local copy only after the new binary is extracted.
        if final_dir.exists():
            shutil.rmtree(final_dir)
        extracted_platform_tools.rename(final_dir)

        ADB_BIN = final_dir / adb_name
        print(f"[OK] Platform Tools extracted to: {final_dir}")
        print(f"[OK] ADB executable: {ADB_BIN}")
        return _verify_adb_binary()

    except (OSError, urllib.error.URLError, zipfile.BadZipFile, RuntimeError, ValueError) as exc:
        print(f"\n[ADB DOWNLOAD ERROR] {exc}")
        print("Check your internet connection and run the script again.")
        return False
    finally:
        if zip_path and zip_path.exists():
            try:
                zip_path.unlink()
            except OSError:
                pass
        if extract_dir.exists():
            try:
                shutil.rmtree(extract_dir)
            except OSError:
                pass


def _verify_adb_binary():
    """Confirm that the selected ADB executable actually runs."""
    global ADB_BIN
    if not ADB_BIN or not ADB_BIN.is_file():
        print("[ADB ERROR] ADB executable does not exist.")
        return False
    try:
        if platform.system().lower() != "windows":
            ADB_BIN.chmod(ADB_BIN.stat().st_mode | 0o111)
        result = subprocess.run(
            [str(ADB_BIN), "version"],
            capture_output=True,
            text=True,
            timeout=15,
            check=False,
        )
        if result.returncode != 0:
            print("[ADB ERROR] ADB executable could not run.")
            print((result.stderr or result.stdout).strip())
            return False
        print("[OK] " + result.stdout.strip().splitlines()[0])
        return True
    except (OSError, subprocess.TimeoutExpired) as exc:
        print(f"[ADB ERROR] Could not execute ADB: {exc}")
        return False


# Keep every backup, log and report beside this script, inside ./backup/.
# This works regardless of the directory from which the script is launched.
SCRIPT_DIR = Path(__file__).resolve().parent
ADB_BIN = None  # Set at startup to system ADB or the downloaded ./adb/adb binary.
APP_DIR = SCRIPT_DIR / "backup"
APP_DIR.mkdir(parents=True, exist_ok=True)
BACKUP_FILE = APP_DIR / "backup.json"
LOG_FILE = APP_DIR / "optimizer.log"
BACKUP_VERIFY_CACHE_FILE = APP_DIR / ".backup_verify_cache.json"
INVENTORY_FILE = APP_DIR / "installed_packages.txt"
REPORT_DIR = APP_DIR / "reports"
APP_BACKUP_DIR = APP_DIR / "app_apk_backup"
XIAOMI_BACKUP_DIR = APP_DIR / "xiaomi_default_apk_backup"
USER_APK_BACKUP_DIR = APP_DIR / "user_apps_apk_backup"
OTHER_APK_BACKUP_DIR = APP_DIR / "other_non_system_apk_backup"
XIAOMI_BACKUP_COMPLETE_MARKER = XIAOMI_BACKUP_DIR / ".backup_complete.json"
FIRST_RUN_BACKUP_MARKER = APP_DIR / ".first_run_apk_backup_complete"
REPORT_DIR.mkdir(exist_ok=True)
APP_BACKUP_DIR.mkdir(exist_ok=True)
XIAOMI_BACKUP_DIR.mkdir(exist_ok=True)
USER_APK_BACKUP_DIR.mkdir(exist_ok=True)
OTHER_APK_BACKUP_DIR.mkdir(exist_ok=True)

# Never offer these packages for disabling or background restriction.
PROTECTED = {
    "com.mi.global.bbs",             # Xiaomi Community
    "cz.rb.app.smartphonebanking",   # Banking app
    "com.whatsapp",                  # Messaging
    "com.google.android.apps.adm",   # Find My Device
    "com.google.android.safetycore", # Google safety services
    "com.google.android.contactkeys",
    "com.miunlock.app",              # Mi Unlock companion/tool
    "com.xiaomi.account",             # Xiaomi Account
    "com.xiaomi.finddevice",          # Find Device
    "com.xiaomi.xmsf",
    "com.xiaomi.xmsfkeeper",
    "com.miui.securitycenter",
    "com.miui.securitycore",
    "com.miui.powerkeeper",
    "com.miui.guardprovider",
    "com.lbe.security.miui",
    "com.android.systemui",
    "com.android.settings",
    "com.android.phone",
    "com.android.providers.settings",
    "com.android.providers.telephony",
    "com.android.providers.contacts",
    "com.android.permissioncontroller",
    "com.google.android.gms",
    "com.google.android.gsf",
    "com.google.android.packageinstaller",
    "com.google.android.permissioncontroller",
    "com.google.android.setupwizard",
    "com.google.android.webview",
    "com.google.android.ext.services",
    "com.google.android.networkstack",
    "com.google.android.documentsui",
    "com.google.android.inputmethod.latin",
    "com.xiaomi.bluetooth",
    "com.android.bluetooth",
    "com.android.nfc",
    "com.android.camera",
    "com.android.mtp",
}

# These names were present in the user's `pm list packages -3` output.
# The script still checks that each package is currently installed.
# Apps used for calls, messages, banking, account recovery and security are
# intentionally excluded from this optional list.
OPTIONAL_USER_APPS = {
    "com.logame.puzzle.lastbullet": "Last Bullet",
    "com.nebula.mahjongtile": "Mahjong Tile",
    "com.tripledot.solitaire": "Solitaire",
    "com.oakever.tiletrip": "Tile Trip",
    "com.miniclip.eightballpool": "8 Ball Pool",
    "com.edkongames.mobs": "Game (EDKongames)",
    "com.king.candycrushsaga": "Candy Crush",
    "com.chess": "Chess",
    "com.vitastudio.mahjong": "Mahjong",
    "com.supercell.brawlstars": "Brawl Stars",
    "com.linkedin.android": "LinkedIn",
    "com.amazon.mShop.android.shopping": "Amazon Shopping",
    "com.utorrent.client": "µTorrent",
    "com.duokan.phone.remotecontroller": "Mi Remote",
    "com.lemon.lvoverseas": "CapCut",
    "com.google.android.apps.magazines": "Google News",
}

# Optional Xiaomi apps: these are NOT automatically disabled. Use only if
# you do not use the feature. Core account/security/cloud components are omitted.
OPTIONAL_XIAOMI_APPS = {
    "com.miui.videoplayer": "Mi Video",
    "com.miui.player": "Mi Music",
    "com.miui.yellowpage": "Yellow Pages / caller information",
    "com.miui.compass": "Compass",
    "com.miui.weather2": "Weather",
    "com.miui.huanji": "Mi Transfer",
}

# Optional Google system components. These are offered in Custom Debloat only.
# The toolkit will try the normal pm disable-user command, never force it.
OPTIONAL_GOOGLE_SYSTEM_APPS = {
    "com.google.android.devicelockcontroller": "Google Device Lock Controller",
    "com.google.android.gms.supervision": "Google Play Services Supervision",
}

# Explicitly requested optional third-party app included in Instant Debloat.
# It is only attempted when installed and enabled; standard pm disable-user only.
INSTANT_THIRD_PARTY_APPS = {
    "com.amazon.mShop.android.shopping": "Amazon Shopping",
    "com.king.candycrushsaga": "Candy Crush Saga",
    "com.lemon.lvoverseas": "CapCut",
    "com.tripledot.solitaire": "Solitaire",
    "com.nebula.mahjongtile": "Mahjong Blast",
    "com.google.android.apps.magazines": "Google News",
    "com.google.android.apps.bard": "Google Gemini",
}

# Explicitly requested Xiaomi system app: try only standard pm disable-user.
# HyperOS may still refuse if this build protects the package.
INSTANT_SYSTEM_APP_ALLOWLIST = {
    "com.xiaomi.calendar": "Xiaomi Calendar",
}

# Only these device-confirmed packages receive the guided update rollback flow.
ROLLBACK_BEFORE_DISABLE = {
    "com.miui.videoplayer",
    "com.miui.player",
    "com.miui.yellowpage",
}

ANIMATION_KEYS = (
    "window_animation_scale",
    "transition_animation_scale",
    "animator_duration_scale",
)


def adb(args, timeout=30):
    if isinstance(args, str):
        args = args.split()
    return subprocess.run(
        [str(ADB_BIN or "adb")] + list(args),
        capture_output=True,
        text=True,
        timeout=timeout,
        check=False,
    )


def shell(*args, timeout=30):
    return adb(["shell", *args], timeout=timeout)


def log(message):
    stamp = datetime.now().isoformat(timespec="seconds")
    with LOG_FILE.open("a", encoding="utf-8") as f:
        f.write(f"[{stamp}] {message}\n")
    print(message)


def load_backup():
    if BACKUP_FILE.exists():
        try:
            data = json.loads(BACKUP_FILE.read_text(encoding="utf-8"))
        except (json.JSONDecodeError, OSError):
            data = {}
    else:
        data = {}
    data.setdefault("created", datetime.now().isoformat(timespec="seconds"))
    data.setdefault("disabled_packages", [])
    data.setdefault("standby_buckets", {})
    data.setdefault("animation_original", None)
    data.setdefault("assistant_settings_original", None)
    data.setdefault("minus_one_page_original", None)
    return data


def save_backup(data):
    temp = BACKUP_FILE.with_suffix(".tmp")
    temp.write_text(json.dumps(data, indent=2), encoding="utf-8")
    temp.replace(BACKUP_FILE)


def check_connection():
    if not ADB_BIN or not Path(ADB_BIN).is_file():
        print("ADB executable is unavailable. Restart the toolkit to download it.")
        sys.exit(1)
    result = adb(["devices"])
    devices = [
        line.split()[0]
        for line in result.stdout.splitlines()[1:]
        if len(line.split()) >= 2 and line.split()[1] == "device"
    ]
    if len(devices) != 1:
        print(result.stdout)
        print("Connect exactly one authorized phone and accept its USB debugging prompt.")
        sys.exit(1)
    print(f"Connected device: {devices[0]}")


def packages(flag=""):
    args = ["shell", "pm", "list", "packages"]
    if flag:
        args.append(flag)
    result = adb(args)
    return {
        line.replace("package:", "", 1).strip()
        for line in result.stdout.splitlines()
        if line.startswith("package:")
    }


def package_status(package):
    result = shell("pm", "list", "packages", package)
    return any(line.strip() == f"package:{package}" for line in result.stdout.splitlines())


def system_packages():
    """Return packages Android classifies as system packages (-s)."""
    return packages("-s")


def is_xiaomi_package(package):
    """Classify Xiaomi-owned package namespaces separately from user apps."""
    return package.startswith(("com.miui.", "com.xiaomi.", "com.mi."))


def discover_non_system_apps():
    """
    Return non-system packages excluding known Xiaomi namespaces and protected
    services. Android's -3 list is not proof of Google Play origin, so unknown
    entries are called 'other non-system apps', not Google Play apps.
    """
    known_names = {}
    known_names.update(OPTIONAL_USER_APPS)
    known_names.update(OPTIONAL_XIAOMI_APPS)
    return {
        pkg: known_names.get(pkg, f"Other app ({pkg})")
        for pkg in sorted(packages("-3"))
        if pkg not in PROTECTED and not is_xiaomi_package(pkg)
    }


def discover_xiaomi_factory_packages():
    """Find installed Xiaomi-owned packages, including system/preloaded apps."""
    return sorted(pkg for pkg in packages() if is_xiaomi_package(pkg))


def discover_user_app_packages():
    """Only the user's explicitly listed personal/Google Play apps."""
    installed = packages()
    return sorted(
        pkg for pkg in OPTIONAL_USER_APPS
        if pkg in installed and pkg not in PROTECTED
    )


def discover_other_non_system_packages():
    """
    Discover additional -3 packages not explicitly categorized as user apps
    or Xiaomi namespace packages. Kept in a separate 'unclassified' backup;
    -3 alone does not prove that an app came from Google Play.
    """
    return sorted(
        pkg for pkg in packages("-3")
        if pkg not in PROTECTED
        and not is_xiaomi_package(pkg)
        and pkg not in OPTIONAL_USER_APPS
    )


def sha256_file(path):
    digest = hashlib.sha256()
    with Path(path).open("rb") as stream:
        for chunk in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def backup_package_group(packages_to_backup, backup_dir, group_name, labels=None):
    """Copy base and split APKs and write a manifest with SHA-256 checksums."""
    labels = labels or {}
    backup_dir.mkdir(parents=True, exist_ok=True)
    manifest = {
        "created": datetime.now().isoformat(timespec="seconds"),
        "group": group_name,
        "device": {
            "model": shell("getprop", "ro.product.model").stdout.strip(),
            "device": shell("getprop", "ro.product.device").stdout.strip(),
            "android_version": shell("getprop", "ro.build.version.release").stdout.strip(),
            "build": shell("getprop", "ro.build.version.incremental").stdout.strip(),
        },
        "package_count": len(packages_to_backup),
        "backup_type": "APK files including split APKs; not private app data",
        "packages": {},
    }

    print(f"\n=== BACKUP: {group_name} ===")
    print(f"Packages detected: {len(packages_to_backup)}")
    print(f"Destination: {backup_dir}")
    failed = 0

    for package in packages_to_backup:
        entry = {
            "label": labels.get(package, package),
            "apk_files": [],
            "status": "failed",
        }
        path_result = shell("pm", "path", package)
        remote_paths = [
            line.strip().replace("package:", "", 1)
            for line in path_result.stdout.splitlines()
            if line.strip().startswith("package:")
        ]
        if not remote_paths:
            entry["error"] = (path_result.stderr or path_result.stdout).strip()
            manifest["packages"][package] = entry
            failed += 1
            print(f"[NO APK PATH] {package}")
            continue

        package_dir = backup_dir / package
        package_dir.mkdir(parents=True, exist_ok=True)
        all_ok = True
        for index, remote_path in enumerate(remote_paths):
            filename = Path(remote_path).name or f"split_{index}.apk"
            local_path = package_dir / filename
            pull = adb(["pull", remote_path, str(local_path)], timeout=180)
            output = (pull.stdout + pull.stderr).strip()
            if (pull.returncode == 0 and local_path.is_file()
                    and local_path.stat().st_size > 0):
                entry["apk_files"].append({
                    "path": str(local_path),
                    "size_bytes": local_path.stat().st_size,
                    "sha256": sha256_file(local_path),
                })
            else:
                all_ok = False
                entry.setdefault("errors", []).append(
                    f"{remote_path}: {output or 'adb pull failed'}"
                )

        entry["status"] = "complete" if all_ok and entry["apk_files"] else "partial"
        if entry["status"] != "complete":
            failed += 1
        print(f"[{entry['status'].upper()}] {package}")
        manifest["packages"][package] = entry

    manifest_path = backup_dir / "manifest.json"
    manifest_path.write_text(json.dumps(manifest, indent=2), encoding="utf-8")
    (backup_dir / "package_inventory.txt").write_text(
        "\n".join(packages_to_backup) + ("\n" if packages_to_backup else ""),
        encoding="utf-8",
    )
    complete = len(packages_to_backup) - failed
    print(f"Result: {complete}/{len(packages_to_backup)} complete; {failed} failed/partial.")
    print(f"Manifest: {manifest_path}")
    log(f"{group_name} APK BACKUP: complete={complete}, failed={failed}")
    return failed == 0


def verify_package_group(backup_dir, expected_packages, group_name, verbose=True):
    """
    Require exact package coverage of the current phone inventory, complete
    entries, existing non-empty APK files, matching sizes and SHA-256 hashes.
    """
    manifest_path = backup_dir / "manifest.json"
    try:
        manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError):
        if verbose:
            print(f"[BACKUP CHECK] {group_name}: no valid manifest.")
        return False

    entries = manifest.get("packages", {})
    expected = set(expected_packages)
    recorded = set(entries)
    missing = sorted(expected - recorded)
    stale = sorted(recorded - expected)
    if missing or stale or manifest.get("package_count") != len(expected):
        if verbose:
            if missing:
                print(f"[BACKUP CHECK] {group_name}: missing packages: {', '.join(missing)}")
            if stale:
                print(f"[BACKUP CHECK] {group_name}: packages no longer in current inventory: {', '.join(stale)}")
            if not missing and not stale:
                print(f"[BACKUP CHECK] {group_name}: package count mismatch.")
        return False

    # An empty inventory is valid: there is simply nothing in this category.
    if not expected:
        if verbose:
            print(f"[BACKUP CHECK] COMPLETE — {group_name}: no packages to back up.")
        return True

    for package in sorted(expected):
        entry = entries[package]
        if entry.get("status") != "complete" or not entry.get("apk_files"):
            if verbose:
                print(f"[BACKUP CHECK] {group_name}: incomplete package {package}.")
            return False
        for apk in entry["apk_files"]:
            # v4.1/v4.2 manifests stored each APK path as a string.
            # v4.3+ manifests store path, size and SHA-256 in a dictionary.
            if isinstance(apk, str):
                file_path = Path(apk)
                expected_size = None
                expected_hash = None
                legacy_format = True
            elif isinstance(apk, dict):
                file_path = Path(apk.get("path", ""))
                expected_size = apk.get("size_bytes")
                expected_hash = apk.get("sha256")
                legacy_format = False
            else:
                if verbose:
                    print(f"[BACKUP CHECK] {group_name}: invalid APK manifest entry for {package}.")
                return False

            if not file_path.is_file() or file_path.stat().st_size <= 0:
                if verbose:
                    print(f"[BACKUP CHECK] {group_name}: missing/empty APK {file_path}.")
                return False

            if expected_size is not None and file_path.stat().st_size != expected_size:
                if verbose:
                    print(f"[BACKUP CHECK] {group_name}: size mismatch {file_path}.")
                return False

            if expected_hash:
                try:
                    actual_hash = sha256_file(file_path)
                except OSError:
                    if verbose:
                        print(f"[BACKUP CHECK] {group_name}: cannot read APK {file_path}.")
                    return False
                if actual_hash != expected_hash:
                    if verbose:
                        print(f"[BACKUP CHECK] {group_name}: SHA-256 mismatch {file_path}.")
                    return False
            elif not legacy_format and verbose:
                print(f"[BACKUP CHECK] {group_name}: no SHA-256 recorded for {file_path}; existence/size checked.")

    if verbose:
        print(f"[BACKUP CHECK] COMPLETE — {group_name}: {len(expected)} packages verified.")
    return True


def _load_existing_backup_entries():
    """Load package entries from every backup category, allowing old category layouts."""
    entries = {}
    backup_dirs = (
        XIAOMI_BACKUP_DIR,
        USER_APK_BACKUP_DIR,
        OTHER_APK_BACKUP_DIR,
    )
    for backup_dir in backup_dirs:
        manifest_path = backup_dir / "manifest.json"
        try:
            manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
        except (OSError, json.JSONDecodeError):
            continue
        for package, entry in manifest.get("packages", {}).items():
            # Keep the first complete-looking entry, but allow a later category
            # to provide the usable copy if an earlier duplicate is damaged.
            entries.setdefault(package, []).append((backup_dir, entry))
    return entries


_BACKUP_VERIFY_CACHE = None


def _load_backup_verify_cache():
    """Load cached successful hashes; cache never replaces file metadata checks."""
    global _BACKUP_VERIFY_CACHE
    if _BACKUP_VERIFY_CACHE is not None:
        return _BACKUP_VERIFY_CACHE
    try:
        data = json.loads(BACKUP_VERIFY_CACHE_FILE.read_text(encoding="utf-8"))
        _BACKUP_VERIFY_CACHE = data if isinstance(data, dict) else {}
    except (OSError, json.JSONDecodeError):
        _BACKUP_VERIFY_CACHE = {}
    return _BACKUP_VERIFY_CACHE


def _file_signature(path, stat_result):
    """Metadata that must remain identical before a cached hash can be reused."""
    return {
        "size": stat_result.st_size,
        "mtime_ns": getattr(stat_result, "st_mtime_ns", int(stat_result.st_mtime * 1e9)),
        "ctime_ns": getattr(stat_result, "st_ctime_ns", int(stat_result.st_ctime * 1e9)),
        "inode": getattr(stat_result, "st_ino", 0),
        "device": getattr(stat_result, "st_dev", 0),
    }


def _save_backup_verify_cache():
    """Atomically persist successful verifications for faster future launches."""
    cache = _load_backup_verify_cache()
    try:
        APP_DIR.mkdir(parents=True, exist_ok=True)
        temp_path = BACKUP_VERIFY_CACHE_FILE.with_suffix(".tmp")
        temp_path.write_text(json.dumps(cache, separators=(",", ":")), encoding="utf-8")
        temp_path.replace(BACKUP_VERIFY_CACHE_FILE)
    except OSError:
        # A cache write failure must never invalidate a verified backup.
        pass


def _verify_apk_file(path, expected_size=None, expected_hash=None):
    """Fast stat check first; hash only if no matching successful cache entry exists."""
    try:
        path = path.resolve()
        before = path.stat()
    except OSError:
        return False

    if not path.is_file() or before.st_size <= 0:
        return False
    if expected_size is not None and before.st_size != expected_size:
        return False

    # Legacy manifests have no hash; their existing size/existence semantics remain.
    if not expected_hash:
        return True

    cache = _load_backup_verify_cache()
    signature = _file_signature(path, before)
    cache_key = str(path)
    cached = cache.get(cache_key)
    if (isinstance(cached, dict)
            and cached.get("signature") == signature
            and cached.get("sha256") == expected_hash):
        return True

    try:
        actual_hash = sha256_file(path)
        after = path.stat()
    except OSError:
        return False

    # Reject a file that changed while it was being hashed.
    if _file_signature(path, before) != _file_signature(path, after):
        return False
    if actual_hash != expected_hash:
        cache.pop(cache_key, None)
        return False

    cache[cache_key] = {
        "signature": _file_signature(path, after),
        "sha256": expected_hash,
    }
    return True


def _verified_apk_entry(package, backup_dir, entry, verbose=False):
    """Validate an APK entry, recovering files after a project-folder move."""
    if entry.get("status") != "complete" or not entry.get("apk_files"):
        return False

    search_roots = (
        XIAOMI_BACKUP_DIR,
        USER_APK_BACKUP_DIR,
        OTHER_APK_BACKUP_DIR,
    )

    for apk in entry["apk_files"]:
        if isinstance(apk, str):
            stored_path = Path(apk)
            expected_size = None
            expected_hash = None
        elif isinstance(apk, dict):
            stored_path = Path(apk.get("path", ""))
            expected_size = apk.get("size_bytes")
            expected_hash = apk.get("sha256")
        else:
            return False

        filename = stored_path.name
        candidates = [stored_path]
        # Support old absolute paths and package backups moved between categories.
        candidates.extend(root / package / filename for root in search_roots)

        valid = False
        seen = set()
        for candidate in candidates:
            try:
                resolved = candidate.resolve()
            except OSError:
                continue
            if resolved in seen:
                continue
            seen.add(resolved)
            if _verify_apk_file(resolved, expected_size, expected_hash):
                valid = True
                break

        if not valid:
            if verbose:
                print(f"[BACKUP CHECK] {package}: APK missing or failed integrity check ({filename}).")
            return False

    return True


def check_all_backups(verbose=True, include_user=True):
    """
    Verify current package coverage using one installed-package inventory and
    cached SHA-256 results. Any file metadata change forces a fresh hash.
    """
    installed = packages()
    non_system = packages("-3")

    targets = {
        "Xiaomi factory apps": sorted(pkg for pkg in installed if is_xiaomi_package(pkg)),
        "Other non-system apps": sorted(
            pkg for pkg in non_system
            if pkg not in PROTECTED
            and not is_xiaomi_package(pkg)
            and pkg not in OPTIONAL_USER_APPS
        ),
    }
    if include_user:
        targets["Your downloaded/personal apps"] = sorted(
            pkg for pkg in OPTIONAL_USER_APPS
            if pkg in installed and pkg not in PROTECTED
        )

    existing = _load_existing_backup_entries()
    all_ok = True

    for group_name, packages_to_check in targets.items():
        missing = []
        invalid = []
        for package in packages_to_check:
            candidates = existing.get(package, [])
            if not candidates:
                missing.append(package)
                continue
            if not any(
                _verified_apk_entry(package, backup_dir, entry, verbose=False)
                for backup_dir, entry in candidates
            ):
                invalid.append(package)

        group_ok = not missing and not invalid
        all_ok = all_ok and group_ok
        if verbose:
            if group_ok:
                print(f"[BACKUP CHECK] COMPLETE — {group_name}: {len(packages_to_check)} packages verified.")
            else:
                if missing:
                    print(f"[BACKUP CHECK] {group_name}: missing packages: {', '.join(missing)}")
                if invalid:
                    print(f"[BACKUP CHECK] {group_name}: invalid/incomplete APK backup: {', '.join(invalid)}")

    _save_backup_verify_cache()

    if not include_user and verbose:
        print("[BACKUP CHECK] Your downloaded/personal apps: SKIPPED BY CHOICE.")

    if verbose:
        print("[BACKUP STATUS] REQUIRED BACKUPS VERIFIED." if all_ok
              else "[BACKUP STATUS] A required backup is missing, outdated, or incomplete.")
    return all_ok

def create_all_backups(include_user=False):
    """Back up Xiaomi and other apps; personal/downloaded apps are opt-in."""
    xiaomi_targets = discover_xiaomi_factory_packages()
    user_targets = discover_user_app_packages() if include_user else []
    other_targets = discover_other_non_system_packages()

    if not xiaomi_targets:
        print("[STOP] No Xiaomi packages detected; refusing to proceed.")
        return False

    labels = {}
    labels.update(OPTIONAL_USER_APPS)
    labels.update(OPTIONAL_XIAOMI_APPS)

    xiaomi_ok = backup_package_group(
        xiaomi_targets, XIAOMI_BACKUP_DIR, "Xiaomi factory/preinstalled apps", labels
    )

    user_ok = True
    if include_user:
        user_ok = backup_package_group(
            user_targets, USER_APK_BACKUP_DIR, "Your downloaded/personal apps", labels
        )
    else:
        print("\n[SKIP] Personal/downloaded app APK backup skipped by your choice.")
        print(f"       Existing personal-app backups, if any, are kept at: {USER_APK_BACKUP_DIR}")

    other_ok = backup_package_group(
        other_targets, OTHER_APK_BACKUP_DIR, "Other unclassified non-system apps", labels
    )

    if not (xiaomi_ok and user_ok and other_ok):
        print("\n[STOP] A required backup category is incomplete. No apps will be disabled.")
        return False

    if not check_all_backups(verbose=True, include_user=include_user):
        print("[STOP] Post-backup verification failed. No apps will be disabled.")
        return False

    print("\n[OK] Required APK backups were copied and verified.")
    print(f"Xiaomi factory apps: {XIAOMI_BACKUP_DIR}")
    print(f"Other non-system apps: {OTHER_APK_BACKUP_DIR}")
    if include_user:
        print(f"Your downloaded/personal apps: {USER_APK_BACKUP_DIR}")
    else:
        print("Your downloaded/personal apps: not backed up (optional choice).")
    print("APK only: private app data, accounts, sessions and internal databases are not included.")
    return True


def ensure_debloat_backups(include_user_backup=False):
    """Verify/create required APK backups before changing any app state."""
    print("\n[BACKUP] Xiaomi and other non-system APK backups are mandatory.")
    if include_user_backup:
        print("[BACKUP] Recommended personal/downloaded APK backup is ENABLED.")

    if check_all_backups(verbose=True, include_user=include_user_backup):
        print("[OK] Selected backups are current and verified; reusing them.")
        return True

    print("[BACKUP REQUIRED] Creating/updating the selected APK backups.")
    return create_all_backups(include_user=include_user_backup)


def get_debloat_candidates():
    """Build the custom list, excluding protected and Android system packages."""
    installed = packages()
    system = system_packages()
    candidates = {}

    for pkg, label in OPTIONAL_USER_APPS.items():
        if pkg in installed and pkg not in PROTECTED and (
            pkg not in system or pkg in ROLLBACK_BEFORE_DISABLE
        ):
            candidates[pkg] = f"[YOUR APP] {label}"

    for pkg, label in OPTIONAL_XIAOMI_APPS.items():
        if pkg in installed and pkg not in PROTECTED and (
            pkg not in system or pkg in ROLLBACK_BEFORE_DISABLE
        ):
            candidates[pkg] = f"[XIAOMI] {label}"

    # These two Google system components are explicitly user-requested.
    # Offer them only in Custom Debloat and attempt a normal, non-forced disable.
    for pkg, label in OPTIONAL_GOOGLE_SYSTEM_APPS.items():
        if pkg in installed and pkg not in PROTECTED:
            candidates[pkg] = f"[GOOGLE SYSTEM — OPTIONAL TRY] {label}"

    for pkg, label in discover_non_system_apps().items():
        if pkg in installed and pkg not in PROTECTED and pkg not in system:
            candidates.setdefault(pkg, f"[OTHER NON-SYSTEM] {label}")

    # Do not offer packages that are already disabled.
    disabled = packages("-d")
    return sorted(
        ((pkg, label) for pkg, label in candidates.items() if pkg not in disabled),
        key=lambda item: (item[1].split("]")[0], item[1].lower(), item[0])
    )


def disable_selected_packages(selected, confirmation_word="DEBLOAT"):
    """Apply a reviewed selection and clearly list apps requiring manual action."""
    if not selected:
        print("Nothing selected; no app packages will be changed.")
        return False

    print("\nReview the selected apps:")
    for pkg, label in selected:
        print(f"  • {label} — {pkg}")
    print("\nThis uses the standard `pm disable-user` command.")
    print("No forced component changes or update rollback are used for Google system components.")
    print("It does not uninstall apps or erase app data.")
    confirm = input(f"\nType {confirmation_word} to continue: ").strip()
    if confirm != confirmation_word:
        print("Confirmation did not match. Nothing was changed.")
        return False

    succeeded = skipped = failed = 0
    manual_action = []

    for pkg, label in selected:
        installed = packages()
        if pkg in PROTECTED:
            print(f"[PROTECTED] Refusing to disable {pkg}")
            skipped += 1
            continue
        if pkg not in installed:
            print(f"[NOT INSTALLED] {pkg}")
            skipped += 1
            continue

        if (pkg in system_packages()
                and pkg not in OPTIONAL_GOOGLE_SYSTEM_APPS
                and pkg not in INSTANT_THIRD_PARTY_APPS
                and pkg not in INSTANT_SYSTEM_APP_ALLOWLIST):
            print(f"[SKIPPED — ANDROID SYSTEM PACKAGE] {label} ({pkg})")
            print("  No force-disable attempt and no update rollback will be performed.")
            manual_action.append((label, pkg))
            log(f"SKIPPED SYSTEM PACKAGE — NO FORCE/ROLLBACK: {pkg}")
            skipped += 1
            continue

        if pkg in OPTIONAL_GOOGLE_SYSTEM_APPS:
            print("[CAUTION] Explicitly requested Google system component.")
            print("  Trying only the standard pm disable-user command; no force or rollback.")
        elif pkg in INSTANT_THIRD_PARTY_APPS:
            print("[CAUTION] Optional third-party app explicitly included in Instant Debloat.")
            print("  Trying only standard pm disable-user; no uninstall or update rollback.")

        print(f"\nDisabling {label} ({pkg})...")
        result = shell("pm", "disable-user", "--user", "0", pkg)
        output = (result.stdout + result.stderr).strip()

        verify = adb(["shell", "pm", "list", "packages", "-d", pkg], timeout=30)
        is_disabled = any(
            line.strip() == f"package:{pkg}"
            for line in verify.stdout.splitlines()
        )

        if is_disabled:
            print("[OK] Package is disabled for Android user 0.")
            remember_disabled(pkg)
            log(f"DEBLOATED/DISABLED: {pkg}")
            succeeded += 1
        elif (
            "exception occurred while executing 'disable-user'" in output.lower()
            or "cannot disable system packages" in output.lower()
            or "securityexception" in output.lower()
        ):
            print("[HYPEROS BLOCKED] Android refused the disable-user request.")
            print("  The app remains enabled; no restore record was created.")
            manual_action.append((label, pkg))
            first_line = next(
                (line.strip() for line in output.splitlines() if line.strip()),
                "SecurityException from Package Manager",
            )
            log(f"BLOCKED BY HYPEROS: {pkg}: {first_line}")
            skipped += 1
        else:
            brief = output.splitlines()[0] if output else f"ADB exit code {result.returncode}"
            print(f"[FAILED] {brief}")
            log(f"DISABLE FAILED: {pkg}: {output or brief}")
            failed += 1

    print("\nDebloat pass finished.")
    print(f"Summary: {succeeded} disabled, {skipped} skipped, {failed} failed.")

    if manual_action:
        # ANSI highlighting is supported by modern Linux terminals and Windows Terminal.
        red = "\\033[1;31m"
        yellow = "\\033[1;33m"
        cyan = "\\033[1;36m"
        reset = "\\033[0m"
        print("\\n" + red + "=" * 68 + reset)
        print(red + "  LEFT UNCHANGED — HYPEROS SYSTEM-PACKAGE PROTECTION" + reset)
        print(red + "=" * 68 + reset)
        print("These apps could not be disabled through the standard ADB command:")
        for label, pkg in manual_action:
            print(f"  {yellow}► {label}{reset}  {cyan}{pkg}{reset}")
        print("\\n" + yellow + "NO AUTOMATIC ACTION TAKEN:" + reset)
        print("  • No force-disable attempt.")
        print("  • No uninstall-updates action.")
        print("  • No update rollback.")
        print("  • No Restore record created for these apps.")
        print(
            "\\nHyperOS identifies these as protected system packages. "
            "The toolkit will leave them enabled and unchanged."
        )
        print(red + "=" * 68 + reset)
        log(
            "LEFT UNCHANGED — no force-disable or update rollback for: "
            + ", ".join(pkg for _, pkg in manual_action)
        )

    print(f"\nRestore records: {BACKUP_FILE}")
    print("Use RESTORE from the main menu to re-enable apps disabled by this script.")
    return True

def ask_recommended_personal_backup():
    """Reuse a verified complete backup quietly; recommend backup only if needed."""
    # If all three groups are already verified, do not show the large warning again.
    if check_all_backups(verbose=False, include_user=True):
        print("[BACKUP] Existing Xiaomi, other-app and personal-app backups verified. Reusing them.")
        return True

    # If required groups are already present but personal APKs are not, ask only
    # about the missing optional group. Keep the prominent recommendation for
    # cases where a new/incomplete backup is actually needed.
    required_backups_ok = check_all_backups(verbose=False, include_user=False)
    if required_backups_ok:
        print("\\n[BACKUP] Required backups are already verified.")
        print("[BACKUP] Your personal/downloaded app APK backup is missing or outdated.")
        answer = input("Include your personal apps in the backup too? [Y/n]: ").strip().lower()
        include_user = answer not in {"n", "no"}
        if include_user:
            print("[BACKUP PLAN] Personal APK backup will be created/updated.")
        else:
            print("[BACKUP PLAN] Keeping existing required backups; personal-app backup skipped.")
        return include_user

    print("\\n" + "!" * 66)
    print("  RECOMMENDED: BACK UP YOUR APPS BEFORE DEBLOATING")
    print("!" * 66)
    print("One or more required APK backups are missing, incomplete or outdated.")
    print("Backing up now gives you APK files you may need if you reinstall apps.")
    print("Personal APK backup is recommended too.")
    print("APK files do NOT include app data, accounts, sessions or logins.")
    print("Debloating will stop if the required backups cannot be verified.")
    answer = input("\\nInclude your personal/downloaded apps in the backup? [Y/n]: ").strip().lower()
    include_user = answer not in {"n", "no"}
    if include_user:
        print("[BACKUP PLAN] Personal APK backup INCLUDED.")
    else:
        print("[BACKUP PLAN] Personal APK backup skipped; required groups will still be backed up.")
    return include_user


ASSISTANT_SETTING_KEYS = ("assistant", "voice_interaction_service")


def disable_digital_assistant_settings():
    """Clear Android's default assistant and voice-interaction selections reversibly."""
    data = load_backup()
    if data.get("assistant_settings_original") is None:
        original = {}
        for key in ASSISTANT_SETTING_KEYS:
            result = shell("settings", "get", "secure", key)
            value = result.stdout.strip()
            original[key] = None if not value or value.lower() == "null" else value
        data["assistant_settings_original"] = original
        save_backup(data)

    print("\n[ DIGITAL ASSISTANT ] Clearing Android's selected digital assistant...")
    changed = 0
    for key in ASSISTANT_SETTING_KEYS:
        result = shell("settings", "delete", "secure", key)
        verify = shell("settings", "get", "secure", key)
        value = verify.stdout.strip()
        if not value or value.lower() == "null":
            print(f"[OK] secure/{key} is cleared.")
            changed += 1
            log(f"DIGITAL ASSISTANT SETTING CLEARED: secure/{key}")
        else:
            detail = (result.stdout + result.stderr).strip() or f"value remains: {value}"
            print(f"[NOT CLEARED] secure/{key}: {detail}")
            log(f"DIGITAL ASSISTANT SETTING NOT CLEARED: secure/{key}: {detail}")

    if changed == len(ASSISTANT_SETTING_KEYS):
        print("[INFO] Default assistant selections were cleared. This does not uninstall Google apps.")
    else:
        print("[INFO] HyperOS may protect or recreate these settings; no app was force-disabled.")


def disable_minus_one_page_setting():
    """Disable the HyperOS leftmost (-1) page using its reported system setting."""
    data = load_backup()
    saved = data.get("minus_one_page_original")
    if not isinstance(saved, dict) or not saved.get("captured"):
        current = shell("settings", "get", "system", "open_personal_assistant").stdout.strip()
        original = None if not current or current.lower() == "null" else current
        data["minus_one_page_original"] = {"captured": True, "value": original}
        save_backup(data)

    print("\n[ HOME SCREEN ] Disabling the HyperOS -1 page (open_personal_assistant)...")
    result = shell("settings", "put", "system", "open_personal_assistant", "0")
    verify = shell("settings", "get", "system", "open_personal_assistant").stdout.strip()
    if verify == "0":
        print("[OK] system/open_personal_assistant = 0. The -1 page switch was applied.")
        log("HYPEROS -1 PAGE SETTING DISABLED: system/open_personal_assistant=0")
    else:
        detail = (result.stdout + result.stderr).strip() or f"value after command: {verify!r}"
        print(f"[NOT CONFIRMED] HyperOS did not confirm the -1 page setting: {detail}")
        print("[INFO] This setting is build-dependent; no launcher package was disabled.")
        log(f"HYPEROS -1 PAGE SETTING NOT CONFIRMED: {detail}")


def restore_minus_one_page_setting():
    data = load_backup()
    saved = data.get("minus_one_page_original")
    if not isinstance(saved, dict) or not saved.get("captured"):
        print("No original -1 page setting value was saved; leaving it unchanged.")
        return

    original = saved.get("value")
    print("\nRestoring saved HyperOS -1 page setting...")
    if original is None:
        result = shell("settings", "delete", "system", "open_personal_assistant")
        verify = shell("settings", "get", "system", "open_personal_assistant").stdout.strip()
        ok = not verify or verify.lower() == "null"
    else:
        original = str(original)
        result = shell("settings", "put", "system", "open_personal_assistant", original)
        verify = shell("settings", "get", "system", "open_personal_assistant").stdout.strip()
        ok = verify == original
    if ok:
        print(f"[OK] system/open_personal_assistant restored to {original!r}.")
        data["minus_one_page_original"] = None
        save_backup(data)
        log(f"HYPEROS -1 PAGE SETTING RESTORED: {original!r}")
    else:
        detail = (result.stdout + result.stderr).strip() or f"value after command: {verify!r}"
        print(f"[FAILED] Could not verify restoration: {detail}")
        log(f"HYPEROS -1 PAGE SETTING RESTORE FAILED: {detail}")


def restore_digital_assistant_settings():
    data = load_backup()
    original = data.get("assistant_settings_original")
    if not isinstance(original, dict):
        print("No digital-assistant settings were changed by this toolkit.")
        return
    print("\nRestoring saved digital-assistant selections...")
    all_ok = True
    for key in ASSISTANT_SETTING_KEYS:
        value = original.get(key)
        if value is None:
            result = shell("settings", "delete", "secure", key)
            restored = shell("settings", "get", "secure", key).stdout.strip()
            ok = not restored or restored.lower() == "null"
        else:
            result = shell("settings", "put", "secure", key, str(value))
            restored = shell("settings", "get", "secure", key).stdout.strip()
            ok = restored == str(value)
        print(f"{'[OK]' if ok else '[FAILED]'} secure/{key}" + (f" → {value}" if value is not None else " → unset"))
        log(f"DIGITAL ASSISTANT SETTING RESTORE {'OK' if ok else 'FAILED'}: secure/{key}")
        all_ok = all_ok and ok
    if all_ok:
        data["assistant_settings_original"] = None
        save_backup(data)
    else:
        print("[INFO] Original settings remain saved for another restore attempt.")


def optimize_all_apps_art():
    """Run Android ART speed-profile compilation for all installed packages."""
    print("\n[ PERFORMANCE ] Running ART speed-profile compilation for all installed apps...")
    print("This may take several minutes and temporarily increase CPU use and temperature.")
    print("It does not install, uninstall, enable, or disable apps.")
    try:
        result = shell("cmd", "package", "compile", "-m", "speed-profile", "-f", "-a", timeout=1800)
    except subprocess.TimeoutExpired:
        detail = "ART compilation exceeded the 30-minute timeout; Android may continue background optimization."
        print(f"[WARNING] {detail}")
        log(f"ART SPEED-PROFILE COMPILATION TIMEOUT: {detail}")
        return False
    output = (result.stdout + result.stderr).strip()
    if result.returncode == 0 and "failure" not in output.lower() and "error" not in output.lower():
        print("[OK] ART compilation command completed.")
        if output:
            print(output[-2500:])
        log("ART SPEED-PROFILE COMPILATION COMPLETED FOR ALL INSTALLED APPS")
        return True
    detail = output[-4000:] if output else f"ADB exit code {result.returncode}"
    print(f"[WARNING] ART compilation did not complete cleanly: {detail}")
    log(f"ART SPEED-PROFILE COMPILATION FAILED/INCOMPLETE: {detail}")
    return False


def run_instant_debloat():
    """Conservative profile: optional Xiaomi apps and user-selected optional apps."""
    print("\n" + "=" * 58)
    print("             INSTANT DEBLOAT — SAFE PROFILE")
    print("=" * 58)
    print("Scope: optional apps, digital-assistant reset, and HyperOS -1 page setting.")
    print("Your downloaded apps and unknown packages are NOT disabled.")
    print("Protected account, banking, messaging, security and Android services are excluded.")
    include_user_backup = ask_recommended_personal_backup()

    if not ensure_debloat_backups(include_user_backup=include_user_backup):
        print("[STOP] Backups are incomplete. No apps were changed.")
        return

    installed = packages()
    disabled = packages("-d")
    system = system_packages()
    selected = [
        (pkg, f"[XIAOMI] {label}")
        for pkg, label in OPTIONAL_XIAOMI_APPS.items()
        if pkg in installed and pkg not in disabled and pkg not in PROTECTED
        and (pkg not in system or pkg in ROLLBACK_BEFORE_DISABLE or pkg in INSTANT_SYSTEM_APP_ALLOWLIST)
    ]
    selected.extend(
        (pkg, f"[OPTIONAL THIRD-PARTY] {label}")
        for pkg, label in INSTANT_THIRD_PARTY_APPS.items()
        if pkg in installed and pkg not in disabled and pkg not in PROTECTED
    )
    system_skipped = [
        (pkg, label) for pkg, label in OPTIONAL_XIAOMI_APPS.items()
        if pkg in installed and pkg not in disabled and pkg in system
        and pkg not in ROLLBACK_BEFORE_DISABLE
        and pkg not in INSTANT_SYSTEM_APP_ALLOWLIST
    ]
    if system_skipped:
        print("\n[INFO] Other HyperOS system apps are excluded from Instant Debloat:")
        for pkg, label in system_skipped:
            print(f"  • {label} — {pkg}")

    if selected:
        print("\nApps found in the instant profile:")
        for pkg, label in selected:
            print(f"  • {label} — {pkg}")
    else:
        print("\nNo enabled apps from the conservative instant profile were found.")

    print("  • [ANDROID SETTING] Clear selected Digital assistant / voice interaction service")
    print("  • [ANDROID SETTING] Set HyperOS -1 page to None (open_personal_assistant=0)")
    if selected:
        confirmed = disable_selected_packages(selected, confirmation_word="INSTANT")
    else:
        confirm = input("\nType INSTANT to clear the digital-assistant settings: ").strip()
        confirmed = confirm == "INSTANT"
        if not confirmed:
            print("Confirmation did not match. Nothing was changed.")
    if confirmed:
        disable_digital_assistant_settings()
        disable_minus_one_page_setting()
        optimize_all_apps_art()


def run_debloat():
    """Custom debloat: review candidates and choose exactly what to disable."""
    print("\n" + "=" * 58)
    print("                 CUSTOM DEBLOAT")
    print("=" * 58)
    print("Choose which optional apps to disable.")
    include_user_backup = ask_recommended_personal_backup()

    if not ensure_debloat_backups(include_user_backup=include_user_backup):
        print("[STOP] Backups are incomplete. No apps were changed.")
        return

    available = get_debloat_candidates()
    if not available:
        print("No eligible enabled optional apps found.")
        return

    print("\nAPP LIST")
    print(" [YOUR APP]       Apps you listed as your own")
    print(" [XIAOMI]         Optional Xiaomi apps")
    print(" [OTHER NON-SYSTEM] Additional non-system apps (origin not guaranteed)")
    print("\nSelect numbers separated by commas, e.g. 1,3,5. Enter cancels.")
    for number, (pkg, label) in enumerate(available, 1):
        print(f"  {number:2}. {label} — {pkg}")

    raw = input("\nApps to disable: ").strip()
    if not raw:
        print("Cancelled. No apps were disabled.")
        return

    selected = []
    invalid = []
    seen = set()
    for token in raw.split(","):
        try:
            number = int(token.strip())
        except ValueError:
            invalid.append(f"{token!r} is not a number")
            continue
        if not 1 <= number <= len(available):
            invalid.append(f"{number} is outside 1-{len(available)}")
            continue
        pkg, label = available[number - 1]
        if pkg not in seen:
            selected.append((pkg, label))
            seen.add(pkg)

    for problem in invalid:
        print(f"[INVALID] {problem}")

    disable_selected_packages(selected, confirmation_word="DEBLOAT")


def export_inventory():
    all_pkgs = sorted(packages())
    user_pkgs = sorted(packages("-3"))
    system_pkgs = sorted(packages("-s"))
    INVENTORY_FILE.write_text(
        "=== ALL INSTALLED ===\n" + "\n".join(all_pkgs)
        + "\n\n=== USER INSTALLED (-3) ===\n" + "\n".join(user_pkgs)
        + "\n\n=== SYSTEM (-s) ===\n" + "\n".join(system_pkgs) + "\n",
        encoding="utf-8",
    )
    print(f"Saved {len(all_pkgs)} packages to {INVENTORY_FILE}")


def diagnostics():
    stamp = datetime.now().strftime("%Y%m%d-%H%M%S")
    report = REPORT_DIR / f"diagnostics-{stamp}.txt"
    sections = [
        ("DEVICE", ["getprop", "ro.product.model"]),
        ("DEVICE CODENAME", ["getprop", "ro.product.device"]),
        ("ANDROID VERSION", ["getprop", "ro.build.version.release"]),
        ("BUILD", ["getprop", "ro.build.version.incremental"]),
        ("MEMORY", ["cat", "/proc/meminfo"]),
        ("STORAGE", ["df", "-h", "/data"]),
        ("CPU / TOP PROCESSES", ["top", "-b", "-n", "1"]),
        ("APP MEMORY SUMMARY", ["dumpsys", "meminfo"]),
        ("BATTERY", ["dumpsys", "battery"]),
        ("REFRESH RATE SETTINGS", ["settings", "get", "system", "peak_refresh_rate"]),
    ]
    output = []
    for title, command in sections:
        result = shell(*command, timeout=60)
        output.append(f"\n===== {title} =====\n{result.stdout}{result.stderr}")
    report.write_text("\n".join(output), encoding="utf-8")
    print(f"Diagnostic report saved: {report}")
    print("\nQuick memory summary:")
    mem = shell("cat", "/proc/meminfo").stdout
    for line in mem.splitlines():
        if line.startswith(("MemTotal:", "MemAvailable:", "SwapTotal:", "SwapFree:")):
            print("  " + line)


def show_optional_apps():
    installed_all = packages()
    installed_user = packages("-3")
    candidates = discover_non_system_apps()

    print("\n=== DETECTED NON-SYSTEM / THIRD-PARTY APPS ===")
    print("Discovered dynamically from the connected phone.")
    print("Some Xiaomi firmware builds may classify OEM-preloaded apps as -3.")
    if not candidates:
        print("No eligible apps found (or all detected packages are protected).")
        return

    for index, (pkg, name) in enumerate(candidates.items(), 1):
        state = "INSTALLED" if pkg in installed_all and pkg in installed_user else "not detected"
        print(f"{index:2}. {name:32} {pkg:44} [{state}]")
    print(f"\nTotal selectable apps: {len(candidates)}")


def remember_disabled(pkg):
    data = load_backup()
    if pkg not in data["disabled_packages"]:
        data["disabled_packages"].append(pkg)
    save_backup(data)


def disable_package(pkg, installed):
    if pkg in PROTECTED:
        print(f"[PROTECTED] Refusing to disable {pkg}")
        return
    if pkg not in installed:
        print(f"[NOT INSTALLED] {pkg}")
        return
    if pkg in system_packages() and pkg not in OPTIONAL_GOOGLE_SYSTEM_APPS:
        print(f"[SYSTEM-PROTECTED] Refusing to change Android system package {pkg}")
        return
    if pkg in OPTIONAL_GOOGLE_SYSTEM_APPS:
        print("[CAUTION] Trying only standard pm disable-user; no force or update rollback.")
    confirm = input(f"Disable {pkg} for Android user 0? Data/APK are retained. [y/N]: ")
    if confirm.strip().lower() != "y":
        return
    result = shell("pm", "disable-user", "--user", "0", pkg)
    output = (result.stdout + result.stderr).strip()
    print(output or "No output")
    if "new state: disabled-user" in output.lower() or "disabled" in output.lower():
        remember_disabled(pkg)
        log(f"DISABLED: {pkg}")
    else:
        log(f"DISABLE RESULT for {pkg}: {output}")


def choose_and_disable():
    installed = packages()
    candidates = discover_non_system_apps()
    available = [(pkg, name) for pkg, name in candidates.items()
                 if pkg in installed and pkg not in PROTECTED]
    if not available:
        print("No eligible non-system apps are currently installed.")
        return

    print("\n=== DYNAMIC APP DISCOVERY ===")
    print("The list comes from the connected phone's current package inventory.")
    print("Some Xiaomi preloaded apps may also appear; check package names carefully.")
    print("Protected account, banking, messaging, security and core services are excluded.")
    for i, (pkg, name) in enumerate(available, 1):
        print(f"{i:2}. {name} — {pkg}")
    print(f"\nDetected {len(available)} selectable app(s).")
    print("Enter one number or comma-separated numbers, e.g. 1 or 2,4.")
    raw = input("App number(s) to disable (or Enter to cancel): ").strip()
    if not raw:
        print("No apps selected; nothing was changed.")
        return

    selected = []
    invalid = []
    selected_packages = set()
    for token in raw.split(","):
        token = token.strip()
        try:
            number = int(token)
        except ValueError:
            invalid.append(f"{token!r} is not a number")
            continue
        if not 1 <= number <= len(available):
            invalid.append(f"{number} is outside the available range 1-{len(available)}")
            continue
        pkg, name = available[number - 1]
        if pkg not in selected_packages:
            selected.append((pkg, name, number))
            selected_packages.add(pkg)

    for problem in invalid:
        print(f"[INVALID SELECTION] {problem}")

    if not selected:
        print("No valid app numbers were selected; nothing was changed.")
        return

    print("\nSelected apps:")
    for pkg, name, number in selected:
        print(f"  {number}. {name} ({pkg})")

    confirm_all = input("\nProceed with these app(s)? [y/N]: ").strip().lower()
    if confirm_all != "y":
        print("Cancelled; nothing was changed.")
        return

    for pkg, name, number in selected:
        print(f"\n--- Processing {name} ---")
        disable_package(pkg, installed)


def restore_disabled():
    data = load_backup()
    remaining = []
    if not data["disabled_packages"]:
        print("No disabled apps recorded by this script.")
        return

    for pkg in list(data["disabled_packages"]):
        if pkg in PROTECTED:
            print(f"[SKIPPED: PROTECTED] {pkg}")
            remaining.append(pkg)
            continue
        result = shell("pm", "enable", "--user", "0", pkg)
        output = (result.stdout + result.stderr).strip()
        print(f"{pkg}: {output or 'enable command sent'}")
        # Confirm actual package state after attempting to enable it.
        state = shell("pm", "list", "packages", "-d", pkg).stdout
        if f"package:{pkg}" not in state.splitlines():
            log(f"RESTORE ENABLED: {pkg}: {output}")
        else:
            print(f"[NOT RESTORED] {pkg} is still reported disabled; keeping it in restore list.")
            remaining.append(pkg)
            log(f"RESTORE FAILED: {pkg}: {output}")
    data["disabled_packages"] = remaining
    save_backup(data)


def current_setting(key):
    result = shell("settings", "get", "global", key)
    value = result.stdout.strip()
    return value if value and value != "null" else "1"


def set_animations():
    data = load_backup()
    if data["animation_original"] is None:
        data["animation_original"] = {
            key: current_setting(key) for key in ANIMATION_KEYS
        }
        save_backup(data)
    for key in ANIMATION_KEYS:
        result = shell("settings", "put", "global", key, "0.5")
        print(f"{key}: set to 0.5")
    log("Applied 0.5x animation profile")


def restore_animations():
    data = load_backup()
    original = data.get("animation_original")
    if not original:
        print("No animation changes recorded by this script; leaving settings unchanged.")
        return
    for key in ANIMATION_KEYS:
        value = str(original.get(key, "1"))
        shell("settings", "put", "global", key, value)
        print(f"{key}: restored to {value}")
    data["animation_original"] = None
    save_backup(data)
    log("Restored animation scales")


def set_standby_bucket():
    installed_user = packages("-3")
    candidates = [(pkg, name) for pkg, name in discover_non_system_apps().items()
                  if pkg in installed_user and pkg not in PROTECTED]
    if not candidates:
        print("No eligible optional user apps found.")
        return
    print("\nRestricted bucket may delay background work and notifications.")
    for i, (pkg, name) in enumerate(candidates, 1):
        print(f"{i:2}. {name} — {pkg}")
    raw = input("Choose app numbers to restrict (comma-separated): ").strip()
    if not raw:
        return
    data = load_backup()
    for token in raw.split(","):
        try:
            index = int(token.strip()) - 1
            if not 0 <= index < len(candidates):
                continue
            pkg, name = candidates[index]
            if pkg not in data["standby_buckets"]:
                old = shell("am", "get-standby-bucket", pkg).stdout.strip()
                data["standby_buckets"][pkg] = old if old else "active"
                save_backup(data)
            result = shell("am", "set-standby-bucket", pkg, "restricted")
            print(f"{name}: {(result.stdout + result.stderr).strip() or 'restriction requested'}")
            log(f"STANDBY RESTRICTED: {pkg}")
        except ValueError:
            print(f"Skipping invalid selection: {token}")


def restore_standby_buckets():
    data = load_backup()
    for pkg, bucket in data["standby_buckets"].items():
        if pkg in PROTECTED:
            continue
        if not bucket or "unknown" in bucket.lower():
            bucket = "active"
        result = shell("am", "set-standby-bucket", pkg, str(bucket))
        print(f"{pkg}: restored bucket {bucket} ({(result.stdout + result.stderr).strip()})")
    data["standby_buckets"] = {}
    save_backup(data)




def _load_apk_manifest_packages():
    """
    Read package names from the three APK backup manifests.
    These manifests prove APK backup presence, not whether an app was enabled
    before debloating; that state is tracked separately in backup.json.
    """
    manifest_locations = [
        XIAOMI_BACKUP_DIR / "manifest.json",
        USER_APK_BACKUP_DIR / "manifest.json",
        OTHER_APK_BACKUP_DIR / "manifest.json",
    ]
    backed_up = set()
    for manifest_path in manifest_locations:
        if not manifest_path.is_file():
            continue
        try:
            manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
            package_map = manifest.get("packages", {})
            if isinstance(package_map, dict):
                backed_up.update(package_map.keys())
        except (OSError, json.JSONDecodeError, AttributeError):
            print(f"[MANIFEST WARNING] Could not read {manifest_path}")
    return backed_up


def revert_all_disabled_bloat():
    """
    Best-effort recovery using both live Android state and the toolkit restore
    manifest. Only currently-disabled packages are candidates for re-enabling.
    """
    print("\n" + "=" * 66)
    print("              REVERT BLOAT — MANIFEST-AWARE RECOVERY")
    print("=" * 66)
    print("Checks the live disabled-package list and this toolkit's backup.json.")
    print("Already-enabled packages are skipped; stale restore records are cleaned.")
    print("Apps disabled outside this toolkit are identified separately.")
    print("APK manifests are checked for backup presence, but do not record")
    print("original enabled/disabled state.")
    print("\nNo apps are uninstalled and no app data is erased.")

    result = adb(["shell", "pm", "list", "packages", "-d"], timeout=45)
    if result.returncode != 0:
        print("[ERROR] Could not query disabled packages.")
        print((result.stderr or result.stdout).strip())
        return

    currently_disabled = {
        line.strip().removeprefix("package:").strip()
        for line in result.stdout.splitlines()
        if line.strip().startswith("package:")
    }

    data = load_backup()
    recorded_list = data.get("disabled_packages", [])
    recorded = set(recorded_list) if isinstance(recorded_list, list) else set()
    backed_up = _load_apk_manifest_packages()

    # Records no longer disabled do not need restoration; prune them safely.
    already_enabled = sorted(recorded - currently_disabled)
    if already_enabled:
        print("\n[ALREADY ENABLED — no restore needed]")
        for package in already_enabled:
            print(f"  ✓ {package}")
        data["disabled_packages"] = sorted(recorded & currently_disabled)
        save_backup(data)

    # Live disabled packages are the actual restore candidates.
    candidates = sorted(currently_disabled)
    saved_assistant = isinstance(data.get("assistant_settings_original"), dict)
    saved_minus_one = (
        isinstance(data.get("minus_one_page_original"), dict)
        and data["minus_one_page_original"].get("captured")
    )
    if not candidates and not saved_assistant and not saved_minus_one:
        print("\n[OK] No disabled packages or saved settings found.")
        confirm = input("Run ART speed-profile optimization anyway? Type REVERT ALL: ").strip()
        if confirm == "REVERT ALL":
            optimize_all_apps_art()
        else:
            print("Cancelled. No changes were made.")
        return
    if not candidates:
        print("\n[OK] No disabled packages found.")
    else:
        print(f"\nFound {len(candidates)} currently disabled package(s):")
    for package in candidates:
        origin = "RECORDED BY THIS TOOLKIT" if package in recorded else "NOT IN TOOLKIT RESTORE LIST"
        apk_status = "APK BACKED UP" if package in backed_up else "NO APK BACKUP FOUND"
        print(f"  • {package}")
        print(f"      State: {origin} | {apk_status}")

    if candidates:
        print("\nThe APK backup status is informational: enabling an installed package")
        print("does not require an APK backup. Packages not in backup.json may have")
        print("been disabled manually or by another debloater.")
    if saved_assistant or saved_minus_one:
        print("\nSaved Android settings will also be restored:")
        if saved_assistant:
            print("  • Original Digital Assistant / voice interaction selections")
        if saved_minus_one:
            print("  • Original HyperOS -1 page setting")
    confirm = input("\nType REVERT ALL to restore disabled packages and saved settings: ").strip()
    if confirm != "REVERT ALL":
        print("Cancelled. No package states or settings were changed.")
        return

    succeeded = []
    failed = []

    for index, package in enumerate(candidates, 1):
        print(f"\n[{index}/{len(candidates)}] Enabling {package} ...")
        enable_result = shell("pm", "enable", "--user", "0", package, timeout=45)
        message = (enable_result.stdout + enable_result.stderr).strip()

        verify = adb(["shell", "pm", "list", "packages", "-d", package], timeout=30)
        still_disabled = any(
            line.strip() == f"package:{package}"
            for line in verify.stdout.splitlines()
        )

        if enable_result.returncode == 0 and not still_disabled:
            print(f"[OK] {message or 'Package is no longer listed as disabled.'}")
            succeeded.append(package)
            log(f"REVERT BLOAT ENABLED: {package}")
        else:
            detail = message or verify.stderr.strip() or "Package remains disabled."
            print(f"[FAILED / STILL DISABLED] {detail}")
            failed.append(package)
            log(f"REVERT BLOAT FAILED: {package}: {detail}")

    # Keep only failed packages that this toolkit had previously recorded.
    # Do not add externally-disabled packages to the normal Restore manifest.
    data = load_backup()
    current_recorded = set(
        data.get("disabled_packages", [])
        if isinstance(data.get("disabled_packages", []), list) else []
    )
    failed_recorded = current_recorded.intersection(failed)
    data["disabled_packages"] = sorted(failed_recorded)
    save_backup(data)

    print("\n" + "-" * 66)
    print(f"Re-enabled: {len(succeeded)}")
    print(f"Still disabled / failed: {len(failed)}")
    print(f"Toolkit restore records still needing retry: {len(failed_recorded)}")
    if failed:
        print("\nPackages needing manual review or another retry:")
        for package in failed:
            print(f"  • {package}")
    print("\n[SETTINGS] Restoring saved Digital Assistant selections...")
    restore_digital_assistant_settings()
    print("\n[SETTINGS] Restoring saved HyperOS -1 page setting...")
    restore_minus_one_page_setting()
    print("\n[PERFORMANCE] Re-running ART compilation after Revert Bloat...")
    optimize_all_apps_art()

    print("\nRecovery is best-effort. It cannot reinstall uninstalled apps or")
    print("recover deleted system files. Review any package that fails to enable.")


def run_restore():
    print("\\n=== RESTORE ===")
    print("This restores app states and settings recorded by this script.")
    print("It does not reinstall apps, restore private app data, or reset the phone.")
    confirm = input("Type RESTORE to continue: ").strip()
    if confirm != "RESTORE":
        print("Cancelled. Nothing was changed.")
        return

    print("\\n[1/5] Re-enabling apps disabled by this script...")
    restore_disabled()
    print("\\n[2/5] Restoring saved animation settings...")
    restore_animations()
    print("\\n[3/5] Restoring saved background standby buckets...")
    restore_standby_buckets()
    print("\\n[4/5] Restoring saved digital-assistant settings...")
    restore_digital_assistant_settings()
    print("\\n[5/5] Restoring saved HyperOS -1 page setting...")
    restore_minus_one_page_setting()
    print("\\nRestore pass finished. Any failed app or setting restores remain recorded for retry.")


def _package_state_sets():
    """Fetch package state sets once for read-only inspection features."""
    return packages(), packages("-s"), packages("-3"), packages("-d")


def smart_package_scanner():
    """Classify installed packages without changing device state."""
    print("\n=== SMART PACKAGE SCANNER — READ ONLY ===")
    all_pkgs, system, user_pkgs, disabled = _package_state_sets()
    known_labels = {}
    known_labels.update(OPTIONAL_USER_APPS)
    known_labels.update(OPTIONAL_XIAOMI_APPS)
    known_labels.update(OPTIONAL_GOOGLE_SYSTEM_APPS)

    groups = {
        "PROTECTED / CRITICAL": [],
        "GOOGLE OPTIONAL SYSTEM COMPONENTS": [],
        "XIAOMI / OEM COMPONENTS": [],
        "THIRD-PARTY / USER APPS": [],
        "OTHER ANDROID SYSTEM COMPONENTS": [],
    }
    for pkg in sorted(all_pkgs):
        if pkg in PROTECTED:
            group = "PROTECTED / CRITICAL"
        elif pkg in OPTIONAL_GOOGLE_SYSTEM_APPS:
            group = "GOOGLE OPTIONAL SYSTEM COMPONENTS"
        elif is_xiaomi_package(pkg):
            group = "XIAOMI / OEM COMPONENTS"
        elif pkg in user_pkgs:
            group = "THIRD-PARTY / USER APPS"
        elif pkg in system:
            group = "OTHER ANDROID SYSTEM COMPONENTS"
        else:
            group = "THIRD-PARTY / USER APPS"

        state = "DISABLED" if pkg in disabled else "enabled"
        label = known_labels.get(pkg, pkg)
        groups[group].append((pkg, label, state))

    lines = [
        "REDMI 13 HYPEROS — SMART PACKAGE SCAN",
        f"Timestamp: {datetime.now().isoformat(timespec='seconds')}",
        f"Installed: {len(all_pkgs)} | System (-s): {len(system)} | User (-3): {len(user_pkgs)} | Disabled: {len(disabled)}",
        "Classification is heuristic: Android's -s/-3 flags and package namespaces are not proof of app purpose or origin.",
    ]
    print(f"Installed: {len(all_pkgs)} | System: {len(system)} | User: {len(user_pkgs)} | Disabled: {len(disabled)}")
    for group_name, entries in groups.items():
        lines.append(f"\n=== {group_name} ({len(entries)}) ===")
        print(f"\n--- {group_name} ({len(entries)}) ---")
        for pkg, label, state in entries:
            row = f"[{state}] {label} — {pkg}"
            print("  " + row)
            lines.append(row)

    report = REPORT_DIR / f"smart-scan-{datetime.now().strftime('%Y%m%d-%H%M%S')}.txt"
    report.write_text("\n".join(lines) + "\n", encoding="utf-8")
    print(f"\n[REPORT SAVED] {report}")
    print("No package state was changed.")


def dry_run_preview():
    """Let the user select candidates and preview actions without mutation."""
    print("\n=== DRY RUN / DEBLOAT PREVIEW — NO CHANGES ===")
    available = get_debloat_candidates()
    if not available:
        print("No enabled optional candidates were found.")
        print("Already-disabled packages are not offered again.")
        return

    print("Select package numbers to preview, or press Enter to preview all candidates.")
    for index, (pkg, label) in enumerate(available, 1):
        print(f"  {index:2}. {label} — {pkg}")
    raw = input("Selection [all/1,2,...] (Enter = all): ").strip().lower()
    if not raw or raw == "all":
        selected = available
    else:
        selected = []
        seen = set()
        for token in raw.split(","):
            try:
                number = int(token.strip())
                if not 1 <= number <= len(available):
                    raise ValueError
            except ValueError:
                print(f"[IGNORED] Invalid selection: {token!r}")
                continue
            pkg, label = available[number - 1]
            if pkg not in seen:
                selected.append((pkg, label))
                seen.add(pkg)

    if not selected:
        print("No valid packages selected. Nothing changed.")
        return

    print("\nPREVIEW — commands that would be considered:")
    for pkg, label in selected:
        if pkg in PROTECTED:
            action = "BLOCKED BY PROTECTED-PACKAGE LIST"
        elif pkg in system_packages() and pkg not in OPTIONAL_GOOGLE_SYSTEM_APPS:
            action = "SKIP — SYSTEM PACKAGE GUARD"
        elif pkg in OPTIONAL_GOOGLE_SYSTEM_APPS:
            action = "TRY standard: pm disable-user --user 0 (HyperOS may reject it)"
        else:
            action = "TRY standard: pm disable-user --user 0"
        print(f"  {label} — {pkg}\n      {action}")

    print("\nBackup status (read-only check):")
    backup_ok = check_all_backups(verbose=True, include_user=False)
    print("Required backup check: PASS" if backup_ok else "Required backup check: INCOMPLETE — real debloat would first require verified backups")
    print("[DRY RUN COMPLETE] No commands that change package state were executed.")


def restore_manager():
    """Show live disabled state against toolkit records; optionally restore records."""
    print("\n=== ADVANCED RESTORE MANAGER ===")
    data = load_backup()
    recorded_raw = data.get("disabled_packages", [])
    recorded = set(recorded_raw if isinstance(recorded_raw, list) else [])
    live_disabled = packages("-d")
    backed_up = _load_apk_manifest_packages()

    print(f"Toolkit restore records: {len(recorded)}")
    print(f"Currently disabled packages on phone: {len(live_disabled)}")
    if not recorded and not live_disabled:
        print("No disabled packages or toolkit restore records found.")
        return

    print("\nPACKAGE STATUS")
    for pkg in sorted(recorded | live_disabled):
        in_record = pkg in recorded
        is_disabled = pkg in live_disabled
        if in_record and is_disabled:
            status = "DISABLED — toolkit restore pending"
        elif in_record and not is_disabled:
            status = "ENABLED — stale record can be cleaned"
        elif is_disabled:
            status = "DISABLED — not recorded by this toolkit"
        else:
            status = "unknown"
        apk = "APK backup present" if pkg in backed_up else "no APK backup found"
        print(f"  [{status}] {pkg} ({apk})")

    print("\nAPK backup presence does not determine whether an installed package can be enabled.")
    print("Only packages recorded in backup.json are restored by the normal Restore action.")
    answer = input("Type RESTORE to retry recorded app restores, or press Enter to return: ").strip()
    if answer == "RESTORE":
        restore_disabled()
    elif answer:
        print("No action taken.")


def performance_analyzer():
    """Collect a concise, read-only snapshot of CPU, memory, storage and battery."""
    print("\n=== PERFORMANCE ANALYZER — READ ONLY SNAPSHOT ===")
    stamp = datetime.now().strftime("%Y%m%d-%H%M%S")
    sections = []
    commands = [
        ("DEVICE", ["getprop", "ro.product.model"]),
        ("ANDROID", ["getprop", "ro.build.version.release"]),
        ("CPU SNAPSHOT", ["top", "-b", "-n", "1"]),
        ("MEMORY", ["cat", "/proc/meminfo"]),
        ("STORAGE", ["df", "-h", "/data"]),
        ("BATTERY", ["dumpsys", "battery"]),
        ("POWER PROFILE", ["dumpsys", "power"]),
    ]
    for title, command in commands:
        result = shell(*command, timeout=60)
        content = (result.stdout or "") + (result.stderr or "")
        sections.append(f"===== {title} =====\n{content.strip()}\n")
        print(f"[COLLECTED] {title}")

    report = REPORT_DIR / f"performance-{stamp}.txt"
    report.write_text("\n".join(sections), encoding="utf-8")

    mem_result = shell("cat", "/proc/meminfo")
    print("\nMEMORY SUMMARY")
    for line in mem_result.stdout.splitlines():
        if line.startswith(("MemTotal:", "MemAvailable:", "SwapTotal:", "SwapFree:")):
            print("  " + line)
    storage = shell("df", "-h", "/data")
    print("\nSTORAGE SUMMARY")
    print(storage.stdout.strip() or storage.stderr.strip() or "Storage summary unavailable.")
    battery = shell("dumpsys", "battery")
    for line in battery.stdout.splitlines():
        if any(key in line.lower() for key in ("level:", "status:", "health:", "temperature:", "plugged:")):
            print("  " + line.strip())
    print(f"\n[REPORT SAVED] {report}")
    print("This is a point-in-time snapshot, not a benchmark or guaranteed battery-health test.")


def package_information_viewer():
    """Inspect one installed package using read-only Package Manager commands."""
    print("\n=== PACKAGE INFORMATION VIEWER ===")
    installed = packages()
    pkg = input("Enter exact package name (or Enter to cancel): ").strip()
    if not pkg:
        return
    if pkg not in installed:
        print(f"[NOT INSTALLED] {pkg}")
        return

    sections = []
    queries = [
        ("APK PATHS", ["pm", "path", pkg]),
        ("INSTALLER", ["pm", "list", "packages", "-i", pkg]),
        ("PACKAGE DUMP", ["dumpsys", "package", pkg]),
    ]
    for title, command in queries:
        result = shell(*command, timeout=60)
        output = (result.stdout or "") + (result.stderr or "")
        sections.append(f"===== {title} =====\n{output.strip()}\n")

    dump = sections[-1]
    lines = dump.splitlines()
    # The complete package dump is saved; print a bounded excerpt for terminal usability.
    print("\nPACKAGE SUMMARY")
    for line in lines[:100]:
        print(line)
    report = REPORT_DIR / f"package-{pkg}-{datetime.now().strftime('%Y%m%d-%H%M%S')}.txt"
    report.write_text("\n".join(sections), encoding="utf-8")
    print(f"\nFull package information saved: {report}")
    print("Inspection is read-only; no permissions or package states were changed.")


def backup_manager():
    """Verify or create APK backups without deleting or overwriting old backup files."""
    print("\n=== APK BACKUP MANAGER ===")
    print(f"Xiaomi factory APKs:       {XIAOMI_BACKUP_DIR}")
    print(f"Personal/user APKs:        {USER_APK_BACKUP_DIR}")
    print(f"Other non-system APKs:     {OTHER_APK_BACKUP_DIR}")
    print(f"Restore state / settings:  {BACKUP_FILE}")
    print("APK backups do not contain private app data, accounts, messages or login sessions.")
    print("\n[1] Verify required APK backups (Xiaomi + other non-system)")
    print("[2] Verify all backups, including personal apps")
    print("[3] Create/update required APK backups")
    print("[4] Create/update backups including personal apps")
    print("[0] Return")
    choice = input("Choose: ").strip()
    if choice == "1":
        check_all_backups(verbose=True, include_user=False)
    elif choice == "2":
        check_all_backups(verbose=True, include_user=True)
    elif choice in {"3", "4"}:
        include_user = choice == "4"
        if input("Type BACKUP to proceed: ").strip() != "BACKUP":
            print("Cancelled; existing backups were not changed.")
            return
        if create_all_backups(include_user=include_user):
            print("[OK] Backup operation completed and verification passed.")
        else:
            print("[WARNING] Backup operation was incomplete. Debloat will remain blocked until required backups verify.")
    elif choice != "0":
        print("Unknown option.")


def _supports_color():
    return sys.stdout.isatty() and not bool(__import__("os").environ.get("NO_COLOR"))


def _paint(text, color):
    if not _supports_color():
        return text
    palette = {
        "cyan": "\033[96m",
        "green": "\033[92m",
        "yellow": "\033[93m",
        "red": "\033[91m",
        "blue": "\033[94m",
        "bold": "\033[1m",
        "dim": "\033[2m",
    }
    return f"{palette.get(color, '')}{text}\033[0m"


def menu():
    """Interactive v6.2 maintenance dashboard."""
    while True:
        print("\n" + _paint("╔══════════════════════════════════════════════════════════════╗", "cyan"))
        print(_paint("║             REDMI 13 • HYPEROS TOOLKIT v7.2                 ║", "bold"))
        print(_paint("║                       FEDORA / ADB                          ║", "cyan"))
        print(_paint("╚══════════════════════════════════════════════════════════════╝", "cyan"))
        print(_paint("  DEBLOAT & PACKAGE INTELLIGENCE", "bold"))
        print("  [1] Instant Debloat          — optional apps + digital assistant reset")
        print("  [2] Custom Debloat           — select optional apps")
        print("  [3] Smart Package Scanner    — classify all installed packages")
        print("  [4] Dry Run / Preview        — preview without changing the phone")
        print("  [5] Package Information      — inspect one installed package")
        print()
        print(_paint("  RESTORE & BACKUPS", "bold"))
        print("  [6] Restore                  — restore apps and saved settings")
        print("  [7] Advanced Restore Manager — compare live state with restore records")
        print("  [8] Revert Bloat             — attempt to enable all disabled packages")
        print("  [9] APK Backup Manager       — verify/create APK backups")
        print()
        print(_paint("  DEVICE & PERFORMANCE", "bold"))
        print("  [10] Performance Analyzer    — CPU, RAM, storage and battery snapshot")
        print("  [11] Full Diagnostics        — detailed device report")
        print("  [12] Package Inventory       — export installed package lists")
        print("  [13] Show Optional Apps      — inspect detected non-system apps")
        print("  [14] Animation Profile       — set reversible 0.5x animations")
        print("  [15] Restore Animations      — restore saved animation scales")
        print("  [16] Standby Bucket          — optionally restrict selected user apps")
        print("  [17] Restore Standby Buckets — restore saved standby buckets")
        print()
        print(_paint("  [0] Exit", "red"))
        print(_paint("─" * 64, "cyan"))
        print(_paint("  Safety: no root, no package uninstall, no factory reset.", "dim"))

        choice = input("\nSelect an action [0-17]: ").strip()
        actions = {
            "1": run_instant_debloat,
            "2": run_debloat,
            "3": smart_package_scanner,
            "4": dry_run_preview,
            "5": package_information_viewer,
            "6": run_restore,
            "7": restore_manager,
            "8": revert_all_disabled_bloat,
            "9": backup_manager,
            "10": performance_analyzer,
            "11": diagnostics,
            "12": export_inventory,
            "13": show_optional_apps,
            "14": set_animations,
            "15": restore_animations,
            "16": set_standby_bucket,
            "17": restore_standby_buckets,
        }
        if choice == "0":
            print("\nGoodbye.")
            return
        action = actions.get(choice)
        if action:
            action()
        else:
            print("Unknown choice. Enter a number from 0 to 17.")
        input("\nPress Enter to return to the main menu...")

def main():
    print("REDMI 13 HYPEROS DEBLOAT v7.2 — Linux / Windows / ADB / no root")
    print("Xiaomi and other non-system APK backups are required; downloaded-app APK backup is optional.")
    print("Includes Smart Scanner, Dry Run, Restore Manager, Performance Analyzer and Backup Manager.")
    if not ensure_adb_installed():
        return
    check_connection()
    print("\n=== STARTUP BACKUP STATUS ===")
    check_all_backups(verbose=True, include_user=False)
    menu()

if __name__ == "__main__":
    try:
        main()
    except KeyboardInterrupt:
        print("\nCancelled.")
    except subprocess.TimeoutExpired:
        print("\nADB command timed out. Check the USB connection and try again.")
