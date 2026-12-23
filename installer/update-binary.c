/*
 * update-binary launcher for Google PixelOS Android 18 (Xiaomi Mi A2 Lite / daisy)
 *
 * Why this exists:
 *   The previous update-binary was a plain shell script starting with "#!/sbin/sh".
 *   The PixelOS / LineageOS-style recovery shipped inside boot.img has NO /sbin
 *   directory, so the kernel could not execute the script and recovery reported
 *   "Error 1" for every sideload / SD-card install. TWRP and OrangeFox have /sbin/sh
 *   but ship different (busybox vs toybox) tool sets.
 *
 *   This static aarch64 launcher removes every interpreter/tool dependency:
 *     1. It reads the ZIP itself and copies two STORED entries to /tmp:
 *          META-INF/com/google/android/busybox       (static busybox, uniform tools)
 *          META-INF/com/google/android/installer.sh  (the real installer logic)
 *     2. It executes:  busybox sh installer.sh <api> <outfd> <zip>
 *        falling back to /system/bin/sh, /sbin/sh, /bin/sh if busybox can't run.
 *
 * Build: aarch64-linux-gnu-gcc -static -Os -s -o update-binary update-binary.c
 */
#include <errno.h>
#include <fcntl.h>
#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <sys/stat.h>
#include <unistd.h>

#define WORKDIR "/tmp/pixelos_installer"
#define BB_ENTRY "META-INF/com/google/android/busybox"
#define SH_ENTRY "META-INF/com/google/android/installer.sh"

static int outfd = -1;

static void ui_print(const char *msg) {
    char buf[512];
    int n;
    if (outfd < 0) { fprintf(stderr, "%s\n", msg); return; }
    n = snprintf(buf, sizeof(buf), "ui_print %s\nui_print\n", msg);
    if (n > 0) { ssize_t w = write(outfd, buf, (size_t)n); (void)w; }
}

static uint16_t le16(const unsigned char *p) { return (uint16_t)(p[0] | (p[1] << 8)); }
static uint32_t le32(const unsigned char *p) {
    return (uint32_t)p[0] | ((uint32_t)p[1] << 8) | ((uint32_t)p[2] << 16) | ((uint32_t)p[3] << 24);
}

static int pread_full(int fd, void *buf, size_t len, off_t off) {
    size_t done = 0;
    while (done < len) {
        ssize_t r = pread(fd, (char *)buf + done, len - done, off + (off_t)done);
        if (r < 0 && errno == EINTR) continue;
        if (r <= 0) return -1;
        done += (size_t)r;
    }
    return 0;
}

/* Copy a STORED (method 0) entry from the zip to dest. Returns 0 on success. */
static int extract_stored(int zfd, const char *name, const char *dest, mode_t mode) {
    struct stat st;
    unsigned char tail[65557];
    off_t size, tail_off;
    size_t tail_len;
    long i, eocd = -1;
    uint32_t cd_off, cd_size, p;
    unsigned char *cd;

    if (fstat(zfd, &st) != 0) return -1;
    size = st.st_size;
    tail_len = size < (off_t)sizeof(tail) ? (size_t)size : sizeof(tail);
    tail_off = size - (off_t)tail_len;
    if (pread_full(zfd, tail, tail_len, tail_off) != 0) return -1;
    for (i = (long)tail_len - 22; i >= 0; i--) {
        if (le32(tail + i) == 0x06054b50) { eocd = i; break; }
    }
    if (eocd < 0) return -1;
    cd_size = le32(tail + eocd + 12);
    cd_off = le32(tail + eocd + 16);
    cd = malloc(cd_size);
    if (!cd) return -1;
    if (pread_full(zfd, cd, cd_size, (off_t)cd_off) != 0) { free(cd); return -1; }

    for (p = 0; p + 46 <= cd_size;) {
        uint16_t method, nlen, xlen, clen;
        uint32_t csize, lho;
        if (le32(cd + p) != 0x02014b50) break;
        method = le16(cd + p + 10);
        csize = le32(cd + p + 20);
        nlen = le16(cd + p + 28);
        xlen = le16(cd + p + 30);
        clen = le16(cd + p + 32);
        lho = le32(cd + p + 42);
        if (nlen == strlen(name) && memcmp(cd + p + 46, name, nlen) == 0) {
            unsigned char lh[30];
            off_t data_off;
            int ofd;
            char *buf;
            uint32_t left;
            free(cd);
            if (method != 0) return -2; /* must be STORED */
            if (pread_full(zfd, lh, 30, (off_t)lho) != 0 || le32(lh) != 0x04034b50) return -1;
            data_off = (off_t)lho + 30 + le16(lh + 26) + le16(lh + 28);
            unlink(dest);
            ofd = open(dest, O_WRONLY | O_CREAT | O_TRUNC, mode);
            if (ofd < 0) return -1;
            buf = malloc(1 << 16);
            if (!buf) { close(ofd); return -1; }
            for (left = csize; left > 0;) {
                size_t chunk = left > (1u << 16) ? (1u << 16) : left;
                if (pread_full(zfd, buf, chunk, data_off) != 0 || write(ofd, buf, chunk) != (ssize_t)chunk) {
                    free(buf); close(ofd); return -1;
                }
                data_off += (off_t)chunk;
                left -= (uint32_t)chunk;
            }
            free(buf);
            fsync(ofd);
            close(ofd);
            chmod(dest, mode);
            return 0;
        }
        p += 46u + nlen + xlen + clen;
    }
    free(cd);
    return -1;
}

int main(int argc, char **argv) {
    int zfd;
    const char *shells[] = { "/system/bin/sh", "/sbin/sh", "/bin/sh", NULL };
    char *bb_argv[] = { WORKDIR "/busybox", "sh", WORKDIR "/installer.sh", NULL, NULL, NULL, NULL };
    char *sh_argv[] = { NULL, WORKDIR "/installer.sh", NULL, NULL, NULL, NULL };
    int i;

    if (argc < 4) {
        fprintf(stderr, "usage: %s <api> <outfd> <zip>\n", argv[0]);
        return 1;
    }
    outfd = atoi(argv[2]);
    if (fcntl(outfd, F_GETFD) < 0) outfd = -1;

    mkdir("/tmp", 0755);
    mkdir(WORKDIR, 0755);

    zfd = open(argv[3], O_RDONLY);
    if (zfd < 0) { ui_print("ERROR: cannot open package zip"); return 1; }
    if (extract_stored(zfd, SH_ENTRY, WORKDIR "/installer.sh", 0755) != 0) {
        ui_print("ERROR: installer.sh missing or not STORED in zip");
        close(zfd);
        return 1;
    }
    if (extract_stored(zfd, BB_ENTRY, WORKDIR "/busybox", 0755) != 0)
        ui_print("! bundled busybox unavailable, using recovery shell");
    close(zfd);

    setenv("PIXELOS_BB", WORKDIR "/busybox", 1);
    for (i = 1; i < 4; i++) { bb_argv[2 + i] = argv[i]; sh_argv[1 + i] = argv[i]; }

    if (access(WORKDIR "/busybox", X_OK) == 0) {
        execv(bb_argv[0], bb_argv);
        ui_print("! bundled busybox could not execute, trying recovery shell");
    }
    unsetenv("PIXELOS_BB");
    for (i = 0; shells[i]; i++) {
        if (access(shells[i], X_OK) == 0) {
            sh_argv[0] = (char *)shells[i];
            execv(shells[i], sh_argv);
        }
    }
    ui_print("ERROR: no usable shell found in this recovery");
    return 1;
}
