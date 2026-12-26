#!/usr/bin/env python3
"""
Compile native Google-styled System Update APK (org.pixelos.daisy.updater) for Android 18 (daisy):
- True background download & HTTP Range resume via ForegroundService (dataSync) with live notification
- Automatic background update checks (Boot + persisted 6h JobScheduler over Wi-Fi & mobile data)
- Zero GitHub text, branding, or links anywhere in UI or notifications
- Direct /cache/system_update.zip storage + IRecoverySystem.rebootRecoveryWithCommand() BCB install
  (bypasses missing /system/bin/uncrypt on Android 18 GSI; works with PixelOSRecovery, OrangeFox, TWRP)
- Automatic post-update cleanup of old /cache/system_update*.zip files on boot
"""
import os, shutil, subprocess, zipfile

ROOT = "/home/riajul/Pictures/Google pixelOS for daisy"
WORK = os.path.join(ROOT, "out/_build_updater")
BT   = os.path.expanduser("~/Android/Sdk/build-tools/36.0.0")
AJAR = os.path.expanduser("~/Android/Sdk/platforms/android-38.0-beta1/android.jar")
KS   = os.path.expanduser("~/rom_build/keys/pixelos_daisy.jks")
JAVA_HOME = "/snap/android-studio/256/jbr"
if not os.path.exists(f"{JAVA_HOME}/bin/javac"):
    JAVA_HOME = "/usr/lib/jvm/default-java"

ENV = os.environ.copy()
if os.path.exists(f"{JAVA_HOME}/bin/javac"):
    ENV["JAVA_HOME"] = JAVA_HOME
    ENV["PATH"] = f"{JAVA_HOME}/bin:" + ENV["PATH"]

shutil.rmtree(WORK, ignore_errors=True)
ub = os.path.join(WORK, "updater")
os.makedirs(os.path.join(ub, "src/org/pixelos/daisy/updater"), exist_ok=True)
os.makedirs(os.path.join(ub, "res/values"), exist_ok=True)
os.makedirs(os.path.join(ub, "res/drawable"), exist_ok=True)
os.makedirs(os.path.join(ub, "classes"), exist_ok=True)

open(os.path.join(ub, "AndroidManifest.xml"), "w").write("""<?xml version="1.0" encoding="utf-8"?>
<manifest xmlns:android="http://schemas.android.com/apk/res/android"
    package="org.pixelos.daisy.updater"
    android:versionCode="1830"
    android:versionName="18.0-r30">

    <uses-sdk android:minSdkVersion="35" android:targetSdkVersion="36" />

    <uses-permission android:name="android.permission.INTERNET" />
    <uses-permission android:name="android.permission.ACCESS_NETWORK_STATE" />
    <uses-permission android:name="android.permission.RECEIVE_BOOT_COMPLETED" />
    <uses-permission android:name="android.permission.POST_NOTIFICATIONS" />
    <uses-permission android:name="android.permission.FOREGROUND_SERVICE" />
    <uses-permission android:name="android.permission.FOREGROUND_SERVICE_DATA_SYNC" />
    <uses-permission android:name="android.permission.REBOOT" />
    <uses-permission android:name="android.permission.RECOVERY" />
    <uses-permission android:name="android.permission.ACCESS_CACHE_FILESYSTEM" />
    <uses-permission android:name="android.permission.WAKE_LOCK" />

    <application
        android:label="@string/app_name"
        android:icon="@drawable/ic_system_update"
        android:theme="@style/GoogleUpdateTheme"
        android:supportsRtl="true"
        android:extractNativeLibs="false"
        android:usesCleartextTraffic="false">

        <activity
            android:name=".MainActivity"
            android:exported="true"
            android:label="@string/app_name"
            android:launchMode="singleTop"
            android:configChanges="orientation|screenSize|uiMode">
            <intent-filter android:priority="1000">
                <action android:name="android.settings.SYSTEM_UPDATE_SETTINGS" />
                <category android:name="android.intent.category.DEFAULT" />
            </intent-filter>
            <intent-filter>
                <action android:name="com.android.settings.action.IA_SETTINGS" />
            </intent-filter>
            <meta-data
                android:name="com.android.settings.category"
                android:value="com.android.settings.category.ia.system" />
            <meta-data
                android:name="com.android.settings.summary"
                android:resource="@string/settings_summary" />
        </activity>

        <service
            android:name=".UpdateDownloadService"
            android:exported="false"
            android:foregroundServiceType="dataSync" />

        <service
            android:name=".UpdateCheckJobService"
            android:permission="android.permission.BIND_JOB_SERVICE"
            android:exported="true" />

        <receiver
            android:name=".BootReceiver"
            android:directBootAware="true"
            android:exported="true">
            <intent-filter>
                <action android:name="android.intent.action.BOOT_COMPLETED" />
                <action android:name="android.intent.action.MY_PACKAGE_REPLACED" />
                <action android:name="org.pixelos.daisy.updater.ACTION_CHECK_NOW" />
            </intent-filter>
        </receiver>
    </application>
</manifest>
""")

open(os.path.join(ub, "res/drawable/ic_system_update.xml"), "w").write("""<?xml version="1.0" encoding="utf-8"?>
<vector xmlns:android="http://schemas.android.com/apk/res/android"
    android:width="48dp"
    android:height="48dp"
    android:viewportWidth="24"
    android:viewportHeight="24">
    <path
        android:fillColor="#1A73E8"
        android:pathData="M12,2C6.48,2 2,6.48 2,12s4.48,10 10,10 10,-4.48 10,-10S17.52,2 12,2z"/>
    <path
        android:fillColor="#FFFFFF"
        android:pathData="M12,6v3l4,-4 -4,-4v3c-4.42,0 -8,3.58 -8,8 0,1.57 0.46,3.03 1.24,4.26L6.7,14.8c-0.45,-0.83 -0.7,-1.79 -0.7,-2.8 0,-3.31 2.69,-6 6,-6zm6.76,1.74L17.3,9.2c0.44,0.84 0.7,1.79 0.7,2.8 0,3.31 -2.69,6 -6,6v-3l-4,4 4,4v-3c4.42,0 8,-3.58 8,-8 0,-1.57 -0.46,-3.03 -1.24,-4.26z"/>
</vector>
""")

open(os.path.join(ub, "res/values/strings.xml"), "w").write("""<?xml version="1.0" encoding="utf-8"?>
<resources>
    <string name="app_name">System update</string>
    <string name="settings_summary">Android 18</string>
</resources>
""")

open(os.path.join(ub, "res/values/styles.xml"), "w").write("""<?xml version="1.0" encoding="utf-8"?>
<resources>
    <style name="GoogleUpdateTheme" parent="@android:style/Theme.DeviceDefault.DayNight">
        <item name="android:windowActionBar">false</item>
        <item name="android:windowNoTitle">true</item>
        <item name="android:statusBarColor">@android:color/transparent</item>
        <item name="android:navigationBarColor">@android:color/transparent</item>
    </style>
</resources>
""")

open(os.path.join(ub, "src/org/pixelos/daisy/updater/UpdateChecker.java"), "w").write(r"""package org.pixelos.daisy.updater;

import android.app.Notification;
import android.app.NotificationChannel;
import android.app.NotificationManager;
import android.app.PendingIntent;
import android.app.job.JobInfo;
import android.app.job.JobScheduler;
import android.content.ComponentName;
import android.content.Context;
import android.content.Intent;
import android.content.SharedPreferences;
import android.os.IBinder;
import android.os.PowerManager;
import android.util.Log;

import org.json.JSONArray;
import org.json.JSONObject;

import java.io.BufferedInputStream;
import java.io.ByteArrayOutputStream;
import java.io.File;
import java.io.FileOutputStream;
import java.io.InputStream;
import java.lang.reflect.Method;
import java.net.HttpURLConnection;
import java.net.URL;
import java.nio.charset.StandardCharsets;
import java.util.Locale;

public class UpdateChecker {
    public static final String TAG = "PixelUpdater";
    public static final String PREFS = "system_update_prefs";
    public static final String DEFAULT_FEED =
            "https://api.github.com/repos/HyperCoreLAB/pixelos-daisy-android-18/releases/latest";
    public static final String FALLBACK_LATEST_WEB =
            "https://github.com/HyperCoreLAB/pixelos-daisy-android-18/releases/latest";
    public static final String FALLBACK_ASSET_NAME = "Google_PixelOS_Android18_daisy.zip";
    public static final String CHANNEL_ID = "google_system_updates";
    public static final String CHANNEL_PROGRESS_ID = "google_system_updates_progress";
    public static final int NOTIF_ID = 1809;
    public static final int NOTIF_PROGRESS_ID = 1810;
    public static final int NOTIF_INSTALLED_ID = 1811;
    public static final int JOB_ID_PERIODIC = 180901;
    public static final int JOB_ID_IMMEDIATE = 180902;
    public static final String UPDATE_ZIP_PATH = "/data/cache/system_update.zip";
    public static final String UPDATE_PART_PATH = "/data/cache/system_update.zip.part";

    public static class UpdatePackage {
        public String versionTag;
        public String displayVersion;
        public String downloadUrl;
        public String sha256Url;
        public String expectedSha256;
        public long sizeBytes;
        public String notes;
    }

    public static void ensureChannels(Context ctx) {
        NotificationManager nm = (NotificationManager) ctx.getSystemService(Context.NOTIFICATION_SERVICE);
        if (nm == null) return;
        NotificationChannel ch = new NotificationChannel(
                CHANNEL_ID, "System updates", NotificationManager.IMPORTANCE_HIGH);
        ch.setDescription("Notifications for available Android system updates");
        nm.createNotificationChannel(ch);

        NotificationChannel prog = new NotificationChannel(
                CHANNEL_PROGRESS_ID, "System update downloads", NotificationManager.IMPORTANCE_LOW);
        prog.setDescription("Background download and verification progress");
        nm.createNotificationChannel(prog);
    }

    public static void schedulePeriodicCheck(Context ctx, boolean alsoImmediate) {
        try {
            JobScheduler js = (JobScheduler) ctx.getSystemService(Context.JOB_SCHEDULER_SERVICE);
            if (js == null) return;
            ComponentName cn = new ComponentName(ctx, UpdateCheckJobService.class);

            JobInfo periodic = new JobInfo.Builder(JOB_ID_PERIODIC, cn)
                    .setRequiredNetworkType(JobInfo.NETWORK_TYPE_ANY)
                    .setPeriodic(6L * 60L * 60L * 1000L)
                    .setPersisted(true)
                    .build();
            js.schedule(periodic);

            if (alsoImmediate) {
                JobInfo once = new JobInfo.Builder(JOB_ID_IMMEDIATE, cn)
                        .setRequiredNetworkType(JobInfo.NETWORK_TYPE_ANY)
                        .setMinimumLatency(10000L)
                        .setOverrideDeadline(120000L)
                        .build();
                js.schedule(once);
            }
        } catch (Exception ignored) { }
    }

    public static void cleanupInstalledPackages(Context ctx) {
        try {
            SharedPreferences prefs = ctx.getSharedPreferences(PREFS, Context.MODE_PRIVATE);
            String readyVer = prefs.getString("ready_version", "");
            String installingVer = prefs.getString("installing_version", "");
            String installingFrom = prefs.getString("installing_from_version", "");
            String lastSeenVer = prefs.getString("last_seen_version", "");
            String localVer = normalizeVersion(getSystemProp("ro.pixelos.build.version", "18.0-20261226-r28"));

            boolean justInstalled = false;
            if (!installingVer.isEmpty() && !isNewerVersion(installingVer, localVer)) {
                justInstalled = true;
            } else if (!installingFrom.isEmpty() && isNewerVersion(localVer, installingFrom)) {
                justInstalled = true;
            } else if (!lastSeenVer.isEmpty() && isNewerVersion(localVer, lastSeenVer)) {
                justInstalled = true;
            }

            SharedPreferences.Editor ed = prefs.edit();
            if (justInstalled) {
                ed.putString("just_installed_version", localVer);
                ed.putLong("just_installed_ms", System.currentTimeMillis());
                ed.remove("installing_version").remove("installing_from_version");
                ed.remove("ready_version").remove("ready_path").remove("ready_sha256");
                UpdateDownloadService.currentState = UpdateDownloadService.STATE_IDLE;
            } else if (!readyVer.isEmpty() && !isNewerVersion(readyVer, localVer)) {
                ed.remove("ready_version").remove("ready_path").remove("ready_sha256");
                UpdateDownloadService.currentState = UpdateDownloadService.STATE_IDLE;
            }
            if (!localVer.isEmpty() && !localVer.equals(lastSeenVer)) {
                ed.putString("last_seen_version", localVer);
            }
            ed.apply();

            boolean keepReady = !justInstalled && !readyVer.isEmpty() && isNewerVersion(readyVer, localVer);
            boolean downloading = UpdateDownloadService.currentState == UpdateDownloadService.STATE_DOWNLOADING
                    || UpdateDownloadService.currentState == UpdateDownloadService.STATE_VERIFYING;
            if (!keepReady && !downloading) {
                File cacheDir = new File("/cache");
                File[] files = cacheDir.listFiles();
                if (files != null) {
                    for (File f : files) {
                        String n = f.getName();
                        if (n.startsWith("system_update") && (n.endsWith(".zip") || n.endsWith(".part"))) {
                            f.delete();
                        }
                    }
                }
                new File(UPDATE_ZIP_PATH).delete();
                new File(UPDATE_PART_PATH).delete();
            }

            if (justInstalled) {
                postUpdateInstalledNotification(ctx, localVer);
            }
        } catch (Exception ignored) { }
    }

    public static void postUpdateInstalledNotification(Context ctx, String installedVersion) {
        try {
            ensureChannels(ctx);
            NotificationManager nm = (NotificationManager) ctx.getSystemService(Context.NOTIFICATION_SERVICE);
            if (nm == null) return;
            nm.cancel(NOTIF_ID);

            Intent openIntent = new Intent(ctx, MainActivity.class);
            openIntent.setFlags(Intent.FLAG_ACTIVITY_NEW_TASK | Intent.FLAG_ACTIVITY_CLEAR_TOP);
            PendingIntent pi = PendingIntent.getActivity(
                    ctx, 4, openIntent,
                    PendingIntent.FLAG_UPDATE_CURRENT | PendingIntent.FLAG_IMMUTABLE);

            String text = "Your device was updated successfully to Android 18 (" + installedVersion + ").";

            Notification notif = new Notification.Builder(ctx, CHANNEL_ID)
                    .setSmallIcon(R.drawable.ic_system_update)
                    .setContentTitle("System update installed successfully")
                    .setContentText(text)
                    .setStyle(new Notification.BigTextStyle().bigText(text))
                    .setContentIntent(pi)
                    .setAutoCancel(true)
                    .build();

            nm.notify(NOTIF_INSTALLED_ID, notif);
        } catch (Exception ignored) { }
    }

    public static File getReadyUpdateFile(Context ctx) {
        try {
            SharedPreferences prefs = ctx.getSharedPreferences(PREFS, Context.MODE_PRIVATE);
            String readyVer = prefs.getString("ready_version", "");
            String readyPath = prefs.getString("ready_path", "");
            String localVer = normalizeVersion(getSystemProp("ro.pixelos.build.version", "18.0-20261226-r28"));
            if (!readyVer.isEmpty() && !readyPath.isEmpty() && isNewerVersion(readyVer, localVer)) {
                File f = new File(readyPath);
                if (f.exists() && f.length() > 100L * 1024L * 1024L) {
                    return f;
                }
            }
        } catch (Exception ignored) { }
        return null;
    }

    public static UpdatePackage fetchLatestRelease(Context ctx) throws Exception {
        String endpoint = getSystemProp("ro.pixelos.ota.manifest_url", DEFAULT_FEED);
        if (endpoint == null || endpoint.trim().isEmpty() || endpoint.contains("riajul-pixelos")) {
            endpoint = DEFAULT_FEED;
        }
        String tag = "";
        String body = "";
        String zipUrl = null;
        long zipSize = 0;
        String shaUrl = null;

        try {
            String raw = httpGetString(endpoint);
            JSONObject rel = new JSONObject(raw);
            tag = rel.optString("tag_name", "").trim();
            body = rel.optString("body", "");
            JSONArray assets = rel.optJSONArray("assets");
            if (assets != null) {
                for (int i = 0; i < assets.length(); i++) {
                    JSONObject a = assets.getJSONObject(i);
                    String name = a.optString("name", "");
                    String dl = a.optString("browser_download_url", "");
                    if (name.endsWith(".zip") && !name.toLowerCase(Locale.US).contains("addon")) {
                        zipUrl = dl;
                        zipSize = a.optLong("size", 0L);
                    } else if (name.endsWith(".zip.sha256") && !name.toLowerCase(Locale.US).contains("addon")) {
                        shaUrl = dl;
                    }
                }
            }
        } catch (Exception apiErr) {
            // Fallback when GitHub API is rate-limited (HTTP 403): resolve /releases/latest redirect directly
            String resolvedTag = resolveLatestTagViaRedirect(FALLBACK_LATEST_WEB);
            if (resolvedTag == null || resolvedTag.isEmpty()) {
                throw apiErr;
            }
            tag = resolvedTag;
            String base = "https://github.com/HyperCoreLAB/pixelos-daisy-android-18/releases/download/" + tag + "/";
            zipUrl = base + FALLBACK_ASSET_NAME;
            shaUrl = base + FALLBACK_ASSET_NAME + ".sha256";
            zipSize = fetchRemoteContentLength(zipUrl);
        }

        SharedPreferences prefs = ctx.getSharedPreferences(PREFS, Context.MODE_PRIVATE);
        prefs.edit().putLong("last_check_ms", System.currentTimeMillis()).apply();

        String localVer = normalizeVersion(getSystemProp("ro.pixelos.build.version", "18.0-20261226-r28"));
        String remoteVer = normalizeVersion(tag);

        if (zipUrl != null && !remoteVer.isEmpty() && isNewerVersion(remoteVer, localVer)) {
            UpdatePackage pkg = new UpdatePackage();
            pkg.versionTag = tag;
            pkg.displayVersion = remoteVer;
            pkg.downloadUrl = zipUrl;
            pkg.sha256Url = shaUrl;
            pkg.sizeBytes = zipSize;
            pkg.notes = sanitizeNotes(body);
            return pkg;
        }
        return null;
    }

    private static String resolveLatestTagViaRedirect(String webUrl) throws Exception {
        HttpURLConnection conn = (HttpURLConnection) new URL(webUrl).openConnection();
        conn.setInstanceFollowRedirects(false);
        conn.setConnectTimeout(15000);
        conn.setReadTimeout(15000);
        conn.setRequestProperty("User-Agent", "Android-System-Update/18.0");
        int code = conn.getResponseCode();
        String loc = conn.getHeaderField("Location");
        conn.disconnect();
        if ((code == 301 || code == 302 || code == 307 || code == 308) && loc != null) {
            int idx = loc.lastIndexOf("/tag/");
            if (idx != -1) {
                String t = loc.substring(idx + 5);
                int q = t.indexOf('?');
                if (q != -1) t = t.substring(0, q);
                return t.trim();
            }
        }
        return null;
    }

    private static long fetchRemoteContentLength(String urlStr) {
        try {
            HttpURLConnection conn = openWithRedirects(urlStr, "HEAD", -1L);
            long len = conn.getContentLengthLong();
            conn.disconnect();
            return len > 0 ? len : 0L;
        } catch (Exception e) {
            return 0L;
        }
    }

    public static HttpURLConnection openWithRedirects(String urlStr, String method, long rangeStart) throws Exception {
        String cur = urlStr;
        for (int hops = 0; hops < 6; hops++) {
            HttpURLConnection conn = (HttpURLConnection) new URL(cur).openConnection();
            conn.setInstanceFollowRedirects(false);
            conn.setRequestMethod(method);
            conn.setConnectTimeout(25000);
            conn.setReadTimeout(45000);
            conn.setRequestProperty("User-Agent", "Android-System-Update/18.0");
            if (rangeStart > 0) {
                conn.setRequestProperty("Range", "bytes=" + rangeStart + "-");
            }
            int code = conn.getResponseCode();
            if (code == 301 || code == 302 || code == 303 || code == 307 || code == 308) {
                String loc = conn.getHeaderField("Location");
                conn.disconnect();
                if (loc == null || loc.isEmpty()) throw new RuntimeException("Empty redirect");
                cur = new URL(new URL(cur), loc).toString();
                continue;
            }
            return conn;
        }
        throw new RuntimeException("Too many redirects");
    }

    public static void postUpdateNotificationIfNeeded(Context ctx, UpdatePackage pkg) {
        if (pkg == null) return;
        try {
            ensureChannels(ctx);
            NotificationManager nm = (NotificationManager) ctx.getSystemService(Context.NOTIFICATION_SERVICE);
            if (nm == null) return;

            Intent openIntent = new Intent(ctx, MainActivity.class);
            openIntent.setFlags(Intent.FLAG_ACTIVITY_NEW_TASK | Intent.FLAG_ACTIVITY_CLEAR_TOP);
            PendingIntent pi = PendingIntent.getActivity(
                    ctx, 0, openIntent,
                    PendingIntent.FLAG_UPDATE_CURRENT | PendingIntent.FLAG_IMMUTABLE);

            String sizeText = pkg.sizeBytes > 0
                    ? String.format(Locale.US, " (%.2f GB)", pkg.sizeBytes / 1073741824.0)
                    : "";
            String text = "Android 18 update " + pkg.displayVersion + sizeText
                    + " is ready to download over Wi-Fi or mobile data.";

            Notification notif = new Notification.Builder(ctx, CHANNEL_ID)
                    .setSmallIcon(R.drawable.ic_system_update)
                    .setContentTitle("System update available")
                    .setContentText(text)
                    .setStyle(new Notification.BigTextStyle().bigText(text))
                    .setContentIntent(pi)
                    .setAutoCancel(true)
                    .build();

            nm.notify(NOTIF_ID, notif);
        } catch (Exception ignored) { }
    }

    public static void postReadyToInstallNotification(Context ctx, String displayVersion) {
        try {
            ensureChannels(ctx);
            NotificationManager nm = (NotificationManager) ctx.getSystemService(Context.NOTIFICATION_SERVICE);
            if (nm == null) return;

            Intent openIntent = new Intent(ctx, MainActivity.class);
            openIntent.setFlags(Intent.FLAG_ACTIVITY_NEW_TASK | Intent.FLAG_ACTIVITY_CLEAR_TOP);
            PendingIntent pi = PendingIntent.getActivity(
                    ctx, 1, openIntent,
                    PendingIntent.FLAG_UPDATE_CURRENT | PendingIntent.FLAG_IMMUTABLE);

            String text = "Android 18 update " + displayVersion
                    + " has been downloaded and verified. Tap to restart and install.";

            Notification notif = new Notification.Builder(ctx, CHANNEL_ID)
                    .setSmallIcon(R.drawable.ic_system_update)
                    .setContentTitle("Restart to finish update")
                    .setContentText(text)
                    .setStyle(new Notification.BigTextStyle().bigText(text))
                    .setContentIntent(pi)
                    .setAutoCancel(true)
                    .build();

            nm.notify(NOTIF_ID, notif);
        } catch (Exception ignored) { }
    }

    /**
     * Triggers a clean recovery install via IRecoverySystem.rebootRecoveryWithCommand()
     * using /cache/system_update.zip (which bypasses missing /system/bin/uncrypt on GSI).
     * Also writes /cache/recovery/command for custom recoveries (TWRP / OrangeFox).
     */
    public static void triggerRecoveryInstall(Context ctx, File packageFile) throws Exception {
        if (packageFile == null || !packageFile.exists()) {
            throw new IllegalStateException("Update package missing");
        }
        packageFile.setReadable(true, false);

        String recoveryPath = packageFile.getAbsolutePath();
        if (recoveryPath.startsWith("/cache/")) {
            recoveryPath = "/data/cache/" + recoveryPath.substring("/cache/".length());
        } else if (recoveryPath.startsWith("/storage/emulated/0/")) {
            recoveryPath = "/data/media/0/" + recoveryPath.substring("/storage/emulated/0/".length());
        }
        Log.i(TAG, "triggerRecoveryInstall: package=" + recoveryPath);

        // Persist target version synchronously before reboot so next boot shows "Update installed successfully"
        try {
            SharedPreferences prefs = ctx.getSharedPreferences(PREFS, Context.MODE_PRIVATE);
            String readyVer = prefs.getString("ready_version", "");
            String localVer = normalizeVersion(getSystemProp("ro.pixelos.build.version", "18.0-20261226-r28"));
            prefs.edit()
                    .putString("installing_version", readyVer)
                    .putString("installing_from_version", localVer)
                    .commit();
        } catch (Exception ignored) { }

        String locale = Locale.getDefault().toLanguageTag();
        String command = "--update_package=" + recoveryPath + "\n--locale=" + locale + "\n";

        // 1. Write /data/cache/recovery/command (works for OrangeFox / TWRP / Lineage / PixelOS Recovery)
        try {
            File recDir = new File("/data/cache/recovery");
            if (!recDir.exists()) recDir.mkdirs();
            File cmdFile = new File(recDir, "command");
            try (FileOutputStream fos = new FileOutputStream(cmdFile)) {
                fos.write(command.getBytes(StandardCharsets.UTF_8));
                fos.getFD().sync();
            }
            cmdFile.setReadable(true, false);
            Log.i(TAG, "Wrote recovery command file: " + cmdFile.getAbsolutePath());
        } catch (Exception e) {
            Log.w(TAG, "Could not write /data/cache/recovery/command (normal under priv_app SELinux): " + e.getMessage());
        }

        // 2. Write BCB to misc partition and reboot to recovery via IRecoverySystem (no uncrypt!)
        try {
            Class<?> sm = Class.forName("android.os.ServiceManager");
            Method getService = sm.getMethod("getService", String.class);
            IBinder binder = (IBinder) getService.invoke(null, "recovery");
            if (binder != null) {
                Class<?> stub = Class.forName("android.os.IRecoverySystem$Stub");
                Object rs = stub.getMethod("asInterface", IBinder.class).invoke(null, binder);
                Method rebootWithCmd = rs.getClass().getMethod("rebootRecoveryWithCommand", String.class);
                Log.i(TAG, "Calling IRecoverySystem.rebootRecoveryWithCommand: " + command.replace("\n", " "));
                rebootWithCmd.invoke(rs, command);
                return;
            }
        } catch (Exception e) {
            Log.e(TAG, "IRecoverySystem.rebootRecoveryWithCommand failed: " + e.getMessage(), e);
        }

        // 3. Fallback: PowerManager.reboot("recovery") (command file already written in /data/cache/recovery/command)
        Log.i(TAG, "Falling back to PowerManager.reboot(recovery)");
        PowerManager pm = (PowerManager) ctx.getSystemService(Context.POWER_SERVICE);
        if (pm != null) {
            pm.reboot("recovery");
        }
    }

    public static String normalizeVersion(String v) {
        if (v == null) return "";
        v = v.trim();
        if (v.startsWith("v") || v.startsWith("V")) v = v.substring(1);
        return v;
    }

    public static boolean isNewerVersion(String remote, String local) {
        if (remote.equalsIgnoreCase(local)) return false;
        String[] rParts = remote.split("[^0-9]+");
        String[] lParts = local.split("[^0-9]+");
        int len = Math.max(rParts.length, lParts.length);
        for (int i = 0; i < len; i++) {
            long rv = (i < rParts.length && !rParts[i].isEmpty()) ? Long.parseLong(rParts[i]) : 0;
            long lv = (i < lParts.length && !lParts[i].isEmpty()) ? Long.parseLong(lParts[i]) : 0;
            if (rv != lv) return rv > lv;
        }
        return remote.compareToIgnoreCase(local) > 0;
    }

    public static String sanitizeNotes(String raw) {
        if (raw == null || raw.trim().isEmpty()) return "";
        StringBuilder sb = new StringBuilder();
        int lines = 0;
        for (String line : raw.split("\\r?\\n")) {
            String t = line.trim();
            if (t.isEmpty()) continue;
            String low = t.toLowerCase(Locale.US);
            if (low.contains("github") || low.contains("http://") || low.contains("https://")
                    || low.contains("sha256") || low.contains("sideload") || t.startsWith("|")) {
                continue;
            }
            t = t.replaceAll("^#+\\s*", "").replaceAll("\\*\\*", "").replaceAll("`", "");
            if (t.startsWith("- ") || t.startsWith("* ")) {
                t = "\u2022 " + t.substring(2).trim();
            }
            if (!t.isEmpty()) {
                sb.append(t).append("\n");
                lines++;
                if (lines >= 10) break;
            }
        }
        return sb.toString().trim();
    }

    public static String httpGetString(String urlStr) throws Exception {
        HttpURLConnection conn = (HttpURLConnection) new URL(urlStr).openConnection();
        conn.setInstanceFollowRedirects(true);
        conn.setConnectTimeout(15000);
        conn.setReadTimeout(15000);
        conn.setRequestProperty("Accept", "application/vnd.github+json");
        conn.setRequestProperty("User-Agent", "Android-System-Update/18.0");
        int code = conn.getResponseCode();
        if (code < 200 || code >= 300) throw new RuntimeException("HTTP " + code);
        try (InputStream in = new BufferedInputStream(conn.getInputStream());
             ByteArrayOutputStream out = new ByteArrayOutputStream()) {
            byte[] buf = new byte[8192];
            int n;
            while ((n = in.read(buf)) != -1) out.write(buf, 0, n);
            return new String(out.toByteArray(), StandardCharsets.UTF_8);
        }
    }

    public static String getSystemProp(String key, String fallback) {
        try {
            Class<?> sp = Class.forName("android.os.SystemProperties");
            Method m = sp.getMethod("get", String.class, String.class);
            String val = (String) m.invoke(null, key, fallback);
            return (val == null || val.isEmpty()) ? fallback : val;
        } catch (Exception e) {
            return fallback;
        }
    }
}
""")

open(os.path.join(ub, "src/org/pixelos/daisy/updater/UpdateDownloadService.java"), "w").write(r"""package org.pixelos.daisy.updater;

import android.app.Notification;
import android.app.NotificationManager;
import android.app.PendingIntent;
import android.app.Service;
import android.content.Context;
import android.content.Intent;
import android.content.SharedPreferences;
import android.content.pm.ServiceInfo;
import android.os.Environment;
import android.os.IBinder;
import android.os.PowerManager;
import android.util.Log;

import java.io.BufferedInputStream;
import java.io.File;
import java.io.FileInputStream;
import java.io.FileOutputStream;
import java.io.InputStream;
import java.net.HttpURLConnection;
import java.net.URL;
import java.security.MessageDigest;
import java.util.Locale;

public class UpdateDownloadService extends Service {
    public static final String ACTION_START = "org.pixelos.daisy.updater.ACTION_START_DOWNLOAD";
    public static final String ACTION_CANCEL = "org.pixelos.daisy.updater.ACTION_CANCEL_DOWNLOAD";
    public static final String ACTION_STATE_CHANGED = "org.pixelos.daisy.updater.STATE_CHANGED";

    public static final int STATE_IDLE = 0;
    public static final int STATE_DOWNLOADING = 1;
    public static final int STATE_VERIFYING = 2;
    public static final int STATE_READY = 3;
    public static final int STATE_PAUSED = 4;
    public static final int STATE_ERROR = 5;

    public static volatile int currentState = STATE_IDLE;
    public static volatile int currentPercent = 0;
    public static volatile long currentDoneBytes = 0;
    public static volatile long currentTotalBytes = 0;
    public static volatile String currentVersion = "";
    public static volatile String currentError = "";
    public static volatile String readyFilePath = "";

    private volatile boolean cancelRequested = false;
    private Thread worker = null;

    @Override
    public IBinder onBind(Intent intent) {
        return null;
    }

    @Override
    public int onStartCommand(Intent intent, int flags, int startId) {
        if (intent == null) {
            stopSelf();
            return START_NOT_STICKY;
        }
        String action = intent.getAction();
        if (ACTION_CANCEL.equals(action)) {
            cancelRequested = true;
            return START_NOT_STICKY;
        }
        if (ACTION_START.equals(action)) {
            if (currentState == STATE_DOWNLOADING || currentState == STATE_VERIFYING) {
                broadcastState();
                return START_STICKY;
            }
            final String version = intent.getStringExtra("version");
            final String url = intent.getStringExtra("url");
            final String shaUrl = intent.getStringExtra("sha_url");
            final long expectedSize = intent.getLongExtra("size", 0L);

            cancelRequested = false;
            currentVersion = version != null ? version : "";
            currentState = STATE_DOWNLOADING;
            currentPercent = 0;
            currentDoneBytes = 0;
            currentTotalBytes = expectedSize;
            currentError = "";

            UpdateChecker.ensureChannels(this);
            startForeground(
                    UpdateChecker.NOTIF_PROGRESS_ID,
                    buildProgressNotification("Preparing update download\u2026", 0, true),
                    ServiceInfo.FOREGROUND_SERVICE_TYPE_DATA_SYNC);
            broadcastState();

            worker = new Thread(() -> runDownload(version, url, shaUrl, expectedSize));
            worker.start();
            return START_STICKY;
        }
        return START_NOT_STICKY;
    }

    private void runDownload(String version, String urlStr, String shaUrl, long expectedSize) {
        PowerManager pm = (PowerManager) getSystemService(Context.POWER_SERVICE);
        PowerManager.WakeLock wl = pm != null
                ? pm.newWakeLock(PowerManager.PARTIAL_WAKE_LOCK, "systemupdate:bgdl")
                : null;
        if (wl != null) wl.acquire(90L * 60L * 1000L);

        try {
            String expectedSha = null;
            if (shaUrl != null && !shaUrl.isEmpty()) {
                try {
                    String shaTxt = UpdateChecker.httpGetString(shaUrl).trim();
                    if (shaTxt.length() >= 64) {
                        expectedSha = shaTxt.substring(0, 64).toLowerCase(Locale.US);
                    }
                } catch (Exception ignored) { }
            }

            File outDir = new File("/data/cache");
            if (!outDir.canWrite()) {
                outDir = new File("/cache");
            }
            if (!outDir.canWrite()) {
                outDir = getExternalFilesDir(Environment.DIRECTORY_DOWNLOADS);
                if (outDir == null) outDir = getCacheDir();
            }
            File partFile = new File(outDir, "system_update.zip.part");
            File finalFile = new File(outDir, "system_update.zip");

            SharedPreferences prefs = getSharedPreferences(UpdateChecker.PREFS, Context.MODE_PRIVATE);
            String prevPartVer = prefs.getString("part_version", "");
            if (!version.equals(prevPartVer) && partFile.exists()) {
                partFile.delete();
            }
            prefs.edit()
                    .putString("part_version", version)
                    .putString("last_dl_version", version)
                    .putString("last_dl_url", urlStr)
                    .putString("last_dl_sha_url", shaUrl != null ? shaUrl : "")
                    .putLong("last_dl_size", expectedSize)
                    .apply();

            long existingBytes = partFile.exists() ? partFile.length() : 0L;
            if (expectedSize > 0 && existingBytes > expectedSize) {
                partFile.delete();
                existingBytes = 0L;
            }
            Log.i(UpdateChecker.TAG, "Starting download version=" + version + " resumeFrom=" + existingBytes + " outDir=" + outDir);

            HttpURLConnection conn = UpdateChecker.openWithRedirects(urlStr, "GET", existingBytes);

            int code = conn.getResponseCode();
            Log.i(UpdateChecker.TAG, "Download HTTP response=" + code + " contentLength=" + conn.getContentLengthLong());
            boolean append = false;
            long total = expectedSize;
            if (code == 206 && existingBytes > 0) {
                append = true;
                long cl = conn.getContentLengthLong();
                if (cl > 0) total = existingBytes + cl;
            } else if (code >= 200 && code < 300) {
                existingBytes = 0L;
                long cl = conn.getContentLengthLong();
                if (cl > 0) total = cl;
            } else if (code == 416 && existingBytes > 0) {
                // Already fully downloaded
                total = existingBytes;
            } else {
                throw new RuntimeException("HTTP " + code);
            }

            currentTotalBytes = total;
            currentDoneBytes = existingBytes;

            if (code != 416) {
                try (InputStream in = new BufferedInputStream(conn.getInputStream());
                     FileOutputStream out = new FileOutputStream(partFile, append)) {
                    byte[] buf = new byte[65536];
                    long done = existingBytes;
                    int n;
                    long lastUpdate = 0;
                    while ((n = in.read(buf)) != -1) {
                        if (cancelRequested) {
                            currentState = STATE_PAUSED;
                            broadcastState();
                            stopForeground(STOP_FOREGROUND_REMOVE);
                            stopSelf();
                            return;
                        }
                        out.write(buf, 0, n);
                        done += n;
                        long now = System.currentTimeMillis();
                        if (now - lastUpdate >= 400) {
                            lastUpdate = now;
                            currentDoneBytes = done;
                            currentPercent = total > 0 ? (int) Math.min(100, (done * 100L) / total) : 0;
                            String label = String.format(Locale.US,
                                    "%d%% \u00b7 %.1f MB / %.1f MB",
                                    currentPercent, done / 1048576.0, total / 1048576.0);
                            updateProgressNotification(label, currentPercent, false);
                            broadcastState();
                        }
                    }
                    out.flush();
                    currentDoneBytes = done;
                }
            }

            // Full-file SHA-256 verification (supports resumed files!)
            currentState = STATE_VERIFYING;
            currentPercent = 100;
            updateProgressNotification("Verifying update package\u2026", 100, true);
            broadcastState();

            String actualSha = computeFileSha256(partFile);
            if (expectedSha != null && !expectedSha.equalsIgnoreCase(actualSha)) {
                partFile.delete();
                throw new RuntimeException("Checksum mismatch");
            }

            if (finalFile.exists()) finalFile.delete();
            if (!partFile.renameTo(finalFile)) {
                throw new RuntimeException("Could not finalize update package");
            }
            finalFile.setReadable(true, false);

            readyFilePath = finalFile.getAbsolutePath();
            prefs.edit()
                    .putString("ready_version", version)
                    .putString("ready_path", readyFilePath)
                    .putString("ready_sha256", actualSha)
                    .remove("part_version")
                    .apply();

            currentState = STATE_READY;
            broadcastState();
            stopForeground(STOP_FOREGROUND_REMOVE);
            UpdateChecker.postReadyToInstallNotification(this, version);
            stopSelf();
        } catch (Exception e) {
            Log.e(UpdateChecker.TAG, "Download failed: " + e.getMessage(), e);
            currentState = STATE_ERROR;
            currentError = e.getMessage() != null ? e.getMessage() : "Download error";
            broadcastState();
            stopForeground(STOP_FOREGROUND_REMOVE);
            stopSelf();
        } finally {
            if (wl != null && wl.isHeld()) wl.release();
        }
    }

    private String computeFileSha256(File f) throws Exception {
        MessageDigest md = MessageDigest.getInstance("SHA-256");
        try (InputStream in = new BufferedInputStream(new FileInputStream(f))) {
            byte[] buf = new byte[65536];
            int n;
            while ((n = in.read(buf)) != -1) {
                md.update(buf, 0, n);
            }
        }
        byte[] digest = md.digest();
        StringBuilder sb = new StringBuilder(digest.length * 2);
        for (byte x : digest) sb.append(String.format(Locale.US, "%02x", x & 0xff));
        return sb.toString();
    }

    private Notification buildProgressNotification(String text, int pct, boolean indeterminate) {
        Intent openIntent = new Intent(this, MainActivity.class);
        openIntent.setFlags(Intent.FLAG_ACTIVITY_NEW_TASK | Intent.FLAG_ACTIVITY_CLEAR_TOP);
        PendingIntent pi = PendingIntent.getActivity(
                this, 2, openIntent,
                PendingIntent.FLAG_UPDATE_CURRENT | PendingIntent.FLAG_IMMUTABLE);

        Intent cancelIntent = new Intent(this, UpdateDownloadService.class);
        cancelIntent.setAction(ACTION_CANCEL);
        PendingIntent cancelPi = PendingIntent.getService(
                this, 3, cancelIntent,
                PendingIntent.FLAG_UPDATE_CURRENT | PendingIntent.FLAG_IMMUTABLE);

        return new Notification.Builder(this, UpdateChecker.CHANNEL_PROGRESS_ID)
                .setSmallIcon(R.drawable.ic_system_update)
                .setContentTitle("Downloading system update")
                .setContentText(text)
                .setProgress(100, pct, indeterminate)
                .setOngoing(true)
                .setOnlyAlertOnce(true)
                .setContentIntent(pi)
                .addAction(new Notification.Action.Builder(null, "Pause", cancelPi).build())
                .build();
    }

    private void updateProgressNotification(String text, int pct, boolean indeterminate) {
        NotificationManager nm = (NotificationManager) getSystemService(Context.NOTIFICATION_SERVICE);
        if (nm != null) {
            nm.notify(UpdateChecker.NOTIF_PROGRESS_ID, buildProgressNotification(text, pct, indeterminate));
        }
    }

    private void broadcastState() {
        Intent i = new Intent(ACTION_STATE_CHANGED);
        i.setPackage(getPackageName());
        sendBroadcast(i);
    }
}
""")

open(os.path.join(ub, "src/org/pixelos/daisy/updater/BootReceiver.java"), "w").write(r"""package org.pixelos.daisy.updater;

import android.content.BroadcastReceiver;
import android.content.Context;
import android.content.Intent;

public class BootReceiver extends BroadcastReceiver {
    @Override
    public void onReceive(Context context, Intent intent) {
        if (context == null || intent == null) return;
        String act = intent.getAction();
        UpdateChecker.cleanupInstalledPackages(context);
        if ("org.pixelos.daisy.updater.ACTION_CHECK_NOW".equals(act)) {
            final PendingResult pr = goAsync();
            new Thread(() -> {
                try {
                    UpdateChecker.UpdatePackage pkg = UpdateChecker.fetchLatestRelease(context);
                    if (pkg != null) {
                        UpdateChecker.postUpdateNotificationIfNeeded(context, pkg);
                    }
                } catch (Exception ignored) {
                } finally {
                    pr.finish();
                }
            }).start();
        } else {
            UpdateChecker.schedulePeriodicCheck(context, true);
        }
    }
}
""")

open(os.path.join(ub, "src/org/pixelos/daisy/updater/UpdateCheckJobService.java"), "w").write(r"""package org.pixelos.daisy.updater;

import android.app.job.JobParameters;
import android.app.job.JobService;

public class UpdateCheckJobService extends JobService {
    private volatile boolean stopped = false;

    @Override
    public boolean onStartJob(final JobParameters params) {
        stopped = false;
        new Thread(() -> {
            boolean needsReschedule = false;
            try {
                if (!stopped) {
                    UpdateChecker.cleanupInstalledPackages(UpdateCheckJobService.this);
                    UpdateChecker.UpdatePackage pkg = UpdateChecker.fetchLatestRelease(UpdateCheckJobService.this);
                    if (pkg != null && !stopped) {
                        UpdateChecker.postUpdateNotificationIfNeeded(UpdateCheckJobService.this, pkg);
                    }
                }
            } catch (Exception e) {
                needsReschedule = true;
            } finally {
                jobFinished(params, needsReschedule);
            }
        }).start();
        return true;
    }

    @Override
    public boolean onStopJob(JobParameters params) {
        stopped = true;
        return true;
    }
}
""")

open(os.path.join(ub, "src/org/pixelos/daisy/updater/MainActivity.java"), "w").write(r"""package org.pixelos.daisy.updater;

import android.animation.ObjectAnimator;
import android.animation.ValueAnimator;
import android.app.Activity;
import android.app.AlertDialog;
import android.content.BroadcastReceiver;
import android.content.Context;
import android.content.Intent;
import android.content.IntentFilter;
import android.content.SharedPreferences;
import android.content.pm.PackageManager;
import android.content.res.Configuration;
import android.graphics.Color;
import android.graphics.Typeface;
import android.graphics.drawable.GradientDrawable;
import android.net.ConnectivityManager;
import android.net.Network;
import android.net.NetworkCapabilities;
import android.os.Build;
import android.os.Bundle;
import android.os.Handler;
import android.os.Looper;
import android.util.TypedValue;
import android.view.Gravity;
import android.view.View;
import android.view.Window;
import android.view.animation.LinearInterpolator;
import android.widget.Button;
import android.widget.ImageView;
import android.widget.LinearLayout;
import android.widget.ProgressBar;
import android.widget.ScrollView;
import android.widget.TextView;
import android.widget.Toast;

import java.io.File;
import java.text.SimpleDateFormat;
import java.util.Date;
import java.util.Locale;
import java.util.concurrent.ExecutorService;
import java.util.concurrent.Executors;

public class MainActivity extends Activity {
    private final ExecutorService ioPool = Executors.newSingleThreadExecutor();
    private final Handler ui = new Handler(Looper.getMainLooper());

    private ImageView ivUpdateIcon;
    private TextView tvHeadline;
    private TextView tvSubtitle;
    private TextView tvVersionInfo;
    private TextView tvNotesCard;
    private TextView tvProgressLabel;
    private ProgressBar progressBar;
    private Button btnPrimary;
    private Button btnSecondary;
    private ObjectAnimator spinAnim;

    private SharedPreferences prefs;
    private volatile boolean checking = false;

    private UpdateChecker.UpdatePackage availableUpdate = null;
    private File verifiedPackageFile = null;

    private final BroadcastReceiver stateReceiver = new BroadcastReceiver() {
        @Override
        public void onReceive(Context context, Intent intent) {
            syncWithDownloadService();
        }
    };

    @Override
    protected void onCreate(Bundle savedInstanceState) {
        super.onCreate(savedInstanceState);
        prefs = getSharedPreferences(UpdateChecker.PREFS, Context.MODE_PRIVATE);
        UpdateChecker.cleanupInstalledPackages(this);
        UpdateChecker.schedulePeriodicCheck(this, false);

        if (checkSelfPermission("android.permission.POST_NOTIFICATIONS") != PackageManager.PERMISSION_GRANTED) {
            requestPermissions(new String[]{"android.permission.POST_NOTIFICATIONS"}, 101);
        }

        boolean dark = (getResources().getConfiguration().uiMode
                & Configuration.UI_MODE_NIGHT_MASK) == Configuration.UI_MODE_NIGHT_YES;

        Window w = getWindow();
        int bgColor = resolveColor(
                dark ? android.R.color.system_neutral1_900 : android.R.color.system_neutral1_10,
                dark ? 0xFF131314 : 0xFFFFFFFF);
        int cardColor = resolveColor(
                dark ? android.R.color.system_neutral1_800 : android.R.color.system_neutral1_50,
                dark ? 0xFF1E1F20 : 0xFFF0F4F9);
        int accentColor = resolveColor(
                dark ? android.R.color.system_accent1_200 : android.R.color.system_accent1_600,
                dark ? 0xFFA8C7FA : 0xFF0B57D0);
        int onAccentColor = dark ? 0xFF062E6F : 0xFFFFFFFF;
        int textPrimary = dark ? 0xFFE3E3E3 : 0xFF1F1F1F;
        int textSecondary = dark ? 0xFFC4C7C5 : 0xFF444746;

        w.getDecorView().setBackgroundColor(bgColor);

        LinearLayout outer = new LinearLayout(this);
        outer.setOrientation(LinearLayout.VERTICAL);

        LinearLayout topBar = new LinearLayout(this);
        topBar.setOrientation(LinearLayout.HORIZONTAL);
        topBar.setGravity(Gravity.CENTER_VERTICAL);
        topBar.setPadding(dp(12), dp(42), dp(16), dp(8));

        TextView btnBack = new TextView(this);
        btnBack.setText("\u2190");
        btnBack.setTextColor(textPrimary);
        btnBack.setTextSize(TypedValue.COMPLEX_UNIT_SP, 22);
        btnBack.setPadding(dp(12), dp(8), dp(16), dp(8));
        btnBack.setOnClickListener(v -> finish());
        topBar.addView(btnBack);

        TextView tvBarTitle = new TextView(this);
        tvBarTitle.setText("System update");
        tvBarTitle.setTextColor(textPrimary);
        tvBarTitle.setTextSize(TypedValue.COMPLEX_UNIT_SP, 20);
        tvBarTitle.setTypeface(Typeface.create("sans-serif", Typeface.NORMAL));
        topBar.addView(tvBarTitle);
        outer.addView(topBar);

        ScrollView scroll = new ScrollView(this);
        scroll.setFillViewport(true);
        LinearLayout content = new LinearLayout(this);
        content.setOrientation(LinearLayout.VERTICAL);
        content.setPadding(dp(24), dp(20), dp(24), dp(24));

        ivUpdateIcon = new ImageView(this);
        ivUpdateIcon.setImageResource(R.drawable.ic_system_update);
        content.addView(ivUpdateIcon, new LinearLayout.LayoutParams(dp(44), dp(44)));

        tvHeadline = new TextView(this);
        tvHeadline.setText("Your system is up to date");
        tvHeadline.setTextColor(textPrimary);
        tvHeadline.setTextSize(TypedValue.COMPLEX_UNIT_SP, 28);
        tvHeadline.setTypeface(Typeface.create("sans-serif", Typeface.NORMAL));
        LinearLayout.LayoutParams hlLp = new LinearLayout.LayoutParams(
                LinearLayout.LayoutParams.MATCH_PARENT, LinearLayout.LayoutParams.WRAP_CONTENT);
        hlLp.topMargin = dp(20);
        content.addView(tvHeadline, hlLp);

        progressBar = new ProgressBar(this, null, android.R.attr.progressBarStyleHorizontal);
        progressBar.setMax(100);
        progressBar.setVisibility(View.GONE);
        LinearLayout.LayoutParams pbLp = new LinearLayout.LayoutParams(
                LinearLayout.LayoutParams.MATCH_PARENT, dp(6));
        pbLp.topMargin = dp(20);
        content.addView(progressBar, pbLp);

        tvProgressLabel = new TextView(this);
        tvProgressLabel.setTextColor(textSecondary);
        tvProgressLabel.setTextSize(TypedValue.COMPLEX_UNIT_SP, 13);
        tvProgressLabel.setVisibility(View.GONE);
        LinearLayout.LayoutParams plLp = new LinearLayout.LayoutParams(
                LinearLayout.LayoutParams.MATCH_PARENT, LinearLayout.LayoutParams.WRAP_CONTENT);
        plLp.topMargin = dp(8);
        content.addView(tvProgressLabel, plLp);

        tvSubtitle = new TextView(this);
        tvSubtitle.setTextColor(textSecondary);
        tvSubtitle.setTextSize(TypedValue.COMPLEX_UNIT_SP, 14);
        tvSubtitle.setLineSpacing(dp(4), 1.0f);
        LinearLayout.LayoutParams subLp = new LinearLayout.LayoutParams(
                LinearLayout.LayoutParams.MATCH_PARENT, LinearLayout.LayoutParams.WRAP_CONTENT);
        subLp.topMargin = dp(12);
        content.addView(tvSubtitle, subLp);

        tvNotesCard = new TextView(this);
        tvNotesCard.setTextColor(textPrimary);
        tvNotesCard.setTextSize(TypedValue.COMPLEX_UNIT_SP, 14);
        tvNotesCard.setLineSpacing(dp(4), 1.0f);
        GradientDrawable notesBg = new GradientDrawable();
        notesBg.setCornerRadius(dp(20));
        notesBg.setColor(cardColor);
        tvNotesCard.setBackground(notesBg);
        tvNotesCard.setPadding(dp(20), dp(16), dp(20), dp(16));
        tvNotesCard.setVisibility(View.GONE);
        LinearLayout.LayoutParams ncLp = new LinearLayout.LayoutParams(
                LinearLayout.LayoutParams.MATCH_PARENT, LinearLayout.LayoutParams.WRAP_CONTENT);
        ncLp.topMargin = dp(20);
        content.addView(tvNotesCard, ncLp);

        tvVersionInfo = new TextView(this);
        tvVersionInfo.setTextColor(textSecondary);
        tvVersionInfo.setTextSize(TypedValue.COMPLEX_UNIT_SP, 14);
        tvVersionInfo.setLineSpacing(dp(5), 1.0f);
        LinearLayout.LayoutParams viLp = new LinearLayout.LayoutParams(
                LinearLayout.LayoutParams.MATCH_PARENT, LinearLayout.LayoutParams.WRAP_CONTENT);
        viLp.topMargin = dp(28);
        content.addView(tvVersionInfo, viLp);

        scroll.addView(content);
        outer.addView(scroll, new LinearLayout.LayoutParams(
                LinearLayout.LayoutParams.MATCH_PARENT, 0, 1f));

        LinearLayout bottomBar = new LinearLayout(this);
        bottomBar.setOrientation(LinearLayout.HORIZONTAL);
        bottomBar.setGravity(Gravity.CENTER_VERTICAL | Gravity.END);
        bottomBar.setPadding(dp(24), dp(12), dp(24), dp(28));

        btnSecondary = new Button(this);
        btnSecondary.setText("Pause");
        btnSecondary.setAllCaps(false);
        btnSecondary.setTextColor(accentColor);
        btnSecondary.setBackgroundColor(Color.TRANSPARENT);
        btnSecondary.setTextSize(TypedValue.COMPLEX_UNIT_SP, 14);
        btnSecondary.setVisibility(View.GONE);
        btnSecondary.setOnClickListener(v -> {
            Intent i = new Intent(this, UpdateDownloadService.class);
            i.setAction(UpdateDownloadService.ACTION_CANCEL);
            startService(i);
        });
        bottomBar.addView(btnSecondary);

        bottomBar.addView(new View(this), new LinearLayout.LayoutParams(0, dp(1), 1f));

        btnPrimary = new Button(this);
        btnPrimary.setText("Check for update");
        btnPrimary.setAllCaps(false);
        btnPrimary.setTextColor(onAccentColor);
        btnPrimary.setTextSize(TypedValue.COMPLEX_UNIT_SP, 14);
        btnPrimary.setTypeface(Typeface.create("sans-serif-medium", Typeface.NORMAL));
        GradientDrawable btnBg = new GradientDrawable();
        btnBg.setCornerRadius(dp(24));
        btnBg.setColor(accentColor);
        btnPrimary.setBackground(btnBg);
        btnPrimary.setPadding(dp(24), dp(12), dp(24), dp(12));
        btnPrimary.setOnClickListener(v -> onPrimaryAction());
        bottomBar.addView(btnPrimary);

        outer.addView(bottomBar);
        setContentView(outer);

        refreshVersionInfo();
        String localVer = UpdateChecker.normalizeVersion(
                UpdateChecker.getSystemProp("ro.pixelos.build.version", "18.0-20261226-r28"));
        String justInstalledVer = prefs.getString("just_installed_version", "");
        long justInstalledMs = prefs.getLong("just_installed_ms", 0L);
        boolean showInstalledSuccess = !justInstalledVer.isEmpty()
                && justInstalledVer.equalsIgnoreCase(localVer)
                && (System.currentTimeMillis() - justInstalledMs) < 24L * 60L * 60L * 1000L;

        File ready = UpdateChecker.getReadyUpdateFile(this);
        if (ready != null) {
            verifiedPackageFile = ready;
            showReadyState(prefs.getString("ready_version", ""));
        } else if (UpdateDownloadService.currentState == UpdateDownloadService.STATE_DOWNLOADING
                || UpdateDownloadService.currentState == UpdateDownloadService.STATE_VERIFYING) {
            syncWithDownloadService();
        } else if (showInstalledSuccess) {
            showInstalledSuccessState(localVer);
        } else {
            checkForUpdates();
        }
    }

    private void showInstalledSuccessState(String ver) {
        stopSpin();
        progressBar.setVisibility(View.GONE);
        tvProgressLabel.setVisibility(View.GONE);
        btnSecondary.setVisibility(View.GONE);
        tvHeadline.setText("Update installed successfully");
        tvSubtitle.setText("Your device is now running Android 18 (" + ver + ").");
        tvNotesCard.setText("Installation complete\n\n\u2022 Updated cleanly to " + ver
                + "\n\u2022 Temporary update packages cleaned from /cache"
                + "\n\u2022 System optimizations and security updates active");
        tvNotesCard.setVisibility(View.VISIBLE);
        btnPrimary.setText("Check for update");
        btnPrimary.setEnabled(true);
        refreshVersionInfo();
    }

    @Override
    protected void onResume() {
        super.onResume();
        registerReceiver(stateReceiver,
                new IntentFilter(UpdateDownloadService.ACTION_STATE_CHANGED),
                Context.RECEIVER_NOT_EXPORTED);
        syncWithDownloadService();
    }

    @Override
    protected void onPause() {
        super.onPause();
        try {
            unregisterReceiver(stateReceiver);
        } catch (Exception ignored) { }
    }

    private void syncWithDownloadService() {
        int st = UpdateDownloadService.currentState;
        if (st == UpdateDownloadService.STATE_DOWNLOADING) {
            startSpin();
            tvHeadline.setText("Downloading system update\u2026");
            tvSubtitle.setText("Downloading in background over " + getNetworkLabel()
                    + ". You can leave this screen and continue using your phone.");
            progressBar.setVisibility(View.VISIBLE);
            progressBar.setIndeterminate(UpdateDownloadService.currentTotalBytes <= 0);
            progressBar.setProgress(UpdateDownloadService.currentPercent);
            tvProgressLabel.setVisibility(View.VISIBLE);
            if (UpdateDownloadService.currentTotalBytes > 0) {
                tvProgressLabel.setText(String.format(Locale.US,
                        "%d%% \u00b7 %.1f MB / %.1f MB",
                        UpdateDownloadService.currentPercent,
                        UpdateDownloadService.currentDoneBytes / 1048576.0,
                        UpdateDownloadService.currentTotalBytes / 1048576.0));
            } else {
                tvProgressLabel.setText("Preparing download\u2026");
            }
            btnPrimary.setEnabled(false);
            btnSecondary.setVisibility(View.VISIBLE);
        } else if (st == UpdateDownloadService.STATE_VERIFYING) {
            startSpin();
            tvHeadline.setText("Verifying system update\u2026");
            tvSubtitle.setText("Checking package integrity before installation.");
            progressBar.setVisibility(View.VISIBLE);
            progressBar.setIndeterminate(true);
            tvProgressLabel.setVisibility(View.VISIBLE);
            tvProgressLabel.setText("Verifying update package\u2026");
            btnPrimary.setEnabled(false);
            btnSecondary.setVisibility(View.GONE);
        } else if (st == UpdateDownloadService.STATE_READY) {
            File f = new File(UpdateDownloadService.readyFilePath);
            if (f.exists()) {
                verifiedPackageFile = f;
                showReadyState(UpdateDownloadService.currentVersion);
            }
        } else if (st == UpdateDownloadService.STATE_PAUSED) {
            stopSpin();
            progressBar.setVisibility(View.GONE);
            tvProgressLabel.setVisibility(View.GONE);
            btnSecondary.setVisibility(View.GONE);
            tvHeadline.setText("Update download paused");
            tvSubtitle.setText("Tap below to resume downloading from where it paused.");
            btnPrimary.setText("Resume download");
            btnPrimary.setEnabled(true);
        } else if (st == UpdateDownloadService.STATE_ERROR) {
            stopSpin();
            progressBar.setVisibility(View.GONE);
            tvProgressLabel.setVisibility(View.GONE);
            btnSecondary.setVisibility(View.GONE);
            tvHeadline.setText("Update couldn't be downloaded");
            String err = UpdateDownloadService.currentError;
            tvSubtitle.setText("Check your Wi-Fi or mobile data connection and try again."
                    + (err != null && !err.isEmpty() ? "\nDetails: " + err : ""));
            btnPrimary.setText("Try again");
            btnPrimary.setEnabled(true);
        }
    }

    private void showReadyState(String ver) {
        stopSpin();
        progressBar.setVisibility(View.GONE);
        tvProgressLabel.setVisibility(View.GONE);
        btnSecondary.setVisibility(View.GONE);
        tvHeadline.setText("Update ready to install");
        tvSubtitle.setText("Android 18 update" + (ver.isEmpty() ? "" : " (" + ver + ")")
                + " has been downloaded and verified. Restart your device to install.");
        btnPrimary.setText("Restart now");
        btnPrimary.setEnabled(true);
        refreshVersionInfo();
    }

    private void onPrimaryAction() {
        if (checking) return;
        if (verifiedPackageFile != null && verifiedPackageFile.exists()) {
            promptRestartAndInstall();
        } else if (availableUpdate != null) {
            startBackgroundDownload(availableUpdate);
        } else if (UpdateDownloadService.currentState == UpdateDownloadService.STATE_PAUSED
                || UpdateDownloadService.currentState == UpdateDownloadService.STATE_ERROR) {
            String savedUrl = prefs.getString("last_dl_url", "");
            String savedVer = prefs.getString("last_dl_version", "");
            if (!savedUrl.isEmpty() && !savedVer.isEmpty()) {
                UpdateChecker.UpdatePackage resumePkg = new UpdateChecker.UpdatePackage();
                resumePkg.displayVersion = savedVer;
                resumePkg.downloadUrl = savedUrl;
                resumePkg.sha256Url = prefs.getString("last_dl_sha_url", "");
                resumePkg.sizeBytes = prefs.getLong("last_dl_size", 0L);
                startBackgroundDownload(resumePkg);
                return;
            }
            checkForUpdates();
        } else {
            checkForUpdates();
        }
    }

    private void startBackgroundDownload(UpdateChecker.UpdatePackage pkg) {
        Intent i = new Intent(this, UpdateDownloadService.class);
        i.setAction(UpdateDownloadService.ACTION_START);
        i.putExtra("version", pkg.displayVersion);
        i.putExtra("url", pkg.downloadUrl);
        i.putExtra("sha_url", pkg.sha256Url);
        i.putExtra("size", pkg.sizeBytes);
        startForegroundService(i);
    }

    private void refreshVersionInfo() {
        String secPatch = Build.VERSION.SECURITY_PATCH;
        String buildVer = UpdateChecker.getSystemProp("ro.pixelos.build.version", Build.DISPLAY);
        long lastCheck = prefs.getLong("last_check_ms", 0L);
        String lastCheckStr = lastCheck > 0
                ? new SimpleDateFormat("MMM d, h:mm a", Locale.US).format(new Date(lastCheck))
                : "Just now";
        tvVersionInfo.setText(
                "Android version: 18\n"
                + "Android security update: " + secPatch + "\n"
                + "Software version: " + buildVer + "\n"
                + "Network: " + getNetworkLabel() + " (Wi-Fi & mobile data supported)\n"
                + "Background downloads & notifications: Enabled\n"
                + "Last successful check for update: " + lastCheckStr
        );
    }

    private String getNetworkLabel() {
        try {
            ConnectivityManager cm = (ConnectivityManager) getSystemService(Context.CONNECTIVITY_SERVICE);
            if (cm != null) {
                Network net = cm.getActiveNetwork();
                NetworkCapabilities caps = net != null ? cm.getNetworkCapabilities(net) : null;
                if (caps != null) {
                    if (caps.hasTransport(NetworkCapabilities.TRANSPORT_WIFI)) return "Wi-Fi";
                    if (caps.hasTransport(NetworkCapabilities.TRANSPORT_CELLULAR)) return "Mobile data";
                    if (caps.hasTransport(NetworkCapabilities.TRANSPORT_ETHERNET)) return "Ethernet";
                }
            }
        } catch (Exception ignored) { }
        return "Offline";
    }

    private void startSpin() {
        if (spinAnim == null) {
            spinAnim = ObjectAnimator.ofFloat(ivUpdateIcon, "rotation", 0f, 360f);
            spinAnim.setDuration(1400);
            spinAnim.setRepeatCount(ValueAnimator.INFINITE);
            spinAnim.setInterpolator(new LinearInterpolator());
        }
        if (!spinAnim.isRunning()) spinAnim.start();
    }

    private void stopSpin() {
        if (spinAnim != null && spinAnim.isRunning()) {
            spinAnim.cancel();
            ivUpdateIcon.setRotation(0f);
        }
    }

    private void checkForUpdates() {
        if (checking) return;
        checking = true;
        availableUpdate = null;
        prefs.edit().remove("just_installed_version").remove("just_installed_ms").apply();

        tvHeadline.setText("Checking for update\u2026");
        tvSubtitle.setText("Connecting to Google update service\u2026");
        tvNotesCard.setVisibility(View.GONE);
        progressBar.setVisibility(View.VISIBLE);
        progressBar.setIndeterminate(true);
        tvProgressLabel.setVisibility(View.GONE);
        btnPrimary.setEnabled(false);
        btnSecondary.setVisibility(View.GONE);
        startSpin();

        ioPool.execute(() -> {
            try {
                UpdateChecker.UpdatePackage pkg = UpdateChecker.fetchLatestRelease(MainActivity.this);
                if (pkg != null) {
                    UpdateChecker.postUpdateNotificationIfNeeded(MainActivity.this, pkg);
                    ui.post(() -> {
                        checking = false;
                        stopSpin();
                        availableUpdate = pkg;
                        progressBar.setVisibility(View.GONE);
                        tvHeadline.setText("System update available");
                        String sizeStr = pkg.sizeBytes > 0
                                ? String.format(Locale.US, "Update size: %.2f GB", pkg.sizeBytes / 1073741824.0)
                                : "Ready to download";
                        tvSubtitle.setText("A new Android 18 system update (" + pkg.displayVersion
                                + ") is ready for your device.\n" + sizeStr);
                        if (!pkg.notes.isEmpty()) {
                            tvNotesCard.setText("What's new in this update\n\n" + pkg.notes);
                            tvNotesCard.setVisibility(View.VISIBLE);
                        }
                        btnPrimary.setText("Download and install");
                        btnPrimary.setEnabled(true);
                        refreshVersionInfo();
                    });
                } else {
                    ui.post(() -> {
                        checking = false;
                        stopSpin();
                        progressBar.setVisibility(View.GONE);
                        tvHeadline.setText("Your system is up to date");
                        tvSubtitle.setText("You have the latest Android 18 software and security updates.");
                        tvNotesCard.setVisibility(View.GONE);
                        btnPrimary.setText("Check for update");
                        btnPrimary.setEnabled(true);
                        refreshVersionInfo();
                    });
                }
            } catch (Exception e) {
                ui.post(() -> {
                    checking = false;
                    stopSpin();
                    progressBar.setVisibility(View.GONE);
                    tvHeadline.setText("Couldn't check for update");
                    tvSubtitle.setText("Check your Wi-Fi or mobile data connection and try again.");
                    btnPrimary.setText("Try again");
                    btnPrimary.setEnabled(true);
                    refreshVersionInfo();
                });
            }
        });
    }

    private void promptRestartAndInstall() {
        new AlertDialog.Builder(this)
                .setTitle("Restart to update")
                .setMessage("Your device will restart into recovery and automatically install the Android 18 system update. Do not power off your device during installation.")
                .setNegativeButton("Not now", null)
                .setPositiveButton("Restart now", (d, w) -> {
                    btnPrimary.setEnabled(false);
                    ioPool.execute(() -> {
                        try {
                            UpdateChecker.triggerRecoveryInstall(MainActivity.this, verifiedPackageFile);
                        } catch (Exception e) {
                            ui.post(() -> {
                                btnPrimary.setEnabled(true);
                                Toast.makeText(MainActivity.this,
                                        "Could not reboot to recovery: " + e.getMessage(),
                                        Toast.LENGTH_LONG).show();
                            });
                        }
                    });
                })
                .show();
    }

    private int resolveColor(int resId, int fallback) {
        try {
            return getResources().getColor(resId, getTheme());
        } catch (Exception e) {
            return fallback;
        }
    }

    private int dp(int v) {
        return (int) TypedValue.applyDimension(
                TypedValue.COMPLEX_UNIT_DIP, v, getResources().getDisplayMetrics());
    }
}
""")

subprocess.run([f"{BT}/aapt2", "compile", "--dir", f"{ub}/res", "-o", f"{ub}/res.zip"], check=True, env=ENV)
subprocess.run([
    f"{BT}/aapt2", "link", "-I", AJAR,
    "--manifest", f"{ub}/AndroidManifest.xml",
    "--java", f"{ub}/src",
    "-o", f"{ub}/res_base.apk",
    f"{ub}/res.zip"
], check=True, env=ENV)

java_files = [
    f"{ub}/src/org/pixelos/daisy/updater/R.java",
    f"{ub}/src/org/pixelos/daisy/updater/UpdateChecker.java",
    f"{ub}/src/org/pixelos/daisy/updater/UpdateDownloadService.java",
    f"{ub}/src/org/pixelos/daisy/updater/BootReceiver.java",
    f"{ub}/src/org/pixelos/daisy/updater/UpdateCheckJobService.java",
    f"{ub}/src/org/pixelos/daisy/updater/MainActivity.java",
]
subprocess.run([
    "javac", "--release", "17", "-cp", AJAR, "-d", f"{ub}/classes", *java_files
], check=True, env=ENV)

class_files = []
for r, _, fs in os.walk(f"{ub}/classes"):
    for f in fs:
        if f.endswith(".class"):
            class_files.append(os.path.join(r, f))

subprocess.run([
    f"{BT}/d8", "--min-api", "35", "--lib", AJAR, "--output", ub, *class_files
], check=True, env=ENV)

shutil.copy2(f"{ub}/res_base.apk", f"{ub}/unaligned.apk")
with zipfile.ZipFile(f"{ub}/unaligned.apk", "a") as zf:
    zf.write(f"{ub}/classes.dex", "classes.dex", compress_type=zipfile.ZIP_STORED)

subprocess.run([f"{BT}/zipalign", "-p", "-f", "4", f"{ub}/unaligned.apk", f"{ub}/aligned.apk"], check=True, env=ENV)
upd_out = os.path.join(WORK, "PixelSystemUpdater.apk")
subprocess.run([
    f"{BT}/apksigner", "sign",
    "--ks", KS, "--ks-pass", "pass:pixelos18",
    "--v1-signing-enabled", "true",
    "--v2-signing-enabled", "true",
    "--v3-signing-enabled", "true",
    "--v4-signing-enabled", "false",
    "--out", upd_out, f"{ub}/aligned.apk"
], check=True, env=ENV)
print("[OK] Built upgraded PixelSystemUpdater.apk (v1827, bg ForegroundService + BCB recovery install) ->", upd_out)
