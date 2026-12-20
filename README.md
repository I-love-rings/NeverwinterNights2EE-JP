# Neverwinter Nights 2 EE 日本語化パッチ（非公式）

PC 版「Neverwinter Nights 2: Enhanced Edition」（Steam 版）を日本語で遊べるようにする非公式パッチと、そのソース・訳ファイルです。
本編、拡張「Mask of the Betrayer」「Storm of Zehir」、「Mysteries of Westgate」「Uninvited Guests」の会話・日誌・アイテム・呪文・メニューなどの文章と、ツールセット（NWN2 Toolset）のメニューや画面を日本語で表示します。音声は英語のままです。

- 配布物: [Releases](https://github.com/I-love-rings/NeverwinterNights2EE-JP/releases) の zip
- 利用者向けの説明: [package/README.txt](package/README.txt)（配布 zip の README.txt の元）

## 使い方（要約）

1. ゲームを終了し、zip を展開する
2. `install.bat` を実行する（ゲームのフォルダは Steam の登録情報から探す。見つからないときは `nwn2.exe` のあるフォルダをドラッグ＆ドロップする）
3. いつもどおりゲームを起動する

外すときは `uninstall.bat` を実行します。パッチが置いたファイルだけを消します。ゲームのファイルは書き換えません。

## しくみ

| 項目 | 内容 |
|---|---|
| 注入 | `version.dll` のプロキシ（64bit。本物の `version.dll` の 17 個のエクスポートを全部転送する）が、`nwn2.exe` とツールセットのファイルを開く処理（CreateFile・FindFirstFile など）をフックする |
| 文章 | ゲームが `dialog.tlk`・`dialogee.tlk` などを開くとき、お使いの英語のファイルに訳を当てた日本語のファイルを `nwn2jp\cache\` に作って渡す。ゲームが更新されたら作り直す |
| モジュールの文 | モジュール・キャンペーン・作成済みキャラクターに埋め込まれた文（地名・人名など）は、GFF のフィールドごとに訳を当てたファイルを同じように作って渡す。仲間の使い魔の名前（`data\templates*.zip` の中の元データ）は、zip の該当する項目だけを書き換えた zip を作って渡す |
| メニュー | UI の XML の文字列を置き換える。日本語で入りきらない見出しは、幅を文字に合わせる指定に変える |
| 時計 | Mask of the Betrayer・Storm of Zehir の時計の文字列を組み立てるスクリプト（.ncs）の、文字のつなぎ方だけを書き換え、「昼 8時」「1376年ハマーの月6日」の並びにする。元のバイトが合わないときは書き換えない |
| 文字 | Windows に入っている BIZ UDP明朝 Medium（`C:\Windows\Fonts\BIZ-UDMinchoM.ttc`）を実行時に読み、ゲームが使える形にして `nwn2jp\cache\fonts\` に置く。このとき字ごとのヒンティングを止める（ゲームの描き方では、大きさによって「ロ」の上の横線などが消えるため。`nwn2jp.ini` の `Hinting=1` で戻せる）。配布物にフォントは入れない |
| ツールセット | 日本語のサテライトアセンブリ（`ja\*.resources.dll`）で、Windows の表示言語が日本語のときにメニューなどを日本語にする |
| 配布 | 配布物に原作のプログラムや文章のデータは入れない。入れるのは訳の表と、置き換える場所を探すためのメニューの短い英語の項目名だけ |

訳はすべて英語の原文から新しく作り、すべての文を原文と一文ずつ突き合わせて見直しました。用語は、同じ作者の「Neverwinter Nights: Enhanced Edition 日本語化パッチ」とそろえています。訳は Claude（Anthropic の AI）によるものです。

## フォルダ構成

```
src/
  nwn2jp.c                パッチ本体（フック・訳の当て方・フォント・時計のスクリプトの書き換え）
  proxy_version.c / version.def   本物の version.dll への転送（tools/gen_proxy.py で生成）
  version.rc              VERSIONINFO
build.bat                 version.dll のビルド
package/
  README.txt              配布 zip の README.txt の元
  install.bat / uninstall.bat   入れる・外すバッチ（tools/make_bats.py で生成。Shift_JIS・CRLF）
build/nwn2jp/
  tlk.tsv                 TLK の訳（対象<TAB>strref<TAB>訳）
  gff.tsv                 モジュールなどに埋め込まれた文の訳（対象<TAB>リソース<TAB>フィールド<TAB>訳）
  ncs.tsv                 時計のスクリプトの書き換え（対象<TAB>位置<TAB>元<TAB>新。16 進）
text/
  ui.tsv                  UI の XML の置換表（対象<TAB>原文<TAB>訳文）
  用語集_NWN2.tsv          訳語の一覧
  文体ガイド.md             表記・記号・口調の決まり
work/
  ts_build.tsv            ツールセットの訳（アセンブリ<TAB>リソース<TAB>キー<TAB>訳）
tools/
  tlk.py / gff.py / erf.py / twoda.py   ゲームのファイル（TLK・GFF・ERF/MOD・2DA）の読み書き
  build_tlk.py / build_gff.py           訳から build/nwn2jp/*.tsv を作る
  make_ui_rules.py / make_ncs.py        text/ui.tsv・build/nwn2jp/ncs.tsv を作る
  ncs_dis.py / ncs_clock_sim.py         NCS の逆アセンブル・時計の文字列の確かめ
  ts_*.py / ts_*.ps1                    ツールセットのサテライトアセンブリを作る
  gen_proxy.py / make_bats.py / make_package.py   転送表・バッチ・配布物を作る
  そのほか                              翻訳・見直しの作業用（英語の原文を含む作業ファイルは公開していません）
```

## ビルド手順

Windows で、Python 3.12 と、その `ziglang`・`pefile` パッケージを使います。

```
build.bat
pwsh -NoProfile -File tools/ts_build.ps1 work/ts_build.tsv build/toolset
python tools/make_package.py
```

2 行目はツールセットのサテライトアセンブリ（`build/toolset/`）を作ります。PowerShell 7 と .NET Framework の ilasm を使い、Steam の既定の場所にあるゲームのフォルダから親アセンブリの版と公開キーを読みます。

`build/nwn2jp/*.tsv` と `text/ui.tsv` は公開しているものをそのまま使えます。作り直すツール（`build_tlk.py` など）は、英語の原文を含む作業ファイル（公開していません）を読みます。

## ライセンス

ソースと訳ファイルは MIT License です（[LICENSE](LICENSE)）。

非公式のパッチです。Beamdog、Obsidian Entertainment、Atari、Wizards of the Coast とは関係ありません。利用は自己責任でお願いします。
