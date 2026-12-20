# ツールセットのアセンブリから、埋め込みリソース（.resources）の文字列を取り出す。
# Windows PowerShell 5.1（.NET Framework）で実行する：
#   powershell -NoProfile -ExecutionPolicy Bypass -File ts_extract.ps1 <出力 TSV>
# 出力: assembly<TAB>resource<TAB>key<TAB>value（\t \n \r \\ をエスケープ）
param([string]$Out = "ts_strings.tsv")
$ErrorActionPreference = 'Stop'
$G = 'C:\Program Files (x86)\Steam\steamapps\common\NWN2 Enhanced Edition'
$targets = @(
  'DotNetMagic200564','GlacialTreeList64','NWN2Toolset64','OEIShared64','QWhale.Common64','QWhale.Editor64',
  'QWhale.Syntax64','Sano.PersonalProjects.ColorPicker.Controls64','SourceGrid264','SourceLibrary64'
) | ForEach-Object { Join-Path $G "$_.dll" }
$plugins = Join-Path $G 'nwn2toolset\Plugins64'
if (Test-Path $plugins) { $targets += Get-ChildItem $plugins -Filter *.dll | Select-Object -Expand FullName }

function Esc([string]$s) { $s.Replace('\','\\').Replace("`t",'\t').Replace("`n",'\n').Replace("`r",'\r') }

$lines = New-Object System.Collections.Generic.List[string]
foreach ($p in $targets) {
  if (-not (Test-Path $p)) { Write-Host "なし: $p"; continue }
  try { $asm = [Reflection.Assembly]::ReflectionOnlyLoadFrom($p) } catch { Write-Host "読めない: $p"; continue }
  $an = [IO.Path]::GetFileNameWithoutExtension($p)
  foreach ($rn in $asm.GetManifestResourceNames()) {
    if (-not $rn.EndsWith('.resources')) { continue }
    $st = $asm.GetManifestResourceStream($rn)
    try { $rd = New-Object System.Resources.ResourceReader($st) } catch { continue }
    $en = $rd.GetEnumerator()
    while ($true) {
      try { if (-not $en.MoveNext()) { break } } catch { break }
      $k = [string]$en.Key
      $type = $null; $data = $null
      $rd.GetResourceData($k, [ref]$type, [ref]$data)
      if ($type -ne 'ResourceTypeCode.String') { continue }
      $v = [string]$en.Value
      $lines.Add(($an, $rn, (Esc $k), (Esc $v)) -join "`t")
    }
    $rd.Close()
  }
}
[IO.File]::WriteAllLines($Out, $lines, (New-Object Text.UTF8Encoding($false)))
Write-Host ("{0} 行" -f $lines.Count)
