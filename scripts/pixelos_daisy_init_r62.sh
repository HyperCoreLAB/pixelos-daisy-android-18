#!/system/bin/sh
# PixelOS Global Android 18 - Xiaomi Mi A2 Lite (daisy) Clean Init Script (r103)
# Runs as user root (UID 0, u:r:shell:s0) oneshot after sys.boot_completed=1.

LOGF="/data/local/tmp/pixelos_daisy_init_r103.log"
: > "$LOGF" 2>/dev/null || true
WARN_CNT=0

log_msg() {
    echo "[$(date '+%H:%M:%S')] $*" >> "$LOGF" 2>/dev/null || true
}

run_log() {
    out=$("$@" 2>&1)
    rc=$?
    if [ "$rc" -ne 0 ]; then
        WARN_CNT=$((WARN_CNT + 1))
        log_msg "WARN rc=$rc cmd='$*' out='$out'"
    fi
}

put_if_unset() {
    ns="$1"; key="$2"; val="$3"
    cur=$(settings get "$ns" "$key" 2>/dev/null)
    if [ -z "$cur" ] || [ "$cur" = "null" ]; then
        run_log settings put "$ns" "$key" "$val"
    fi
}

log_msg "start uid=$(id -u) r103"

# Wait up to 60s for user-0 CE storage before CE settings, QS tiles, and runtime grants
CE_WAIT=0
while [ "$CE_WAIT" -lt 60 ]; do
    [ "$(getprop sys.user.0.ce_available 2>/dev/null)" = "true" ] && break
    sleep 2
    CE_WAIT=$((CE_WAIT + 2))
done
log_msg "ce_available=$(getprop sys.user.0.ce_available 2>/dev/null) wait=${CE_WAIT}s"

# 1. Dual-SIM preferred network mode normalization (LTE/WCDMA/GSM = 9)
CUR_NET=$(settings get global preferred_network_mode 2>/dev/null)
case "$CUR_NET" in
    *20*|*23*|*24*|*25*|*26*|*27*|*28*|*29*|*30*|*31*|*32*|*33*)
        run_log settings put global preferred_network_mode 9,9
        run_log settings put global preferred_network_mode1 9
        run_log settings put global preferred_network_mode2 9
        ;;
esac

# 1b. One-time dirty-flash APN restore from patched /system/product/etc/apns-conf.xml (clean factory resets load it natively)
APN_MARKER="/data/local/tmp/.pixelos_r93_apn_restore"
if [ ! -f "$APN_MARKER" ]; then
    content delete --uri content://telephony/carriers/restore >/dev/null 2>&1 || true
    touch "$APN_MARKER" 2>/dev/null || true
    log_msg "r93 APN restore from apns-conf.xml complete"
fi

# 2. DeviceConfig sync lock + SystemUI ARMv8.0-safe overrides + one-time r64 stale-flag cleanup
run_log device_config set_sync_disabled_for_tests persistent
CLEAN_MARKER="/data/local/tmp/.pixelos_r64_clean_done"
if [ ! -f "$CLEAN_MARKER" ]; then
    for sf in \
        com.android.compose.animation.scene.complete_swipe_velocity_on_cancel \
        com.android.systemui.scene_overlays_interaction_barrier \
        com.android.systemui.global_actions_blur_sc_transaction \
        com.android.systemui.lockscreen_blur_throttling \
        com.android.systemui.clock_stack_update \
        com.android.systemui.shared.app_launch_quick_affordances; do
        cmd device_config clear_override systemui "$sf" >/dev/null 2>&1 || true
        cmd device_config delete systemui "$sf" >/dev/null 2>&1 || true
    done
    for lf in \
        com.android.launcher3.apply_ai_icon_for_archived_apps \
        com.google.android.apps.nexuslauncher.ai_icon_options \
        com.google.android.apps.nexuslauncher.fallback_ai_icon; do
        cmd device_config clear_override launcher "$lf" >/dev/null 2>&1 || true
        cmd device_config delete launcher "$lf" >/dev/null 2>&1 || true
    done
    for pp in \
        persist.device_config.systemui.com.android.compose.animation.scene.complete_swipe_velocity_on_cancel \
        persist.device_config.systemui.com.android.systemui.scene_overlays_interaction_barrier \
        persist.device_config.systemui.com.android.systemui.global_actions_blur_sc_transaction \
        persist.device_config.systemui.com.android.systemui.lockscreen_blur_throttling; do
        [ -n "$(getprop "$pp" 2>/dev/null)" ] && setprop "$pp" "" 2>/dev/null || true
    done
    touch "$CLEAN_MARKER" 2>/dev/null || true
    log_msg "r64 stale device_config cleanup complete"
fi

run_log device_config override systemui use_back_gesture_ml_model false
run_log device_config put systemui android.app.jank.app_jank_trace_trigger false
# Disable Adreno 506 SystemUI Compose blur shaders (fixes 77% SystemUI jank / 4950ms GPU stalls)
for sb in \
    com.android.systemui.notification_shade_blur \
    com.android.systemui.compose_blur_modifier_node \
    com.android.systemui.enable_lockscreen_blur \
    com.android.systemui.lockscreen_blur_for_notifications \
    com.android.systemui.lockscreen_bundle_header_blur; do
    run_log device_config override systemui "$sb" false
done

for st in \
    shortcut_appsearch_integration \
    android.app.media_suggestion_card \
    android.app.notification_transparent_badge_ring \
    android.app.fix_text_contrast_with_dimming \
    android.view.flags.scroll_to_top; do
    run_log device_config override systemui "$st" true
done
run_log device_config override system_performance android.server.fix_theme_overlay_error_palette true
run_log device_config override accessibility com.android.systemui.floating_menu_scrollability_fix true
run_log device_config override accessibility com.android.systemui.floating_menu_skip_redundant_target_load true
run_log device_config override notifications com.android.systemui.lockscreen_stack_height_layout_fix true
run_log device_config override notifications com.android.systemui.notif_focusable_with_qs_open true

# 3. High-multitasking & instant-resume profile: 32 cached processes + 2h empty timeout + ZRAM-backed retention
run_log device_config put activity_manager max_cached_processes 32
run_log device_config put activity_manager max_empty_time_millis 7200000
run_log device_config put activity_manager bg_current_drain_auto_restrict_abusive_apps_enabled false
run_log device_config put activity_manager bg_current_drain_monitor_enabled false
run_log device_config put activity_manager max_phantom_processes 64
run_log device_config put jobscheduler fc_applied_min_delay_ms 60000
run_log device_config put activity_manager_native_boot use_freezer false
run_log device_config put lmkd_native use_psi false
run_log device_config put lmkd_native kill_heaviest_task false
run_log device_config put lmkd_native swap_util_max 95
run_log device_config put lmkd_native swap_free_low_percentage 5
run_log device_config put runtime_native_boot usap_pool_enabled true
run_log device_config put runtime_native use_app_image_startup_cache true

# 4. IPS LCD Doze/black-screen fix + Display, Blur, Power, Badges & Gestures
run_log settings put secure restart_nap_after_start 0
run_log settings put secure doze_enabled 0
run_log settings put secure doze_always_on 0
run_log settings put secure doze_pulse_on_double_tap 0
run_log settings put secure doze_tap_gesture 0
run_log settings put secure screensaver_enabled 0
run_log settings put secure screensaver_activate_on_sleep 0
put_if_unset secure double_tap_to_wake 1
put_if_unset secure double_tap_to_sleep 1
# Force numeric notification count badges (2 = number badge; 1 = dot only)
run_log settings put secure notification_badging 2
aflags enable com.android.launcher3.enable_notification_count_badge >/dev/null 2>&1 || true

run_log settings put system min_refresh_rate 60.0
run_log settings put system peak_refresh_rate 60.0
run_log settings put global cached_apps_freezer disabled
run_log settings put global disable_window_blurs 1
wm disable-blur 1 >/dev/null 2>&1 || true
run_log settings put secure accessibility_reduce_transparency 0
run_log settings put secure sysui_rounded_content_padding 8
run_log settings put global heads_up_notifications_enabled 1
run_log settings put global notification_bubbles 1
run_log settings put secure notification_bubbles 1
run_log settings put global force_resizable_activities 1
run_log settings put global enable_freeform_support 1
run_log settings put global enable_non_resizable_multi_window 1
run_log settings put global wifi_scan_always_enabled 0
run_log settings put global ble_scan_always_enabled 0
run_log settings put global adaptive_battery_management_enabled 0
run_log settings put global app_standby_enabled 0
run_log settings put global wifi_power_save 0
run_log settings put secure charging_sounds_enabled 1
run_log settings put secure adaptive_charging_visible 1
run_log settings put global power_button_long_press 5
run_log settings put global power_button_long_press_duration_ms 250
run_log settings put secure long_press_power_for_assistant 1
# Keep animation scales at 1.0: 0.5 races Android 18 WindowManagerLsVis vs KeyguardViewMediator and deadlocks unlock transition
run_log settings put global window_animation_scale 1.0
run_log settings put global transition_animation_scale 1.0
run_log settings put global animator_duration_scale 1.0
run_log settings put global device_idle_constants light_after_inactive_to=300000,light_pre_idle_to=300000,light_idle_to=300000,light_max_idle_to=900000,inactive_to=1800000,sensing_to=0,locating_to=0,idle_after_inactive_to=1800000

put_if_unset global device_name "Pixel 11 Pro XL"
put_if_unset secure bluetooth_name "Pixel 11 Pro XL"
put_if_unset secure assistant com.google.android.googlequicksearchbox/com.google.android.voiceinteraction.GsaVoiceInteractionService
put_if_unset secure voice_interaction_service com.google.android.googlequicksearchbox/com.google.android.voiceinteraction.GsaVoiceInteractionService
put_if_unset secure voice_recognition_service com.google.android.googlequicksearchbox/com.google.android.voicesearch.serviceapi.GoogleRecognitionService

# One-time clean defaults: Gesture Nav, Power-Button Camera, Night Light + Extra Dim QS tiles
INIT_MARKER="/data/local/tmp/.pixelos_r62_init_done"
if [ ! -f "$INIT_MARKER" ]; then
    run_log cmd overlay enable com.android.internal.systemui.navbar.gestural
    run_log settings put secure double_tap_power_button_gesture_enabled 1
    run_log settings put secure camera_double_tap_power_gesture_disabled 0
    CUR_QS=$(settings get secure sysui_qs_tiles 2>/dev/null)
    if [ -n "$CUR_QS" ] && [ "$CUR_QS" != "null" ]; then
        NEW_QS="$CUR_QS"
        case ",$NEW_QS," in *,night,*) ;; *) NEW_QS="${NEW_QS},night" ;; esac
        case ",$NEW_QS," in *,reduce_brightness,*) ;; *) NEW_QS="${NEW_QS},reduce_brightness" ;; esac
        [ "$NEW_QS" != "$CUR_QS" ] && run_log settings put secure sysui_qs_tiles "$NEW_QS"
    fi
    touch "$INIT_MARKER" 2>/dev/null || true
fi

# 5. Pixel Launcher defaults (no AI-icon triggers)
for lflag in \
    com.android.launcher3.enable_notification_count_badge \
    com.android.launcher3.optimized_widget_model \
    com.android.launcher3.remove_hw_layer_on_swipe \
    com.android.launcher3.enable_expressive_folder_expansion \
    com.android.launcher3.enable_app_lock_shortcut \
    com.android.launcher3.force_monochrome_app_icons \
    com.android.launcher3.enable_widgets_section_in_options_menu \
    com.android.launcher3.enable_tap_to_move \
    com.android.launcher3.widget_config_then_add \
    com.android.launcher3.enable_responsive_workspace \
    com.android.launcher3.enable_recents_surface_touch_controller \
    com.android.launcher3.prevent_overlay_open_during_app_launch \
    com.android.launcher3.reset_home_surface_scale_and_alpha \
    com.android.launcher3.enable_home_task_dismiss_handling \
    com.android.launcher3.use_multisensory_manager_feedback \
    com.android.launcher3.dedupe_icon_cache_bitmaps \
    com.android.launcher3.gesture_papercuts_part2 \
    com.android.launcher3.enable_archived_app_custom_icon_shapes \
    com.android.launcher3.theme_restored_shortcut_icons \
    com.android.launcher3.fix_archived_app_label_icon_tint \
    com.android.launcher3.compose_snackbar_commit_dismissal_on_stop \
    com.android.systemui.shared.theme_archived_app_session_icons \
    com.android.systemui.shared.workspace_items_label_hidden \
    android.content.pm.archived_app_full_bleed_icons \
    android.view.flags.skip_drawing_cache_for_layers \
    ENABLE_SMARTSPACE_ENHANCED \
    INJECT_FALLBACK_APP_CORPUS_RESULTS \
    ENABLE_SETTINGS_OSE_CUSTOMIZATIONS; do
    run_log device_config override launcher "$lflag" true
done
run_log device_config override launcher com.android.launcher3.reapply_blur_on_window_visibility_change false
run_log device_config override launcher short_suggestion_cnt 4
run_log device_config override launcher_overview com.android.launcher3.enable_overview_select_text_view true
run_log device_config override launcher_search com.android.launcher3.bc25_theme_in_settings true
run_log device_config override launcher_search com.google.android.apps.nexuslauncher.unify_all_apps_thumbnail_cache true
run_log device_config override customization_picker com.android.wallpaper.enable_picker_main_screen_promo_carousel true
run_log device_config override customization_picker com.android.wallpaper.new_creative_wallpaper_category true

if pm path com.google.android.apps.nexuslauncher >/dev/null 2>&1; then
    pm grant com.google.android.apps.nexuslauncher android.permission.POST_NOTIFICATIONS >/dev/null 2>&1 || true
    cmd role add-role-holder android.app.role.HOME com.google.android.apps.nexuslauncher >/dev/null 2>&1 || true
    cmd package set-home-activity com.google.android.apps.nexuslauncher/.NexusLauncherActivity >/dev/null 2>&1 || true
    cmd notification allow_listener com.google.android.apps.nexuslauncher/com.android.launcher3.notification.NotificationListener >/dev/null 2>&1 || true
    dumpsys deviceidle whitelist +com.google.android.apps.nexuslauncher >/dev/null 2>&1 || true
    cmd appops set com.google.android.apps.nexuslauncher RUN_IN_BACKGROUND allow >/dev/null 2>&1 || true
    cmd appops set com.google.android.apps.nexuslauncher RUN_ANY_IN_BACKGROUND allow >/dev/null 2>&1 || true
    am set-standby-bucket com.google.android.apps.nexuslauncher active >/dev/null 2>&1 || true
fi

# 6. At a Glance / Smartspace (keep working; no on-device MDD/NowPlaying/AgentUnderstander triggers)
if pm path com.google.android.as >/dev/null 2>&1; then
    run_log cmd pcc_sandbox add-allowed-package com.google.android.as
    for perm in android.permission.ACCESS_COARSE_LOCATION android.permission.ACCESS_FINE_LOCATION android.permission.ACCESS_BACKGROUND_LOCATION android.permission.POST_NOTIFICATIONS android.permission.WRITE_SECURE_SETTINGS android.permission.BLUETOOTH_CONNECT android.permission.BLUETOOTH_SCAN android.permission.READ_PHONE_STATE android.permission.READ_CONTACTS android.permission.CAMERA android.permission.RECORD_AUDIO; do
        pm grant --user 0 com.google.android.as "$perm" >/dev/null 2>&1 || true
    done
    for op in COARSE_LOCATION FINE_LOCATION POST_NOTIFICATION GET_USAGE_STATS WRITE_SETTINGS RUN_IN_BACKGROUND RUN_ANY_IN_BACKGROUND; do
        cmd appops set com.google.android.as "$op" allow >/dev/null 2>&1 || true
    done
    run_log cmd notification allow_listener com.google.android.as/com.google.android.apps.miphone.aiai.common.notification.service.AiAiNotificationListenerService
    dumpsys deviceidle whitelist +com.google.android.as >/dev/null 2>&1 || true
    am set-standby-bucket com.google.android.as active >/dev/null 2>&1 || true

    for asi_flag in \
        Captions__enable \
        Captions__enable_setting_page \
        Captions__support_captions_toggle_in_volume_dialog_v1 \
        Captions__support_captions_toggle_in_volume_dialog_v2 \
        Captions__enable_emotional_tags_animation \
        Captions__enable_duration_animation \
        Captions__enable_translation_stabilization \
        Echo__smartspace_enable_light_predictor \
        Echo__smartspace_enable_light_off_predictor \
        Echo__smartspace_use_flashlight_action_chip \
        Echo__smartspace_enable_paired_device_predictor \
        Echo__smartspace_enable_paired_device_connections \
        Echo__smartspace_enable_battery_notification_parser \
        Echo__smartspace_enable_bedtime_active_predictor \
        Echo__smartspace_enable_bedtime_reminder_predictor \
        Echo__smartspace_enable_dwb_bedtime_predictor \
        Echo__smartspace_enable_earthquake_alert_predictor \
        Echo__smartspace_enable_safety_check_predictor \
        Echo__smartspace_enable_step_predictor \
        Echo__smartspace_enable_package_delivery \
        Echo__smartspace_enable_food_delivery_eta \
        Echo__include_event_reservation_in_smartspace_upcoming_setting \
        EchoSmartspace__enable_gemini_ambient_data \
        EchoSmartspace__enable_calendar_ambient_data \
        EchoSmartspace__enable_trip_bundle_ambient_data \
        EchoSmartspace__enable_weather_data_extras \
        EchoSmartspace__enable_wallet_suggestions \
        EchoSmartspace__enable_semantic_location_wallet_pass_ambient_data \
        EchoSmartspace__enable_semantic_location_restaurant_ambient_data \
        EchoSmartspace__enable_sports_card_explanation \
        EchoSmartspace__enable_sports_score_background_container \
        EchoSmartspace__enable_loud_sound_alert \
        EchoSmartspace__enable_remote_views_mobile_hub_mode_timer \
        HearingHealth__enable_loud_sound_alerts \
        Overview__enable_lens \
        Overview__enable_proactive_hints \
        SmartRecPixelSearch__enable_search_on_files \
        SmartRecPixelSearch__enable_search_on_photos \
        Translate__enable_spa_setting \
        Notification__enable_pixel_spoon_suggestions_animation \
        SmartNotification__text_classifier_language_detection_enabled \
        SmartNotification__support_non_message_style_summary \
        SmartNotification__support_unknown_language_summary; do
        run_log device_config put device_personalization_services "$asi_flag" true
    done
    # Keep experimental Smartspace debug cards OFF
    run_log device_config put device_personalization_services EchoSmartspace__enable_thing_ambient_data false
    run_log device_config put device_personalization_services EchoSmartspace__enable_ambient_data_wrapper false
    run_log device_config put device_personalization_services EchoSmartspace__enable_remote_views_hub_mode_timer false
    run_log device_config put content_capture service_explicitly_enabled true

    for sk in \
        smartspace_pref_personal_results_key \
        smartspace_pref_weather_key \
        smartspace_pref_upcoming_key \
        smartspace_pref_timer_stopwatch_key \
        smartspace_pref_cross_device_timer_key \
        smartspace_pref_alert_key \
        smartspace_pref_air_quality_key \
        smartspace_pref_commute_key \
        smartspace_pref_package_delivery_key \
        smartspace_pref_travel_key \
        smartspace_pref_work_profile_key; do
        put_if_unset secure "$sk" 1
    done

    # Bounded content_capture rebind + single nexuslauncher refresh (background, non-blocking)
    (
        ASI_WAIT=0
        while [ "$ASI_WAIT" -lt 15 ]; do
            pidof com.google.android.as >/dev/null 2>&1 && break
            sleep 1
            ASI_WAIT=$((ASI_WAIT + 1))
        done
        CC_BOUND=0
        for cc_try in 1 2 3 4; do
            CC_DUMP=$(dumpsys content_capture 2>/dev/null)
            if echo "$CC_DUMP" | grep -q 'bound=true' \
                && echo "$CC_DUMP" | grep -q 'connected=true' \
                && ! echo "$CC_DUMP" | grep -q 'Zombie: true' \
                && ! echo "$CC_DUMP" | grep -q 'State: empty'; then
                log_msg "content_capture bound attempt=$cc_try asi_wait=${ASI_WAIT}s"
                log -t pixelos_daisy_init "content_capture bound attempt=$cc_try"
                CC_BOUND=1
                break
            fi
            settings put secure content_capture_enabled 0 >/dev/null 2>&1 || true
            sleep 2
            settings put secure content_capture_enabled 1 >/dev/null 2>&1 || true
            sleep 4
        done
        [ "$CC_BOUND" -eq 0 ] && { settings put secure content_capture_enabled 1 >/dev/null 2>&1 || true; log_msg "content_capture bind timeout"; }
        if pidof com.google.android.apps.nexuslauncher >/dev/null 2>&1; then
            am force-stop com.google.android.apps.nexuslauncher >/dev/null 2>&1 || true
            log_msg "refreshed nexuslauncher for Smartspace session"
        fi
    ) &
fi

# 7. Core Google apps, Gboard IME, standby buckets & grants
if pm path com.google.android.inputmethod.latin >/dev/null 2>&1; then
    pm grant com.google.android.inputmethod.latin android.permission.RECORD_AUDIO >/dev/null 2>&1 || true
    GB_IME="com.google.android.inputmethod.latin/com.google.android.inputmethod.latin.LatinIME"
    ime enable "$GB_IME" >/dev/null 2>&1 || true
    CUR_IME=$(settings get secure default_input_method 2>/dev/null)
    if [ -z "$CUR_IME" ] || [ "$CUR_IME" = "null" ] || echo "$CUR_IME" | grep -q "pixelboard"; then
        ime set "$GB_IME" >/dev/null 2>&1 || true
    fi
fi

for core_pkg in com.google.android.gms com.google.android.gsf com.android.vending com.google.android.googlequicksearchbox com.google.android.apps.bard com.google.android.apps.wallpaper com.google.android.inputmethod.latin org.pixelos.daisy.updater com.google.android.apps.messaging com.google.android.gm com.whatsapp com.facebook.orca org.telegram.messenger; do
    if pm path "$core_pkg" >/dev/null 2>&1; then
        cmd app_hibernation set-state "$core_pkg" false >/dev/null 2>&1 || true
        am set-standby-bucket "$core_pkg" active >/dev/null 2>&1 || true
        dumpsys deviceidle whitelist +"$core_pkg" >/dev/null 2>&1 || true
        cmd appops set "$core_pkg" RUN_IN_BACKGROUND allow >/dev/null 2>&1 || true
        cmd appops set "$core_pkg" RUN_ANY_IN_BACKGROUND allow >/dev/null 2>&1 || true
    fi
done
for ws_pkg in com.google.android.soundpicker com.google.android.verifier com.google.android.apps.wellbeing; do
    if pm path "$ws_pkg" >/dev/null 2>&1; then
        cmd app_hibernation set-state "$ws_pkg" false >/dev/null 2>&1 || true
        am set-standby-bucket "$ws_pkg" working_set >/dev/null 2>&1 || true
    fi
done
pm grant com.google.android.settings.intelligence android.permission.WRITE_SECURE_SETTINGS >/dev/null 2>&1 || true
pm grant com.google.android.soundpicker android.permission.READ_MEDIA_AUDIO >/dev/null 2>&1 || true
pm grant --user 0 org.pixelos.daisy.updater android.permission.POST_NOTIFICATIONS >/dev/null 2>&1 || true
for perm in android.permission.READ_CALENDAR android.permission.ACCESS_COARSE_LOCATION android.permission.ACCESS_FINE_LOCATION android.permission.ACCESS_BACKGROUND_LOCATION android.permission.POST_NOTIFICATIONS; do
    pm grant com.google.android.googlequicksearchbox "$perm" >/dev/null 2>&1 || true
done

# Trigger init (u:r:init:s0) to set GPU default_pwrlevel=3 (510 MHz) + 2.016GHz input_boost after vendor.post_boot.parsed=1
setprop debug.pixelos.gpu_tuned 1 >/dev/null 2>&1 || true

# Boost rear fingerprint HAL priority for fastest possible screen-off wake & unlock
FP_PID=$(pidof android.hardware.biometrics.fingerprint-service.xiaomi 2>/dev/null || true)
[ -n "$FP_PID" ] && renice -n -10 "$FP_PID" >/dev/null 2>&1 || true

# Core UI/input/Settings packages -> full -m speed AOT; 3rd-party user apps -> one-time -m speed-profile pass (never re-runs on every reboot)
for spkg in com.android.systemui com.google.android.apps.nexuslauncher com.google.android.inputmethod.latin com.google.android.apps.bard com.android.settings; do
    if pm path "$spkg" >/dev/null 2>&1 && ! dumpsys package "$spkg" 2>/dev/null | grep -qE "status=speed(\]| )"; then
        nice -n 10 cmd package compile -m speed "$spkg" >/dev/null 2>&1 || true
    fi
done
AOT3_MARKER="/data/local/tmp/.pixelos_r97_aot3_done"
if [ ! -f "$AOT3_MARKER" ]; then
    touch "$AOT3_MARKER" 2>/dev/null || true
    for upkg in $(pm list packages -3 2>/dev/null | sed 's/^package://'); do
        if dumpsys package "$upkg" 2>/dev/null | grep -qE "status=(verify|quicken|extract)(\]| )"; then
            nice -n 15 cmd package compile -m speed-profile "$upkg" >/dev/null 2>&1 || true
        fi
    done
fi

run_log device_config put activity_manager bg_current_drain_auto_restrict_abusive_apps_enabled false
run_log device_config put activity_manager bg_current_drain_monitor_enabled false
log_msg "done warnings=$WARN_CNT"
log -t pixelos_daisy_init "r103 init complete (warnings=$WARN_CNT, ce_wait=${CE_WAIT}s)"
exit 0
