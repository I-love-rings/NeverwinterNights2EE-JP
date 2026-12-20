/* 自動生成: tools/gen_proxy.py version */
#include <windows.h>
static FARPROC p_[17];
static const char *n_[17] = {"GetFileVersionInfoA", "GetFileVersionInfoByHandle", "GetFileVersionInfoExA", "GetFileVersionInfoExW", "GetFileVersionInfoSizeA", "GetFileVersionInfoSizeExA", "GetFileVersionInfoSizeExW", "GetFileVersionInfoSizeW", "GetFileVersionInfoW", "VerFindFileA", "VerFindFileW", "VerInstallFileA", "VerInstallFileW", "VerLanguageNameA", "VerLanguageNameW", "VerQueryValueA", "VerQueryValueW"};
static const WORD o_[17] = {1, 2, 3, 4, 5, 6, 7, 8, 9, 10, 11, 12, 13, 14, 15, 16, 17};
static HMODULE real_;
void proxy_init(void) {
    WCHAR p[MAX_PATH]; UINT n = GetSystemDirectoryW(p, MAX_PATH);
    lstrcpyW(p + n, L"\\version.dll");
    real_ = LoadLibraryW(p);
    if (!real_) return;
    for (int i = 0; i < 17; i++)
        p_[i] = GetProcAddress(real_, n_[i] ? n_[i] : (LPCSTR)(ULONG_PTR)o_[i]);
}
__attribute__((naked)) void px_1(void) { __asm__ volatile("jmp *%0" :: "m"(p_[0])); }
__attribute__((naked)) void px_2(void) { __asm__ volatile("jmp *%0" :: "m"(p_[1])); }
__attribute__((naked)) void px_3(void) { __asm__ volatile("jmp *%0" :: "m"(p_[2])); }
__attribute__((naked)) void px_4(void) { __asm__ volatile("jmp *%0" :: "m"(p_[3])); }
__attribute__((naked)) void px_5(void) { __asm__ volatile("jmp *%0" :: "m"(p_[4])); }
__attribute__((naked)) void px_6(void) { __asm__ volatile("jmp *%0" :: "m"(p_[5])); }
__attribute__((naked)) void px_7(void) { __asm__ volatile("jmp *%0" :: "m"(p_[6])); }
__attribute__((naked)) void px_8(void) { __asm__ volatile("jmp *%0" :: "m"(p_[7])); }
__attribute__((naked)) void px_9(void) { __asm__ volatile("jmp *%0" :: "m"(p_[8])); }
__attribute__((naked)) void px_10(void) { __asm__ volatile("jmp *%0" :: "m"(p_[9])); }
__attribute__((naked)) void px_11(void) { __asm__ volatile("jmp *%0" :: "m"(p_[10])); }
__attribute__((naked)) void px_12(void) { __asm__ volatile("jmp *%0" :: "m"(p_[11])); }
__attribute__((naked)) void px_13(void) { __asm__ volatile("jmp *%0" :: "m"(p_[12])); }
__attribute__((naked)) void px_14(void) { __asm__ volatile("jmp *%0" :: "m"(p_[13])); }
__attribute__((naked)) void px_15(void) { __asm__ volatile("jmp *%0" :: "m"(p_[14])); }
__attribute__((naked)) void px_16(void) { __asm__ volatile("jmp *%0" :: "m"(p_[15])); }
__attribute__((naked)) void px_17(void) { __asm__ volatile("jmp *%0" :: "m"(p_[16])); }
