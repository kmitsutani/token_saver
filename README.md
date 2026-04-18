# Claude Token Saver Kit

Claude Code で一般的なタスクを処理するときに、無駄なトークン消費を減らすためのローカルキットです。特にコード調査では、Claude が広く読み回る代わりに Python スクリプトで候補を圧縮し、短い JSON だけを読む運用を優先します。`~/.claude` に直接入れる前の作業場として、このディレクトリ内に `.claude/`、rules、skills、hooks 用 Python スクリプト、サンプル payload をまとめています。

## 構成

- `.claude/settings.json`
  - `UserPromptSubmit`、`PreToolUse`、`Stop`、`SubagentStop` の hooks を登録します。
- `.claude/rules/`
  - 常時効く軽量な運用ルールです。冗長応答、広すぎる探索、無駄な subagent 利用を抑えます。
- `.claude/skills/compact-task`
  - 広い依頼を最小実行ブリーフに圧縮します。
- `.claude/skills/minimal-research`
  - 調査範囲を最小化し、まず Python ヘルパーで入口候補を絞らせます。
- `.claude/skills/entry-finder`
  - 「どこから読めばよいか」を見つけるための skill です。
  - `scripts/context_pack.py`、`scripts/repo_map.py`、`scripts/symbol_skim.py` を内包します。
  - `examples/sample-output.md` に期待する JSON 形状を置いています。
- `.claude/skills/handoff-brief`
  - 次ターンや別 agent への handoff を短くします。
- `.claude/skills/review-compress`
  - 長いレビューやログを findings 中心に圧縮します。
- `tools/prompt_guard.py`
  - 長文化しやすい依頼を検出し、短く処理する system message を追加します。
- `tools/tool_guard.py`
  - Bash の広い探索コマンドを止め、Python スクリプトへの置き換えを促します。
- `tools/stop_formatter.py`
  - 最終応答と subagent 応答を短く締める system message を追加します。
- `examples/hooks/*.json`
  - hook スクリプトのローカル検証用サンプルです。
- `examples/research/*.json`
  - コード調査圧縮スクリプトのローカル検証用サンプルです。

## ねらい

このキットは次を防ぐことを目的にしています。

- 依頼の言い換えや背景説明の繰り返し
- 広すぎる `find` / `grep -R` / `ls -R` / `tree` による探索
- コード調査のたびに repo 全体を人力でなめること
- 大量ログや差分のそのまま貼り付け
- subagent の長い戻り値
- 仕上げ段階での不要な長文まとめ

中庸設定なので、通常作業を止めすぎず、浪費しやすいケースだけを主に抑えます。

## コード調査の基本フロー

リポジトリ調査では次の順で進める想定です。

1. `python3 .claude/skills/entry-finder/scripts/context_pack.py --task "<task>" --json`
2. 必要なら `python3 .claude/skills/entry-finder/scripts/repo_map.py --json`
3. シンボルが分かっていれば `python3 .claude/skills/entry-finder/scripts/symbol_skim.py --symbol "<symbol>" --json`
4. 返ってきた `next_reads` 上位 1-3 件だけを Claude が読む

これにより、広い `find` や総当たりの `rg` を減らし、Claude が読むトークン量をかなり絞れます。

## ローカルでの試し方

このディレクトリで次を実行します。

```bash
python3 .claude/skills/entry-finder/scripts/repo_map.py --json
python3 .claude/skills/entry-finder/scripts/context_pack.py --task "hook entry points" --json
python3 .claude/skills/entry-finder/scripts/symbol_skim.py --symbol build_prompt_guidance --json
python3 tools/prompt_guard.py < examples/hooks/user_prompt_long.json
python3 tools/tool_guard.py < examples/hooks/pretool_broad_scan.json
python3 tools/tool_guard.py < examples/hooks/pretool_targeted.json
python3 tools/stop_formatter.py < examples/hooks/stop.json
```

期待される挙動:

- `entry-finder/scripts/repo_map.py` は主要ディレクトリと入口候補を返します。
- `entry-finder/scripts/context_pack.py` はタスクに対する候補ファイル上位と `next_reads` を返します。
- `entry-finder/scripts/symbol_skim.py` は定義候補と参照候補を返します。
- `prompt_guard.py` は `systemMessage` を返します。
- `tool_guard.py` は広い探索に対して deny を返します。
- `tool_guard.py` は限定的な `rg` には何も返さず終了します。
- `stop_formatter.py` は簡潔な締め方を指示する `systemMessage` を返します。

## Claude Code で使う方法

このディレクトリは staging 用です。実運用では以下のいずれかを行います。

1. この `.claude/` を対象プロジェクトへコピーする。
2. 個人用にしたい場合だけ `~/.claude/` へ内容を移す。

`settings.json` は `python3 "$CLAUDE_PROJECT_DIR"/tools/...` を参照しているため、そのまま使う場合は `tools/` も同じプロジェクト直下に置いてください。

## 調整ポイント

- プロンプト検出しきい値は `tools/hooklib.py` の `MAX_PROMPT_CHARS`、`MAX_PROMPT_LINES`、`PROMPT_RED_FLAGS` で調整できます。
- Bash の検出ルールは `WIDE_BASH_PATTERNS` にあります。
- 最終応答の長さ制約は `MAX_OUTPUT_LINES` と `MAX_SUBAGENT_OUTPUT_LINES` で調整できます。
- コード調査の入口候補スコアリングは `.claude/skills/entry-finder/scripts/repo_helpers.py` の `ENTRYPOINT_TOKENS` と `candidate_reasons` で調整できます。

## 参考

- Claude Code Skills docs: https://code.claude.com/docs/ja/skills
- Claude Code Hooks docs: https://code.claude.com/docs/ja/hooks
