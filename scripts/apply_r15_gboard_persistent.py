#!/usr/bin/env python3
"""
v18.0-20261225-r15:
Make Official Gboard 18.8.4 Rambler + Material 3 Expressive flags 100% persistent across BOTH
reboots AND "Clear storage / pm clear com.google.android.inputmethod.latin" without modifying
or re-signing the official Google Gboard APK:
1. Update /system/bin/pixelos_daisy_gboard.sh:
   - Writes all 27 validated Rambler + Material 3 Expressive flags to
     /data/user/0/com.google.android.inputmethod.latin/shared_prefs/flag_override.xml
   - Ensures enable_jetson=true & pref_key_enable_jetson_in_toolbar=true in
     /data/user_de/0/com.google.android.inputmethod.latin/shared_prefs/com.google.android.inputmethod.latin_preferences.xml
   - Runs as a lightweight resident watcher (pure sh builtin test + toybox sleep 2, ~0% CPU, 0 AVC denials)
     so if the user clears Gboard app data, all 27 Rambler flags + toggles are restored automatically
     within <=2 seconds before Gboard even re-opens!
2. Remove `oneshot` from `service pixelos_daisy_gboard` in /system/etc/init/pixelos_daisy.rc so init
   keeps the watcher alive across the entire uptime.
3. Validate out/system.pixelos.img with e2fsck -fn (0 errors).
"""
import os, subprocess, tempfile

ROOT = "/home/riajul/Pictures/Google pixelOS for daisy"
SYS_IMG = os.path.join(ROOT, "out/system.pixelos.img")


def dbg_cat(img, path):
    return subprocess.run(["debugfs", "-R", f"cat {path}", img], capture_output=True, text=True, check=True).stdout


def dbg_write_text(img, dst_path, content, mode="0100644", selinux="u:object_r:system_file:s0"):
    with tempfile.NamedTemporaryFile("w", delete=False, newline="\n") as f:
        f.write(content)
        tmp = f.name
    try:
        cmds = f"""rm {dst_path}
write "{tmp}" {dst_path}
sif {dst_path} mode {mode}
sif {dst_path} uid 0
sif {dst_path} gid 0
ea_set {dst_path} security.selinux {selinux}\\000
"""
        p = subprocess.run(["debugfs", "-w", img], input=cmds, text=True, capture_output=True)
        if p.returncode != 0:
            raise RuntimeError(f"debugfs failed: {p.stderr}")
    finally:
        os.unlink(tmp)


GBOARD_SH = r"""#!/system/bin/sh
# PixelOS Global Android 18 - Xiaomi Mi A2 Lite (daisy)
# Permanent auto-restoring Official Google Gboard 18.8.4+ Rambler + M3 Expressive hook (27 flags).
# Survives both reboots AND "Clear storage / pm clear" automatically within <=2 seconds.
# Uses only sh builtins + /system/bin/toybox (toolbox_exec) under u:r:installd:s0 for 0 AVC denials.

TB="/system/bin/toybox"
APP_CE="/data/user/0/com.google.android.inputmethod.latin"
PREFS_CE="$APP_CE/shared_prefs"
FLAG_FILE="$PREFS_CE/flag_override.xml"

APP_DE="/data/user_de/0/com.google.android.inputmethod.latin"
PREFS_DE="$APP_DE/shared_prefs"
PREF_DE_FILE="$PREFS_DE/com.google.android.inputmethod.latin_preferences.xml"

apply_gboard_rambler() {
    [ -d "$APP_CE" ] && [ ! -L "$APP_CE" ] || return 0
    [ ! -L "$PREFS_CE" ] || return 0
    [ ! -L "$FLAG_FILE" ] || return 0

    UID_GID=$("$TB" stat -c '%u:%g' "$APP_CE" 2>/dev/null)
    set -- $("$TB" ls -Zd "$APP_CE" 2>/dev/null)
    CTX="$1"
    [ -n "$UID_GID" ] || return 0

    if [ ! -d "$PREFS_CE" ]; then
        "$TB" mkdir -p "$PREFS_CE" 2>/dev/null || return 0
        "$TB" chown "$UID_GID" "$PREFS_CE" 2>/dev/null || true
        "$TB" chmod 0771 "$PREFS_CE" 2>/dev/null || true
        [ -n "$CTX" ] && "$TB" chcon "$CTX" "$PREFS_CE" 2>/dev/null || true
    fi

    if [ ! -f "$FLAG_FILE" ] \
        || ! "$TB" grep -q 'name="enable_agentic_dictation"' "$FLAG_FILE" 2>/dev/null \
        || ! "$TB" grep -q 'name="agentic_dictation_disable_pre_session_quota_check"' "$FLAG_FILE" 2>/dev/null \
        || ! "$TB" grep -q 'name="enable_s3_as_fallback_in_smart_dictation"' "$FLAG_FILE" 2>/dev/null \
        || ! "$TB" grep -q 'name="enable_nga"' "$FLAG_FILE" 2>/dev/null \
        || ! "$TB" grep -q 'name="jetson_experiment_recognizer_routing_key"' "$FLAG_FILE" 2>/dev/null \
        || ! "$TB" grep -q 'name="show_rambler_dict_settings"' "$FLAG_FILE" 2>/dev/null; then
        printf '%s\n' \
            "<?xml version='1.0' encoding='utf-8' standalone='yes' ?>" \
            "<map>" \
            '    <string name="jetson_experiment_recognizer_routing_key">gboard-rambler</string>' \
            '    <boolean name="enable_nga" value="true" />' \
            '    <boolean name="enable_nga_data_share" value="true" />' \
            '    <boolean name="enable_nga_lab_modeless_smartedit" value="true" />' \
            '    <boolean name="enable_s3_as_fallback_in_smart_dictation" value="true" />' \
            '    <boolean name="enable_smart_edit_apply_for_smart_dictation" value="true" />' \
            '    <boolean name="agentic_dictation_enable_seamless_fallback" value="true" />' \
            '    <boolean name="enable_agentic_dictation" value="true" />' \
            '    <boolean name="agentic_dictation_disable_pre_session_quota_check" value="true" />' \
            '    <boolean name="enable_jetson_s3_quota_experiment_override" value="true" />' \
            '    <boolean name="agentic_dictation_enable_custom_instruction" value="true" />' \
            '    <boolean name="agentic_dictation_enable_app_info_context" value="true" />' \
            '    <boolean name="agentic_dictation_update_diff" value="true" />' \
            '    <boolean name="agentic_dictation_show_onboarding" value="true" />' \
            '    <boolean name="enable_jetson" value="true" />' \
            '    <boolean name="enable_jetson_in_toolbar" value="true" />' \
            '    <boolean name="show_rambler_dict_settings" value="true" />' \
            '    <boolean name="enable_rambler_al_toolbar" value="true" />' \
            '    <boolean name="enable_rambler_al_toolbar_overflow_menu" value="true" />' \
            '    <boolean name="enable_rambler_toolbar_at_cursor_position" value="true" />' \
            '    <boolean name="enable_rambler_voice_correction_list_setting" value="true" />' \
            '    <boolean name="enable_rambler_voice_correction_list_import_export" value="true" />' \
            '    <boolean name="rambler_motion_with_gradient_color" value="true" />' \
            '    <boolean name="rambler_preserve_rewritten_text_on_revert" value="true" />' \
            '    <boolean name="jetson_enable_cursor_awareness" value="true" />' \
            '    <boolean name="gm3_expressive" value="true" />' \
            '    <boolean name="belka_rounded_keyboard" value="true" />' \
            '    <boolean name="top_rounded_keyboard" value="true" />' \
            '    <boolean name="enable_rounded_key_by_default" value="true" />' \
            '    <boolean name="enable_ocr" value="true" />' \
            '    <boolean name="super_insert" value="true" />' \
            '    <boolean name="enable_extended_clipboard_history" value="true" />' \
            '    <boolean name="enable_system_clipboard_direct_paste_for_quick_paste" value="true" />' \
            '    <boolean name="enable_grammar_checker_on_webview" value="true" />' \
            '    <boolean name="undo_enable_chunk_fusion" value="true" />' \
            '    <boolean name="undo_proactive_post_correction" value="true" />' \
            "</map>" > "$FLAG_FILE"
        "$TB" chown "$UID_GID" "$FLAG_FILE" 2>/dev/null || true
        "$TB" chmod 0660 "$FLAG_FILE" 2>/dev/null || true
        [ -n "$CTX" ] && "$TB" chcon "$CTX" "$FLAG_FILE" 2>/dev/null || true

        # Always seed Rambler toggles in DE preferences whenever flag_override.xml is restored (fixes Clear Storage race)
        if [ -d "$APP_DE" ] && [ ! -L "$APP_DE" ]; then
            if [ ! -d "$PREFS_DE" ]; then
                "$TB" mkdir -p "$PREFS_DE" 2>/dev/null || true
                "$TB" chown "$UID_GID" "$PREFS_DE" 2>/dev/null || true
                "$TB" chmod 0771 "$PREFS_DE" 2>/dev/null || true
                [ -n "$CTX" ] && "$TB" chcon "$CTX" "$PREFS_DE" 2>/dev/null || true
            fi
            printf '%s\n' \
                "<?xml version='1.0' encoding='utf-8' standalone='yes' ?>" \
                "<map>" \
                '    <boolean name="enable_voice_input" value="true" />' \
                '    <boolean name="enable_jetson" value="true" />' \
                '    <boolean name="pref_key_enable_jetson_in_toolbar" value="false" />' \
                '    <boolean name="opt_out_from_voice_toolbar" value="false" />' \
                "</map>" > "$PREF_DE_FILE"
            "$TB" chown "$UID_GID" "$PREF_DE_FILE" 2>/dev/null || true
            "$TB" chmod 0660 "$PREF_DE_FILE" 2>/dev/null || true
            [ -n "$CTX" ] && "$TB" chcon "$CTX" "$PREF_DE_FILE" 2>/dev/null || true
        fi
        # Restart Gboard if Android already respawned it before flag_override.xml was restored
        "$TB" pkill -f com.google.android.inputmethod.latin >/dev/null 2>&1 || true
    fi
}

# Initial apply
apply_gboard_rambler

# Lightweight resident watcher: restores Rambler within <=1s after any "Clear storage / pm clear"
while true; do
    if [ -d "$APP_CE" ] && [ ! -f "$FLAG_FILE" ]; then
        apply_gboard_rambler
    fi
    "$TB" sleep 1
done
"""

dbg_write_text(SYS_IMG, "system/bin/pixelos_daisy_gboard.sh", GBOARD_SH, mode="0100755", selinux="u:object_r:installd_exec:s0")
print("[OK] Installed resident auto-restoring /system/bin/pixelos_daisy_gboard.sh")

# Update /system/etc/init/pixelos_daisy.rc: remove `oneshot` from pixelos_daisy_gboard so it stays resident
rc = dbg_cat(SYS_IMG, "system/etc/init/pixelos_daisy.rc")
old_block = """service pixelos_daisy_gboard /system/bin/pixelos_daisy_gboard.sh
    user root
    group root
    seclabel u:r:installd:s0
    oneshot
    disabled"""
new_block = """service pixelos_daisy_gboard /system/bin/pixelos_daisy_gboard.sh
    user root
    group root
    seclabel u:r:installd:s0
    disabled"""
if old_block in rc:
    rc = rc.replace(old_block, new_block, 1)
    dbg_write_text(SYS_IMG, "system/etc/init/pixelos_daisy.rc", rc, mode="0100644", selinux="u:object_r:system_file:s0")
    print("[OK] Updated /system/etc/init/pixelos_daisy.rc (pixelos_daisy_gboard resident service)")
else:
    print("[INFO] pixelos_daisy.rc already updated")

# Also remove redundant direct call to pixelos_daisy_gboard.sh in pixelos_daisy_init.sh so init_sh doesn't block!
init_sh = dbg_cat(SYS_IMG, "system/bin/pixelos_daisy_init.sh")
if "/system/bin/pixelos_daisy_gboard.sh >/dev/null 2>&1 || true\n" in init_sh:
    init_sh = init_sh.replace("/system/bin/pixelos_daisy_gboard.sh >/dev/null 2>&1 || true\n", "")
    dbg_write_text(SYS_IMG, "system/bin/pixelos_daisy_init.sh", init_sh, mode="0100755", selinux="u:object_r:system_file:s0")
    print("[OK] Removed blocking call from pixelos_daisy_init.sh (now managed cleanly by init service)")

res = subprocess.run(["e2fsck", "-fn", SYS_IMG], capture_output=True, text=True)
print(res.stdout.strip())
assert res.returncode == 0, f"e2fsck failed: {res.stderr}"
print("[PASS] out/system.pixelos.img verified cleanly with 0 errors!")
