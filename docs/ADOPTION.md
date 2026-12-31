# 導入手順

**前提：既存のリポジトリは 1 行も壊しません。**
やることは `work.toml` を 1 枚置くことと、hook を 1 本入れることだけです。
合わなければ `work.toml` を消せば元に戻ります。

`enforcement = "warn"` の間も、**`kernel` と宣言したパスへの AI の書き込みだけは
止まります**（憲法 §6-1 が enforcement に条件を付けずに禁じているため。
`hooks/claude_guard.py` がその1点だけ warn に従いません）。この手順では `kernel` を
空で始めるので、Day 3 まで実際に止まるものはありません。

以下、パスは `<repos>` 前提です。

---

## Day 0 — 実測する（15分・書き込みなし）

まだ何も置きません。まず今どうなっているかを見ます。

```bash
cd <repos>/work-os

# 1. 全リポジトリの棚卸し（どのドメインに何本あるか）
# 標準出力に出る。手元の産物なので commit しない
python3 engine/registry.py <repos> > /tmp/repos.toml
less /tmp/repos.toml

# 2. marketing ドメインの共通性・変動点・複製世代を実測
python3 engine/scan.py <repos> --group <domain-prefix>
```

`scan` の「世代の検出」で、**版数が社数よりずっと少ない**ものが出てきます。
その差は顧客要件ではなく複製時期の差なので、統合コストは見た目より低い、という判断ができます。

---

## Day 1 — 中央に宣言を置く（30分）

まずドメインの中央リポジトリだけ。クライアントリポには触れません。

```bash
cd <repos>/work-os

# ドメインリポジトリとして宣言する
python3 engine/adopt.py <repos>/<a-domain-repo>        # 内容を確認
python3 engine/adopt.py <repos>/<a-domain-repo> --write

# capabilities.toml の草案を実測から生成する
python3 engine/scan.py <repos> --group <domain-prefix> --emit \
  > <repos>/<a-domain-repo>/capabilities.toml
```

ここで **手を入れるのは 1 か所だけ**です。生成された `capabilities.toml` を開いて、
各 capability の `layer` を上から見ていき、
**「壊れると他のリポジトリが壊れるか？」に Yes と答えられないものを `kernel` から降ろします。**

降ろす先の目安：

| 迷ったら | 層 |
|---|---|
| 他リポが壊れる | `kernel` |
| 中央が配りたいが、外れてもよい | `golden_path` |
| コードを書かずに変えたい | `config` |
| そのリポだけで足したもの | `extension` |

終わったら検証します。

```bash
python3 engine/validate.py <repos>/<a-domain-repo>
```

人が読む一覧は `capabilities.toml` をそのまま読みます。

---

## Day 2 — クライアントリポに宣言を配る（20分）

13 本まとめて置けます。生成されるのは `work.toml` 1 枚だけです。

```bash
cd <repos>/work-os

# まず表示して確認（--write なし）
python3 engine/adopt.py <repos> --group <domain-prefix>

# よければ書き込む
python3 engine/adopt.py <repos> --group <domain-prefix> \
  --domain-repo <a-domain-repo> --write

# 全部まとめて検証
python3 engine/validate.py <repos>/<a-domain-repo>-*
```

この時点では警告が大量に出ます。**それが正常です。**
警告は「宣言と実態がずれている箇所の一覧」であって、直す義務はまだありません。

---

## Day 3 — AI に守らせる（10分・ここが本題）

人間が気をつけるのではなく、書き込みの瞬間に止めます。

```bash
cd <repos>/work-os
bash hooks/install.sh <repos>/<a-repo>
```

`.claude/settings.json` が既にあるリポジトリでは、貼り付ける JSON が表示されるので手でマージしてください。

```json
{
  "hooks": {
    "PreToolUse": [
      {
        "matcher": "Edit|Write|MultiEdit|NotebookEdit",
        "hooks": [
          { "type": "command",
            "command": "python3 <repos>/work-os/hooks/claude_guard.py" }
        ]
      }
    ]
  }
}
```

動作確認：`kernel` に宣言したファイルを Claude に編集させると、警告が出ます。
`work.toml` の `enforcement` を `"block"` にすると、その場で拒否されます。

**推奨は、しばらく `warn` のままにすること。**
何回警告が出たかが、宣言が実態に合っているかの指標になります。
警告がほとんど出なくなってから `block` に上げてください。

---

## 毎週 — 昇格判定（5分）

```bash
cd <repos>/work-os
python3 engine/promote.py <repos>
```

「昇格できるもの」に出たものだけ、`capabilities.toml` の `status` を **1 段だけ** 上げます。
2 段飛ばしはしません。`stable` 以上にするときは `invariant` の宣言が必須です。

---

## 新しい仕事を足すとき

```bash
cp -r <repos>/work-os/templates/domain <repos>/sales-core
cd <repos>/sales-core
# work.toml の CHANGEME を置き換えて git init するだけ
```

`kernel` は空で始めます。3 リポジトリで必要になってから足す、が原則です。
最初から共通化しようとすると、必ず間違った境界を引きます。

---

## やめるとき

```bash
rm work.toml capabilities.toml .git/hooks/pre-commit
```

これで完全に元に戻ります。work-os は既存のコードに一切依存を作りません。

## 旧仕様の撤去手順（Issue #10）

[Issue #10 で決定した方針](https://github.com/tkbstore/work-os/issues/10#issuecomment-8251186325) の対象に限る。親の 0.4.0 で旧3仕様の配布を終了した。
[憲法](../CONSTITUTION.md) §3・§4・§6 に従い、親が配布をやめても派生先で過去の記録を読める状態を保つ。

### 親の変更前に確認すること

1. 親の `kernel_version = "0.3.0"` で廃止を予告した `plan.md`、`sessions/_schema.md`、`interactions/_schema.md` が対象。派生先ごとに最新の既定ブランチで宣言、手順、構成検査、記録の参照先を調べる。
2. 稼働中の派生先は、受領を反映した PR とコミット、親の旧仕様がなくても通る検査、既存記録の件数と内容が変わらず読めることを確認する。必要な手順や書式は派生先で保持する。版番号だけの変更は受領とみなさない。管理対象外なら理由と確認根拠を残す。
3. アーカイブ済みの派生先は保存状態を確認し、そのまま保管する。受領済みと数えず、親の撤去前の移行対象から除外する。再開する場合は通常運用に戻す前に、旧版から現行版までの差分と上記の移行条件を確認する。
4. 手元だけにある派生先も利用状況を確認する。リモートがないだけでは対象外にしない。今回の未着手の雛形は保存し、再開時に移行を確認する。判断の根拠は各管理先に残し、公開の場には非公開の名前や記録内容を載せない。

### 親の撤去 PR

未確認の派生先があれば保留する。条件が揃ったら、廃止予告とは別の PR で親の `[layers].kernel` から上記3項目を外し、親の `kernel_version` を `0.3.0` から `0.4.0` に上げる。
親が追跡する旧仕様ファイルだけを削除し、関連する検査・手順も更新する。`CLAUDE.md` は `golden_path` に残す。派生先のファイルや記録は削除しない。

マージ前に派生先の状態を再確認する。親の宣言検査、依頼書の検査、回帰テストを実行し、旧仕様を必須とする参照が残っていないことを確認する。結果と確認根拠を親の PR に残す。差分や検査結果に疑義があれば撤去を止める。
