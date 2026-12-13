/* ev6patch: copy a stock APK (zip) with some STORED entries replaced by files.
 *   usage: ev6patch [--set home|ev] in.apk out.apk entry=file [entry=file ...]
 * v1.4.1 (package ev6.gt.graphic). No MD5 pin. The input is accepted only when it is a zip with AndroidManifest.xml,
 * resources.arsc and META-INF/MANIFEST.MF AND it holds every entry of the chosen set, every one STORED:
 *   --set home (default, as in 1.3.0): Launcher_WP3.apk, 128 EV home-widget entries (126 home_etc_battery*.webp +
 *     2 ev_etc_battery_s_charging.png, day = res/drawable-hdpi, night = res/drawable-night-hdpi).
 *   --set ev: HKMC_TAppEV3.apk, 220 CORE Electric Vehicle / Electricity Use screen entries (day = res/drawable-nodpi,
 *     night = res/drawable-night-nodpi; per mode: ev_ic_battery_bg_hatch_nor/_war, ev_ic_battery_cover_hatch,
 *     ev_etc_battery_charging, ev_etc_battery_s_charging and ev_etc_battery_{,y_,r_,s_,s_r_}00..20), plus 21 OPTIONAL
 *     car-body entries (1.4.1): the generic ev_ic_battery_bg_nor/_bg_war/_cover and the suv, ce_sedan, sedan and 1ttruck
 *     bg_*_nor/_war and cover_* layers (day-only ones in res/drawable-nodpi; suv and ce_sedan also in
 *     res/drawable-night-nodpi). An optional entry the apk does not hold is skipped (its replacement file is ignored).
 * Every CORE entry (and every optional entry the apk holds) must also be given a replacement file. Otherwise no output
 * file is written.
 * --set ev only: the stock HKMC_TAppEV3.apk keeps 5 of its 220 targets DEFLATED (night ev_etc_battery_y_16..y_20, with
 *   a data descriptor). Those are accepted too; like every replaced entry they are written STORED and 4-byte aligned
 *   (the stock deflated data is not copied). --set home still requires all 128 STORED, as in 1.3.0.
 * Everything else is copied as it was (same order, same bytes; STORED data stays 4-byte aligned like zipalign),
 * so AndroidManifest.xml, resources.arsc and META-INF stay byte-for-byte. Replaced entries are written STORED.
 * Exit 0: written. 1: error (reason on stderr, last line). 2: usage. 3: this apk does not hold the set's entries
 * (another head unit / app variant), nothing written.
 * Plain C, libc only (static ARMv7 on the head unit, any CPU on a PC for testing). Zip fields are read and written
 * byte by byte, so it is endian- and alignment-safe. No zip64, no zlib: deflated entries are copied untouched. */
#define _FILE_OFFSET_BITS 64
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <stdint.h>

static FILE *fo, *fi;
static const char *outname;
static void die_rc(int rc, const char *m, const char *a) {
    fprintf(stderr, "ev6patch: %s%s%s\n", m, a ? " " : "", a ? a : "");
    if (fo) { fclose(fo); fo = NULL; if (outname) remove(outname); }   /* never leave a partial output */
    exit(rc);
}
static void die(const char *m, const char *a) { die_rc(1, m, a); }
static uint32_t g16(const uint8_t *p) { return (uint32_t)p[0] | (uint32_t)p[1] << 8; }
static uint32_t g32(const uint8_t *p) { return (uint32_t)p[0] | (uint32_t)p[1] << 8 | (uint32_t)p[2] << 16 | (uint32_t)p[3] << 24; }
static void p16(uint8_t *p, uint32_t v) { p[0] = (uint8_t)v; p[1] = (uint8_t)(v >> 8); }
static void p32(uint8_t *p, uint32_t v) { p[0] = (uint8_t)v; p[1] = (uint8_t)(v >> 8); p[2] = (uint8_t)(v >> 16); p[3] = (uint8_t)(v >> 24); }

static uint32_t crc_tab[256];
static uint32_t crc32_of(const uint8_t *b, size_t n) {
    uint32_t c = 0xffffffffu; size_t i;
    if (!crc_tab[1]) for (i = 0; i < 256; i++) { uint32_t x = (uint32_t)i; int k; for (k = 0; k < 8; k++) x = (x & 1) ? 0xedb88320u ^ (x >> 1) : x >> 1; crc_tab[i] = x; }
    for (i = 0; i < n; i++) c = crc_tab[(c ^ b[i]) & 0xff] ^ (c >> 8);
    return c ^ 0xffffffffu;
}

static uint64_t opos;
static const char *inname;
static void wr(const void *p, size_t n) { if (n && fwrite(p, 1, n, fo) != n) die("write failed (disk full?)", NULL); opos += n; }
static void rd_at(uint64_t off, void *p, size_t n, const char *what) {
    if (fseek(fi, (long)off, SEEK_SET) || fread(p, 1, n, fi) != n) die("cannot read", what);
}
static void copy_at(uint64_t off, uint64_t n, const char *what) {
    static uint8_t buf[65536];
    if (fseek(fi, (long)off, SEEK_SET)) die("cannot read", what);
    while (n) { size_t k = n < sizeof(buf) ? (size_t)n : sizeof(buf); if (fread(buf, 1, k, fi) != k) die("cannot read", what); wr(buf, k); n -= k; }
}
static uint8_t *slurp(const char *path, size_t *n) {
    FILE *f = fopen(path, "rb"); long sz = 0; uint8_t *b;
    if (!f) die("cannot open", path);
    if (fseek(f, 0, SEEK_END) || (sz = ftell(f)) < 0 || fseek(f, 0, SEEK_SET)) die("cannot size", path);
    if (!(b = malloc(sz ? (size_t)sz : 1))) die("out of memory", NULL);
    if (fread(b, 1, (size_t)sz, f) != (size_t)sz) die("cannot read", path);
    fclose(f); *n = (size_t)sz; return b;
}

typedef struct { const char *name, *file; int used; } repl_t;

#define NMAX 241
static int set_ev = 0, nexp = 128, ncore = 128;
static const char *set_what = "EV home-widget";
/* home (128): idx 0..63 day (res/drawable-hdpi), 64..127 night (res/drawable-night-hdpi); within a half:
 *   0 = ev_etc_battery_s_charging.png, 1..21 home_etc_battery_NN, 22..42 _y_NN, 43..63 _r_NN.
 * ev (220): idx 0..109 day (res/drawable-nodpi), 110..219 night (res/drawable-night-nodpi); within a half:
 *   0..2 ev_ic_battery_bg_hatch_nor, _bg_hatch_war, _cover_hatch; 3 ev_etc_battery_charging; 4 ev_etc_battery_s_charging;
 *   5..109 ev_etc_battery_{,y_,r_,s_,s_r_}NN (21 each).
 * ev optional (220..240, 1.4.1): 220..222 generic ev_ic_battery_bg_nor, _bg_war, _cover (nodpi); then, in order, suv
 *   (day nor/war/cover, night nor/war/cover), ce_sedan (same 6), sedan (day 3), 1ttruck (day 3). */
static void expected_name(int idx, char *b, size_t n) {
    if (set_ev && idx >= 220) {
        static const char *body[4] = { "suv", "ce_sedan", "sedan", "1ttruck" };
        int k = idx - 220;
        if (k < 3) { static const char *g[3] = { "bg_nor", "bg_war", "cover" }; snprintf(b, n, "res/drawable-nodpi/ev_ic_battery_%s.webp", g[k]); return; }
        k -= 3;
        {   /* k 0..17: suv day 0..2, suv night 3..5, ce_sedan day 6..8, night 9..11, sedan 12..14, 1ttruck 15..17 */
            int bi, night = 0, w; const char *bn;
            if (k < 12) { bi = k / 6; night = (k % 6) >= 3; w = k % 3; } else { bi = 2 + (k - 12) / 3; w = (k - 12) % 3; }
            bn = body[bi];
            if (w == 2) snprintf(b, n, "res/%s/ev_ic_battery_cover_%s.webp", night ? "drawable-night-nodpi" : "drawable-nodpi", bn);
            else snprintf(b, n, "res/%s/ev_ic_battery_bg_%s_%s.webp", night ? "drawable-night-nodpi" : "drawable-nodpi", bn, w ? "war" : "nor");
        }
        return;
    }
    if (set_ev) {
        static const char *car[3] = { "ev_ic_battery_bg_hatch_nor", "ev_ic_battery_bg_hatch_war", "ev_ic_battery_cover_hatch" };
        static const char *pre[5] = { "", "y_", "r_", "s_", "s_r_" };
        const char *dir = idx < 110 ? "res/drawable-nodpi" : "res/drawable-night-nodpi";
        int k = idx % 110;
        if (k < 3) snprintf(b, n, "%s/%s.webp", dir, car[k]);
        else if (k == 3) snprintf(b, n, "%s/ev_etc_battery_charging.webp", dir);
        else if (k == 4) snprintf(b, n, "%s/ev_etc_battery_s_charging.webp", dir);
        else { k -= 5; snprintf(b, n, "%s/ev_etc_battery_%s%02d.webp", dir, pre[k / 21], k % 21); }
        return;
    }
    {
        const char *dir = idx < 64 ? "res/drawable-hdpi" : "res/drawable-night-hdpi";
        int k = idx % 64;
        if (k == 0) snprintf(b, n, "%s/ev_etc_battery_s_charging.png", dir);
        else { k--; snprintf(b, n, "%s/home_etc_battery_%s%02d.webp", dir, k / 21 == 0 ? "" : (k / 21 == 1 ? "y_" : "r_"), k % 21); }
    }
}
static int name_is(const uint8_t *p, uint32_t nl, const char *s) { return strlen(s) == nl && !memcmp(p, s, nl); }

/* Validate the input BEFORE the output file is created. Exits 1 (no output) unless the input is a launcher apk that
 * holds all 128 expected entries, STORED, and every one of them has a replacement file. */
static void precheck(const uint8_t *cd, size_t cdsz, uint32_t n_ent, repl_t *rp, size_t nrepl) {
    static const char *req[3] = { "AndroidManifest.xml", "resources.arsc", "META-INF/MANIFEST.MF" };
    static char ex[NMAX][96]; char msg[400]; static int present[NMAX], stored[NMAX], given[NMAX], has[3] = { 0, 0, 0 };
    int i, miss = 0, nstored = 0, ngiven = 0, nneed = 0; size_t e = 0, j; uint32_t k; const char *first = NULL;
    for (i = 0; i < nexp; i++) { expected_name(i, ex[i], sizeof(ex[i])); present[i] = stored[i] = given[i] = 0; }
    for (k = 0; k < n_ent; k++) {
        const uint8_t *c = cd + e; uint32_t nl, xl, cl;
        if (e + 46 > cdsz || g32(c) != 0x02014b50u) die("damaged central directory in", inname);
        nl = g16(c + 28); xl = g16(c + 30); cl = g16(c + 32);
        if (e + 46 + nl + xl + cl > cdsz) die("damaged central directory in", inname);
        for (i = 0; i < 3; i++) if (name_is(c + 46, nl, req[i])) has[i] = 1;
        for (i = 0; i < nexp; i++) if (name_is(c + 46, nl, ex[i])) { present[i] = 1; stored[i] = g16(c + 10) == 0 || (set_ev && g16(c + 10) == 8); }
        e += 46 + nl + xl + cl;
    }
    for (i = 0; i < 3; i++) if (!has[i]) die_rc(3, "this is not an Android apk of the expected kind, it has no", req[i]);
    for (i = 0; i < nexp; i++) {
        if (!present[i]) { if (i < ncore) { miss++; if (!first) first = ex[i]; } }
        else if (!stored[i]) nstored++;
    }
    if (miss) {
        snprintf(msg, sizeof(msg), "%d of %d core %s entries are missing from this apk (first: %.90s). Wrong head unit or app version, nothing written.", miss, ncore, set_what, first);
        die_rc(3, msg, NULL);
    }
    if (nstored) { snprintf(msg, sizeof(msg), "%d of %d %s entries are not STORED (or, for --set ev, DEFLATED) in this apk. Nothing written.", nstored, nexp, set_what); die_rc(3, msg, NULL); }
    for (j = 0; j < nrepl; j++) {
        int hit = 0; FILE *t;
        for (i = 0; i < nexp; i++) if (!strcmp(rp[j].name, ex[i])) { hit = 1; given[i] = 1; if (!present[i]) rp[j].used = 2; }  /* 2: optional entry this apk lacks, skipped */
        if (!hit) die("not one of the expected entries of this set:", rp[j].name);
        if (!(t = fopen(rp[j].file, "rb"))) die("cannot open", rp[j].file);
        fclose(t);
    }
    for (i = 0; i < nexp; i++) if (present[i] || i < ncore) { nneed++; ngiven += given[i]; }
    if (ngiven != nneed) { snprintf(msg, sizeof(msg), "the package passed %d of %d replacement files. Nothing written.", ngiven, nneed); die(msg, NULL); }
}

int main(int argc, char **argv) {
    uint8_t tail[65557 + 22], *cd, *cdout; size_t tl, cdsz, nrepl = 0, e = 0, cdlen = 0, i, hits = 0;
    uint32_t cd_off, n_ent, k, prev = 0; repl_t *rp; long fsz = 0; int found = 0;
    if (argc >= 3 && !strcmp(argv[1], "--set")) {
        if (!strcmp(argv[2], "ev")) { set_ev = 1; ncore = 220; nexp = 241; set_what = "EV app screen"; }
        else if (strcmp(argv[2], "home")) { fprintf(stderr, "ev6patch: unknown set %s (home or ev)\n", argv[2]); return 2; }
        argv += 2; argc -= 2;
    }
    if (argc < 4) { fprintf(stderr, "usage: ev6patch [--set home|ev] in.apk out.apk entry=file ...\n"); return 2; }
    inname = argv[1];
    rp = calloc((size_t)argc, sizeof(repl_t));
    for (i = 3; i < (size_t)argc; i++) {
        char *eq = strchr(argv[i], '=');
        if (!eq || eq == argv[i] || !eq[1]) { fprintf(stderr, "ev6patch: bad argument %s\n", argv[i]); return 2; }
        *eq = 0; rp[nrepl].name = argv[i]; rp[nrepl].file = eq + 1; nrepl++;
    }
    if (!(fi = fopen(inname, "rb"))) die("cannot open", inname);
    if (fseek(fi, 0, SEEK_END) || (fsz = ftell(fi)) < 22) die("not a zip:", inname);
    tl = (uint64_t)fsz < sizeof(tail) ? (size_t)fsz : sizeof(tail);
    rd_at((uint64_t)fsz - tl, tail, tl, "the end of the input");
    for (i = tl - 22 + 1; i-- > 0;) if (g32(tail + i) == 0x06054b50u) { found = 1; break; }
    if (!found) die("no zip end record in", inname);
    n_ent = g16(tail + i + 10); cdsz = g32(tail + i + 12); cd_off = g32(tail + i + 16);
    if (n_ent == 0xffffu || cdsz == 0xffffffffu || cd_off == 0xffffffffu) die("zip64 is not supported:", inname);
    cd = malloc(cdsz + 1); cdout = malloc(cdsz + 64);
    if (!cd || !cdout) die("out of memory", NULL);
    rd_at(cd_off, cd, cdsz, "the central directory");
    precheck(cd, cdsz, n_ent, rp, nrepl);
    outname = argv[2];
    if (!(fo = fopen(argv[2], "wb"))) die("cannot create", argv[2]);

    for (k = 0; k < n_ent; k++) {
        const uint8_t *c = cd + e; uint8_t lh[30], cdh[46], *nm, *lx; uint32_t flag, meth, crc, csz, usz, off, nl, xl, cl, lnl, lxl, j, dstart;
        uint32_t cflag, cmeth, ccrc, ccsz, cusz; int any = 0; uint64_t start; repl_t *r = NULL;
        if (e + 46 > cdsz || g32(c) != 0x02014b50u) die("damaged central directory in", inname);
        flag = g16(c + 8); meth = g16(c + 10); crc = g32(c + 16); csz = g32(c + 20); usz = g32(c + 24);
        nl = g16(c + 28); xl = g16(c + 30); cl = g16(c + 32); off = g32(c + 42);
        if (e + 46 + nl + xl + cl > cdsz) die("damaged central directory in", inname);
        if (k && off <= prev) die("entries are not in file order in", inname);
        prev = off;
        rd_at(off, lh, 30, "a local header");
        if (g32(lh) != 0x04034b50u) die("damaged local header in", inname);
        lnl = g16(lh + 26); lxl = g16(lh + 28);
        if (lnl != nl) die("local and central names differ in", inname);
        nm = malloc(nl + 1); lx = malloc(lxl + 4);
        if (!nm || !lx) die("out of memory", NULL);
        rd_at((uint64_t)off + 30, nm, nl, "an entry name"); nm[nl] = 0;
        if (memcmp(nm, c + 46, nl)) die("local and central names differ in", inname);
        rd_at((uint64_t)off + 30 + nl, lx, lxl, "an entry extra field");
        for (j = 0; j < lxl; j++) if (lx[j]) any = 1;
        dstart = off + 30 + nl + lxl;
        for (i = 0; i < nrepl; i++) if (!strcmp(rp[i].name, (char *)nm)) { r = &rp[i]; break; }
        start = opos;
        if (r) {
            size_t dn; uint8_t *data; uint32_t pad = (uint32_t)((4 - (opos + 30 + nl) % 4) % 4);
            if (meth != 0 && !(set_ev && meth == 8)) die("entry is not STORED in the stock apk:", (char *)nm);
            if (r->used) die("entry named twice:", (char *)nm);
            data = slurp(r->file, &dn);
            if (dn > 0x7fffffffu) die("file too large:", r->file);
            p16(lh + 6, 0); p16(lh + 8, 0);
            ccrc = crc32_of(data, dn); p32(lh + 14, ccrc); p32(lh + 18, (uint32_t)dn); p32(lh + 22, (uint32_t)dn); p16(lh + 28, pad);
            memset(lx, 0, pad);
            wr(lh, 30); wr(nm, nl); wr(lx, pad); wr(data, dn);
            free(data); r->used = 1; hits++;
            cflag = 0; cmeth = 0; ccsz = cusz = (uint32_t)dn;
        } else if (meth == 0) {
            uint32_t n_ex;
            if (flag & 8) die("STORED entry with a data descriptor in", inname);
            if (lxl && any) { n_ex = lxl + (uint32_t)((4 - (opos + 30 + nl + lxl) % 4) % 4); memset(lx + lxl, 0, n_ex - lxl); }
            else { n_ex = (uint32_t)((4 - (opos + 30 + nl) % 4) % 4); memset(lx, 0, n_ex); }
            p16(lh + 28, n_ex);
            wr(lh, 30); wr(nm, nl); wr(lx, n_ex);
            copy_at(dstart, csz, "an entry");
            cflag = flag; cmeth = meth; ccrc = crc; ccsz = csz; cusz = usz;
        } else {                                                    /* deflated: copy the whole record as it is */
            uint64_t len = 30 + (uint64_t)nl + lxl + csz;
            if (flag & 8) { uint8_t d[4]; rd_at((uint64_t)dstart + csz, d, 4, "a data descriptor"); len += g32(d) == 0x08074b50u ? 16 : 12; }
            copy_at(off, len, "an entry");
            cflag = flag; cmeth = meth; ccrc = crc; ccsz = csz; cusz = usz;
        }
        memcpy(cdh, c, 46);
        p16(cdh + 8, cflag); p16(cdh + 10, cmeth); p32(cdh + 16, ccrc); p32(cdh + 20, ccsz); p32(cdh + 24, cusz);
        if (start > 0xffffffffu) die("output too large", NULL);
        p32(cdh + 42, (uint32_t)start);
        memcpy(cdout + cdlen, cdh, 46); memcpy(cdout + cdlen + 46, c + 46, nl + xl + cl); cdlen += 46 + nl + xl + cl;
        free(nm); free(lx);
        e += 46 + nl + xl + cl;
    }
    for (i = 0; i < nrepl; i++) if (!rp[i].used) die("the apk has no entry", rp[i].name);
    {
        uint8_t eo[22]; uint64_t cdo = opos;
        wr(cdout, cdlen);
        memset(eo, 0, sizeof(eo)); p32(eo, 0x06054b50u); p16(eo + 8, n_ent); p16(eo + 10, n_ent); p32(eo + 12, (uint32_t)cdlen); p32(eo + 16, (uint32_t)cdo);
        wr(eo, 22);
    }
    if (fclose(fo)) die("write failed (disk full?)", NULL);
    printf("ev6patch: %lu entries, %lu replaced\n", (unsigned long)n_ent, (unsigned long)hits);
    free(cd); free(cdout); free(rp); fclose(fi);
    return 0;
}
