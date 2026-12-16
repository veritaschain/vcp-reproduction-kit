"""Independent VCP v1.2 verifier.

Written from the VCP v1.2 specification (vcp-spec tag v1.2.0, commit b23acb2),
the SDK's published INTERPRETATIONS.md (its declared interpretation choices
I-1..I-7), and public standards: RFC 8785 (JCS), RFC 6962/9162 (Merkle),
RFC 8032 (Ed25519), SHA-256. The vcp-sdk source code was NOT consulted;
only the specification, the interpretations document, and test-vector
inputs/outputs were used.

Overall status only: VALID / INVALID / INDETERMINATE, combined with
precedence INVALID > INDETERMINATE > VALID (INTERPRETATIONS.md, Result values).
"""
import base64
import hashlib
import json
import math
import re
from datetime import datetime, timedelta, timezone

VALID, INVALID, INDET = "VALID", "INVALID", "INDETERMINATE"
_RANK = {VALID: 0, INDET: 1, INVALID: 2}

def combine(*statuses):
    return max(statuses, key=lambda s: _RANK[s]) if statuses else VALID

# ---------------------------------------------------------------- strict JSON
# INTERPRETATIONS I-7: duplicate keys, NaN, out-of-range numbers, BOM,
# nesting > 128, integer literals > 4300 digits are rejected.

class ParseError(ValueError):
    pass

def _check_depth_and_digits(text):
    depth = 0
    in_str = False
    esc = False
    i = 0
    while i < len(text):
        ch = text[i]
        if in_str:
            if esc:
                esc = False
            elif ch == "\\":
                esc = True
            elif ch == '"':
                in_str = False
            i += 1
            continue
        if ch == '"':
            in_str = True
        elif ch in "[{":
            depth += 1
            if depth > 128:
                raise ParseError("nesting deeper than 128")
        elif ch in "]}":
            depth -= 1
        elif ch.isdigit() or (ch == "-" and i + 1 < len(text) and text[i+1].isdigit()):
            j = i + (1 if ch == "-" else 0)
            start = j
            while j < len(text) and text[j].isdigit():
                j += 1
            if j - start > 4300:
                raise ParseError("integer literal longer than 4300 digits")
            i = j
            continue
        i += 1

def strict_parse(text):
    if text.startswith("\ufeff"):
        raise ParseError("byte-order mark")
    _check_depth_and_digits(text)
    def no_dupes(pairs):
        obj = {}
        for k, v in pairs:
            if k in obj:
                raise ParseError("duplicate key")
            obj[k] = v
        return obj
    def parse_float(s):
        f = float(s)
        if math.isinf(f):
            raise ParseError("number outside binary64 range")
        return f
    def bad_const(s):
        raise ParseError("invalid constant " + s)
    try:
        return json.loads(text, object_pairs_hook=no_dupes,
                          parse_float=parse_float, parse_constant=bad_const)
    except ParseError:
        raise
    except Exception as e:
        raise ParseError(str(e))

def parse_jsonl(text):
    # I-7: split on \n only, trailing \r removed, blank lines skipped.
    out = []
    for line in text.split("\n"):
        if line.endswith("\r"):
            line = line[:-1]
        if line.strip() == "":
            continue
        out.append(strict_parse(line))
    return out

# ---------------------------------------------------------------- JCS (RFC 8785)
# With I-4: integers written as exact decimal digits; floats per RFC 8785
# (ECMAScript Number#toString), except integral floats with magnitude in
# [2^53, 10^21) are rejected.

class CanonicalizationError(ValueError):
    pass

def _es_number(f):
    """ECMAScript Number#toString for a finite float (RFC 8785 section 3.2.2.3)."""
    if f == 0:
        return "0"
    sign = "-" if f < 0 else ""
    f = abs(f)
    # shortest round-trip digits via repr
    r = repr(f)
    if "e" in r or "E" in r:
        mant, exp = r.lower().split("e")
        exp = int(exp)
        digits = mant.replace(".", "")
        point = mant.index(".") if "." in mant else len(mant)
        # value = digits * 10^(exp + point - len(digits)); decimal exponent n:
        # value = 0.digits * 10^n  -> n = exp + point
        n = exp + point
    else:
        if "." in r:
            ip, fp = r.split(".")
        else:
            ip, fp = r, ""
        if ip != "0":
            digits = (ip + fp).lstrip("0")
            n = len(ip)
        else:
            stripped = fp.lstrip("0")
            n = -(len(fp) - len(stripped))
            digits = stripped
    digits = digits.rstrip("0") or "0"
    k = len(digits)
    # ECMAScript rules (n = position of decimal point relative to digits)
    if k <= n <= 21:
        return sign + digits + "0" * (n - k)
    if 0 < n <= 21:
        return sign + digits[:n] + "." + digits[n:]
    if -6 < n <= 0:
        return sign + "0." + "0" * (-n) + digits
    if k == 1:
        mant = digits
    else:
        mant = digits[0] + "." + digits[1:]
    e = n - 1
    return sign + mant + "e" + ("+" if e >= 0 else "-") + str(abs(e))

def _canon_number(v, strict=False):
    if isinstance(v, bool):
        raise CanonicalizationError("bool is not a number")
    if isinstance(v, int):
        if strict:
            f = float(v)
            if int(f) != v:
                raise CanonicalizationError("integer not representable in binary64")
            return _es_number(f)
        return str(v)  # I-4 exact digits
    f = float(v)
    if math.isnan(f) or math.isinf(f):
        raise CanonicalizationError("non-finite number")
    if f == int(f) and 2**53 <= abs(f) < 10**21:
        raise CanonicalizationError("integral float in [2^53, 10^21) rejected (I-4)")
    return _es_number(f)

_ESCAPES = {'"': '\\"', "\\": "\\\\", "\b": "\\b", "\f": "\\f",
            "\n": "\\n", "\r": "\\r", "\t": "\\t"}

def _canon_string(s):
    out = ['"']
    for ch in s:
        o = ord(ch)
        if ch in _ESCAPES:
            out.append(_ESCAPES[ch])
        elif o < 0x20:
            out.append("\\u%04x" % o)
        elif 0xD800 <= o <= 0xDFFF:
            raise CanonicalizationError("lone surrogate")
        else:
            out.append(ch)
    out.append('"')
    return "".join(out)

def canonicalize(v, strict=False):
    if v is None:
        return "null"
    if v is True:
        return "true"
    if v is False:
        return "false"
    if isinstance(v, (int, float)):
        return _canon_number(v, strict)
    if isinstance(v, str):
        return _canon_string(v)
    if isinstance(v, list):
        return "[" + ",".join(canonicalize(x, strict) for x in v) + "]"
    if isinstance(v, dict):
        # RFC 8785: sort keys by UTF-16 code units
        keys = sorted(v.keys(), key=lambda k: k.encode("utf-16-be", "surrogatepass"))
        return "{" + ",".join(_canon_string(k) + ":" + canonicalize(v[k], strict)
                              for k in keys) + "}"
    raise CanonicalizationError("unsupported type %r" % type(v))

# ---------------------------------------------------------------- Merkle
# Spec 6.2.1 MUST follow RFC 6962; I-1: leaf=SHA256(0x00||hash),
# node=SHA256(0x01||L||R), split at largest power of two below n.

def _leaf(h):
    return hashlib.sha256(b"\x00" + h).digest()

def _node(l, r):
    return hashlib.sha256(b"\x01" + l + r).digest()

def merkle_root(hashes):
    if not hashes:
        return hashlib.sha256(b"").digest()
    if len(hashes) == 1:
        return _leaf(hashes[0])
    k = 1
    while k * 2 < len(hashes):
        k *= 2
    return _subtree_root(hashes, 0, len(hashes))

def _subtree_root(hashes, lo, hi):
    if hi - lo == 1:
        return _leaf(hashes[lo])
    k = 1
    while k * 2 < hi - lo:
        k *= 2
    return _node(_subtree_root(hashes, lo, lo + k),
                 _subtree_root(hashes, lo + k, hi))

def legacy_root(hashes):
    """Spec 6.2.1 example construction: duplicate last node of odd level (I-1)."""
    if not hashes:
        return hashlib.sha256(b"").digest()
    level = [_leaf(h) for h in hashes]
    while len(level) > 1:
        if len(level) % 2:
            level = level + [level[-1]]
        level = [_node(level[i], level[i+1]) for i in range(0, len(level), 2)]
    return level[0]

def inclusion_root(leaf_hash, index, tree_size, proof):
    """RFC 9162 2.1.3.2 verification; returns computed root or None."""
    if index < 0 or tree_size <= 0 or index >= tree_size:
        return None
    fn, sn = index, tree_size - 1
    r = _leaf(leaf_hash)
    for p in proof:
        if sn == 0:
            return None
        if fn % 2 == 1 or fn == sn:
            r = _node(p, r)
            while fn % 2 == 0 and fn != 0:
                fn //= 2
                sn //= 2
        else:
            r = _node(r, p)
        fn //= 2
        sn //= 2
    if sn != 0:
        return None
    return r

# ---------------------------------------------------------------- Ed25519
# RFC 8032 with I-5 rules: canonical prime-order-subgroup public key,
# S < L, cofactorless equation encode([S]B - [k]A) == R.
# Pure-Python curve arithmetic (extended coordinates not needed at this scale).

_P = 2**255 - 19
_L = 2**252 + 27742317777372353535851937790883648493
_D = (-121665 * pow(121666, _P - 2, _P)) % _P
_I = pow(2, (_P - 1) // 4, _P)

def _decode_point(b):
    if len(b) != 32:
        return None
    y = int.from_bytes(b, "little") & ((1 << 255) - 1)
    sign = b[31] >> 7
    if y >= _P:
        return None  # non-canonical
    # x^2 = (y^2 - 1) / (d y^2 + 1)
    yy = y * y % _P
    xx = (yy - 1) * pow(_D * yy + 1, _P - 2, _P) % _P
    x = pow(xx, (_P + 3) // 8, _P)
    if (x * x - xx) % _P != 0:
        x = x * _I % _P
    if (x * x - xx) % _P != 0:
        return None
    if x == 0 and sign == 1:
        return None
    if (x & 1) != sign:
        x = _P - x
    return (x, y)

def _add(Pt, Qt):
    x1, y1 = Pt
    x2, y2 = Qt
    t = _D * x1 * x2 * y1 * y2 % _P
    x3 = (x1 * y2 + x2 * y1) * pow(1 + t, _P - 2, _P) % _P
    y3 = (y1 * y2 + x1 * x2) * pow(1 - t, _P - 2, _P) % _P
    return (x3, y3)

def _mul(Pt, e):
    Q = (0, 1)
    while e > 0:
        if e & 1:
            Q = _add(Q, Pt)
        Pt = _add(Pt, Pt)
        e >>= 1
    return Q

def _encode(Pt):
    x, y = Pt
    b = bytearray(y.to_bytes(32, "little"))
    if x & 1:
        b[31] |= 0x80
    return bytes(b)

_BY = 4 * pow(5, _P - 2, _P) % _P
_B = _decode_point(_BY.to_bytes(32, "little"))

_key_cache = {}
def key_established(pub):
    if pub in _key_cache:
        return _key_cache[pub]
    r = _key_established(pub)
    _key_cache[pub] = r
    return r

def _key_established(pub):
    """I-5: canonical encoding, prime-order subgroup, not identity/small order."""
    A = _decode_point(pub)
    if A is None:
        return False
    if _encode(A) != pub:
        return False
    if A == (0, 1):
        return False
    return _mul(A, _L) == (0, 1)

def ed25519_verify(pub, msg, sig):
    if len(sig) != 64 or len(pub) != 32:
        return False
    A = _decode_point(pub)
    if A is None:
        return False
    R_bytes, S = sig[:32], int.from_bytes(sig[32:], "little")
    if S >= _L:
        return False
    try:
        from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PublicKey
        from cryptography.exceptions import InvalidSignature
        try:
            Ed25519PublicKey.from_public_bytes(pub).verify(sig, msg)
            return True
        except InvalidSignature:
            return False
    except ImportError:
        pass
    k = int.from_bytes(hashlib.sha512(R_bytes + pub + msg).digest(), "little")
    # cofactorless: [S]B == R + [k]A  <=> encode([S]B - [k]A) == R
    neg_A = (_P - A[0], A[1])
    return _encode(_add(_mul(_B, S), _mul(neg_A, k))) == R_bytes

# ---------------------------------------------------------------- helpers

_HEX64 = re.compile(r"\A[0-9a-fA-F]{64}\Z")
_UUID = re.compile(r"\A[0-9a-fA-F]{8}-[0-9a-fA-F]{4}-[0-9a-fA-F]{4}-[0-9a-fA-F]{4}-[0-9a-fA-F]{12}\Z")
EVENT_TYPES = {"INIT","SIG","ORD","ACK","EXE","CXL","MOD","RSK","ERR","HBT",
               "CLS","ANC","ERR_CONN","ERR_AUTH","ERR_TIMEOUT","ERR_REJECT",
               "ERR_PARSE","ERR_SYNC","ERR_RISK","ERR_SYSTEM","ERR_RECOVER",
               "ERASURE","SYS_RECOVERY_ANNOUNCE","SYS_CHECKPOINT","SYS_AUDIT",
               "SYS_ANCHOR_MIGRATION","SYS_ANCHOR_FAILOVER"}

def _b64_canonical(s):
    """I-5: standard base64 with padding, canonical (no nonzero pad bits)."""
    if not isinstance(s, str):
        return None
    try:
        raw = base64.b64decode(s, validate=True)
    except Exception:
        return None
    if base64.b64encode(raw).decode() != s:
        return None
    return raw

def _parse_hash_value(s):
    """Returns (algo_prefix_or_None, bare_lower_hex) or None if malformed (I-2)."""
    if not isinstance(s, str):
        return None
    if ":" in s:
        prefix, _, rest = s.partition(":")
        if _HEX64.match(rest):
            return (prefix, rest.lower())
        return None
    if _HEX64.match(s):
        return (None, s.lower())
    return None

def _is_int(v):
    return isinstance(v, int) and not isinstance(v, bool)

def _int_value(v):
    """JSON Schema integer: integral floats accepted (I-4)."""
    if _is_int(v):
        return v
    if isinstance(v, float) and v == int(v) and abs(v) < 2**63:
        return int(v)
    return None

_TS_RE = re.compile(r"\A(\d{4})-(\d{2})-(\d{2})T(\d{2}):(\d{2}):(\d{2})"
                    r"(?:\.(\d{1,9}))?(Z|[+-]\d{2}:\d{2})\Z")

def _timestamp_ok(iso, ts_int):
    """I-7: RFC 3339, ASCII digits, no leap second; instant must agree with
    TimestampInt (nanoseconds) at the precision written."""
    if not isinstance(iso, str) or not iso.isascii():
        return False
    m = _TS_RE.match(iso)
    if not m:
        return False
    year, mon, day, hh, mm, ss = (int(m.group(i)) for i in range(1, 7))
    frac = m.group(7) or ""
    if ss > 59 or hh > 23 or mm > 59 or not (1 <= year <= 9999):
        return False
    try:
        dt = datetime(year, mon, day, hh, mm, ss, tzinfo=timezone.utc)
    except ValueError:
        return False
    off = m.group(8)
    if off != "Z":
        sign = 1 if off[0] == "+" else -1
        dt -= sign * timedelta(hours=int(off[1:3]), minutes=int(off[4:6]))
    epoch = datetime(1970, 1, 1, tzinfo=timezone.utc)
    delta = dt - epoch
    base_ns = (delta.days * 86400 + delta.seconds) * 10**9
    frac_ns = int(frac.ljust(9, "0")) if frac else 0
    instant_ns = base_ns + frac_ns
    if ts_int is None:
        return False
    # agreement at written precision: truncate both to that precision
    unit = 10 ** (9 - len(frac))
    return instant_ns // unit == ts_int // unit if ts_int >= 0 else \
        -((-instant_ns) // unit) == -((-ts_int) // unit) and instant_ns == ts_int or \
        (instant_ns // unit == ts_int // unit)

# ---------------------------------------------------------------- event verify
# Spec 6.1.1 hash, 6.1.2 chain, 6.3.1 signatures; I-2..I-7 decisions.

def compute_event_hash(event):
    """Returns (status, bare_hex_or_None)."""
    sec = event.get("Security") if isinstance(event, dict) else None
    algo = sec.get("HashAlgo", "SHA256") if isinstance(sec, dict) else "SHA256"
    if not isinstance(algo, str):
        return INVALID, None
    if algo != "SHA256":
        return INDET, None  # only SHA256 implemented here; SHA3/BLAKE3 not in vectors
    prev = sec.get("PrevHash") if isinstance(sec, dict) else None
    prev_hex = ""
    if prev is not None:
        parsed = _parse_hash_value(prev)
        if parsed is None:
            return INVALID, None
        if parsed[1] != "0" * 64:
            prev_hex = parsed[1]
    try:
        data = canonicalize(event["Header"]) + canonicalize(event["Payload"]) + prev_hex
    except (CanonicalizationError, KeyError, TypeError):
        return INDET, None
    return VALID, hashlib.sha256(data.encode("utf-8")).hexdigest()

def verify_event(event, public_key_b64=None, require_sign_algo=None, check_signature=True):
    if not isinstance(event, dict):
        return INVALID
    header, payload, sec = event.get("Header"), event.get("Payload"), event.get("Security")
    if not isinstance(header, dict) or not isinstance(payload, dict) \
            or not isinstance(sec, dict):
        return INVALID
    # structure (I-7)
    if not isinstance(header.get("EventID"), str) or not _UUID.match(header["EventID"]):
        return INVALID
    if not isinstance(header.get("ActorID"), str):
        return INVALID
    if header.get("EventType") not in EVENT_TYPES:
        return INVALID
    if _int_value(header.get("SequenceNum")) is None:
        return INVALID
    if not isinstance(header.get("TimestampISO"), str):
        return INVALID
    ts_int = _int_value(header.get("TimestampInt"))
    if ts_int is None and not isinstance(header.get("TimestampInt"), float):
        return INVALID
    for field in ("HashAlgo", "SignAlgo", "Signature", "EventHash", "PrevHash",
                  "MerkleRoot", "Version", "AnchorReference"):
        if field in sec and not isinstance(sec[field], str):
            return INVALID
    if "MerkleIndex" in sec and not _is_int(sec["MerkleIndex"]):
        return INVALID
    pi = event.get("PolicyIdentification")
    if pi is not None:
        if not isinstance(pi, dict):
            return INVALID
        if pi.get("PolicyID") != header.get("PolicyID"):
            return INVALID
    statuses = []
    # timestamp agreement (I-7); a float TimestampInt is judged by canonicalization
    if ts_int is not None and not _timestamp_ok(header["TimestampISO"], ts_int):
        statuses.append(INVALID)
    # hash
    h_status, recomputed = compute_event_hash(event)
    statuses.append(h_status)
    stated = sec.get("EventHash")
    if stated is None:
        statuses.append(INDET)
    else:
        parsed = _parse_hash_value(stated)
        algo = sec.get("HashAlgo", "SHA256")
        if parsed is None:
            statuses.append(INVALID)
        elif parsed[0] is not None and parsed[0] != "sha256":
            statuses.append(INVALID)
        elif parsed[0] == "sha256" and algo != "SHA256":
            statuses.append(INVALID)  # HASH_FORMAT_MISMATCH (I-2)
        elif recomputed is not None and parsed[1] != recomputed:
            statuses.append(INVALID)
    # signature (I-5): over ASCII bare hex of recomputed hash
    sign_algo = sec.get("SignAlgo", "ED25519")
    if not check_signature:
        pass
    elif sign_algo != "ED25519":
        statuses.append(INVALID if require_sign_algo == "ED25519" else INDET)
    elif recomputed is None:
        statuses.append(INDET)
    elif public_key_b64 is None:
        statuses.append(INDET)
    else:
        pub = _b64_canonical(public_key_b64)
        sig = _b64_canonical(sec.get("Signature", ""))
        if pub is None or len(pub) != 32 or not key_established(pub):
            statuses.append(INDET)  # KEY_NOT_ESTABLISHED
        elif sig is None or len(sig) != 64:
            statuses.append(INVALID)
        elif not ed25519_verify(pub, recomputed.encode("ascii"), sig):
            statuses.append(INVALID)
    return combine(*statuses)

# ---------------------------------------------------------------- batch / chain

def verify_batch(events, anchor, public_key_b64=None, external_anchor_result=None,
                 require_sign_algo=None):
    if not isinstance(events, list) or not isinstance(anchor, dict):
        return INVALID
    statuses = [verify_event(e, public_key_b64, require_sign_algo) for e in events]
    hashes = []
    for e in events:
        _, h = compute_event_hash(e) if isinstance(e, dict) else (INVALID, None)
        hashes.append(bytes.fromhex(h) if h else None)
    root_hex = anchor.get("MerkleRoot")
    if not isinstance(root_hex, str) or not _HEX64.match(root_hex):
        statuses.append(INVALID)
        root = None
    else:
        root = bytes.fromhex(root_hex.lower())
    if root is not None and all(h is not None for h in hashes):
        if merkle_root(hashes) == root:
            pass
        elif legacy_root(hashes) == root:
            statuses.append(INDET)  # LEGACY_MERKLE_CONSTRUCTION (I-1)
        else:
            statuses.append(INVALID)
    # per-event Merkle fields (I-6)
    for idx, e in enumerate(events):
        sec = e.get("Security", {}) if isinstance(e, dict) else {}
        if "MerkleRoot" not in sec or "MerkleIndex" not in sec:
            statuses.append(INDET)
        elif sec["MerkleIndex"] != idx or \
                (isinstance(sec["MerkleRoot"], str) and root is not None
                 and sec["MerkleRoot"].lower() != root.hex()):
            # legacy-construction batches carry the legacy root here too
            if not (all(h is not None for h in hashes)
                    and isinstance(sec["MerkleRoot"], str)
                    and sec["MerkleRoot"].lower() == legacy_root(hashes).hex()):
                statuses.append(INVALID)
    # root signature over raw root bytes (I-5/I-6)
    sign_algo = anchor.get("SignAlgo", "ED25519")
    if sign_algo != "ED25519":
        statuses.append(INVALID if require_sign_algo == "ED25519" else INDET)
    elif root is None or public_key_b64 is None:
        statuses.append(INDET)
    else:
        pub = _b64_canonical(public_key_b64)
        sig = _b64_canonical(anchor.get("Signature", ""))
        if pub is None or len(pub) != 32 or not key_established(pub):
            statuses.append(INDET)
        elif sig is None or len(sig) != 64 or not ed25519_verify(pub, root, sig):
            statuses.append(INVALID)
    # anchor binding (I-6): unsigned metadata compared with supplied events
    def hdr(e, f):
        return e.get("Header", {}).get(f) if isinstance(e, dict) else None
    if anchor.get("EventCount") != len(events) or not _is_int(anchor.get("EventCount")):
        statuses.append(INVALID)
    if events:
        if anchor.get("FirstEventID") != hdr(events[0], "EventID") \
                or not isinstance(anchor.get("FirstEventID"), str):
            statuses.append(INVALID)
        if anchor.get("LastEventID") != hdr(events[-1], "EventID") \
                or not isinstance(anchor.get("LastEventID"), str):
            statuses.append(INVALID)
        if anchor.get("PolicyID") != hdr(events[0], "PolicyID"):
            statuses.append(INVALID)
    # anchor timestamp format only (I-6/I-7)
    ts = anchor.get("Timestamp")
    if not _is_int(ts) or ts < 0:
        statuses.append(INVALID)
    # AnchorTarget (I-7)
    target = anchor.get("AnchorTarget")
    if target is not None:
        if not isinstance(target, dict) \
                or target.get("Type") not in ("BLOCKCHAIN", "TSA", "DATABASE", "PUBLIC_SERVICE"):
            statuses.append(INVALID)
        elif "Proof" in target and not isinstance(target["Proof"], str):
            statuses.append(INVALID)
        elif not target.get("Proof"):
            statuses.append(INDET)  # MISSING_ANCHOR_PROOF
    # external anchor (I-6): caller-supplied result only
    if external_anchor_result is True:
        pass
    elif external_anchor_result is False:
        statuses.append(INVALID)
    else:
        statuses.append(INDET)
    return combine(*statuses)

def verify_chain(events, public_key_b64=None, prior_hash=None, require_sign_algo=None):
    if not isinstance(events, list):
        return INVALID
    statuses = [verify_event(e, public_key_b64, require_sign_algo, check_signature=False) for e in events]
    seqs = [_int_value(e.get("Header", {}).get("SequenceNum"))
            if isinstance(e, dict) else None for e in events]
    for a, b in zip(seqs, seqs[1:]):
        if a is None or b is None or b != a + 1:
            statuses.append(INVALID)  # SEQUENCE_GAP
    prior_ok = prior_hash is not None and isinstance(prior_hash, str) \
        and _HEX64.match(prior_hash) is not None
    if prior_hash is not None and not prior_ok:
        statuses.append(INDET)  # PRIOR_HASH_MALFORMED; other checks still run
    prev_recomputed = prior_hash.lower() if prior_ok else None
    for idx, e in enumerate(events):
        sec = e.get("Security", {}) if isinstance(e, dict) else {}
        prev = sec.get("PrevHash")
        parsed = _parse_hash_value(prev) if prev is not None else None
        has_prev = parsed is not None and parsed[1] != "0" * 64
        if idx == 0:
            if prior_hash is not None and prior_ok and not has_prev:
                statuses.append(INDET)  # CHAIN_NOT_USED
            elif not has_prev and e.get("Header", {}).get("EventType") != "INIT" \
                    and prior_hash is None:
                statuses.append(INDET)
        else:
            if not has_prev:
                statuses.append(INDET)
            elif prev_recomputed is not None and parsed[1] != prev_recomputed:
                statuses.append(INVALID)
        _, prev_recomputed = compute_event_hash(e) if isinstance(e, dict) else (INVALID, None)
    return combine(*statuses)

def verify_inclusion(event_hash, index, tree_size, proof, root, root_authenticated=None):
    if not isinstance(event_hash, str) or not _HEX64.match(event_hash) \
            or not isinstance(root, str) or not _HEX64.match(root) \
            or not _is_int(index) or not _is_int(tree_size) \
            or not isinstance(proof, list) \
            or any(not isinstance(p, str) or not _HEX64.match(p) for p in proof):
        return INVALID
    computed = inclusion_root(bytes.fromhex(event_hash.lower()), index, tree_size,
                              [bytes.fromhex(p.lower()) for p in proof])
    if computed is None or computed.hex() != root.lower():
        return INVALID
    if root_authenticated is True:
        return VALID
    return INDET  # ROOT_NOT_AUTHENTICATED (I-6)
