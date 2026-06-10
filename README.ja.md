# tts-video-pipeline

[![CI](https://github.com/0xkaz/tts-video-pipeline/actions/workflows/ci.yml/badge.svg)](https://github.com/0xkaz/tts-video-pipeline/actions/workflows/ci.yml)

Markdown / テキスト記事を、ナレーション付き動画に変換するパイプライン(テキスト → 音声 → 動画、任意で配信まで)。
**ローカルファースト:既定はオンデバイス実行で API キー不要**(Kokoro TTS + ffmpeg)。クラウド音声と YouTube 配信はオプトインのプラグインです。

小さなプラグイン型パイプラインです。

1. **テキスト整形** — Markdown / プレーンテキストから読み上げ用テキストを生成(記法除去・長文分割)。
2. **音声合成(TTS)** — プラガブルなプロバイダ。既定は **Kokoro(ローカル、API キー不要)**、任意で ElevenLabs / Gemini。
3. **動画生成** — ffmpeg で背景画像(または生成した単色背景)+ タイトルを焼き込み。
4. **(任意)配信** — YouTube アップロードと任意のプレイリスト追加を別プラグインとして提供。

> ステータス: alpha — コアのテキスト→音声→動画パイプライン(ローカル Kokoro)は
> 実装済みで `make demo` により end-to-end 動作確認済み。クラウド TTS と YouTube
> プラグインは任意。設計は `docs/architecture.md` 参照。

## 仕組み

```mermaid
flowchart LR
    A[Markdown / text] --> B[prepare<br/>strip + chunk]
    B --> C{TTS provider}
    C --> D[kokoro<br/>local, default]
    C --> E[elevenlabs<br/>cloud]
    C --> F[gemini<br/>cloud]
    E -. fallback .-> D
    F -. fallback .-> D
    D --> G[concat audio<br/>ffmpeg]
    E --> G
    F --> G
    G --> H[render video<br/>ffmpeg: bg + title]
    H --> I[(MP4)]
    I -.->|--publish youtube| J[YouTube<br/>upload + playlist]
```

既定経路(kokoro → ffmpeg)は API キーなしでローカル実行できます。クラウド
プロバイダと YouTube 配信は任意で、クラウドプロバイダが失敗した場合は
ローカル Kokoro へ自動フォールバックします。

## クイックスタート

**前提:** Python 3.10+ と [ffmpeg](https://ffmpeg.org/)(`PATH` 上)。

```bash
# macOS
brew install ffmpeg
# Debian / Ubuntu
sudo apt-get install -y ffmpeg
```

```bash
make install
make demo                          # sample_input/article.md → output/article.mp4(Kokoro / キー不要)
make demo INPUT=path/to/post.md    # 任意の Markdown / テキストを変換
```

既定の demo は同梱の `article.md` を 1280×720 H.264 + AAC の MP4 にレンダリング
します(キー・アカウント不要)。`INPUT=path/to/file` で任意のファイルを指定でき、
出力名は入力ファイル名から決まります。

## CLI オプション

```
ttsvp render <input...> [options]
```

| オプション | 既定値 | 説明 |
|---|---|---|
| `--out PATH` | `output` | 出力ファイル、または一括処理用の出力ディレクトリ。 |
| `--provider NAME` | `kokoro` | `kokoro`(ローカル)、`elevenlabs`、`gemini`。 |
| `--title TEXT` | ファイル名から生成 | 画面に表示するタイトル(単一入力時)。 |
| `--heading TEXT` | — | タイトルの上に表示する見出し。 |
| `--bg-image PATH` | 単色背景 | 生成した単色背景の代わりに使う背景画像。 |
| `--no-fallback` | off | ローカル Kokoro への自動フォールバックを無効化。 |
| `--keep-audio` | off | 中間生成されたナレーション MP3 を残す。 |
| `--publish youtube` | off | YouTube プラグインで公開する。 |
| `--privacy LEVEL` | `unlisted` | `public` / `unlisted` / `private`。 |
| `--playlist ID` | — | アップロード後に追加するプレイリスト ID。 |
| `--dry-run` / `--force` | off | 実行計画の表示 / 既存動画の上書き。 |

入力にディレクトリを渡すと、その中の Markdown / テキストファイルを一括でレンダリングします。

## 任意: クラウド TTS プロバイダ

ElevenLabs と Gemini は任意のクラウドプロバイダです。使う場合は cloud extra を
インストールし、プロバイダごとの環境変数を設定してから選択します。

```bash
pip install -e ".[cloud]"
export ELEVENLABS_API_KEY=...
export ELEVENLABS_VOICE_ID=...
ttsvp render article.md --provider elevenlabs --out output

export GEMINI_API_KEY=...
ttsvp render article.md --provider gemini --out output
```

`--no-fallback` を指定していない場合、クラウドプロバイダが失敗するとローカル
Kokoro で再試行します。

## 見どころ

- **ローカルファースト、API キー不要** — 既定経路は Kokoro で音声合成し、
  ffmpeg で動画を生成します。アカウント不要、従量課金なし、音声をクラウドに
  送信しません(Kokoro モデルは初回実行時に取得されます)。
- **プロバイダ抽象化** — ローカル / クラウド TTS を共通 IF の裏に置き、
  クラウドプロバイダ失敗時はローカルへ自動フォールバックします。
- **冪等な CLI** — `--dry-run`、`--force`、既存出力のスキップ、
  ディレクトリ一括処理に対応しています。

## 任意: YouTube に公開

YouTube Data API v3 でレンダリング済み動画をアップロードします(OAuth desktop
flow、resumable upload、任意のプレイリスト追加)。

```bash
pip install -e ".[youtube]"
export TTSVP_YT_CLIENT_SECRETS=client_secrets.json   # Google Cloud の OAuth desktop app
export TTSVP_YT_TOKEN=youtube_token.json             # 初回実行時に作成
ttsvp render article.md --out output/article.mp4 \
  --provider kokoro --publish youtube --privacy unlisted --playlist <PLAYLIST_ID>
```

認証情報はソースから読みません。上記の環境変数、または明示的に渡したパスからのみ読みます。
これらのファイルは gitignore 済みです。

## ドキュメント

- [docs/architecture.md](docs/architecture.md)
- [docs/agent-workflow.md](docs/agent-workflow.md)
- [README.md](README.md)

## ライセンス

MIT([LICENSE](LICENSE) 参照)。
