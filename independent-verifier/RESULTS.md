# SDK-independent verifier (first-party): results

[日本語](#日本語)

Run date: 2026-12-16
Environment: Python 3.12.3 (the starter kit's virtual environment, cryptography 51.0.1)
Subject: every case in the three test-vector files at vcp-sdk commit `adc72f0`

A rerun on 17 December 2026 (Python 3.13.18, cryptography 51.0.1) gave the
same totals; see [../starter-kit/VERIFICATION.md](../starter-kit/VERIFICATION.md).
Both runs are first-party.

## Result: 5,366 of 5,366 cases matched, no mismatches

| Category | Matched |
|---|---|
| JCS canonicalization | 9/9 |
| Integers (I-4 default/strict) | 28/28 |
| Float formatting (RFC 8785) | 4489/4489 (and the 22 cases that I-4 says to reject were rejected) |
| Merkle root (RFC 6962) | 25/25 |
| Merkle legacy root (the example method of specification §6.2.1) | 24/24 |
| Inclusion proofs | 300/300 |
| Consistency proofs | 276/276 |
| Ed25519 RFC 8032 | 3/3 |
| Ed25519 key rejection (small order, non-canonical, twist, forged identity) | 18/18 |
| Ed25519 signature rejection (mixed-order R, S+L) | 2/2 |
| Event canonicalization, hash and status | 20/20 |
| Batch root and inclusion | 6/6 |
| Vector cases (overall status of batch/chain) | 12/12 |
| Hostile events | 47/47 |
| Hostile batches | 30/30 |
| Hostile chains | 6/6 |
| Hostile inclusion | 10/10 |
| Hostile parsing | 15/15 |
| Hostile JSONL | 6/6 |
| Interoperability-boundary fixtures | 18/18 |

The machine-readable record is `results.json`.

## Mismatches along the way, and their causes (all errors in the verifier, all fixed)

The first run produced 93 mismatches. Their breakdown and causes follow. None
was a problem in the specification or in the SDK.

1. **Consistency proofs, 89 cases:** the step in RFC 9162 §2.1.4.2 that
   prepends the first root when `first` is a power of two had not been
   implemented. An error in the verifier.
2. **Acceptance of a trailing newline, 2 cases:** in Python, `$` in a regular
   expression also matches before a trailing newline. Changed to `\Z`. An
   error in the verifier.
3. **Chain, 1 case:** chain verification does not include a signature check
   (a chain can be VALID without a key); this had been overlooked. An error
   in the verifier.
4. **Forged identity, 1 case:** the runner misread the shape of the vector
   (a dict). An error in the runner.

## Where the specification's ambiguity has a measurable effect (INTERPRETATIONS I-1 / I-4)

The results match because the verifier follows the choices in
`INTERPRETATIONS.md`. An implementation written plainly from the
specification text alone does not match. Measured:

- **I-1 (Merkle):** the example-code method of specification §6.2.1
  (duplicating the odd node) and the RFC 6962 method give different roots at
  tree sizes 3, 5, 6, 7, 9 to 15 and 17 to 24 (sizes up to 24). They agree
  only at powers of two.
- **I-4 (integers):** in 10 of the 14 integer vectors, the exact digit string
  (the SDK's method) and the RFC 8785 binary64 method give different output.
  The TimestampInt of event 0 (1791504000123456789) cannot be represented in
  binary64; an implementation that applies RFC 8785 literally cannot compute
  the hash of this event (it rejects it, or produces a different hash).
- **I-6 (signature coverage):** the AnchorRecord signature covers the root
  only. Metadata such as EventCount is not protected by the signature. In the
  "EventCount altered" vector case and the anchor-unsigned-metadata
  interoperability fixtures, the alteration was not detectable from the
  signature and became INVALID only by comparison with the supplied events.

## Conclusion and limits

A separate implementation written from the specification plus
`INTERPRETATIONS.md` matched all 5,366 of the SDK's test-vector cases. That
is a demonstration that a third party can reproduce the results once the
interpretation choices are stated. The author worked at the request of the
first party, and the vectors are first-party-generated; the result cannot be
counted as a true third-party reproduction or as an external implementation.
External implementations remain at zero, and without an anchor the outcome
stays INDETERMINATE.

---

## 日本語

**SDK非依存の検証器（第一者作成） 実行結果**

実行日: 2026-12-16
環境: Python 3.12.3（スターターキットの venv、cryptography 51.0.1）
対象: vcp-sdk コミット `adc72f0` のテストベクター3ファイル全件

2026年12月17日の再実行（Python 3.13.18、cryptography 51.0.1）でも合計は
同じでした（[../starter-kit/VERIFICATION.md](../starter-kit/VERIFICATION.md)）。
どちらも第一者による実行です。

### 結果: 5366 / 5366 件一致、不一致ゼロ

| カテゴリ | 一致 |
|---|---|
| JCS正規化 | 9/9 |
| 整数（I-4 既定/strict） | 28/28 |
| 浮動小数点整形（RFC 8785） | 4489/4489（別途 I-4 で拒否すべき22件も正しく拒否） |
| Merkle root（RFC 6962） | 25/25 |
| Merkle legacy root（仕様§6.2.1例示方式） | 24/24 |
| 包含証明 | 300/300 |
| 整合性証明 | 276/276 |
| Ed25519 RFC 8032 | 3/3 |
| Ed25519 鍵拒否（小位数・非正規・ねじれ・恒等元偽造） | 18/18 |
| Ed25519 署名拒否（mixed-order R、S+L） | 2/2 |
| イベント正規化・ハッシュ・ステータス | 20/20 |
| バッチ root・包含 | 6/6 |
| vectors ケース（バッチ/チェーン全体ステータス） | 12/12 |
| hostile イベント | 47/47 |
| hostile バッチ | 30/30 |
| hostile チェーン | 6/6 |
| hostile 包含 | 10/10 |
| hostile パース | 15/15 |
| hostile JSONL | 6/6 |
| 相互運用境界フィクスチャ | 18/18 |

機械可読な記録は `results.json`。

### 途中で出た不一致と原因切り分け（すべて検証器側の誤り、修正済み）

初回実行では93件の不一致が出ました。内訳と原因は以下のとおりで、
いずれも仕様やSDKの問題ではありませんでした。

1. **整合性証明 89件**: RFC 9162 §2.1.4.2 の「first が2の冪のとき
   最初の root を前置する」手順を実装し忘れていた。検証器の誤り。
2. **末尾改行の受理 2件**: 正規表現の `$` が末尾改行の前にも一致する
   Python の仕様によるもの。`\Z` に修正。検証器の誤り。
3. **チェーン1件**: チェーン検証は署名チェックを含まない（鍵なしでも
   VALID になりうる）ことを見落としていた。検証器の誤り。
4. **恒等元偽造1件**: ベクターの形式（dict）を読み違えたランナーの誤り。

### 仕様の曖昧さが実際に効いている箇所（INTERPRETATIONS I-1 / I-4）

一致したのは INTERPRETATIONS.md の解釈選択に従ったからであり、
仕様本文だけから素直に実装すると一致しません。実測:

- **I-1（Merkle）**: 仕様§6.2.1の例示コード方式（奇数ノード複製）と
  RFC 6962方式では、木サイズ3,5,6,7,9〜15,17〜24（24以下）で root が
  異なります。2の冪のサイズでのみ一致します。
- **I-4（整数）**: 整数ベクター14件中10件で、正確な数字列（SDK方式）と
  RFC 8785 の binary64 方式の出力が異なります。イベント0の
  TimestampInt（1791504000123456789）は binary64 で表現できず、
  RFC 8785 を文字どおり適用する実装はこのイベントのハッシュを
  計算できません（拒否するか、別のハッシュになります）。
- **I-6（署名範囲）**: AnchorRecord の署名は root のみを覆い、
  EventCount 等のメタデータは署名で守られていません。ベクターの
  「EventCount altered」ケースと相互運用フィクスチャの
  anchor-unsigned-metadata 系ケースで、改変が署名では検出できず
  供給イベントとの照合でのみ INVALID になることを確認しました。

### 結論と限界

仕様＋INTERPRETATIONS.md から書いた別実装が、SDKのテストベクター
全5366件と一致しました。これは「解釈選択を明示すれば第三者が再現できる」
ことの実証にはなりますが、作成者は first-party の依頼によるもので、
ベクターも first-party 生成です。真の第三者再現や外部実装の数には
数えられません。外部実装ゼロ、アンカーなしでは INDETERMINATE 止まり
という現状も変わりません。
