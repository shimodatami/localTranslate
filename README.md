# localTranslate

英単語や日本語の短い文を選択して **Ctrl+J**。マウスのそばに訳が出て、そのあとに発音・語源・トリビア・例文が続く、Windows 11 向けの常駐辞書です。翻訳も補足の生成も、PC 上の Ollama で行います。

![localTranslate の実画面。左は break the ice の訳「場を和ませる」と語源・トリビア・例文、右上は直接入力、右下はショートカットと補助モデルの設定](docs/screenshots/break-the-ice.png)

たとえば **break the ice** の訳は「場を和ませる」。語源の欄では人の間の緊張を氷に見立てた比喩を、トリビアの欄では自己紹介のゲームも砕氷船も **icebreaker** と呼ぶことを紹介します。

## 使い方

[セットアップ](#セットアップ)と[ビルド](#ビルド)を済ませて `out/localTranslate.exe` を起動します。

- 翻訳したい語句を選択して **Ctrl+J**。マウス付近で手前に開きます。文字を直接入力して Enter でも翻訳できます。
- スピーカーで英語を再生。重なった四角で訳文をコピー。語源の行を押すと元の英文と訳を切り替えられます。
- 上部をドラッグで移動。Esc／× で非表示。トレイのアイコンを左クリックで再表示、右クリックで終了。
- 右上のスライダー → 現在のキー表示 → 新しい組み合わせを押します。Ctrl または Alt ＋ 英数字か F1〜F11、Shift も追加可。Ctrl+C は不可。競合時は元の割り当てを維持。設定は `%LOCALAPPDATA%\localTranslate\settings.json`。
- 右上のスライダー → **補助モデル**。開くたびに Ollama からインストール済みの生成モデルを取得。選ぶと保存して、表示中の語にも反映します。初期値は `gemma3:4b`。PLaMo、埋め込み専用、クラウド用のモデルは対象外です。候補の表示だけではモデルをロードしません。
- `cypress`、`coffee`、`moon` などでトリビアを試せます。**語源**を押すと Wiktionary の原文、**WordNet のトリビアカード**を押すとその生成に使った語義の原文に切り替わります。もう一度押すと戻ります。長い内容はスクロールできます。

## セットアップ

Windows 11 x64、[.NET 8 Desktop Runtime](https://dotnet.microsoft.com/download/dotnet/8.0)、[Ollama](https://ollama.com/download/windows) が必要です。読み上げには Windows の英語音声を使います。Ollama を起動し、次のコマンドで翻訳モデルと既定の補助モデルを取得してください。

```
ollama pull hf.co/pfnet/plamo-3-translate-2b-GGUF:Q4_K_M
ollama pull gemma3:4b
```

スクリーンショットでは補助モデルに `gemma3:12b` を選択しています。翻訳は補助モデルにかかわらず PLaMo 3 Translate 2B です。

## 翻訳とデータの扱い

翻訳と補足は `127.0.0.1:11434` のみに送信し、外部 API にはフォールバックしません。起動時に PLaMo を予熱。メモリ保持指定は翻訳 30 分、既定の補助モデル 10 分、他の補助モデル 1 分。初回やモデル解放後は読み込みに時間がかかります。アプリ自身は履歴をファイルに記録しません。

英日／日英を文字種で判定。翻訳は UTF-16 で 512 単位まで、補足は 100 単位まで。

- 語源：Wiktionary の語源資料（多義語は語義数を優先、最大 1,600 文字）を使用します。
- トリビア：`clue` や `salary` などの編集済みコラムを優先します。自動生成は語源資料を使わず、WordNet 3.1 の語義をもとに、対象の具体的な特徴や意外な別の意味を紹介します。語源の言い換えなどを検出した場合は、WordNet の語義の機械訳を試し、独立した内容がない場合は省略します。

用法・英語例文・辞書にない IPA も補助モデルが生成。原文と例文の翻訳は PLaMo です。生成内容・訳・発音・語義の選択には誤りがあり得ます。

選択取得は Windows UI Automation 優先、非対応時は Ctrl+C とクリップボードの一時使用・復元を試みます。Windows のクリップボード履歴・同期機能には残る場合があります。端末や一部のエディタ、保護された入力、復元できない形式があるときはコピーを試みない場合があります。取得不能なら貼り付けて Enter。別のアプリに移った場合はフォーカスを奪いません。

## ビルド

GUI は Rust + GPUI、翻訳・音声・Windows 連携は C# です。Rust 1.100.1（MSVC）、Windows SDK、Visual Studio C++ Build Tools、.NET 8 SDK を用意し、リポジトリのルートで実行します。更新時は先にトレイから終了してください。辞書は同梱しているので再生成は不要です。

```powershell
rustup toolchain install 1.100.1 --profile minimal
cargo +1.100.1 build --release --locked --manifest-path gui/Cargo.toml
dotnet publish src -c Release -o out/engine
Copy-Item gui/target/release/localTranslate.exe out/localTranslate.exe
```

起動するのは `out/localTranslate.exe` です。移動するときも `out/engine/TranslateHost.exe` との位置関係を保ってください。

## テスト

```powershell
cargo +1.100.1 test --release --locked --manifest-path gui/Cargo.toml
python tests/dict_test.py
dotnet run --project tests
```

<details>
<summary>実機での結合テストと辞書の再生成</summary>

常駐中のアプリを終了してから、必要なテストだけを実行してください。画面テストは表示倍率やインストール済みモデルの種類・順序に依存します。

```powershell
$env:TMPDIR = $env:TEMP
python tests/bridge.py
python tests/trivia.py out gemma3:12b  # WordNet 語義と語源の分離、原文照合、資料なし
python tests/desktop.py --frame-only out/localTranslate.exe --trivia  # cypress の実画面
python tests/reading.py  # gemma3:4b と Qwen 27B を使用。空き VRAM に注意
python tests/desktop.py --frame-only  # 設定とモデル一覧の表示を確認
python tests/desktop.py
```

`tests/desktop.py` は実デスクトップで専用の Tk 入力欄と実行ファイルを使い、キー入力とウィンドウのキャプチャを行います（Python: pywin32, Pillow）。通常操作と同時に実行しないでください。`tests/desktop.py` と `tests/reading.py` は `LOCALTRANSLATE_PROFILE` で設定を一時フォルダーに分離します（`TMPDIR` を指定）。`LT_CHECK_PREFS=1` は一時的に Ctrl+K へ変更後に戻し、読み上げを再生します。辞書再生成は `uv run --no-project --with duckdb python tools/lexicon.py`。アイコンは `python tools/mark.py`。

</details>

## データおよび利用条件

- トリビア用語義：[WordNet 3.1](https://wordnet.princeton.edu/) Copyright 2011 by Princeton University. All rights reserved. `python tools/wordnet.py` で [辞書アーカイブ](https://wordnetcode.princeton.edu/wn3.1.dict.tar.gz) から語義を抽出・並べ替え。利用条件は [src/wordnet-license.txt](src/wordnet-license.txt) と埋め込み辞書の `LICENSE.txt` に収録。
- 編集済みコラムは Wiktionary と WordNet のほか、`launch window` は [NASA](https://science.nasa.gov/learn/basics-of-space-flight/chapter14-1/)、`a nice distinction` は [OED](https://oed.com/dictionary/nice_adj) の語義を参照。

- [Twilight 5](https://lospec.com/palette-list/twilight-5) by [Star](https://lospec.com/starlane)。
- [PLaMo 3 Translate 2B](https://huggingface.co/pfnet/plamo-3-translate-2b-GGUF) — PLaMo Community License、[Gemma](https://ai.google.dev/gemma/terms) は別途各モデルの利用条件が適用されます。アプリにはモデルを同梱しません。
- 語源・トリビア: [English Wiktionary contributors](https://en.wiktionary.org/) → wiktextract → [jake-anto/wiktionary](https://huggingface.co/datasets/jake-anto/wiktionary) 2026-07-06 dump。英語項目を選択・抽出・短縮し、引用中のメールアドレスと URL 署名を除き、日本語の解説と比較を加えました。語源データとその翻訳・翻案（`src/Stories.cs` の各項目を含む）は [CC BY-SA 4.0](https://creativecommons.org/licenses/by-sa/4.0/)。各語の履歴は `https://en.wiktionary.org/wiki/<word>?action=history` を参照。
- 米語 IPA: [open-dict-data/ipa-dict](https://github.com/open-dict-data/ipa-dict) の en_US より第一候補を抽出。cmudict-ipa、CMUdict に基づきます。ライセンスは `src/*license.txt` 参照。

開発：**shimodatami**。このリポジトリではソースコードと辞書データを公開しています。モデルとビルド済みの実行ファイルは含みません。
