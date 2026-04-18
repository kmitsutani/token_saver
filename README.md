# token-saver

Claude Code のトークン消費を抑えるための APM パッケージです。

「広すぎる調査」「冗長な応答」「不要な subagent 呼び出し」といった消費パターンを、常時有効なルール・スキル・フック の 3 層で抑制します。通常の作業を止めすぎないよう、浪費しやすいケースに絞って介入します。

## 何が入っているか

| 種別 | 内容 |
|------|------|
| **Instructions** (常時有効) | トークン節約ルール、subagent 使用基準 |
| **Skills** | `compact-task` / `entry-finder` / `handoff-brief` / `minimal-research` / `review-compress` |
| **Hook scripts** | `prompt_guard` / `tool_guard` / `stop_formatter` (Python) |

### Instructions

- **token-discipline** — 最短回答の優先、ツール出力の要約、不要な追記の禁止など
- **subagent-economy** — subagent を生む基準と、呼び出し前後の作業分担ルール

### Skills

- **compact-task** — 曖昧な依頼を「目標 / 制約 / 完了条件 / 最初のアクション」の 8 行ブリーフに圧縮
- **entry-finder** — リポジトリ調査の入口ファイルを Python ヘルパーで絞り込み、広い `find` / `grep -R` を回避
- **handoff-brief** — 次ターンや別エージェントへの引き継ぎを 120 語以内に圧縮
- **minimal-research** — 調査計画を「仮説 / 最小チェック / 停止条件」の 10 行に収める
- **review-compress** — レビュー・ログ・差分を重大度順の 5 件以内の findings に要約

### Hook scripts

Claude Code の lifecycle フックとして動作する Python スクリプトです。

- **prompt_guard** (`UserPromptSubmit`) — 長文化しやすいプロンプトを検出し、短く処理するよう system message を注入
- **tool_guard** (`PreToolUse`) — `find -type f` / `grep -R` 等の広い Bash 探索を deny し、Python ヘルパーへの切り替えを促す
- **stop_formatter** (`Stop` / `SubagentStop`) — 最終応答と subagent 応答を簡潔に締めるよう system message を注入

## インストール

### APM (推奨 — instructions と skills のみ)

```bash
apm install kmitsutani/token_saver
```

**カバー範囲:** `.apm/instructions/` と `.apm/skills/` がプロジェクトの `.claude/` に展開されます。

**カバー外:** hook scripts は APM がネイティブ対応していないため自動登録されません。hooks も使う場合は下記の `deploy.py` を追加で実行してください。

---

### deploy.py (instructions + skills + hooks をまとめてインストール)

`~/.claude/` にグローバルインストールします。すべての Claude Code プロジェクトで有効になります。

```bash
git clone https://github.com/kmitsutani/token_saver.git
cd token_saver
python3 deploy.py
```

既存の `~/.claude/settings.json` とはディープマージされます（上書きではありません）。

dry-run で変更内容を確認してから実行することを推奨します。

```bash
python3 deploy.py --dry-run
```

**デプロイ先:**

| ソース | デプロイ先 |
|--------|-----------|
| `.apm/instructions/` | `~/.claude/instructions/` |
| `.apm/skills/` | `~/.claude/skills/` |
| `.apm/hooks/` | `~/.claude/tools/` |
| `.claude/settings.json` | `~/.claude/settings.json` (マージ) |

---

### プロジェクト単位で使う

このリポジトリをそのままプロジェクトディレクトリに置くと、`.claude/settings.json` が自動的に読み込まれ、hooks が有効になります。instructions と skills は `apm install` または手動コピーで追加してください。

## コード調査フロー (entry-finder)

リポジトリ調査では広い探索より Python ヘルパーを先に使います。

```bash
# タスクに関連するファイル候補を取得
python3 .claude/skills/entry-finder/scripts/context_pack.py --task "<task>" --json

# リポジトリの全体マップ
python3 .claude/skills/entry-finder/scripts/repo_map.py --json

# 特定シンボルの定義・参照を検索
python3 .claude/skills/entry-finder/scripts/symbol_skim.py --symbol "<symbol>" --json
```

返ってきた `next_reads` の上位 1〜3 件だけを Claude が読むことで、読み込みトークンを大幅に削減できます。

## 動作確認

hook スクリプト単体のテスト:

```bash
python3 .apm/hooks/prompt_guard.py < .claude/hooks/user_prompt_long.json
python3 .apm/hooks/tool_guard.py   < .claude/hooks/pretool_broad_scan.json
python3 .apm/hooks/tool_guard.py   < .claude/hooks/pretool_targeted.json
python3 .apm/hooks/stop_formatter.py < .claude/hooks/stop.json
```

期待する結果:
- `prompt_guard.py` → `systemMessage` を返す
- `tool_guard.py` (広い探索) → `deny` を返す
- `tool_guard.py` (限定的な `rg`) → 何も返さず終了
- `stop_formatter.py` → 簡潔な締め方を指示する `systemMessage` を返す

## 調整

しきい値やルールは `.apm/hooks/hooklib.py` で変更できます。

| 定数 | 用途 |
|------|------|
| `MAX_PROMPT_CHARS` / `MAX_PROMPT_LINES` | prompt_guard の検出しきい値 |
| `PROMPT_RED_FLAGS` | 長文化しやすいキーワードパターン |
| `WIDE_BASH_PATTERNS` | tool_guard がブロックする Bash パターン |
| `MAX_OUTPUT_LINES` / `MAX_SUBAGENT_OUTPUT_LINES` | stop_formatter の行数制限 |

entry-finder のスコアリングは `.apm/skills/entry-finder/scripts/repo_helpers.py` の `ENTRYPOINT_TOKENS` と `candidate_reasons` で調整できます。

## 参考

- [Claude Code Hooks](https://docs.anthropic.com/ja/docs/claude-code/hooks)
- [Claude Code Skills](https://docs.anthropic.com/ja/docs/claude-code/skills)
- [Microsoft APM](https://github.com/microsoft/apm)
