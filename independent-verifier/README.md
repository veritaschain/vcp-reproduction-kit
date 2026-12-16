# VCP 独立検証器（independent verifier）

VCP v1.2 のイベント／バッチ／チェーン／包含証明を、vcp-sdk を使わずに検証する
最小実装です。

## 申告（何を使い、何を使っていないか）

- **使っていないもの**: vcp-sdk のソースコード。参照していません。
- **使ったもの**:
  - VCP v1.2 仕様（vcp-spec タグ `v1.2.0`、コミット `b23acb2`）§1.5、§3.2、
    §5.5、§6.1〜§6.4
  - vcp-sdk の `INTERPRETATIONS.md`（SDKが公表している解釈選択 I-1〜I-7 の
    申告文書）。仕様が曖昧・矛盾する箇所でSDKがどちらを選んだかは、
    この文書なしには分からないため、第三者実装者もこれを読む前提です
  - 公開標準: RFC 8785（JCS）、RFC 6962 / 9162（Merkle）、RFC 8032（Ed25519）、
    SHA-256
  - テストベクターの入出力（`vectors.json` / `hostile.json` /
    `interoperability-boundaries.json`）は検証対象としてのみ使用
- 依存: Python 3.10+ 標準ライブラリ。Ed25519 の署名方程式の検証に
  `cryptography` があれば使い、なければ内蔵の純Python実装に落ちます
  （鍵の部分群チェックは常に内蔵実装）。

## 実行手順

前提: スターターキット（`../starter-kit/`）で `./fetch.sh` 済みであること
（テストベクターと venv をそこから借ります）。

```sh
cd independent-verifier
../starter-kit/.venv/bin/python run_vectors.py
```

カテゴリ別の一致件数と不一致一覧を表示し、`results.json` に記録します。
不一致があれば終了コード 1 です。

## 限界（正直に）

- **これは真の第三者再現ではありません。** 作成者は first-party の依頼で
  動いており、ベクター自体も first-party 生成です。一致が示すのは
  「仕様＋INTERPRETATIONS.md から書いた別実装が、SDKの期待結果と
  全件一致した」ことまでで、仕様解釈の正しさ自体は保証しません。
- 比較しているのは**全体ステータス**（VALID / INVALID / INDETERMINATE）と
  正規化出力・ハッシュ・root 等の値であり、SDK内部のチェック一覧・
  理由コードの一致までは検証していません。
- 外部アンカーの検証は行いません（呼び出し側の結果を受け取るのみ）。
  アンカー証明なしでは INDETERMINATE 止まりという現状は変わりません。
- SHA3_256 / BLAKE3、ECDSA 等の他アルゴリズムは未実装です
  （ベクターに含まれていないため INDETERMINATE 扱い）。
- JSON Schema 全体の検証はしていません（構造チェックは必須フィールドと
  型のみ。INTERPRETATIONS I-7 のSDK側の範囲と同程度）。
