# 本物のシステム DLL のエクスポートから、転送スタブ（C）と .def を生成する。
# 使い方: python gen_proxy.py version  -> src/proxy_version.c, src/version.def
import sys, os, pefile

name = sys.argv[1]
root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
pe = pefile.PE(os.path.join(os.environ['SystemRoot'], 'System32', name + '.dll'))
syms = [(e.ordinal, e.name.decode() if e.name else None) for e in pe.DIRECTORY_ENTRY_EXPORT.symbols]

c = ['/* 自動生成: tools/gen_proxy.py %s */' % name,
     '#include <windows.h>',
     'static FARPROC p_[%d];' % len(syms),
     'static const char *n_[%d] = {%s};' % (len(syms), ', '.join('"%s"' % n if n else 'NULL' for _, n in syms)),
     'static const WORD o_[%d] = {%s};' % (len(syms), ', '.join(str(o) for o, _ in syms)),
     'static HMODULE real_;',
     'void proxy_init(void) {',
     '    WCHAR p[MAX_PATH]; UINT n = GetSystemDirectoryW(p, MAX_PATH);',
     '    lstrcpyW(p + n, L"\\\\%s.dll");' % name,
     '    real_ = LoadLibraryW(p);',
     '    if (!real_) return;',
     '    for (int i = 0; i < %d; i++)' % len(syms),
     '        p_[i] = GetProcAddress(real_, n_[i] ? n_[i] : (LPCSTR)(ULONG_PTR)o_[i]);',
     '}']
d = ['LIBRARY %s' % name, 'EXPORTS']
for i, (o, n) in enumerate(syms):
    fn = 'px_%d' % o
    c.append('__attribute__((naked)) void %s(void) { __asm__ volatile("jmp *%%0" :: "m"(p_[%d])); }' % (fn, i))
    d.append('    %s=%s @%d' % (n, fn, o) if n else '    %s @%d NONAME' % (fn, o))
open(os.path.join(root, 'src', 'proxy_%s.c' % name), 'w', encoding='utf-8', newline='\n').write('\n'.join(c) + '\n')
open(os.path.join(root, 'src', '%s.def' % name), 'w', encoding='utf-8', newline='\n').write('\n'.join(d) + '\n')
print(len(syms), 'exports')
