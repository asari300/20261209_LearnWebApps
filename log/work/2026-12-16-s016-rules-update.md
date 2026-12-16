# S016 rules-update（2026-12-16）

ユーザーの決定（2026-12-16）を、規則とプランに反映した。スーパーバイザーが直接行った（文書だけの数行の変更のため）。

## 変えたもの

- `CLAUDE.md`: 取り込んだ worktree とブランチはそのつど片づける（確認は要らない）。セッション記録はコミットも push もしない。
- `.claude/skills/finish-session/SKILL.md`: 付録から、記録を `log/sessions/` に写してコミットする手順を外した。片づけの行を直した。
- `doc/plan/README.md`: 7.8 を足した（記録は push しない、片づけ、exam は非公開、第 4 章 4.4・4.5 の外部への通信の範囲）。8.1 の問いを 1 つ消した。
- `.gitignore`: `log/sessions/` を足した。

## 数字

- 変えたファイル 4、足したファイル 1（この記録）
- 片づけた worktree とブランチ 14（s002〜s015）
- `mise run check`: 通った
