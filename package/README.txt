Neverwinter Nights 2 EE 日本語化パッチ（非公式） v1.0.0
================================================================

PC 版「Neverwinter Nights 2: Enhanced Edition」（Steam 版）を日本語で遊ぶための非公式パッチです。
本編、Mask of the Betrayer、Storm of Zehir、Mysteries of Westgate、
Uninvited Guests のゲーム内の文章とメニュー、ツールセット（NWN2 Toolset）の
メニューや画面を日本語にします。

このパッチには原作のプログラムや文章のデータは入っていません。入っているのは訳の表
（置き換える場所を探すための、メニューの短い英語の項目名を含みます）だけで、
初めてゲームを起動したときに、ゲームの英語のファイルに訳を当てた日本語のファイルを
nwn2jp\cache に作ります（数秒かかります。ゲームが更新されたときも自動で作り直します）。

ゲームのファイルは書き換えません。ゲームのフォルダに version.dll と nwn2jp フォルダ、
ツールセット用の ja フォルダ（2 か所）を追加するだけで、ゲームが文章を読み込むときに
日本語のものを渡します。
取り除けば元の英語に戻ります。


■ 対応している版
  PC 版「Neverwinter Nights 2: Enhanced Edition」（Steam 版）
  ほかの版（GOG 版、旧版の Neverwinter Nights 2 など）では動作を確認していません。


■ インストール
  1. ゲームを終了しておきます。
  2. zip をすべて展開します（ゲームのフォルダの外のどこでも構いません）。
  3. install.bat をダブルクリックします。
     ゲームのフォルダは Steam の登録情報から自動で探します。
     見つからないときは、nwn2.exe のあるフォルダを画面にドラッグ＆ドロップしてください。
  4. ゲームを起動します。

  手作業で入れるときは、zip の game フォルダの中身（version.dll、nwn2jp、ja、
  nwn2toolset）を、nwn2.exe のあるフォルダにそのままコピーしてください。

  ゲームの言語設定は英語のままで構いません。


■ アンインストール
  uninstall.bat をダブルクリックします。
  ゲームのフォルダから version.dll、nwn2jp フォルダ、このパッチが入れた
  ツールセット用の日本語ファイル（ja と nwn2toolset\Plugins64\ja の *.resources.dll）を削除します。
  ゲームのほかのファイルやセーブデータには触れません。


■ Steam の「ゲームファイルの整合性を確認」について
  このパッチはゲームのファイルを書き換えないので、整合性の確認をしても消されません。
  ゲームが更新されたときも、そのまま使えます（更新で文章が増えた場合、増えた分は英語になります）。


■ 設定（nwn2jp\nwn2jp.ini）
  Enable=0 にすると、パッチを入れたまま英語で遊べます。
  Log=1 にすると、nwn2jp\nwn2jp.log に動作の記録を書き出します（不具合の報告用）。


■ ツールセット（NWN2 Toolset）
  メニュー・ボタン・プロパティの名前と説明などを日本語で表示します。
  Windows の表示言語が日本語のときに日本語になります（ほかの言語の Windows では英語のまま）。
  会話・アイテム名など、TLK から読む文字列も日本語になります。
  ツールセットでは、公式モジュールやキャンペーンの中身は英語のまま開きます
  （日本語化した中身を保存してしまわないため）。
  nwn2jp\nwn2jp.ini で Toolset=0 にすると、ツールセットでは TLK の差し替えをしません。
  メニューも英語に戻したいときは、ja フォルダと nwn2toolset\Plugins64\ja フォルダを消してください。


■ 英語のまま残しているもの
  ・クレジット（制作者の名前の一覧）
  ・Westgate に出てくる「Rabid Dog」という名前
    スクリプトがこの名前で判定しているため、訳すと動作が変わります。
  ・公式モジュールの、マップ上のごく一部の飾りの名前（ゲーム中ほとんど目に入らないもの）
  ・ツールセット（NWN2 Toolset）の一部（スクリプトのエラー文など、プログラムに直接書かれた文字列）


■ ほかの日本語化との併用
  ゲームのフォルダの localization\japanese に別の日本語化が入っていても、このパッチは
  そのファイルを使わず、英語の原文と、このパッチの訳を使います。
  ほかの日本語化を消す必要はありません。


■ 訳について
  訳はすべて英語の原文から新しく作ったものです。訳は Claude（Anthropic の AI）によるものです。
  訳したあと、すべての文を原文と一文ずつ突き合わせて、誤訳・訳抜け・口調・用語のぶれを
  見直しています。
  用語は、PC 版「Neverwinter Nights: Enhanced Edition」の日本語化パッチとそろえています。
  Mask of the Betrayer と Storm of Zehir の時計（時刻と日付の表示）は、
  「昼 8時」「1376年ハマーの月6日」のように日本語の並びで出します
  （時計を作るスクリプトの、文字のつなぎ方だけを実行時に書き換えています）。


■ フォント
  Windows に入っている「BIZ UDP明朝 Medium」（C:\Windows\Fonts\BIZ-UDMinchoM.ttc）を使います。
  Windows 10 以降には最初から入っています。このパッチにはフォントのファイルは入っていません。
  ゲームを起動したとき、パッチがこのフォントを読み、ゲームが使える形にしたものを
  nwn2jp\cache\fonts に作ります（アンインストールで消えます）。

  BIZ UDP明朝 が入っていないとき、または別のフォントを使いたいときは、
  nwn2jp\nwn2jp.ini で次のように指定します。
    FontRegular=フォントのファイル名（例：BIZ-UDGothicR.ttc、YuGothM.ttc、自分で用意した .ttf）
    FontBold=太字用のファイル名（空なら FontRegular と同じ）
    FontFace=TTC（.ttc）の中から使う書体の名前（例：BIZ UDPGothic、Yu Gothic Medium）
  フォントは nwn2jp\fonts、ユーザーのフォントフォルダ、C:\Windows\Fonts の順に探します。
  BIZ UDP明朝 の代わりには、Windows に付いている「BIZ UDPゴシック」（BIZ-UDGothicR.ttc、
  書体名 BIZ UDPGothic）や、SIL Open Font License の「BIZ UDPMincho」「Noto Serif JP」
  （配布元から入手した .ttf を nwn2jp\fonts に置く）が使えます。


■ 配布ページ・不具合の報告
  https://github.com/I-love-rings/NeverwinterNights2EE-JP
  不具合は、上のページの Issues に、ゲームの場面と、できれば
  nwn2jp\nwn2jp.log（Log=1 のとき）を添えて書いてください。


■ 免責
  このパッチは非公式のものです。Beamdog、Obsidian Entertainment、Atari、
  Wizards of the Coast とは関係ありません。
  使用によって生じたいかなる損害についても、作者は責任を負いません。
  自己責任でお使いください。
