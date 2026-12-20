# ツールセットの日本語サテライトアセンブリ（ja\<アセンブリ名>.resources.dll）を作る。PowerShell 7 で実行する：
#   pwsh -NoProfile -File ts_build.ps1 <ts_build.tsv> <出力フォルダ>
# 出力フォルダの下に ja\ と nwn2toolset\Plugins64\ja\ を作る。
# 組み立て：ResourceWriter で .resources → ilasm（署名なし）→ ts_sign.py で親と同じ公開キーの遅延署名の形にする。
# 親アセンブリと同じ名前・版・公開キーなので、.NET の厳密名の検証省略（完全信頼）で読み込まれる。
param([string]$Table, [string]$OutDir)
$ErrorActionPreference = 'Stop'
$G = 'C:\Program Files (x86)\Steam\steamapps\common\NWN2 Enhanced Edition'
$ilasm = Join-Path $env:WINDIR 'Microsoft.NET\Framework64\v4.0.30319\ilasm.exe'
$tools = $PSScriptRoot
$OutDir = [IO.Path]::GetFullPath($OutDir)
$tmp = Join-Path $OutDir '_tmp'
if (Test-Path $tmp) { Remove-Item $tmp -Recurse -Force }
New-Item -ItemType Directory -Force $tmp | Out-Null

function Unesc([string]$s) {
  [regex]::Replace($s, '\\([tnr\\])', { param($m) switch ($m.Groups[1].Value) { 't' { "`t" } 'n' { "`n" } 'r' { "`r" } default { '\' } } })
}
function Hex([byte[]]$b) { ($b | ForEach-Object { $_.ToString('X2') }) -join ' ' }

# アセンブリ → リソース → キー → 訳
$data = @{}
foreach ($line in [IO.File]::ReadAllLines($Table, [Text.Encoding]::UTF8)) {
  if (-not $line) { continue }
  $c = $line.Split("`t")
  $asm = $c[0]; $res = $c[1]
  if (-not $data.ContainsKey($asm)) { $data[$asm] = @{} }
  if (-not $data[$asm].ContainsKey($res)) { $data[$asm][$res] = [Collections.Generic.Dictionary[string, string]]::new() }
  $data[$asm][$res][(Unesc $c[2])] = (Unesc $c[3])
}

$mark = Hex ([byte[]](@(0xA5, 0x5A) * 64))
$count = 0
foreach ($asm in $data.Keys) {
  $parent = Join-Path $G "$asm.dll"; $sub = 'ja'
  if (-not (Test-Path $parent)) { $parent = Join-Path $G "nwn2toolset\Plugins64\$asm.dll"; $sub = 'nwn2toolset\Plugins64\ja' }
  if (-not (Test-Path $parent)) { Write-Host "親が見つからない: $asm"; continue }
  $an = [Reflection.AssemblyName]::GetAssemblyName($parent)
  $v = $an.Version
  $work = Join-Path $tmp $asm
  New-Item -ItemType Directory -Force $work | Out-Null
  $mres = ''
  foreach ($res in $data[$asm].Keys) {
    $name = $res.Substring(0, $res.Length - '.resources'.Length) + '.ja.resources'
    $w = [Resources.ResourceWriter]::new((Join-Path $work $name))
    foreach ($kv in $data[$asm][$res].GetEnumerator()) { $w.AddResource($kv.Key, $kv.Value) }
    $w.Generate(); $w.Close()
    $mres += ".mresource public '$name' { }`r`n"
  }
  $pk = $an.GetPublicKey()
  $ext = ''
  if ($pk -and $pk.Length) { $ext = ".assembly extern '$asm' { .publickey = ($(Hex $pk)) .ver $($v.Major):$($v.Minor):$($v.Build):$($v.Revision) }" }
  $il = @"
.assembly extern mscorlib { .publickeytoken = (B7 7A 5C 56 19 34 E0 89) .ver 4:0:0:0 }
$ext
.assembly '$asm.resources' {
  .hash algorithm 0x00008004
  .ver $($v.Major):$($v.Minor):$($v.Build):$($v.Revision)
  .locale "ja"
}
.module '$asm.resources.dll'
.data cil SNS = bytearray ($mark)
.field private static int32 '<sns>' at SNS
$mres
"@
  [IO.File]::WriteAllText((Join-Path $work 'a.il'), $il, [Text.UTF8Encoding]::new($true))
  $fv = "$($v.Major),$($v.Minor),$($v.Build),$($v.Revision)"; $fs = $v.ToString()
  $rc = @"
1 VERSIONINFO
FILEVERSION $fv
PRODUCTVERSION $fv
FILEOS 0x40004
FILETYPE 0x2
BEGIN
  BLOCK "StringFileInfo"
  BEGIN
    BLOCK "041104B0"
    BEGIN
      VALUE "CompanyName", "NWN2 EE JP patch\0"
      VALUE "FileDescription", "$asm Japanese resources (NWN2 EE Japanese patch)\0"
      VALUE "FileVersion", "$fs\0"
      VALUE "InternalName", "$asm.resources.dll\0"
      VALUE "OriginalFilename", "$asm.resources.dll\0"
      VALUE "ProductName", "NWN2 EE Japanese patch\0"
      VALUE "ProductVersion", "$fs\0"
      VALUE "LegalCopyright", "Translation patch. No game data included.\0"
    END
  END
  BLOCK "VarFileInfo"
  BEGIN
    VALUE "Translation", 0x0411, 1200
  END
END
"@
  [IO.File]::WriteAllText((Join-Path $work 'v.rc'), $rc, [Text.UTF8Encoding]::new($false))
  Push-Location $work
  try {
    & python -m ziglang rc -fo v.res v.rc
    if ($LASTEXITCODE -ne 0) { throw "rc に失敗: $asm" }
    & $ilasm /nologo /quiet /dll /resource=v.res "/output=$asm.resources.dll" a.il
    if ($LASTEXITCODE -ne 0) { throw "ilasm に失敗: $asm" }
    if ($pk -and $pk.Length) {
      & python (Join-Path $tools 'ts_sign.py') "$asm.resources.dll" $asm
      if ($LASTEXITCODE -ne 0) { throw "公開キーの書き込みに失敗: $asm" }
    }
  } finally { Pop-Location }
  $dst = Join-Path $OutDir $sub
  New-Item -ItemType Directory -Force $dst | Out-Null
  Copy-Item (Join-Path $work "$asm.resources.dll") $dst -Force
  $count++
}
Remove-Item $tmp -Recurse -Force
Write-Host ("{0} 個のサテライトアセンブリを作った" -f $count)
