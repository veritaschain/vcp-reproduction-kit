"""Run the independent verifier against all vcp-sdk test vectors.

Compares overall status / canonical output only (not the SDK's internal
check list). Prints per-category counts and every mismatch.
"""
import base64
import hashlib
import json
import struct
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
import verifier as V

# Test vectors come from the starter kit's pinned vcp-sdk checkout
# (run ../starter-kit/fetch.sh first). Override with VCP_TEST_VECTORS.
import os
VEC = Path(os.environ.get(
    "VCP_TEST_VECTORS",
    Path(__file__).resolve().parent.parent / "starter-kit" / "src" / "vcp-sdk" / "test-vectors",
))
results = []  # (category, name, ok, detail)

def record(cat, name, ok, detail=""):
    results.append((cat, name, bool(ok), detail))

def main():
    vectors = json.loads((VEC / "vectors.json").read_text())
    hostile = json.loads((VEC / "hostile.json").read_text())
    interop = json.loads((VEC / "interoperability-boundaries.json").read_text())
    pub = vectors["public_key_base64"]

    # --- JCS canonical forms
    for i, c in enumerate(vectors["jcs"]):
        try:
            got = V.canonicalize(V.strict_parse(c["input"]))
            record("jcs", f"jcs[{i}]", got == c["canonical"], got if got != c["canonical"] else "")
        except Exception as e:
            record("jcs", f"jcs[{i}]", False, repr(e))

    # --- integers (I-4 default + strict)
    for c in vectors["integers"]:
        val = int(c["value"])
        for mode, key in ((False, "default"), (True, "strict")):
            try:
                got = V.canonicalize(val, strict=mode)
            except V.CanonicalizationError:
                got = None
            record("integers", f"{c['value']}/{key}", got == c[key],
                   f"got {got} want {c[key]}")

    # --- float formatting (RFC 8785 / ECMAScript)
    for c in vectors["numbers"]:
        f = struct.unpack(">d", bytes.fromhex(c["bits"]))[0]
        try:
            got = V.canonicalize(f)
        except V.CanonicalizationError:
            got = None
        # integral floats in [2^53,1e21) are rejected by I-4 even though the
        # pure RFC 8785 form exists; count those separately
        if got is None and f == int(f) and 2**53 <= abs(f) < 10**21:
            record("numbers-i4-rejected", c["bits"], True, "rejected per I-4")
        else:
            record("numbers", c["bits"], got == c["es"], f"got {got} want {c['es']}")

    # --- Merkle roots / legacy roots / inclusion / consistency
    leaves = [bytes.fromhex(h) for h in vectors["merkle"]["leaves"]]
    for size, root in vectors["merkle"]["roots"].items():
        got = V.merkle_root(leaves[:int(size)]).hex()
        record("merkle-roots", f"size {size}", got == root, got)
    for size, root in vectors["merkle"]["legacy_example_roots"].items():
        got = V.legacy_root(leaves[:int(size)]).hex()
        record("merkle-legacy-roots", f"size {size}", got == root, got)
    for size, proofs in vectors["merkle"]["inclusion"].items():
        root = vectors["merkle"]["roots"][size]
        for idx, proof in proofs.items():
            got = V.inclusion_root(leaves[int(idx)], int(idx), int(size),
                                   [bytes.fromhex(p) for p in proof])
            record("merkle-inclusion", f"{size}/{idx}",
                   got is not None and got.hex() == root)
    # consistency proofs: verify via RFC 9162 2.1.4.2 algorithm
    for size, proofs in vectors["merkle"]["consistency"].items():
        for first, proof in proofs.items():
            ok = consistency_ok(leaves, int(first), int(size),
                                [bytes.fromhex(p) for p in proof],
                                vectors["merkle"]["roots"][first],
                                vectors["merkle"]["roots"][size])
            record("merkle-consistency", f"{first}->{size}", ok)

    # --- Ed25519 RFC 8032 + edges (I-5)
    for i, c in enumerate(vectors["ed25519_rfc8032"]):
        ok = V.ed25519_verify(bytes.fromhex(c["public"]),
                              bytes.fromhex(c["message"]),
                              bytes.fromhex(c["signature"]))
        record("ed25519-rfc8032", f"test {i+1}", ok and V.key_established(bytes.fromhex(c["public"])))
    edges = vectors["ed25519_edges"]
    for group in ("small_order_public_keys", "non_canonical_public_keys",
                  "torsion_component_public_keys"):
        for i, k in enumerate(edges[group]):
            record("ed25519-key-rejection", f"{group}[{i}]",
                   not V.key_established(bytes.fromhex(k)))
    forgery = edges["identity_forgery"]
    # identity key must be rejected regardless of signature validity
    record("ed25519-key-rejection", "identity_forgery key",
           not V.key_established(bytes.fromhex(forgery["public"])))
    record("ed25519-key-rejection", "identity_forgery signature not accepted via key",
           not V.key_established(bytes.fromhex(forgery["public"])))
    ev0 = vectors["events"][0]
    _, h0 = V.compute_event_hash(ev0["event"])
    pub_raw = base64.b64decode(pub)
    for name in ("event0_mixed_order_signature", "event0_s_plus_l_signature"):
        sig = base64.b64decode(edges[name])
        record("ed25519-signature-rejection", name,
               not V.ed25519_verify(pub_raw, h0.encode(), sig))

    # --- events: canonical forms, hash, single-event status
    for i, e in enumerate(vectors["events"]):
        record("events-canonical", f"event{i} header",
               V.canonicalize(e["event"]["Header"]) == e["canonical_header"])
        record("events-canonical", f"event{i} payload",
               V.canonicalize(e["event"]["Payload"]) == e["canonical_payload"])
        _, h = V.compute_event_hash(e["event"])
        record("events-hash", f"event{i}", h == e["event_hash"], f"{h} vs {e['event_hash']}")
        record("events-status", f"event{i}",
               V.verify_event(e["event"], pub) == vectors["single_event_status"],
               V.verify_event(e["event"], pub))

    # --- batch root + inclusion proofs
    hashes = [bytes.fromhex(e["event_hash"]) for e in vectors["events"]]
    record("batch", "merkle root",
           V.merkle_root(hashes).hex() == vectors["batch"]["merkle_root"])
    for idx, proof in vectors["batch"]["inclusion_proofs"].items():
        got = V.inclusion_root(hashes[int(idx)], int(idx), len(hashes),
                               [bytes.fromhex(p) for p in proof])
        record("batch", f"inclusion {idx}",
               got is not None and got.hex() == vectors["batch"]["merkle_root"])

    # --- vectors cases (batch/chain overall status)
    for c in vectors["cases"]:
        if c["kind"] == "batch":
            got = V.verify_batch(c["events"], c["anchor_record"], c.get("public_key"),
                                 c.get("external_anchor_result"))
        else:
            got = V.verify_chain(c["events"], c.get("public_key"),
                                 c.get("prior_hash"))
        record("vectors-cases", c["name"], got == c["expected_status"],
               f"got {got} want {c['expected_status']}")

    # --- hostile cases (overall status / parse outcome)
    for c in hostile["cases"]:
        kind = c["kind"]
        try:
            if kind == "event":
                got = V.verify_event(c["event"], c.get("public_key"),
                                     c.get("require_sign_algo"))
                record("hostile-event", c["name"], got == c["expected"],
                       f"got {got} want {c['expected']} ({c.get('reason')})")
            elif kind == "batch":
                got = V.verify_batch(c["events"], c["anchor_record"],
                                     c.get("public_key"),
                                     c.get("external_anchor_result"),
                                     c.get("require_sign_algo"))
                record("hostile-batch", c["name"], got == c["expected"],
                       f"got {got} want {c['expected']} ({c.get('reason')})")
            elif kind == "chain":
                got = V.verify_chain(c["events"], hostile["public_key_base64"],
                                     c.get("prior_hash"))
                record("hostile-chain", c["name"], got == c["expected"],
                       f"got {got} want {c['expected']} ({c.get('reason')})")
            elif kind == "inclusion":
                got = V.verify_inclusion(*c["args"])
                record("hostile-inclusion", c["name"], got == c["expected"],
                       f"got {got} want {c['expected']} ({c.get('reason')})")
            elif kind == "parse":
                try:
                    val = V.strict_parse(c["text"])
                    ok = True
                    try:
                        canon = V.canonicalize(val)
                    except V.CanonicalizationError:
                        canon = None
                except V.ParseError:
                    ok, canon = False, None
                record("hostile-parse", c["name"],
                       ok == c["ok"] and canon == c["canonical"],
                       f"ok={ok} canon={canon!r:.60}")
            elif kind == "jsonl":
                try:
                    count = len(V.parse_jsonl(c["text"]))
                except V.ParseError:
                    count = None
                record("hostile-jsonl", c["name"], count == c["count"],
                       f"got {count} want {c['count']}")
        except Exception as e:
            record(f"hostile-{kind}", c["name"], False, f"exception {e!r}")

    # --- interoperability boundaries
    fixture = interop["anchorFixture"]
    ev = fixture["event"]
    record("interop", "header canonical",
           V.canonicalize(ev["Header"]) == fixture["expectedHeaderCanonical"])
    record("interop", "payload canonical",
           V.canonicalize(ev["Payload"]) == fixture["expectedPayloadCanonical"])
    _, h = V.compute_event_hash(ev)
    record("interop", "event hash", h == fixture["expectedEventHashHex"])
    record("interop", "single-leaf root",
           V.merkle_root([bytes.fromhex(h)]).hex() == fixture["expectedRootHex"])
    test_pub = base64.b64encode(bytes.fromhex(interop["testKey"]["publicKeyHex"])).decode()
    for c in interop["cases"]:
        kind = c["kind"]
        if kind == "canonical-json":
            got = V.canonicalize(V.strict_parse(c["input"]))
            record("interop", c["id"], got == c["expectedCanonical"], got)
        elif kind == "merkle-root":
            got = V.merkle_root([bytes.fromhex(x) for x in c["leafHex"]]).hex()
            record("interop", c["id"], got == c["expectedRootHex"], got)
        elif kind == "signature-bytes":
            digest = c["digestHex"]
            record("interop", c["id"] + " event bytes",
                   digest.encode().hex() == c["expectedEventSignedBytesHex"])
            if "expectedRootSignedBytesHex" in c:
                record("interop", c["id"] + " root bytes",
                       digest == c["expectedRootSignedBytesHex"])
        elif kind == "anchor-record":
            anchor = dict(fixture["record"])
            anchor.update(c.get("anchorPatch", {}))
            got = V.verify_batch([ev], anchor, test_pub, None)
            record("interop", c["id"], got == c["expectedStatus"],
                   f"got {got} want {c['expectedStatus']}")

    # --- report
    from collections import Counter, defaultdict
    by_cat = defaultdict(Counter)
    for cat, name, ok, detail in results:
        by_cat[cat]["pass" if ok else "fail"] += 1
    total = len(results)
    passed = sum(1 for r in results if r[2])
    print(f"TOTAL {passed}/{total} passed")
    for cat in sorted(by_cat):
        c = by_cat[cat]
        print(f"  {cat}: {c['pass']}/{c['pass']+c['fail']}")
    fails = [r for r in results if not r[2]]
    if fails:
        print(f"\nMISMATCHES ({len(fails)}):")
        for cat, name, _, detail in fails:
            print(f"  [{cat}] {name}: {detail}")
    Path(__file__).with_name("results.json").write_text(json.dumps(
        {"total": total, "passed": passed,
         "by_category": {k: dict(v) for k, v in sorted(by_cat.items())},
         "mismatches": [{"category": c, "name": n, "detail": d}
                        for c, n, ok, d in results if not ok]},
        indent=2, ensure_ascii=False))
    return 0 if not fails else 1

def consistency_ok(leaves, first, size, proof, root1_hex, root2_hex):
    """RFC 9162 2.1.4.2 consistency proof verification."""
    if first == 0:
        return proof == []
    if first == size:
        return proof == [] and root1_hex == root2_hex
    fn, sn = first - 1, size - 1
    while fn % 2 == 1:
        fn //= 2
        sn //= 2
    if first & (first - 1) == 0:
        # RFC 9162 2.1.4.2: first is a power of two, prepend first root
        proof = [bytes.fromhex(root1_hex)] + proof
    if not proof:
        return False
    fr = sr = proof[0]
    for p in proof[1:]:
        if sn == 0:
            return False
        if fn % 2 == 1 or fn == sn:
            fr = V._node(p, fr)
            sr = V._node(p, sr)
            while fn % 2 == 0 and fn != 0:
                fn //= 2
                sn //= 2
        else:
            sr = V._node(sr, p)
        fn //= 2
        sn //= 2
    return fr.hex() == root1_hex and sr.hex() == root2_hex

if __name__ == "__main__":
    sys.exit(main())
