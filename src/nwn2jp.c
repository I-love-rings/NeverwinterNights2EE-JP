/*
 * NWN2 EE 日本語化パッチ  version.dll（プロキシ）
 *
 * ゲームのファイルは書き換えず、nwn2.exe がファイルを開くときに
 *   - 訳した TLK（ユーザーの英語の TLK に nwn2jp\tlk.tsv の訳を当てて nwn2jp\cache\lang\... に作る）
 *   - 日本語フォント（Windows のフォントフォルダの BIZ UDP明朝 Medium。TTC から取り出した TTF を nwn2jp\cache\fonts に作る）
 *   - 原本に置換表を当てて作った UI XML・campaign.cam・作成済みキャラクター（.bic）・モジュール・時計のスクリプト（.ncs）・
 *     仲間の元データ（data\templates*.zip の使い魔の名前）（nwn2jp\cache\...）
 * へ差し替える。読み取り専用の open だけを差し替える。
 * nwn2jp を消すか version.dll を消せば英語に戻る。
 */
#define WIN32_LEAN_AND_MEAN
#ifndef _WIN32_WINNT
#define _WIN32_WINNT 0x0A00
#endif
#include <windows.h>
#include <stdarg.h>
#include <stddef.h>
#include <stdint.h>
#include <string.h>
#include <wchar.h>

void proxy_init(void);

/* ------------------------------------------------------------------ */
/* 基本                                                                */
/* ------------------------------------------------------------------ */
static WCHAR g_root[MAX_PATH];   /* ゲームフォルダ（末尾 \）            */
static WCHAR g_lroot[MAX_PATH];  /* 小文字版                            */
static size_t g_rootlen;
static WCHAR g_jp[MAX_PATH];     /* g_root + nwn2jp\                     */
static int g_active, g_log, g_utf8 = 1, g_bypassjp = 1;
static int g_toolset;             /* ツールセット（TLK の差し替えと文字コード変換だけ行う） */
static CRITICAL_SECTION g_cs;
static HANDLE g_logh = INVALID_HANDLE_VALUE;
static WCHAR g_fontR[MAX_PATH] = L"BIZ-UDMinchoM.ttc";   /* フォントのファイル名（nwn2jp\fonts → ユーザーのフォント → Windows\Fonts の順に探す） */
static WCHAR g_fontB[MAX_PATH] = L"";                    /* 太字用（空なら FontRegular と同じ） */
static WCHAR g_face[128] = L"BIZ UDPMincho Medium";      /* TTC のときに取り出す書体の名前 */
static int g_hinting;            /* 0 ならフォントの字ごとのヒンティング命令を止める（FreeType で「ロ」の上の線が消える大きさがあるため） */
static FILETIME g_rules_time;    /* 置換表の新しいほうの更新時刻        */
static HMODULE g_self;

typedef HANDLE (WINAPI *CreateFileW_t)(LPCWSTR, DWORD, DWORD, LPSECURITY_ATTRIBUTES, DWORD, DWORD, HANDLE);
typedef HANDLE (WINAPI *CreateFileA_t)(LPCSTR, DWORD, DWORD, LPSECURITY_ATTRIBUTES, DWORD, DWORD, HANDLE);
typedef HANDLE (WINAPI *CreateFile2_t)(LPCWSTR, DWORD, DWORD, DWORD, LPCREATEFILE2_EXTENDED_PARAMETERS);
typedef DWORD (WINAPI *GetFileAttributesW_t)(LPCWSTR);
typedef DWORD (WINAPI *GetFileAttributesA_t)(LPCSTR);
typedef BOOL (WINAPI *GetFileAttributesExW_t)(LPCWSTR, GET_FILEEX_INFO_LEVELS, LPVOID);
typedef BOOL (WINAPI *GetFileAttributesExA_t)(LPCSTR, GET_FILEEX_INFO_LEVELS, LPVOID);
typedef HANDLE (WINAPI *FindFirstFileW_t)(LPCWSTR, LPWIN32_FIND_DATAW);
typedef HANDLE (WINAPI *FindFirstFileA_t)(LPCSTR, LPWIN32_FIND_DATAA);
typedef HANDLE (WINAPI *FindFirstFileExW_t)(LPCWSTR, FINDEX_INFO_LEVELS, LPVOID, FINDEX_SEARCH_OPS, LPVOID, DWORD);
typedef BOOL (WINAPI *FindNextFileW_t)(HANDLE, LPWIN32_FIND_DATAW);
typedef BOOL (WINAPI *FindClose_t)(HANDLE);
typedef int (WINAPI *MultiByteToWideChar_t)(UINT, DWORD, LPCCH, int, LPWSTR, int);
typedef int (WINAPI *WideCharToMultiByte_t)(UINT, DWORD, LPCWCH, int, LPSTR, int, LPCCH, LPBOOL);

static CreateFileW_t r_CreateFileW;
static CreateFileA_t r_CreateFileA;
static CreateFile2_t r_CreateFile2;
static GetFileAttributesW_t r_GetFileAttributesW;
static GetFileAttributesA_t r_GetFileAttributesA;
static GetFileAttributesExW_t r_GetFileAttributesExW;
static GetFileAttributesExA_t r_GetFileAttributesExA;
static FindFirstFileW_t r_FindFirstFileW;
static FindFirstFileA_t r_FindFirstFileA;
static FindFirstFileExW_t r_FindFirstFileExW;
static FindNextFileW_t r_FindNextFileW;
static FindClose_t r_FindClose;
static MultiByteToWideChar_t r_MultiByteToWideChar;
static WideCharToMultiByte_t r_WideCharToMultiByte;

static void *xalloc(size_t n) { return HeapAlloc(GetProcessHeap(), 0, n ? n : 1); }
static void *xrealloc(void *p, size_t n) { return p ? HeapReAlloc(GetProcessHeap(), 0, p, n ? n : 1) : xalloc(n); }
static void xfree(void *p) { if (p) HeapFree(GetProcessHeap(), 0, p); }
static WCHAR wlower(WCHAR c) { return (c >= 'A' && c <= 'Z') ? (WCHAR)(c + 32) : c; }
static int wstarts(const WCHAR *s, const WCHAR *p) { while (*p) if (*s++ != *p++) return 0; return 1; }
static int wends(const WCHAR *s, const WCHAR *p) { size_t a = lstrlenW(s), b = lstrlenW(p); return a >= b && !lstrcmpW(s + a - b, p); }
static WCHAR *wdup(const WCHAR *s) { size_t n = (lstrlenW(s) + 1) * sizeof(WCHAR); WCHAR *d = xalloc(n); memcpy(d, s, n); return d; }

/* ------------------------------------------------------------------ */
/* ログ（nwn2jp.ini で Log=1 のときだけ）                               */
/* ------------------------------------------------------------------ */
static void logw(const WCHAR *fmt, ...)
{
    if (!g_log || g_logh == INVALID_HANDLE_VALUE) return;
    WCHAR w[2048]; char u[6144]; DWORD wr;
    va_list ap; va_start(ap, fmt); wvsprintfW(w, fmt, ap); va_end(ap);
    int n = r_WideCharToMultiByte(CP_UTF8, 0, w, -1, u, sizeof(u) - 2, NULL, NULL);
    if (n <= 0) return;
    u[n - 1] = '\r'; u[n] = '\n';
    EnterCriticalSection(&g_cs);
    WriteFile(g_logh, u, n + 1, &wr, NULL);
    LeaveCriticalSection(&g_cs);
}

/* ------------------------------------------------------------------ */
/* ファイル補助（自前の呼び出しは本物の API を使う）                    */
/* ------------------------------------------------------------------ */
static int file_info(const WCHAR *p, WIN32_FILE_ATTRIBUTE_DATA *d)
{
    WIN32_FILE_ATTRIBUTE_DATA t;
    if (!d) d = &t;
    return r_GetFileAttributesExW(p, GetFileExInfoStandard, d) && !(d->dwFileAttributes & FILE_ATTRIBUTE_DIRECTORY);
}

static uint8_t *read_all(const WCHAR *p, size_t *len)
{
    HANDLE h = r_CreateFileW(p, GENERIC_READ, FILE_SHARE_READ | FILE_SHARE_WRITE | FILE_SHARE_DELETE, NULL, OPEN_EXISTING, 0, NULL);
    if (h == INVALID_HANDLE_VALUE) return NULL;
    LARGE_INTEGER sz;
    if (!GetFileSizeEx(h, &sz) || sz.QuadPart > 0x7fffffff) { CloseHandle(h); return NULL; }
    uint8_t *b = xalloc((size_t)sz.QuadPart + 1);
    size_t got = 0;
    while (got < (size_t)sz.QuadPart) {
        DWORD rd = 0, want = (DWORD)((size_t)sz.QuadPart - got > 0x1000000 ? 0x1000000 : (size_t)sz.QuadPart - got);
        if (!ReadFile(h, b + got, want, &rd, NULL) || !rd) break;
        got += rd;
    }
    CloseHandle(h);
    if (got != (size_t)sz.QuadPart) { xfree(b); return NULL; }
    b[got] = 0;
    *len = got;
    return b;
}

static void make_dirs(const WCHAR *file)
{
    WCHAR d[1024]; lstrcpynW(d, file, 1024);
    for (WCHAR *p = d + 3; *p; p++) {
        if (*p == '\\') { *p = 0; CreateDirectoryW(d, NULL); *p = '\\'; }
    }
}

static int write_all(const WCHAR *p, const uint8_t *b, size_t n)
{
    WCHAR tmp[1024];
    make_dirs(p);
    lstrcpynW(tmp, p, 1000); lstrcatW(tmp, L".tmp");
    HANDLE h = r_CreateFileW(tmp, GENERIC_WRITE, 0, NULL, CREATE_ALWAYS, 0, NULL);
    if (h == INVALID_HANDLE_VALUE) return 0;
    size_t done = 0;
    while (done < n) {
        DWORD wr = 0, want = (DWORD)(n - done > 0x1000000 ? 0x1000000 : n - done);
        if (!WriteFile(h, b + done, want, &wr, NULL) || !wr) break;
        done += wr;
    }
    CloseHandle(h);
    if (done != n) { DeleteFileW(tmp); return 0; }
    if (!MoveFileExW(tmp, p, MOVEFILE_REPLACE_EXISTING)) { DeleteFileW(tmp); return 0; }
    return 1;
}

/* ------------------------------------------------------------------ */
/* 置換表                                                               */
/*  nwn2jp\ui.tsv  : 対象<TAB>原文<TAB>訳文   （UI XML の文字列置換）    */
/*  nwn2jp\gff.tsv : 対象<TAB>リソース<TAB>フィールド<TAB>訳文            */
/*    （リソースは ERF なら "名前.拡張子"、ZIP なら中のパス。単体の GFF は空） */
/*  対象はゲームフォルダからの相対パス。localization\<言語>\ は lang\ と書く。 */
/*  \t \n \\ を書ける。# で始まる行は注記。                                */
/* ------------------------------------------------------------------ */
typedef struct { WCHAR *target; char *res; char *a; size_t alen; char *b; size_t blen; int hits; } Rule;
static Rule *g_ui; static int g_nui;
static Rule *g_gff; static int g_ngff;
static Rule *g_tlk; static int g_ntlk;   /* nwn2jp\tlk.tsv : 対象<TAB>行番号<TAB>訳文（TLK の行の差し替え） */
static Rule *g_ncs; static int g_nncs;   /* nwn2jp\ncs.tsv : 対象<TAB>位置<TAB>元<TAB>新（NCS の命令の差し替え） */

static size_t unescape(char *s)
{
    char *d = s, *p = s;
    while (*p) {
        if (*p == '\\' && p[1]) {
            p++;
            *d++ = *p == 't' ? '\t' : *p == 'n' ? '\n' : *p == 'r' ? '\r' : *p;
            p++;
        } else *d++ = *p++;
    }
    *d = 0;
    return (size_t)(d - s);
}

static WCHAR *u2w_lower(const char *s)
{
    int n = r_MultiByteToWideChar(CP_UTF8, 0, s, -1, NULL, 0);
    WCHAR *w = xalloc(n * sizeof(WCHAR));
    r_MultiByteToWideChar(CP_UTF8, 0, s, -1, w, n);
    for (WCHAR *p = w; *p; p++) { *p = wlower(*p); if (*p == '/') *p = '\\'; }
    return w;
}

static void load_rules(const WCHAR *name, Rule **out, int *count, int ncol)
{
    WCHAR p[MAX_PATH]; size_t len;
    lstrcpyW(p, g_jp); lstrcatW(p, name);
    WIN32_FILE_ATTRIBUTE_DATA fa;
    if (!file_info(p, &fa)) return;
    if (CompareFileTime(&fa.ftLastWriteTime, &g_rules_time) > 0) g_rules_time = fa.ftLastWriteTime;
    char *b = (char *)read_all(p, &len);
    if (!b) return;
    char *s = b;
    if ((uint8_t)s[0] == 0xEF && (uint8_t)s[1] == 0xBB && (uint8_t)s[2] == 0xBF) s += 3;
    int cap = 64; Rule *r = xalloc(cap * sizeof(Rule)); int n = 0; const char *prev = NULL;
    while (*s) {
        char *e = s; while (*e && *e != '\n') e++;
        char *next = *e ? e + 1 : e;
        if (e > s && e[-1] == '\r') e--;
        *e = 0;
        if (*s && *s != '#') {
            char *col[4] = {0}; int c = 0; col[c++] = s;
            for (char *q = s; *q && c < ncol; q++) if (*q == '\t') { *q = 0; col[c++] = q + 1; }
            if (c == ncol) {
                if (n == cap) { cap *= 2; r = xrealloc(r, cap * sizeof(Rule)); }
                Rule *x = &r[n++]; memset(x, 0, sizeof(*x));
                /* 同じ対象が続く行は対象の文字列を使い回す（tlk.tsv は数十万行あるため） */
                if (n > 1 && prev && !strcmp(prev, col[0])) x->target = r[n - 2].target;
                else x->target = u2w_lower(col[0]);
                prev = col[0];
                if (ncol == 3) { x->a = col[1]; x->b = col[2]; }
                else { x->res = col[1]; x->a = col[2]; x->b = col[3]; }
                x->alen = unescape(x->a);
                x->blen = unescape(x->b);
                if (x->res) for (char *q = x->res; *q; q++) if (*q >= 'A' && *q <= 'Z') *q += 32;
            }
        }
        s = next;
    }
    /* b は解放しない（規則が指す） */
    *out = r; *count = n;
}

static int has_rules(Rule *r, int n, const WCHAR *target)
{
    for (int i = 0; i < n; i++) if (!lstrcmpW(r[i].target, target)) return 1;
    return 0;
}

/* ---- XML: 単純な文字列置換 ---- */
static uint8_t *apply_text(const WCHAR *target, uint8_t *src, size_t len, size_t *olen)
{
    uint8_t *cur = src; size_t clen = len; int owned = 0;
    for (int i = 0; i < g_nui; i++) {
        Rule *r = &g_ui[i];
        if (lstrcmpW(r->target, target) || !r->alen) continue;
        size_t cnt = 0;
        for (size_t k = 0; k + r->alen <= clen; k++)
            if (cur[k] == (uint8_t)r->a[0] && !memcmp(cur + k, r->a, r->alen)) { cnt++; k += r->alen - 1; }
        r->hits += (int)cnt;
        if (!cnt) { logw(L"UI置換 該当なし: %s 規則 %d", target, i + 1); continue; }
        size_t nlen = clen + cnt * r->blen - cnt * r->alen;
        uint8_t *o = xalloc(nlen + 1), *d = o;
        for (size_t k = 0; k < clen;) {
            if (k + r->alen <= clen && !memcmp(cur + k, r->a, r->alen)) { memcpy(d, r->b, r->blen); d += r->blen; k += r->alen; }
            else *d++ = cur[k++];
        }
        if (owned) xfree(cur);
        cur = o; clen = nlen; owned = 1;
    }
    if (!owned) { uint8_t *o = xalloc(clen); memcpy(o, cur, clen); cur = o; }
    *olen = clen;
    return cur;
}

/* ---- GFF V3.2: CExoLocString・CExoString の差し替え ---- */
static uint32_t rd32(const uint8_t *p) { return p[0] | (p[1] << 8) | (p[2] << 16) | ((uint32_t)p[3] << 24); }
static void wr32(uint8_t *p, uint32_t v) { p[0] = (uint8_t)v; p[1] = (uint8_t)(v >> 8); p[2] = (uint8_t)(v >> 16); p[3] = (uint8_t)(v >> 24); }

typedef struct { const uint8_t *b; size_t len; uint32_t so, sc, fo, fc, lo, lc, fdo, fds, fio, fis, lio, lis; } Gff;

static int gff_open(Gff *g, const uint8_t *b, size_t len)
{
    if (len < 56 || memcmp(b + 4, "V3.2", 4)) return 0;
    g->b = b; g->len = len;
    uint32_t *f[12] = {&g->so, &g->sc, &g->fo, &g->fc, &g->lo, &g->lc, &g->fdo, &g->fds, &g->fio, &g->fis, &g->lio, &g->lis};
    for (int i = 0; i < 12; i++) *f[i] = rd32(b + 8 + i * 4);
    if ((uint64_t)g->so + g->sc * 12ull > len || (uint64_t)g->fo + g->fc * 12ull > len || (uint64_t)g->lo + g->lc * 16ull > len ||
        (uint64_t)g->fdo + g->fds > len || (uint64_t)g->fio + g->fis > len || (uint64_t)g->lio + g->lis > len) return 0;
    return 1;
}

/* 構造体 s の中から label のフィールド番号を返す（なければ -1） */
static long gff_field(Gff *g, uint32_t s, const char *label, size_t ll)
{
    if (s >= g->sc || ll > 16) return -1;
    const uint8_t *st = g->b + g->so + s * 12;
    uint32_t data = rd32(st + 4), cnt = rd32(st + 8);
    for (uint32_t i = 0; i < cnt; i++) {
        uint32_t fi;
        if (cnt == 1) fi = data;
        else { if ((uint64_t)data + i * 4 + 4 > g->fis) return -1; fi = rd32(g->b + g->fio + data + i * 4); }
        if (fi >= g->fc) return -1;
        uint32_t li = rd32(g->b + g->fo + fi * 12 + 4);
        if (li >= g->lc) continue;
        const char *lab = (const char *)g->b + g->lo + li * 16;
        size_t k = 0; while (k < 16 && lab[k]) k++;
        if (k == ll && !memcmp(lab, label, ll)) return (long)fi;
    }
    return -1;
}

/* "/A/B[3]/C" を解いて CExoLocString（12）か CExoString（10）のフィールド番号を返す */
static long gff_resolve(Gff *g, const char *path)
{
    uint32_t s = 0;
    const char *p = path;
    if (*p == '/') p++;
    while (*p) {
        const char *e = p; while (*e && *e != '/') e++;
        const char *br = p; while (br < e && *br != '[') br++;
        long fi = gff_field(g, s, p, (size_t)(br - p));
        if (fi < 0) return -1;
        const uint8_t *f = g->b + g->fo + fi * 12;
        uint32_t type = rd32(f), data = rd32(f + 8);
        if (br < e) {
            long idx = 0; for (const char *q = br + 1; q < e && *q >= '0' && *q <= '9'; q++) idx = idx * 10 + (*q - '0');
            if (type != 15 || (uint64_t)data + 4 > g->lis) return -1;
            uint32_t n = rd32(g->b + g->lio + data);
            if ((uint32_t)idx >= n || (uint64_t)data + 4 + idx * 4 + 4 > g->lis) return -1;
            s = rd32(g->b + g->lio + data + 4 + idx * 4);
        } else if (*e) {
            if (type != 14) return -1;
            s = data;
        } else {
            return (type == 12 || type == 10) ? fi : -1;
        }
        p = *e ? e + 1 : e;
    }
    return -1;
}

/* res（"01_pitney.dlg"、単体ファイルなら ""）に当たる規則を GFF に当てる */
static uint8_t *apply_gff(const WCHAR *target, const char *res, const uint8_t *src, size_t len, size_t *olen)
{
    Gff g;
    if (!gff_open(&g, src, len)) return NULL;
    long *fis = NULL; uint8_t **blobs = NULL; size_t *blen = NULL; int n = 0, cap = 0; size_t add = 0;
    for (int i = 0; i < g_ngff; i++) {
        Rule *r = &g_gff[i];
        if (lstrcmpW(r->target, target) || strcmp(r->res, res)) continue;
        long fi = gff_resolve(&g, r->a);
        if (fi < 0) { logw(L"GFF置換 該当なし: %s 規則 %d", target, i + 1); continue; }
        uint32_t ftype = rd32(g.b + g.fo + fi * 12), off = rd32(g.b + g.fo + fi * 12 + 8);
        if (ftype == 10) {                      /* CExoString：長さ＋文字列（使い魔の名前など） */
            if ((uint64_t)off + 4 > g.fds) continue;
            size_t sz = 4 + r->blen;
            uint8_t *bl = xalloc(sz);
            wr32(bl, (uint32_t)r->blen); memcpy(bl + 4, r->b, r->blen);
            if (n == cap) { cap = cap ? cap * 2 : 16; fis = xrealloc(fis, cap * sizeof(long)); blobs = xrealloc(blobs, cap * sizeof(void *)); blen = xrealloc(blen, cap * sizeof(size_t)); }
            fis[n] = fi; blobs[n] = bl; blen[n] = sz; n++; add += sz;
            r->hits++;
            continue;
        }
        if ((uint64_t)off + 12 > g.fds) continue;
        const uint8_t *ls = g.b + g.fdo + off;
        uint32_t strref = rd32(ls + 4), cnt = rd32(ls + 8);
        uint32_t ids[16]; uint32_t nid = 0; const uint8_t *q = ls + 12;
        for (uint32_t k = 0; k < cnt && nid < 16; k++) {
            if ((size_t)(q + 8 - g.b) > len) break;
            ids[nid++] = rd32(q); uint32_t sl = rd32(q + 4); q += 8 + sl;
        }
        if (!nid) ids[nid++] = 0;
        size_t sz = 12 + nid * (8 + r->blen);
        uint8_t *bl = xalloc(sz);
        wr32(bl, (uint32_t)(sz - 4)); wr32(bl + 4, strref); wr32(bl + 8, nid);
        uint8_t *d = bl + 12;
        for (uint32_t k = 0; k < nid; k++) { wr32(d, ids[k]); wr32(d + 4, (uint32_t)r->blen); memcpy(d + 8, r->b, r->blen); d += 8 + r->blen; }
        if (n == cap) { cap = cap ? cap * 2 : 16; fis = xrealloc(fis, cap * sizeof(long)); blobs = xrealloc(blobs, cap * sizeof(void *)); blen = xrealloc(blen, cap * sizeof(size_t)); }
        fis[n] = fi; blobs[n] = bl; blen[n] = sz; n++; add += sz;
        r->hits++;
    }
    if (!n) { xfree(fis); xfree(blobs); xfree(blen); return NULL; }
    /* フィールドデータの末尾に足し、後ろにある区画の位置をずらす */
    size_t ins = g.fdo + g.fds;
    uint8_t *o = xalloc(len + add);
    memcpy(o, src, ins);
    size_t pos = ins, cur = g.fds;
    for (int i = 0; i < n; i++) { memcpy(o + pos, blobs[i], blen[i]); pos += blen[i]; }
    memcpy(o + pos, src + ins, len - ins);
    for (int i = 0; i < 12; i += 2) {           /* 各区画の位置（offset）を直す */
        uint32_t v = rd32(o + 8 + i * 4);
        if (v >= ins && i != 6) wr32(o + 8 + i * 4, (uint32_t)(v + add));
    }
    wr32(o + 8 + 7 * 4, (uint32_t)(g.fds + add));
    uint32_t nfo = rd32(o + 8 + 2 * 4);
    for (int i = 0; i < n; i++) { wr32(o + nfo + fis[i] * 12 + 8, (uint32_t)cur); cur += blen[i]; xfree(blobs[i]); }
    xfree(fis); xfree(blobs); xfree(blen);
    *olen = len + add;
    return o;
}

/* ---- ERF / MOD / HAK V1.0・V1.1 ---- */
static const struct { uint16_t t; const char *e; } k_types[] = {
    {2012, "are"}, {2014, "ifo"}, {2023, "git"}, {2025, "uti"}, {2027, "utc"}, {2029, "dlg"}, {2032, "utt"},
    {2035, "uts"}, {2040, "ute"}, {2042, "utd"}, {2044, "utp"}, {2046, "gic"}, {2051, "utm"}, {2056, "jrl"},
    {2058, "utw"}, {3004, "utr"}, {3005, "uen"}, {3009, "cam"}, {3012, "upe"}, {0, NULL}};

static uint8_t *apply_erf(const WCHAR *target, const uint8_t *src, size_t len, size_t *olen)
{
    if (len < 160) return NULL;
    int v11 = !memcmp(src + 4, "V1.1", 4);
    if (!v11 && memcmp(src + 4, "V1.0", 4)) return NULL;
    size_t rl = v11 ? 32 : 16, ksz = rl + 8;
    uint32_t cnt = rd32(src + 16), okey = rd32(src + 24), ores = rd32(src + 28);
    if ((uint64_t)okey + (uint64_t)cnt * ksz > len || (uint64_t)ores + cnt * 8ull > len) return NULL;
    uint8_t **nd = xalloc(cnt * sizeof(void *)); size_t *nl = xalloc(cnt * sizeof(size_t));
    int changed = 0;
    for (uint32_t i = 0; i < cnt; i++) {
        nd[i] = NULL; nl[i] = 0;
        const uint8_t *k = src + okey + i * ksz;
        uint16_t t = (uint16_t)(k[rl + 4] | (k[rl + 5] << 8));
        const char *ext = NULL;
        for (int j = 0; k_types[j].e; j++) if (k_types[j].t == t) ext = k_types[j].e;
        if (!ext) continue;
        char name[64]; size_t m = 0;
        while (m < rl && k[m]) { char c = (char)k[m]; name[m++] = (c >= 'A' && c <= 'Z') ? c + 32 : c; }
        name[m++] = '.'; lstrcpyA(name + m, ext);
        int want = 0;
        for (int j = 0; j < g_ngff; j++) if (!strcmp(g_gff[j].res, name) && !lstrcmpW(g_gff[j].target, target)) { want = 1; break; }
        if (!want) continue;
        uint32_t off = rd32(src + ores + i * 8), sz = rd32(src + ores + i * 8 + 4);
        if ((uint64_t)off + sz > len) continue;
        nd[i] = apply_gff(target, name, src + off, sz, &nl[i]);
        if (nd[i]) changed++;
    }
    if (!changed) { xfree(nd); xfree(nl); return NULL; }
    /* 書き直す：見出し・言語文字列・キー表はそのまま、資源表とデータを詰め直す */
    size_t head = ores + cnt * 8, total = head;
    for (uint32_t i = 0; i < cnt; i++) total += nd[i] ? nl[i] : rd32(src + ores + i * 8 + 4);
    uint8_t *o = xalloc(total);
    memcpy(o, src, ores);
    size_t pos = head;
    for (uint32_t i = 0; i < cnt; i++) {
        uint32_t off = rd32(src + ores + i * 8), sz = rd32(src + ores + i * 8 + 4);
        const uint8_t *d = nd[i] ? nd[i] : src + off; size_t l = nd[i] ? nl[i] : sz;
        wr32(o + ores + i * 8, (uint32_t)pos); wr32(o + ores + i * 8 + 4, (uint32_t)l);
        memcpy(o + pos, d, l); pos += l;
        xfree(nd[i]);
    }
    xfree(nd); xfree(nl);
    *olen = total;
    return o;
}

/* ---- ZIP（data\templates*.zip）：該当する項目だけを展開して GFF の規則を当て、無圧縮で入れ直す ---- */
static uint16_t rd16(const uint8_t *p) { return (uint16_t)(p[0] | (p[1] << 8)); }
static void wr16(uint8_t *p, uint16_t v) { p[0] = (uint8_t)v; p[1] = (uint8_t)(v >> 8); }

static uint32_t crc32_of(const uint8_t *p, size_t n)
{
    static uint32_t tab[256]; static int ready;
    if (!ready) {
        for (uint32_t i = 0; i < 256; i++) { uint32_t c = i; for (int k = 0; k < 8; k++) c = (c & 1) ? 0xEDB88320u ^ (c >> 1) : c >> 1; tab[i] = c; }
        ready = 1;
    }
    uint32_t c = 0xFFFFFFFFu;
    while (n--) c = tab[(c ^ *p++) & 0xFF] ^ (c >> 8);
    return c ^ 0xFFFFFFFFu;
}

/* raw deflate（RFC 1951）の展開。出力の大きさ（zip の見出しの値）がちょうど合うときだけ返す */
typedef struct { const uint8_t *s, *e; uint32_t bb; int bc; uint8_t *o; size_t on, oc; int err; } Inf;
typedef struct { uint16_t cnt[16]; uint16_t sym[288]; } Huff;

static int inf_bits(Inf *z, int n)
{
    while (z->bc < n) {
        if (z->s >= z->e) { z->err = 1; return 0; }
        z->bb |= (uint32_t)*z->s++ << z->bc; z->bc += 8;
    }
    int v = (int)(z->bb & ((1u << n) - 1));
    z->bb >>= n; z->bc -= n;
    return v;
}

static void huff_build(Huff *h, const uint8_t *len, int n)
{
    uint16_t offs[16];
    memset(h->cnt, 0, sizeof(h->cnt));
    for (int i = 0; i < n; i++) h->cnt[len[i]]++;
    h->cnt[0] = 0;
    offs[1] = 0;
    for (int i = 1; i < 15; i++) offs[i + 1] = (uint16_t)(offs[i] + h->cnt[i]);
    for (int i = 0; i < n; i++) if (len[i]) h->sym[offs[len[i]]++] = (uint16_t)i;
}

static int huff_dec(Inf *z, const Huff *h)
{
    int code = 0, first = 0, idx = 0;
    for (int l = 1; l < 16; l++) {
        code |= inf_bits(z, 1);
        if (z->err) return -1;
        int c = h->cnt[l];
        if (code - c < first) return h->sym[idx + (code - first)];
        idx += c; first += c; first <<= 1; code <<= 1;
    }
    z->err = 1;
    return -1;
}

static uint8_t *inflate_raw(const uint8_t *src, size_t sl, size_t ol)
{
    static const uint16_t lbase[29] = {3, 4, 5, 6, 7, 8, 9, 10, 11, 13, 15, 17, 19, 23, 27, 31, 35, 43, 51, 59, 67, 83, 99, 115, 131, 163, 195, 227, 258};
    static const uint8_t lext[29] = {0, 0, 0, 0, 0, 0, 0, 0, 1, 1, 1, 1, 2, 2, 2, 2, 3, 3, 3, 3, 4, 4, 4, 4, 5, 5, 5, 5, 0};
    static const uint16_t dbase[30] = {1, 2, 3, 4, 5, 7, 9, 13, 17, 25, 33, 49, 65, 97, 129, 193, 257, 385, 513, 769, 1025, 1537, 2049, 3073,
                                       4097, 6145, 8193, 12289, 16385, 24577};
    static const uint8_t dext[30] = {0, 0, 0, 0, 1, 1, 2, 2, 3, 3, 4, 4, 5, 5, 6, 6, 7, 7, 8, 8, 9, 9, 10, 10, 11, 11, 12, 12, 13, 13};
    static const uint8_t order[19] = {16, 17, 18, 0, 8, 7, 9, 6, 10, 5, 11, 4, 12, 3, 13, 2, 14, 1, 15};
    Inf z; memset(&z, 0, sizeof(z));
    z.s = src; z.e = src + sl; z.o = xalloc(ol); z.oc = ol;
    Huff lh, dh;
    int last = 0;
    while (!last && !z.err) {
        last = inf_bits(&z, 1);
        int type = inf_bits(&z, 2);
        if (z.err) break;
        if (type == 0) {                         /* 無圧縮の区画 */
            z.bb = 0; z.bc = 0;
            if (z.e - z.s < 4) { z.err = 1; break; }
            size_t n = rd16(z.s);
            if ((uint16_t)~rd16(z.s + 2) != n || (size_t)(z.e - z.s - 4) < n || z.oc - z.on < n) { z.err = 1; break; }
            memcpy(z.o + z.on, z.s + 4, n); z.s += 4 + n; z.on += n;
            continue;
        }
        if (type == 3) { z.err = 1; break; }
        uint8_t lens[320];
        int nl = 288, nd = 30;
        if (type == 1) {                         /* 固定ハフマン */
            for (int i = 0; i < 144; i++) lens[i] = 8;
            for (int i = 144; i < 256; i++) lens[i] = 9;
            for (int i = 256; i < 280; i++) lens[i] = 7;
            for (int i = 280; i < 288; i++) lens[i] = 8;
            for (int i = 0; i < 30; i++) lens[288 + i] = 5;
        } else {                                 /* 動的ハフマン */
            nl = inf_bits(&z, 5) + 257; nd = inf_bits(&z, 5) + 1;
            int nc = inf_bits(&z, 4) + 4;
            if (nl > 286 || nd > 30) { z.err = 1; break; }
            uint8_t cl[19]; memset(cl, 0, sizeof(cl));
            for (int i = 0; i < nc; i++) cl[order[i]] = (uint8_t)inf_bits(&z, 3);
            Huff ch; huff_build(&ch, cl, 19);
            int i = 0;
            while (i < nl + nd && !z.err) {
                int sym = huff_dec(&z, &ch);
                if (sym < 0) break;
                if (sym < 16) { lens[i++] = (uint8_t)sym; continue; }
                int rep, val = 0;
                if (sym == 16) { if (!i) { z.err = 1; break; } val = lens[i - 1]; rep = 3 + inf_bits(&z, 2); }
                else if (sym == 17) rep = 3 + inf_bits(&z, 3);
                else rep = 11 + inf_bits(&z, 7);
                if (i + rep > nl + nd) { z.err = 1; break; }
                while (rep--) lens[i++] = (uint8_t)val;
            }
            if (z.err) break;
            memmove(lens + 288, lens + nl, nd);   /* 距離の符号の長さを 288 からに置き直す */
        }
        huff_build(&lh, lens, nl);
        huff_build(&dh, lens + 288, nd);
        for (;;) {
            int sym = huff_dec(&z, &lh);
            if (sym < 0) break;
            if (sym < 256) {
                if (z.on >= z.oc) { z.err = 1; break; }
                z.o[z.on++] = (uint8_t)sym;
                continue;
            }
            if (sym == 256) break;
            sym -= 257;
            if (sym >= 29) { z.err = 1; break; }
            size_t n = lbase[sym] + inf_bits(&z, lext[sym]);
            int ds = huff_dec(&z, &dh);
            if (ds < 0 || ds >= 30) { z.err = 1; break; }
            size_t dist = dbase[ds] + inf_bits(&z, dext[ds]);
            if (z.err || dist > z.on || z.oc - z.on < n) { z.err = 1; break; }
            for (size_t k = 0; k < n; k++, z.on++) z.o[z.on] = z.o[z.on - dist];
        }
    }
    if (z.err || z.on != ol) { xfree(z.o); return NULL; }
    return z.o;
}

static uint8_t *apply_zip(const WCHAR *target, const uint8_t *src, size_t len, size_t *olen)
{
    if (len < 22) return NULL;
    size_t eo = len - 22, lim = len > 22 + 65535 ? len - 22 - 65535 : 0;
    while (rd32(src + eo) != 0x06054b50u) { if (eo == lim) return NULL; eo--; }
    uint32_t cnt = rd16(src + eo + 10), cdsz = rd32(src + eo + 12), cdo = rd32(src + eo + 16);
    size_t tail = len - eo;                      /* 終端レコード＋コメント */
    if ((uint64_t)cdo + cdsz > eo || cnt == 0xFFFF) return NULL;
    typedef struct { const uint8_t *cd; const uint8_t *data; uint32_t csz; uint8_t *nd; size_t nl; uint32_t crc; } Ent;
    Ent *z = xalloc(cnt * sizeof(Ent));
    memset(z, 0, cnt * sizeof(Ent));
    const uint8_t *p = src + cdo, *pe = src + cdo + cdsz;
    int changed = 0, bad = 0;
    for (uint32_t i = 0; i < cnt; i++) {
        if (p + 46 > pe || rd32(p) != 0x02014b50u) { bad = 1; break; }
        uint32_t fnl = rd16(p + 28), xl = rd16(p + 30), cl = rd16(p + 32);
        if (p + 46 + fnl + xl + cl > pe) { bad = 1; break; }
        uint32_t lho = rd32(p + 42), csz = rd32(p + 20), usz = rd32(p + 24);
        if ((uint64_t)lho + 30 > cdo || rd32(src + lho) != 0x04034b50u) { bad = 1; break; }
        const uint8_t *data = src + lho + 30 + rd16(src + lho + 26) + rd16(src + lho + 28);
        if ((uint64_t)(data - src) + csz > cdo) { bad = 1; break; }
        z[i].cd = p; z[i].data = data; z[i].csz = csz; z[i].nd = NULL; z[i].nl = 0; z[i].crc = 0;
        char name[256];
        if (fnl < sizeof(name)) {
            for (uint32_t k = 0; k < fnl; k++) { char c = (char)p[46 + k]; name[k] = (c >= 'A' && c <= 'Z') ? c + 32 : c; }
            name[fnl] = 0;
            int want = 0;
            for (int j = 0; j < g_ngff; j++) if (!strcmp(g_gff[j].res, name) && !lstrcmpW(g_gff[j].target, target)) { want = 1; break; }
            uint16_t method = rd16(p + 10);
            if (want && (method == 0 || method == 8)) {
                uint8_t *raw = NULL;
                if (method == 0) { if (csz == usz) { raw = xalloc(usz); memcpy(raw, data, usz); } }
                else raw = inflate_raw(data, csz, usz);
                if (!raw || crc32_of(raw, usz) != rd32(p + 16)) logw(L"ZIP 展開できない: %s %S", target, name);
                else {
                    z[i].nd = apply_gff(target, name, raw, usz, &z[i].nl);
                    if (z[i].nd) { z[i].crc = crc32_of(z[i].nd, z[i].nl); changed++; }
                }
                xfree(raw);
            }
        }
        p += 46 + fnl + xl + cl;
    }
    if (bad || !changed) {
        if (bad) logw(L"ZIP の形が読めない: %s", target);
        for (uint32_t i = 0; i < cnt; i++) xfree(z[i].nd);
        xfree(z);
        return NULL;
    }
    /* 書き直す：各項目は余分なフィールドなしのローカル見出し＋データ、中央ディレクトリは位置などを直して写す */
    size_t total = tail;
    for (uint32_t i = 0; i < cnt; i++) {
        const uint8_t *c = z[i].cd;
        size_t fnl = rd16(c + 28), xl = rd16(c + 30), cl = rd16(c + 32);
        total += 30 + fnl + (z[i].nd ? z[i].nl : z[i].csz) + 46 + fnl + xl + cl;
    }
    uint8_t *o = xalloc(total), *q = o;
    uint32_t *loff = xalloc(cnt * sizeof(uint32_t));
    for (uint32_t i = 0; i < cnt; i++) {
        const uint8_t *c = z[i].cd;
        uint16_t fnl = rd16(c + 28);
        loff[i] = (uint32_t)(q - o);
        wr32(q, 0x04034b50u); wr16(q + 4, rd16(c + 6)); wr16(q + 6, (uint16_t)(rd16(c + 8) & ~8));
        wr16(q + 8, z[i].nd ? 0 : rd16(c + 10)); wr16(q + 10, rd16(c + 12)); wr16(q + 12, rd16(c + 14));
        wr32(q + 14, z[i].nd ? z[i].crc : rd32(c + 16));
        wr32(q + 18, z[i].nd ? (uint32_t)z[i].nl : z[i].csz);
        wr32(q + 22, z[i].nd ? (uint32_t)z[i].nl : rd32(c + 24));
        wr16(q + 26, fnl); wr16(q + 28, 0);
        memcpy(q + 30, c + 46, fnl); q += 30 + fnl;
        if (z[i].nd) { memcpy(q, z[i].nd, z[i].nl); q += z[i].nl; }
        else { memcpy(q, z[i].data, z[i].csz); q += z[i].csz; }
    }
    size_t ncdo = (size_t)(q - o);
    for (uint32_t i = 0; i < cnt; i++) {
        const uint8_t *c = z[i].cd;
        size_t n = 46 + rd16(c + 28) + rd16(c + 30) + rd16(c + 32);
        memcpy(q, c, n);
        wr16(q + 8, (uint16_t)(rd16(c + 8) & ~8));
        if (z[i].nd) { wr16(q + 10, 0); wr32(q + 16, z[i].crc); wr32(q + 20, (uint32_t)z[i].nl); wr32(q + 24, (uint32_t)z[i].nl); }
        wr32(q + 42, loff[i]);
        q += n;
        xfree(z[i].nd);
    }
    memcpy(q, src + eo, tail);
    wr32(q + 12, (uint32_t)(q - o - ncdo)); wr32(q + 16, (uint32_t)ncdo);
    q += tail;
    xfree(z); xfree(loff);
    *olen = (size_t)(q - o);
    return o;
}
/* ---- TLK V3.0: 行番号ごとに文字列を差し替える（原文の TLK はユーザーのものを使い、配布物には訳だけを入れる） ---- */
static uint32_t le32(const uint8_t *p) { return (uint32_t)p[0] | p[1] << 8 | p[2] << 16 | (uint32_t)p[3] << 24; }
static void put32(uint8_t *p, uint32_t v) { p[0] = (uint8_t)v; p[1] = (uint8_t)(v >> 8); p[2] = (uint8_t)(v >> 16); p[3] = (uint8_t)(v >> 24); }

static uint8_t *apply_tlk(const WCHAR *target, uint8_t *src, size_t len, size_t *olen)
{
    if (len < 20 || memcmp(src, "TLK V3.0", 8)) return NULL;
    uint32_t cnt = le32(src + 12), soff = le32(src + 16);
    if (20 + (size_t)cnt * 40 > len || soff > len) return NULL;
    int *idx = xalloc(cnt * sizeof(int));
    for (uint32_t i = 0; i < cnt; i++) idx[i] = -1;
    int nset = 0;
    for (int i = 0; i < g_ntlk; i++) {
        Rule *r = &g_tlk[i];
        if (lstrcmpW(r->target, target)) continue;
        unsigned long v = 0; const char *q = r->a;
        while (*q >= '0' && *q <= '9') v = v * 10 + (unsigned)(*q++ - '0');
        if (*q || v >= cnt) continue;
        idx[v] = i; r->hits++; nset++;
    }
    size_t total = 20 + (size_t)cnt * 40;
    for (uint32_t i = 0; i < cnt; i++) {
        const uint8_t *e = src + 20 + 40 * (size_t)i;
        if (idx[i] >= 0) total += g_tlk[idx[i]].blen;
        else if (le32(e) & 1) total += le32(e + 32);
    }
    uint8_t *o = xalloc(total);
    memcpy(o, src, 20 + (size_t)cnt * 40);
    put32(o + 16, 20 + cnt * 40);
    size_t pos = 0, base = 20 + (size_t)cnt * 40;
    for (uint32_t i = 0; i < cnt; i++) {
        uint8_t *e = o + 20 + 40 * (size_t)i;
        const char *s = NULL; size_t l = 0;
        if (idx[i] >= 0) { s = g_tlk[idx[i]].b; l = g_tlk[idx[i]].blen; }
        else if (le32(e) & 1) {
            size_t so = soff + (size_t)le32(e + 28); l = le32(e + 32);
            if (so + l > len) { xfree(o); xfree(idx); return NULL; }
            s = (const char *)src + so;
        }
        if (l) { memcpy(o + base + pos, s, l); put32(e, le32(e) | 1); }
        put32(e + 28, l ? (uint32_t)pos : 0);
        put32(e + 32, (uint32_t)l);
        pos += l;
    }
    logw(L"TLK %s: %d 行を差し替え（全 %u 行）", target, nset, cnt);
    xfree(idx);
    *olen = total;
    return o;
}

/* ---- NCS（コンパイル済みスクリプト）：命令単位の差し替え。跳び先を付け直す ---- */
/*  nwn2jp\ncs.tsv : 対象<TAB>位置<TAB>元のバイト<TAB>新しいバイト（16 進）。               */
/*  MotB・SoZ の時計の文字列のつなぎ方を日本語の並びにする（tools\make_ncs.py が作る）。     */
/*  元のバイトが一つでも合わなければ書き換えない（ゲームの更新でスクリプトが変わった場合）。 */
static size_t ncs_isize(const uint8_t *b, size_t i, size_t len)
{
    if (i + 2 > len) return 0;
    uint8_t op = b[i], t = b[i + 1];
    switch (op) {
    case 1: case 3: case 38: case 39: case 33: return 8;
    case 4: if (t == 5) return i + 4 <= len ? 4 + (size_t)(b[i + 2] << 8 | b[i + 3]) : 0; return 6;
    case 5: return 5;
    case 11: case 12: return t == 0x24 ? 4 : 2;
    case 27: case 29: case 30: case 31: case 37: case 35: case 36: case 40: case 41: return 6;
    case 44: return 10;
    case 66: return 5;
    default: return 2;
    }
}
static int ncs_jump(uint8_t op) { return op == 29 || op == 30 || op == 31 || op == 37; }
static int32_t rdbe32(const uint8_t *p) { return (int32_t)((uint32_t)p[0] << 24 | p[1] << 16 | p[2] << 8 | p[3]); }
static void wrbe32(uint8_t *p, uint32_t v) { p[0] = (uint8_t)(v >> 24); p[1] = (uint8_t)(v >> 16); p[2] = (uint8_t)(v >> 8); p[3] = (uint8_t)v; }
static size_t unhex(const char *s, uint8_t *o, size_t cap)
{
    size_t n = 0;
    for (; s[0] && s[1] && n < cap; s += 2) {
        int h = s[0] <= '9' ? s[0] - '0' : (s[0] | 32) - 'a' + 10, l = s[1] <= '9' ? s[1] - '0' : (s[1] | 32) - 'a' + 10;
        if (h < 0 || h > 15 || l < 0 || l > 15) return (size_t)-1;
        o[n++] = (uint8_t)(h << 4 | l);
    }
    return s[0] ? (size_t)-1 : n;
}
typedef struct { size_t off, olen, nlen; uint8_t *nb; } NcsEdit;

static uint8_t *apply_ncs(const WCHAR *target, const uint8_t *src, size_t len, size_t *olen)
{
    if (len < 13 || memcmp(src, "NCS V1.0", 8) || src[8] != 0x42) return NULL;
    /* 命令の頭の印 */
    uint8_t *start = xalloc(len + 1); memset(start, 0, len + 1);
    for (size_t i = 8; i < len;) {
        size_t n = ncs_isize(src, i, len);
        if (!n || i + n > len) { xfree(start); logw(L"NCS %s: 命令を読めない", target); return NULL; }
        start[i] = 1; i += n;
    }
    start[len] = 1;
    int cap = 0; for (int i = 0; i < g_nncs; i++) if (!lstrcmpW(g_ncs[i].target, target)) cap++;
    NcsEdit *ed = xalloc((cap ? cap : 1) * sizeof(NcsEdit)); int ne = 0, ok = 1;
    uint8_t tmp[1024];
    for (int i = 0; i < g_nncs && ok; i++) {
        Rule *r = &g_ncs[i];
        if (lstrcmpW(r->target, target)) continue;
        size_t off = 0; const char *q = r->res;
        while (*q >= '0' && *q <= '9') off = off * 10 + (size_t)(*q++ - '0');
        size_t ol = unhex(r->a, tmp, sizeof tmp);
        if (*q || ol == (size_t)-1 || off + ol > len || !start[off] || !start[off + ol] || memcmp(src + off, tmp, ol) ||
            (ne && off < ed[ne - 1].off + ed[ne - 1].olen)) { ok = 0; break; }
        NcsEdit *e = &ed[ne++];
        e->off = off; e->olen = ol; e->nb = xalloc(sizeof tmp);
        e->nlen = unhex(r->b, e->nb, sizeof tmp);
        if (e->nlen == (size_t)-1) ok = 0;
        r->hits++;
    }
    uint8_t *o = NULL;
    if (ok && ne) {
        size_t total = len;
        for (int i = 0; i < ne; i++) total += ed[i].nlen - ed[i].olen;
        o = xalloc(total);
        /* 新しい位置：o より前で終わる差し替えの増減を足す（差し替えの頭はその頭へ） */
        #define NCS_MAP(x) ({ size_t _x = (x), _n = _x; for (int _k = 0; _k < ne; _k++) \
            if (ed[_k].off + ed[_k].olen <= _x && !(ed[_k].off == _x && ed[_k].olen)) _n += ed[_k].nlen - ed[_k].olen; _n; })
        size_t p = 0, d = 0;
        for (int i = 0; i < ne; i++) {
            memcpy(o + d, src + p, ed[i].off - p); d += ed[i].off - p;
            memcpy(o + d, ed[i].nb, ed[i].nlen); d += ed[i].nlen;
            p = ed[i].off + ed[i].olen;
        }
        memcpy(o + d, src + p, len - p);
        int k = 0;
        for (size_t i = 8; i < len; i += ncs_isize(src, i, len)) {
            while (k < ne && ed[k].off + ed[k].olen <= i && !(ed[k].off == i && ed[k].olen)) k++;
            if (k < ne && ed[k].off <= i && i < ed[k].off + ed[k].olen) continue;   /* 差し替えた命令 */
            if (!ncs_jump(src[i])) continue;
            size_t t = (size_t)((int64_t)i + rdbe32(src + i + 2));
            if (t > len || !start[t]) { ok = 0; break; }
            size_t ni = NCS_MAP(i), nt = NCS_MAP(t);
            wrbe32(o + ni + 2, (uint32_t)((int64_t)nt - (int64_t)ni));
        }
        #undef NCS_MAP
        wrbe32(o + 9, (uint32_t)total);
        if (ok) *olen = total; else { xfree(o); o = NULL; }
    }
    logw(L"NCS %s: %s（%d か所）", target, o ? L"書き換え" : L"書き換えない（原本が違う）", ne);
    for (int i = 0; i < ne; i++) xfree(ed[i].nb);
    xfree(ed); xfree(start);
    return o;
}

/* 原本 src に置換を当てて dst を作る（新しければ作り直さない） */
static int build(const WCHAR *target, const WCHAR *src, const WCHAR *dst, int kind)
{
    WIN32_FILE_ATTRIBUTE_DATA s, d;
    if (!file_info(src, &s)) return 0;
    if (file_info(dst, &d) && CompareFileTime(&d.ftLastWriteTime, &s.ftLastWriteTime) >= 0 &&
        CompareFileTime(&d.ftLastWriteTime, &g_rules_time) >= 0) return 1;
    size_t len, olen = 0; uint8_t *b = read_all(src, &len), *o = NULL;
    if (!b) return 0;
    if (kind == 1) o = apply_text(target, b, len, &olen);
    else if (kind == 2) { o = apply_gff(target, "", b, len, &olen); }
    else if (kind == 3) { o = apply_erf(target, b, len, &olen); }
    else if (kind == 4) { o = apply_tlk(target, b, len, &olen); }
    else if (kind == 5) { o = apply_ncs(target, b, len, &olen); }
    else if (kind == 6) { o = apply_zip(target, b, len, &olen); }
    int ok = 0;
    if (o) ok = write_all(dst, o, olen);
    logw(L"作成 %s: %s", ok ? L"成功" : L"失敗", dst);
    xfree(b); xfree(o);
    return ok;
}

/* ------------------------------------------------------------------ */
/* パスの対応                                                           */
/* ------------------------------------------------------------------ */
static int to_rel(LPCWSTR path, WCHAR *rel, size_t cap)
{
    WCHAR full[1024];
    if (!path || !*path) return 0;
    if (path[0] == '\\' && path[1] == '\\' && path[2] == '?' && path[3] == '\\') path += 4;
    DWORD n = GetFullPathNameW(path, 1024, full, NULL);
    if (!n || n >= 1024 || n <= g_rootlen) return 0;
    for (size_t i = 0; i < g_rootlen; i++) {
        WCHAR c = wlower(full[i]); if (c == '/') c = '\\';
        if (c != g_lroot[i]) return 0;
    }
    size_t j = 0;
    for (size_t i = g_rootlen; full[i] && j + 1 < cap; i++) { WCHAR c = wlower(full[i]); rel[j++] = c == '/' ? '\\' : c; }
    rel[j] = 0;
    return j > 0;
}

/* 結果の覚え書き（rel → 差し替え先。空文字は差し替えなし） */
#define MEMO_N 8192
static struct { WCHAR *k; WCHAR *v; } g_memo[MEMO_N];
static unsigned whash(const WCHAR *s) { unsigned h = 2166136261u; while (*s) h = (h ^ *s++) * 16777619u; return h; }

static int is_bold_font(const WCHAR *rel)
{
    const WCHAR *f = rel; for (const WCHAR *p = rel; *p; p++) if (*p == '\\') f = p + 1;
    return wcsstr(f, L"bold") || wcsstr(f, L"mainb") || wcsstr(f, L"titleb") || wstarts(f, L"b_");
}

/* ------------------------------------------------------------------ */
/* フォント（OS のフォントを実行時に読む。配布物にフォントは入れない）    */
/* ------------------------------------------------------------------ */
static uint32_t be32(const uint8_t *p) { return (uint32_t)p[0] << 24 | p[1] << 16 | p[2] << 8 | p[3]; }
static uint16_t be16(const uint8_t *p) { return (uint16_t)(p[0] << 8 | p[1]); }

/* sfnt（off から始まる 1 書体）の name 表に、名前 face（ID 1 か 4、Windows の Unicode）があるか */
static int sfnt_has_name(const uint8_t *b, size_t len, size_t off, const WCHAR *face)
{
    if (off + 12 > len) return 0;
    unsigned n = be16(b + off + 4);
    if (off + 12 + 16 * (size_t)n > len) return 0;
    for (unsigned i = 0; i < n; i++) {
        const uint8_t *r = b + off + 12 + 16 * i;
        if (memcmp(r, "name", 4)) continue;
        size_t o = be32(r + 8), l = be32(r + 12);
        if (o + 6 > len || o + l > len) return 0;
        unsigned cnt = be16(b + o + 2), so = be16(b + o + 4);
        for (unsigned j = 0; j < cnt; j++) {
            if (o + 6 + 12 * (size_t)(j + 1) > len) return 0;
            const uint8_t *nr = b + o + 6 + 12 * j;
            unsigned pid = be16(nr), nid = be16(nr + 6), nl = be16(nr + 8), no = be16(nr + 10);
            if (pid != 3 || (nid != 1 && nid != 4) || nl > 254) continue;
            size_t at = o + so + no;
            if (at + nl > len) continue;
            WCHAR w[128]; unsigned k;
            for (k = 0; k < nl / 2; k++) w[k] = be16(b + at + 2 * k);
            w[k] = 0;
            if (!lstrcmpiW(w, face)) return 1;
        }
    }
    return 0;
}

/* TTC から名前が face の書体を取り出して単独の TTF にする */
static uint8_t *ttc_extract(const uint8_t *b, size_t len, const WCHAR *face, size_t *olen)
{
    if (len < 12 || memcmp(b, "ttcf", 4)) return NULL;
    unsigned nf = be32(b + 8);
    if (12 + 4 * (size_t)nf > len) return NULL;
    for (unsigned f = 0; f < nf; f++) {
        size_t off = be32(b + 12 + 4 * f);
        if (!sfnt_has_name(b, len, off, face)) continue;
        unsigned n = be16(b + off + 4);
        size_t total = 12 + 16 * (size_t)n;
        for (unsigned i = 0; i < n; i++) {
            const uint8_t *r = b + off + 12 + 16 * i;
            size_t o = be32(r + 8), l = be32(r + 12);
            if (o + l > len) return NULL;
            total += (l + 3) & ~(size_t)3;
        }
        uint8_t *o = xalloc(total);
        memset(o, 0, total);
        memcpy(o, b + off, 12 + 16 * (size_t)n);
        size_t pos = 12 + 16 * (size_t)n;
        for (unsigned i = 0; i < n; i++) {
            uint8_t *r = o + 12 + 16 * i;
            size_t so = be32(r + 8), l = be32(r + 12);
            memcpy(o + pos, b + so, l);
            r[8] = (uint8_t)(pos >> 24); r[9] = (uint8_t)(pos >> 16); r[10] = (uint8_t)(pos >> 8); r[11] = (uint8_t)pos;
            pos += (l + 3) & ~(size_t)3;
        }
        *olen = total;
        return o;
    }
    return NULL;
}

/* TrueType の prep を「INSTCTRL で字ごとの命令を実行しない」だけにする（FreeType は字の輪郭をそのまま使う）。
   BIZ UDP明朝を FreeType で描くと、12・15・21px などで「ロ」の上の横線がヒンティングで消えるため */
static int sfnt_nohint(uint8_t *o, size_t len)
{
    if (len < 12) return 0;
    unsigned n = be16(o + 4);
    if (12 + 16 * (size_t)n > len) return 0;
    for (unsigned i = 0; i < n; i++) {
        uint8_t *r = o + 12 + 16 * i;
        if (memcmp(r, "prep", 4)) continue;
        size_t off = be32(r + 8), l = be32(r + 12);
        if (l < 4 || off + l > len) return 0;
        static const uint8_t prog[4] = {0xB1, 0x01, 0x01, 0x8E};   /* PUSHB[1] 1 1、INSTCTRL（選択子 1：字の命令を禁止） */
        memcpy(o + off, prog, 4); memset(o + off + 4, 0, l - 4);
        r[12] = 0; r[13] = 0; r[14] = 0; r[15] = 4;
        return 1;
    }
    return 0;
}

/* フォントのファイル名から、ゲームに読ませるファイルを決める（TTC なら取り出した TTF を作る。ヒンティングを止めるときは TTF も写しを作る） */
static int resolve_font(const WCHAR *name, WCHAR *out)
{
    WCHAR src[MAX_PATH] = {0}, d[MAX_PATH];
    if (!*name) return 0;
    lstrcpyW(d, g_jp); lstrcatW(d, L"fonts\\"); lstrcatW(d, name);
    if (file_info(d, NULL)) lstrcpyW(src, d);
    if (!*src && GetEnvironmentVariableW(L"LOCALAPPDATA", d, MAX_PATH - 64)) {
        lstrcatW(d, L"\\Microsoft\\Windows\\Fonts\\"); lstrcatW(d, name);
        if (file_info(d, NULL)) lstrcpyW(src, d);
    }
    if (!*src && GetWindowsDirectoryW(d, MAX_PATH - 64)) {
        lstrcatW(d, L"\\Fonts\\"); lstrcatW(d, name);
        if (file_info(d, NULL)) lstrcpyW(src, d);
    }
    if (!*src) { logw(L"フォントが見つからない: %s", name); return 0; }
    int ttc = !lstrcmpiW(src + lstrlenW(src) - 4, L".ttc");
    if (!ttc && g_hinting) { lstrcpyW(out, src); return 1; }
    /* 作るファイル：<名前>.ttf（ヒンティングあり）か <名前>_nohint.ttf（なし）。もう片方は消す */
    WCHAR other[MAX_PATH];
    lstrcpyW(out, g_jp); lstrcatW(out, L"cache\\fonts\\"); lstrcatW(out, name);
    lstrcpyW(out + lstrlenW(out) - 4, L"_nohint.ttf");
    lstrcpyW(other, out);
    lstrcpyW(other + lstrlenW(other) - 11, L".ttf");
    if (g_hinting) { WCHAR t2[MAX_PATH]; lstrcpyW(t2, out); lstrcpyW(out, other); lstrcpyW(other, t2); }
    if (file_info(other, NULL)) DeleteFileW(other);
    WIN32_FILE_ATTRIBUTE_DATA s, t;
    if (file_info(src, &s) && file_info(out, &t) && CompareFileTime(&t.ftLastWriteTime, &s.ftLastWriteTime) >= 0) return 1;
    size_t len, olen = 0; uint8_t *b = read_all(src, &len), *o = NULL;
    if (b && ttc) o = ttc_extract(b, len, g_face, &olen);
    else if (b) { o = b; olen = len; b = NULL; }
    if (o && !g_hinting && !sfnt_nohint(o, olen)) logw(L"フォントに prep がなく、ヒンティングを止められない: %s", src);
    int ok = o && write_all(out, o, olen);
    logw(L"フォント作成 %s: %s（%s から「%s」）", ok ? L"成功" : L"失敗", out, src, g_face);
    xfree(b); xfree(o);
    return ok;
}

static int font_path(int bold, WCHAR *out)
{
    static WCHAR path[2][MAX_PATH]; static int state[2];   /* 0 未解決、1 あり、2 なし（compute はロックの中） */
    int i = bold && *g_fontB ? 1 : 0;
    if (!state[i]) state[i] = resolve_font(i ? g_fontB : g_fontR, path[i]) ? 1 : 2;
    if (state[i] != 1) return 0;
    lstrcpyW(out, path[i]);
    return 1;
}

static int compute(const WCHAR *rel, WCHAR *out)
{
    WCHAR key[1024], src[1024], tmp[1024];
    int is_jp = 0;
    const WCHAR *rest = NULL;
    if (wstarts(rel, L"nwn2jp\\")) return 0;
    if (wstarts(rel, L"localization\\")) {
        const WCHAR *p = rel + 13, *q = p; while (*q && *q != '\\') q++;
        if (!*q || !q[1]) return 0;
        is_jp = (q - p == 8 && !memcmp(p, L"japanese", 16));
        rest = q + 1;
        lstrcpyW(key, L"lang\\"); lstrcatW(key, rest);
    } else if (wstarts(rel, L"tlk\\")) {
        lstrcpyW(key, L"lang\\"); lstrcatW(key, rel);
    } else lstrcpyW(key, rel);

    /* ツールセットでは訳した TLK だけを見せる（公式モジュールを編集・保存することがあるため、モジュールなどの作り直しは使わない） */
    if (g_toolset && !wends(rel, L".tlk")) return 0;
    /* 1. フォント */
    if (!g_toolset && wends(rel, L".ttf") && (wstarts(key, L"ui\\default\\fonts\\") || wstarts(key, L"lang\\ui\\default\\fonts\\"))) {
        if (font_path(is_bold_font(rel), out)) return 1;
    }
    /* 2. そのまま置くファイル */
    lstrcpyW(out, g_jp); lstrcatW(out, L"files\\"); lstrcatW(out, key);
    if (file_info(out, NULL)) return 1;

    /* 原本：japanese フォルダ（別の日本語化）は english の同じファイルを原本にする */
    lstrcpyW(src, g_root); lstrcatW(src, rel);
    if (is_jp && g_bypassjp) {
        lstrcpyW(tmp, g_root); lstrcatW(tmp, L"localization\\english\\"); lstrcatW(tmp, rest);
        if (file_info(tmp, NULL)) lstrcpyW(src, tmp);
        else if (wstarts(key, L"lang\\ui\\")) { lstrcpyW(tmp, g_root); lstrcatW(tmp, key + 5); if (file_info(tmp, NULL)) lstrcpyW(src, tmp); }
    }
    /* 3. 置換表から作るファイル */
    const WCHAR *t = wstarts(key, L"lang\\ui\\") ? key + 5 : key;   /* UI は言語フォルダでも ui\default\... で引く */
    int kind = 0;
    if (wends(rel, L".xml") && has_rules(g_ui, g_nui, t)) kind = 1;
    else if ((wends(rel, L".cam") || wends(rel, L".bic")) && has_rules(g_gff, g_ngff, t)) kind = 2;
    else if ((wends(rel, L".mod") || wends(rel, L".hak") || wends(rel, L".erf")) && has_rules(g_gff, g_ngff, t)) kind = 3;
    else if (wends(rel, L".tlk") && has_rules(g_tlk, g_ntlk, t)) kind = 4;
    else if (wends(rel, L".ncs") && has_rules(g_ncs, g_nncs, t)) kind = 5;
    else if (wends(rel, L".zip") && has_rules(g_gff, g_ngff, t)) kind = 6;
    if (kind) {
        lstrcpyW(out, g_jp); lstrcatW(out, L"cache\\"); lstrcatW(out, key);
        if (build(t, src, out, kind)) return 1;
    }
    /* 4. japanese フォルダの残り（音声など）は english を見せる */
    if (is_jp && g_bypassjp && lstrcmpiW(src + g_rootlen, rel) && file_info(src, NULL)) { lstrcpyW(out, src); return 1; }
    return 0;
}

static int map_path(LPCWSTR path, WCHAR *out)
{
    WCHAR rel[1024];
    if (!g_active || !to_rel(path, rel, 1024)) return 0;
    unsigned h = whash(rel) & (MEMO_N - 1);
    EnterCriticalSection(&g_cs);
    for (unsigned i = 0; i < 32; i++) {
        unsigned j = (h + i) & (MEMO_N - 1);
        if (!g_memo[j].k) break;
        if (!lstrcmpW(g_memo[j].k, rel)) {
            int r = g_memo[j].v[0] != 0;
            if (r) lstrcpyW(out, g_memo[j].v);
            LeaveCriticalSection(&g_cs);
            return r;
        }
    }
    int r = compute(rel, out);
    for (unsigned i = 0; i < 32; i++) {
        unsigned j = (h + i) & (MEMO_N - 1);
        if (!g_memo[j].k) { g_memo[j].k = wdup(rel); g_memo[j].v = wdup(r ? out : L""); break; }
    }
    LeaveCriticalSection(&g_cs);
    if (r) logw(L"差し替え %s -> %s", rel, out);
    return r;
}

static int read_only(DWORD access, DWORD disp)
{
    const DWORD w = GENERIC_WRITE | GENERIC_ALL | FILE_WRITE_DATA | FILE_APPEND_DATA | FILE_WRITE_EA |
                    FILE_WRITE_ATTRIBUTES | DELETE | WRITE_DAC | WRITE_OWNER;
    return !(access & w) && disp == OPEN_EXISTING;
}

/* UTF-8 として正しく、ASCII 以外を含むか */
static int is_utf8_hi(const char *s, int n)
{
    int hi = 0;
    const uint8_t *p = (const uint8_t *)s, *e = n < 0 ? NULL : p + n;
    while (e ? p < e : *p) {
        uint8_t c = *p;
        if (c < 0x80) { p++; continue; }
        int k = (c & 0xE0) == 0xC0 ? 1 : (c & 0xF0) == 0xE0 ? 2 : (c & 0xF8) == 0xF0 ? 3 : -1;
        if (k < 0 || (c & 0xFE) == 0xC0) return 0;
        for (int i = 1; i <= k; i++) { if ((e && p + i >= e) || (p[i] & 0xC0) != 0x80) return 0; }
        p += k + 1; hi = 1;
    }
    return hi;
}

/* ANSI パスをワイドに（UTF-8 として正しく日本語を含むなら UTF-8 として読む） */
static int a2w(LPCSTR s, WCHAR *w, int cap, int *utf8)
{
    *utf8 = 0;
    if (!s) return 0;
    if (g_utf8 && is_utf8_hi(s, -1)) { *utf8 = 1; return r_MultiByteToWideChar(CP_UTF8, 0, s, -1, w, cap) > 0; }
    return r_MultiByteToWideChar(CP_ACP, 0, s, -1, w, cap) > 0;
}

/* ------------------------------------------------------------------ */
/* フック                                                               */
/* ------------------------------------------------------------------ */
static HANDLE WINAPI h_CreateFileW(LPCWSTR n, DWORD a, DWORD s, LPSECURITY_ATTRIBUTES sa, DWORD d, DWORD f, HANDLE t)
{
    WCHAR o[1024];
    if (read_only(a, d) && map_path(n, o)) return r_CreateFileW(o, a, s, sa, d, f, t);
    return r_CreateFileW(n, a, s, sa, d, f, t);
}

static HANDLE WINAPI h_CreateFile2(LPCWSTR n, DWORD a, DWORD s, DWORD d, LPCREATEFILE2_EXTENDED_PARAMETERS x)
{
    WCHAR o[1024];
    if (read_only(a, d) && map_path(n, o)) return r_CreateFile2(o, a, s, d, x);
    return r_CreateFile2(n, a, s, d, x);
}

static HANDLE WINAPI h_CreateFileA(LPCSTR n, DWORD a, DWORD s, LPSECURITY_ATTRIBUTES sa, DWORD d, DWORD f, HANDLE t)
{
    WCHAR w[1024], o[1024]; int u;
    if (a2w(n, w, 1024, &u)) {
        if (read_only(a, d) && map_path(w, o)) return r_CreateFileW(o, a, s, sa, d, f, t);
        if (u) return r_CreateFileW(w, a, s, sa, d, f, t);
    }
    return r_CreateFileA(n, a, s, sa, d, f, t);
}

static DWORD WINAPI h_GetFileAttributesW(LPCWSTR n)
{
    WCHAR o[1024];
    if (map_path(n, o)) return r_GetFileAttributesW(o);
    return r_GetFileAttributesW(n);
}

static DWORD WINAPI h_GetFileAttributesA(LPCSTR n)
{
    WCHAR w[1024], o[1024]; int u;
    if (a2w(n, w, 1024, &u)) {
        if (map_path(w, o)) return r_GetFileAttributesW(o);
        if (u) return r_GetFileAttributesW(w);
    }
    return r_GetFileAttributesA(n);
}

static BOOL WINAPI h_GetFileAttributesExW(LPCWSTR n, GET_FILEEX_INFO_LEVELS l, LPVOID i)
{
    WCHAR o[1024];
    if (map_path(n, o)) return r_GetFileAttributesExW(o, l, i);
    return r_GetFileAttributesExW(n, l, i);
}

static BOOL WINAPI h_GetFileAttributesExA(LPCSTR n, GET_FILEEX_INFO_LEVELS l, LPVOID i)
{
    WCHAR w[1024], o[1024]; int u;
    if (a2w(n, w, 1024, &u)) {
        if (map_path(w, o)) return r_GetFileAttributesExW(o, l, i);
        if (u) return r_GetFileAttributesExW(w, l, i);
    }
    return r_GetFileAttributesExA(n, l, i);
}

/* 検索結果の大きさを差し替え先に合わせる */
#define FIND_N 64
static struct { HANDLE h; WCHAR *dir; } g_find[FIND_N];

static void dir_of(const WCHAR *pat, WCHAR *dir)
{
    lstrcpynW(dir, pat, 1000);
    WCHAR *s = NULL; for (WCHAR *p = dir; *p; p++) if (*p == '\\' || *p == '/') s = p;
    if (s) s[1] = 0; else dir[0] = 0;
}

static void fix_find(const WCHAR *dir, WIN32_FIND_DATAW *fd)
{
    WCHAR p[1100], o[1024]; WIN32_FILE_ATTRIBUTE_DATA a;
    if (fd->dwFileAttributes & FILE_ATTRIBUTE_DIRECTORY) return;
    lstrcpyW(p, dir); lstrcatW(p, fd->cFileName);
    if (map_path(p, o) && file_info(o, &a)) { fd->nFileSizeHigh = a.nFileSizeHigh; fd->nFileSizeLow = a.nFileSizeLow; }
}

static void track_find(HANDLE h, const WCHAR *pat)
{
    WCHAR dir[1024], full[1024];
    dir_of(pat, dir);
    DWORD n = GetFullPathNameW(dir[0] ? dir : L".\\", 1020, full, NULL);
    if (!n || n >= 1020) return;
    if (full[n - 1] != '\\') { full[n++] = '\\'; full[n] = 0; }
    if (n < g_rootlen || CompareStringOrdinal(full, (int)g_rootlen, g_root, (int)g_rootlen, TRUE) != CSTR_EQUAL) return;
    EnterCriticalSection(&g_cs);
    for (int i = 0; i < FIND_N; i++) if (!g_find[i].h) { g_find[i].h = h; g_find[i].dir = wdup(full); break; }
    LeaveCriticalSection(&g_cs);
}

static HANDLE WINAPI h_FindFirstFileW(LPCWSTR n, LPWIN32_FIND_DATAW fd)
{
    WCHAR o[1024];
    HANDLE h;
    int wild = n && (wcschr(n, '*') || wcschr(n, '?'));
    if (!wild && map_path(n, o)) {          /* 1 件だけの検索は差し替え先で */
        h = r_FindFirstFileW(o, fd);
        if (h != INVALID_HANDLE_VALUE) { const WCHAR *b = n; for (const WCHAR *p = n; *p; p++) if (*p == '\\' || *p == '/') b = p + 1; lstrcpynW(fd->cFileName, b, MAX_PATH); }
        return h;
    }
    h = r_FindFirstFileW(n, fd);
    if (h != INVALID_HANDLE_VALUE && g_active) {
        WCHAR dir[1024]; dir_of(n, dir);
        fix_find(dir, fd);
        track_find(h, n);
    }
    return h;
}

static HANDLE WINAPI h_FindFirstFileExW(LPCWSTR n, FINDEX_INFO_LEVELS l, LPVOID d, FINDEX_SEARCH_OPS so, LPVOID sf, DWORD fl)
{
    HANDLE h = r_FindFirstFileExW(n, l, d, so, sf, fl);
    if (h != INVALID_HANDLE_VALUE && g_active && (l == FindExInfoStandard || l == FindExInfoBasic)) {
        WCHAR dir[1024]; dir_of(n, dir);
        fix_find(dir, (WIN32_FIND_DATAW *)d);
        track_find(h, n);
    }
    return h;
}

static BOOL WINAPI h_FindNextFileW(HANDLE h, LPWIN32_FIND_DATAW fd)
{
    BOOL r = r_FindNextFileW(h, fd);
    if (r && g_active) {
        WCHAR dir[1024]; dir[0] = 0;
        EnterCriticalSection(&g_cs);
        for (int i = 0; i < FIND_N; i++) if (g_find[i].h == h) { lstrcpyW(dir, g_find[i].dir); break; }
        LeaveCriticalSection(&g_cs);
        if (dir[0]) fix_find(dir, fd);
    }
    return r;
}

static BOOL WINAPI h_FindClose(HANDLE h)
{
    EnterCriticalSection(&g_cs);
    for (int i = 0; i < FIND_N; i++) if (g_find[i].h == h) { g_find[i].h = NULL; xfree(g_find[i].dir); g_find[i].dir = NULL; }
    LeaveCriticalSection(&g_cs);
    return r_FindClose(h);
}

static HANDLE WINAPI h_FindFirstFileA(LPCSTR n, LPWIN32_FIND_DATAA fd)
{
    WCHAR w[1024]; int u;
    if (a2w(n, w, 1024, &u) && u) {         /* 日本語名は W 版で探して UTF-8 で返す */
        WIN32_FIND_DATAW d;
        HANDLE h = h_FindFirstFileW(w, &d);
        if (h != INVALID_HANDLE_VALUE) {
            memcpy(fd, &d, offsetof(WIN32_FIND_DATAA, cFileName));
            if (!r_WideCharToMultiByte(CP_UTF8, 0, d.cFileName, -1, fd->cFileName, MAX_PATH, NULL, NULL)) fd->cFileName[0] = 0;
            r_WideCharToMultiByte(CP_ACP, 0, d.cAlternateFileName, -1, fd->cAlternateFileName, 14, NULL, NULL);
        }
        return h;
    }
    return r_FindFirstFileA(n, fd);
}

/* 日本語のモジュール名など：ANSI 変換を UTF-8 にそろえる */
static int WINAPI h_MultiByteToWideChar(UINT cp, DWORD fl, LPCCH s, int n, LPWSTR w, int wn)
{
    if ((cp == CP_ACP || cp == CP_THREAD_ACP) && s && n != 0 && is_utf8_hi(s, n))
        return r_MultiByteToWideChar(CP_UTF8, fl & MB_ERR_INVALID_CHARS, s, n, w, wn);
    return r_MultiByteToWideChar(cp, fl, s, n, w, wn);
}

static int WINAPI h_WideCharToMultiByte(UINT cp, DWORD fl, LPCWCH w, int n, LPSTR s, int sn, LPCCH dc, LPBOOL ud)
{
    if ((cp == CP_ACP || cp == CP_THREAD_ACP) && w && n != 0) {
        int hi = 0;
        for (int i = 0; n < 0 ? w[i] : i < n; i++) if (w[i] >= 0x80) { hi = 1; break; }
        if (hi) { if (ud) *ud = FALSE; return r_WideCharToMultiByte(CP_UTF8, 0, w, n, s, sn, NULL, NULL); }
    }
    return r_WideCharToMultiByte(cp, fl, w, n, s, sn, dc, ud);
}

/* ------------------------------------------------------------------ */
/* IAT の書き換え                                                       */
/* ------------------------------------------------------------------ */
typedef struct { const char *name; void *hook; void **real; int utf8; } Hook;
static Hook g_hooks[] = {
    {"CreateFileW", h_CreateFileW, (void **)&r_CreateFileW, 0},
    {"CreateFileA", h_CreateFileA, (void **)&r_CreateFileA, 0},
    {"CreateFile2", h_CreateFile2, (void **)&r_CreateFile2, 0},
    {"GetFileAttributesW", h_GetFileAttributesW, (void **)&r_GetFileAttributesW, 0},
    {"GetFileAttributesA", h_GetFileAttributesA, (void **)&r_GetFileAttributesA, 0},
    {"GetFileAttributesExW", h_GetFileAttributesExW, (void **)&r_GetFileAttributesExW, 0},
    {"GetFileAttributesExA", h_GetFileAttributesExA, (void **)&r_GetFileAttributesExA, 0},
    {"FindFirstFileW", h_FindFirstFileW, (void **)&r_FindFirstFileW, 0},
    {"FindFirstFileA", h_FindFirstFileA, (void **)&r_FindFirstFileA, 0},
    {"FindFirstFileExW", h_FindFirstFileExW, (void **)&r_FindFirstFileExW, 0},
    {"FindNextFileW", h_FindNextFileW, (void **)&r_FindNextFileW, 0},
    {"FindClose", h_FindClose, (void **)&r_FindClose, 0},
    {"MultiByteToWideChar", h_MultiByteToWideChar, (void **)&r_MultiByteToWideChar, 1},
    {"WideCharToMultiByte", h_WideCharToMultiByte, (void **)&r_WideCharToMultiByte, 1},
    {NULL, NULL, NULL, 0}};

static void resolve_real(void)
{
    HMODULE k = GetModuleHandleW(L"kernel32.dll");
    for (Hook *h = g_hooks; h->name; h++) *h->real = (void *)GetProcAddress(k, h->name);
}

static int dll_is_kernel(const char *n)
{
    char b[64]; int i = 0;
    for (; n[i] && i < 63; i++) b[i] = (n[i] >= 'A' && n[i] <= 'Z') ? n[i] + 32 : n[i];
    b[i] = 0;
    return !strncmp(b, "kernel32", 8) || !strncmp(b, "kernelbase", 10) || !strncmp(b, "api-ms-win-core-file", 20) ||
           !strncmp(b, "api-ms-win-core-string", 22);
}

static void patch_module(HMODULE m)
{
    if (!m || m == g_self) return;
    uint8_t *base = (uint8_t *)m;
    IMAGE_DOS_HEADER *dos = (IMAGE_DOS_HEADER *)base;
    IMAGE_NT_HEADERS *nt = (IMAGE_NT_HEADERS *)(base + dos->e_lfanew);
    IMAGE_DATA_DIRECTORY *dd = &nt->OptionalHeader.DataDirectory[IMAGE_DIRECTORY_ENTRY_IMPORT];
    if (!dd->VirtualAddress) return;
    HMODULE kb = GetModuleHandleW(L"kernelbase.dll"), k32 = GetModuleHandleW(L"kernel32.dll");
    for (IMAGE_IMPORT_DESCRIPTOR *d = (IMAGE_IMPORT_DESCRIPTOR *)(base + dd->VirtualAddress); d->Name; d++) {
        if (!dll_is_kernel((const char *)(base + d->Name))) continue;
        IMAGE_THUNK_DATA *iat = (IMAGE_THUNK_DATA *)(base + d->FirstThunk);
        IMAGE_THUNK_DATA *ilt = d->OriginalFirstThunk ? (IMAGE_THUNK_DATA *)(base + d->OriginalFirstThunk) : NULL;
        for (; iat->u1.Function; iat++, ilt = ilt ? ilt + 1 : NULL) {
            for (Hook *h = g_hooks; h->name; h++) {
                if (h->utf8 && !g_utf8) continue;
                int hit = 0;
                if (ilt && !IMAGE_SNAP_BY_ORDINAL(ilt->u1.Ordinal)) {
                    IMAGE_IMPORT_BY_NAME *ibn = (IMAGE_IMPORT_BY_NAME *)(base + ilt->u1.AddressOfData);
                    hit = !strcmp((const char *)ibn->Name, h->name);
                } else {
                    void *f = (void *)iat->u1.Function;
                    hit = (k32 && f == (void *)GetProcAddress(k32, h->name)) || (kb && f == (void *)GetProcAddress(kb, h->name));
                }
                if (!hit) continue;
                DWORD old;
                if (VirtualProtect(&iat->u1.Function, sizeof(void *), PAGE_READWRITE, &old)) {
                    iat->u1.Function = (ULONG_PTR)h->hook;
                    VirtualProtect(&iat->u1.Function, sizeof(void *), old, &old);
                }
            }
        }
    }
}

/* ツールセット：あとから読み込まれる DLL にもフックを入れる */
typedef struct { USHORT Length, MaximumLength; PWSTR Buffer; } NJ_USTR;
typedef struct { ULONG Flags; const NJ_USTR *FullDllName; const NJ_USTR *BaseDllName; PVOID DllBase; ULONG SizeOfImage; } NJ_DLLDATA;
typedef VOID (CALLBACK *NJ_DLLCB)(ULONG reason, const NJ_DLLDATA *data, PVOID ctx);
typedef LONG (NTAPI *LdrRegisterDllNotification_t)(ULONG, NJ_DLLCB, PVOID, PVOID *);
static const WCHAR *k_ts_mods[] = {L"clr.dll", L"ucrtbase.dll", L"msvcp140.dll", L"NWN2RulesLib64.dll", L"NWN2_MemoryMgr64.dll",
                                   L"NWN2_MemoryMgr_Toolset64.dll", L"ManagedResourceInterface64.dll", L"NWN2ToolsetRenderer64.dll", NULL};

static int is_ts_mod(const WCHAR *name, int len)
{
    for (int i = 0; k_ts_mods[i]; i++)
        if (lstrlenW(k_ts_mods[i]) == len && CompareStringOrdinal(name, len, k_ts_mods[i], len, TRUE) == CSTR_EQUAL) return 1;
    return 0;
}

static VOID CALLBACK on_dll(ULONG reason, const NJ_DLLDATA *d, PVOID ctx)
{
    (void)ctx;
    if (reason != 1 || !d || !d->BaseDllName || !d->BaseDllName->Buffer) return;   /* 1 = 読み込み（取り込みの解決後） */
    if (is_ts_mod(d->BaseDllName->Buffer, d->BaseDllName->Length / 2)) {
        WCHAR nm[MAX_PATH]; int n = d->BaseDllName->Length / 2; if (n > MAX_PATH - 1) n = MAX_PATH - 1;
        memcpy(nm, d->BaseDllName->Buffer, n * sizeof(WCHAR)); nm[n] = 0;
        patch_module((HMODULE)d->DllBase);
        logw(L"フック: %s", nm);
    }
}

/* ------------------------------------------------------------------ */
/* 初期化                                                               */
/* ------------------------------------------------------------------ */
static void init(void)
{
    WCHAR exe[MAX_PATH], ini[MAX_PATH];
    InitializeCriticalSection(&g_cs);
    resolve_real();
    GetModuleFileNameW(NULL, exe, MAX_PATH);
    WCHAR *b = exe; for (WCHAR *p = exe; *p; p++) if (*p == '\\') b = p + 1;
    /* 対象はゲーム本体・DM クライアント・ツールセット（64 ビット）だけ。ほかでは何もしない */
    if (!lstrcmpiW(b, L"NWN2ToolsetLauncher64.exe")) g_toolset = 1;
    else if (lstrcmpiW(b, L"nwn2.exe") && lstrcmpiW(b, L"nwn2_DMx64.exe")) return;
    lstrcpynW(g_root, exe, (int)(b - exe) + 1);
    g_rootlen = lstrlenW(g_root);
    for (size_t i = 0; i <= g_rootlen; i++) g_lroot[i] = wlower(g_root[i]);
    lstrcpyW(g_jp, g_root); lstrcatW(g_jp, L"nwn2jp\\");
    lstrcpyW(ini, g_jp); lstrcatW(ini, L"nwn2jp.ini");
    if (r_GetFileAttributesW(g_jp) == INVALID_FILE_ATTRIBUTES) return;   /* nwn2jp が無ければ英語のまま */
    if (GetPrivateProfileIntW(L"nwn2jp", L"Enable", 1, ini) == 0) return;
    if (g_toolset && GetPrivateProfileIntW(L"nwn2jp", L"Toolset", 1, ini) == 0) return;
    g_log = GetPrivateProfileIntW(L"nwn2jp", L"Log", 0, ini);
    g_utf8 = GetPrivateProfileIntW(L"nwn2jp", L"Utf8Names", 1, ini);
    g_bypassjp = GetPrivateProfileIntW(L"nwn2jp", L"BypassJapaneseFolder", 1, ini);
    GetPrivateProfileStringW(L"nwn2jp", L"FontRegular", g_fontR, g_fontR, MAX_PATH, ini);
    GetPrivateProfileStringW(L"nwn2jp", L"FontBold", g_fontB, g_fontB, MAX_PATH, ini);
    GetPrivateProfileStringW(L"nwn2jp", L"FontFace", g_face, g_face, 128, ini);
    g_hinting = GetPrivateProfileIntW(L"nwn2jp", L"Hinting", 0, ini);
    if (g_log) {
        WCHAR lp[MAX_PATH]; lstrcpyW(lp, g_jp); lstrcatW(lp, g_toolset ? L"nwn2jp_toolset.log" : L"nwn2jp.log");
        g_logh = r_CreateFileW(lp, GENERIC_WRITE, FILE_SHARE_READ, NULL, CREATE_ALWAYS, 0, NULL);
    }
    load_rules(L"ui.tsv", &g_ui, &g_nui, 3);
    load_rules(L"gff.tsv", &g_gff, &g_ngff, 4);
    load_rules(L"tlk.tsv", &g_tlk, &g_ntlk, 3);
    load_rules(L"ncs.tsv", &g_ncs, &g_nncs, 4);
    logw(L"開始: %s  UI 規則 %d  GFF 規則 %d", g_root, g_nui, g_ngff);
    g_active = 1;
    if (g_toolset) {
        logw(L"ツールセット: %s", g_root);
        patch_module(GetModuleHandleW(NULL));
        for (int i = 0; k_ts_mods[i]; i++) patch_module(GetModuleHandleW(k_ts_mods[i]));
        LdrRegisterDllNotification_t reg = (LdrRegisterDllNotification_t)GetProcAddress(GetModuleHandleW(L"ntdll.dll"), "LdrRegisterDllNotification");
        PVOID cookie;
        if (reg) reg(0, on_dll, NULL, &cookie);
        return;
    }
    patch_module(GetModuleHandleW(NULL));
    const WCHAR *mods[] = {L"ucrtbase.dll", L"msvcp140.dll", L"NWN2_MemoryMgr64.dll", L"managednwscript64.dll", NULL};
    for (int i = 0; mods[i]; i++) patch_module(GetModuleHandleW(mods[i]));
}

BOOL WINAPI DllMain(HINSTANCE h, DWORD reason, LPVOID r)
{
    (void)r;
    if (reason == DLL_PROCESS_ATTACH) {
        g_self = h;
        DisableThreadLibraryCalls(h);
        proxy_init();
        init();
    }
    return TRUE;
}
