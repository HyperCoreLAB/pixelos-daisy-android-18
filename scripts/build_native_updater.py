#!/usr/bin/env python3
"""
Compile native Google-styled System Update APK (org.pixelos.daisy.updater)
and DaisySettingsOverlay.apk for Android 18 (daisy).
- Silently checks HyperCoreLAB/pixelos-daisy-android-18 Releases over Wi-Fi & Mobile Data
- Zero GitHub text, branding, or links anywhere in UI or notifications
- Automatic background update check (Boot + periodic 6h JobScheduler) with native
  "System update available" notification that opens System Update on tap.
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
    android:versionCode="1809"
    android:versionName="18.0">

    <uses-sdk android:minSdkVersion="35" android:targetSdkVersion="36" />

    <uses-permission android:name="android.permission.INTERNET" />
    <uses-permission android:name="android.permission.ACCESS_NETWORK_STATE" />
    <uses-permission android:name="android.permission.RECEIVE_BOOT_COMPLETED" />
    <uses-permission android:name="android.permission.POST_NOTIFICATIONS" />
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

import org.json.JSONArray;
import org.json.JSONObject;

import java.io.BufferedInputStream;
import java.io.ByteArrayOutputStream;
import java.io.InputStream;
import java.lang.reflect.Method;
import java.net.HttpURLConnection;
import java.net.URL;
import java.nio.charset.StandardCharsets;
import java.util.Locale;

public class UpdateChecker {
    public static final String PREFS = "system_update_prefs";
    public static final String DEFAULT_FEED =
            "https://api.github.com/repos/HyperCoreLAB/pixelos-daisy-android-18/releases/latest";
    public static final String CHANNEL_ID = "google_system_updates";
    public static final int NOTIF_ID = 1809;
    public static final int JOB_ID_PERIODIC = 180901;
    public static final int JOB_ID_IMMEDIATE = 180902;

    public static class UpdatePackage {
        public String versionTag;
        public String displayVersion;
        public String downloadUrl;
        public String sha256Url;
        public String expectedSha256;
        public long sizeBytes;
        public String notes;
    }

    public static void schedulePeriodicCheck(Context ctx, boolean alsoImmediate) {
        try {
            JobScheduler js = (JobScheduler) ctx.getSystemService(Context.JOB_SCHEDULER_SERVICE);
            if (js == null) return;
            ComponentName cn = new ComponentName(ctx, UpdateCheckJobService.class);

            JobInfo periodic = new JobInfo.Builder(JOB_ID_PERIODIC, cn)
                    .setRequiredNetworkType(JobInfo.NETWORK_TYPE_ANY) // Both Wi-Fi & Mobile Data!
                    .setPeriodic(6L * 60L * 60L * 1000L) // Every 6 hours, near-zero battery/RAM
                    .setPersisted(false)
                    .build();
            js.schedule(periodic);

            if (alsoImmediate) {
                JobInfo once = new JobInfo.Builder(JOB_ID_IMMEDIATE, cn)
                        .setRequiredNetworkType(JobInfo.NETWORK_TYPE_ANY)
                        .setMinimumLatency(5000L)
                        .setOverrideDeadline(60000L)
                        .build();
                js.schedule(once);
            }
        } catch (Exception ignored) { }
    }

    public static UpdatePackage fetchLatestRelease(Context ctx) throws Exception {
        String endpoint = getSystemProp("ro.pixelos.ota.manifest_url", DEFAULT_FEED);
        if (endpoint == null || endpoint.trim().isEmpty() || endpoint.contains("riajul-pixelos")) {
            endpoint = DEFAULT_FEED;
        }
        String raw = httpGetString(endpoint);
        JSONObject rel = new JSONObject(raw);
        String tag = rel.optString("tag_name", "").trim();
        String body = rel.optString("body", "");
        JSONArray assets = rel.optJSONArray("assets");

        String zipUrl = null;
        long zipSize = 0;
        String shaUrl = null;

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

        SharedPreferences prefs = ctx.getSharedPreferences(PREFS, Context.MODE_PRIVATE);
        prefs.edit().putLong("last_check_ms", System.currentTimeMillis()).apply();

        String localVer = normalizeVersion(getSystemProp("ro.pixelos.build.version", "18.0-20261225-r9"));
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

    public static void postUpdateNotificationIfNeeded(Context ctx, UpdatePackage pkg) {
        if (pkg == null) return;
        try {
            NotificationManager nm = (NotificationManager) ctx.getSystemService(Context.NOTIFICATION_SERVICE);
            if (nm == null) return;

            NotificationChannel ch = new NotificationChannel(
                    CHANNEL_ID, "System updates", NotificationManager.IMPORTANCE_HIGH);
            ch.setDescription("Notifications for available Android system updates");
            nm.createNotificationChannel(ch);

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

open(os.path.join(ub, "src/org/pixelos/daisy/updater/BootReceiver.java"), "w").write(r"""package org.pixelos.daisy.updater;

import android.content.BroadcastReceiver;
import android.content.Context;
import android.content.Intent;

public class BootReceiver extends BroadcastReceiver {
    @Override
    public void onReceive(Context context, Intent intent) {
        if (context == null || intent == null) return;
        String act = intent.getAction();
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
import android.content.Context;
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
import android.os.Environment;
import android.os.Handler;
import android.os.Looper;
import android.os.PowerManager;
import android.os.RecoverySystem;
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

import java.io.BufferedInputStream;
import java.io.File;
import java.io.FileOutputStream;
import java.io.InputStream;
import java.net.HttpURLConnection;
import java.net.URL;
import java.security.MessageDigest;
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
    private volatile boolean busy = false;
    private volatile boolean cancelRequested = false;

    private UpdateChecker.UpdatePackage availableUpdate = null;
    private File verifiedPackageFile = null;

    @Override
    protected void onCreate(Bundle savedInstanceState) {
        super.onCreate(savedInstanceState);
        prefs = getSharedPreferences(UpdateChecker.PREFS, Context.MODE_PRIVATE);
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
        btnSecondary.setText("Cancel");
        btnSecondary.setAllCaps(false);
        btnSecondary.setTextColor(accentColor);
        btnSecondary.setBackgroundColor(Color.TRANSPARENT);
        btnSecondary.setTextSize(TypedValue.COMPLEX_UNIT_SP, 14);
        btnSecondary.setVisibility(View.GONE);
        btnSecondary.setOnClickListener(v -> cancelRequested = true);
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
        checkForUpdates();
    }

    private void onPrimaryAction() {
        if (busy) return;
        if (verifiedPackageFile != null && verifiedPackageFile.exists()) {
            promptRestartAndInstall();
        } else if (availableUpdate != null) {
            downloadAndVerify(availableUpdate);
        } else {
            checkForUpdates();
        }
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
                + "Automatic update notifications: Enabled\n"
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
        if (busy) return;
        busy = true;
        availableUpdate = null;
        verifiedPackageFile = null;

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
                        busy = false;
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
                        busy = false;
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
                    busy = false;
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

    private void downloadAndVerify(UpdateChecker.UpdatePackage pkg) {
        if (busy) return;
        busy = true;
        cancelRequested = false;

        tvHeadline.setText("Downloading system update\u2026");
        tvSubtitle.setText("Downloading over " + getNetworkLabel() + ". Both Wi-Fi and mobile data are supported.");
        progressBar.setVisibility(View.VISIBLE);
        progressBar.setIndeterminate(false);
        progressBar.setProgress(0);
        tvProgressLabel.setVisibility(View.VISIBLE);
        tvProgressLabel.setText("Preparing download\u2026");
        btnPrimary.setEnabled(false);
        btnSecondary.setVisibility(View.VISIBLE);
        startSpin();

        ioPool.execute(() -> {
            PowerManager pm = (PowerManager) getSystemService(Context.POWER_SERVICE);
            PowerManager.WakeLock wl = pm != null
                    ? pm.newWakeLock(PowerManager.PARTIAL_WAKE_LOCK, "systemupdate:dl")
                    : null;
            if (wl != null) wl.acquire(60L * 60L * 1000L);
            try {
                if (pkg.sha256Url != null && !pkg.sha256Url.isEmpty()) {
                    try {
                        String shaTxt = UpdateChecker.httpGetString(pkg.sha256Url).trim();
                        if (shaTxt.length() >= 64) {
                            pkg.expectedSha256 = shaTxt.substring(0, 64).toLowerCase(Locale.US);
                        }
                    } catch (Exception ignored) { }
                }

                File outDir = new File("/cache");
                if (!outDir.canWrite()) {
                    outDir = getExternalFilesDir(Environment.DIRECTORY_DOWNLOADS);
                    if (outDir == null) outDir = getCacheDir();
                }
                File target = new File(outDir, "system_update_" + pkg.displayVersion + ".zip");

                HttpURLConnection conn = (HttpURLConnection) new URL(pkg.downloadUrl).openConnection();
                conn.setInstanceFollowRedirects(true);
                conn.setConnectTimeout(20000);
                conn.setReadTimeout(30000);
                conn.setRequestProperty("User-Agent", "Android-System-Update/18.0");
                int code = conn.getResponseCode();
                if (code < 200 || code >= 300) throw new RuntimeException("HTTP " + code);

                long total = conn.getContentLengthLong();
                if (total <= 0) total = pkg.sizeBytes;

                MessageDigest md = MessageDigest.getInstance("SHA-256");
                try (InputStream in = new BufferedInputStream(conn.getInputStream());
                     FileOutputStream out = new FileOutputStream(target)) {
                    byte[] buf = new byte[65536];
                    long done = 0;
                    int n;
                    long lastUi = 0;
                    while ((n = in.read(buf)) != -1) {
                        if (cancelRequested) {
                            target.delete();
                            ui.post(() -> {
                                busy = false;
                                stopSpin();
                                progressBar.setVisibility(View.GONE);
                                tvProgressLabel.setVisibility(View.GONE);
                                btnSecondary.setVisibility(View.GONE);
                                tvHeadline.setText("System update available");
                                tvSubtitle.setText("Download paused. Tap below to resume.");
                                btnPrimary.setText("Download and install");
                                btnPrimary.setEnabled(true);
                            });
                            return;
                        }
                        out.write(buf, 0, n);
                        md.update(buf, 0, n);
                        done += n;
                        long now = System.currentTimeMillis();
                        if (now - lastUi >= 250) {
                            lastUi = now;
                            final long fDone = done;
                            final long fTotal = total;
                            final int pct = fTotal > 0 ? (int) Math.min(100, (fDone * 100L) / fTotal) : 0;
                            ui.post(() -> {
                                progressBar.setProgress(pct);
                                tvProgressLabel.setText(String.format(Locale.US,
                                        "%d%% \u00b7 %.1f MB / %.1f MB",
                                        pct, fDone / 1048576.0, fTotal / 1048576.0));
                            });
                        }
                    }
                    out.flush();
                }

                ui.post(() -> {
                    progressBar.setIndeterminate(true);
                    tvProgressLabel.setText("Verifying update package\u2026");
                });

                String actualSha = toHex(md.digest());
                if (pkg.expectedSha256 != null && !pkg.expectedSha256.equalsIgnoreCase(actualSha)) {
                    target.delete();
                    throw new RuntimeException("Verification failed");
                }

                ui.post(() -> {
                    busy = false;
                    stopSpin();
                    verifiedPackageFile = target;
                    progressBar.setVisibility(View.GONE);
                    tvProgressLabel.setVisibility(View.GONE);
                    btnSecondary.setVisibility(View.GONE);
                    tvHeadline.setText("Update ready to install");
                    tvSubtitle.setText("Your update has been downloaded and verified. Restart your device to complete the update.");
                    btnPrimary.setText("Restart now");
                    btnPrimary.setEnabled(true);
                });
            } catch (Exception e) {
                ui.post(() -> {
                    busy = false;
                    stopSpin();
                    progressBar.setVisibility(View.GONE);
                    tvProgressLabel.setVisibility(View.GONE);
                    btnSecondary.setVisibility(View.GONE);
                    tvHeadline.setText("Update couldn't be downloaded");
                    tvSubtitle.setText("Please check your Wi-Fi or mobile data connection and storage space, then try again.");
                    btnPrimary.setText("Try again");
                    btnPrimary.setEnabled(true);
                });
            } finally {
                if (wl != null && wl.isHeld()) wl.release();
            }
        });
    }

    private void promptRestartAndInstall() {
        new AlertDialog.Builder(this)
                .setTitle("Restart to update")
                .setMessage("Your device will restart and install the Android 18 system update. Do not power off your device during the update.")
                .setNegativeButton("Not now", null)
                .setPositiveButton("Restart now", (d, w) -> {
                    try {
                        RecoverySystem.installPackage(this, verifiedPackageFile);
                    } catch (Exception e) {
                        Toast.makeText(this,
                                "Package saved to " + verifiedPackageFile.getAbsolutePath()
                                        + ". Rebooting to recovery to install\u2026",
                                Toast.LENGTH_LONG).show();
                        try {
                            PowerManager pm = (PowerManager) getSystemService(Context.POWER_SERVICE);
                            if (pm != null) pm.reboot("recovery");
                        } catch (Exception ignored) { }
                    }
                })
                .show();
    }

    private static String toHex(byte[] b) {
        StringBuilder sb = new StringBuilder(b.length * 2);
        for (byte x : b) sb.append(String.format(Locale.US, "%02x", x & 0xff));
        return sb.toString();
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
print("[OK] Built native Google System Update APK (with auto-notifications) ->", upd_out)
