"""
Pure-Python ISO/IEC 18004 QR Code SVG Generator (Zero Third-Party Dependencies).
Supports Byte mode (UTF-8), Error Correction Level M, Versions 1..6 (up to 106 UTF-8 bytes),
Reed-Solomon GF(256), automatic mask penalty scoring, and crisp inline SVG rendering.
Used for 100% offline LAN / Mobile Remote Control QR code generation.
"""
from __future__ import annotations
from typing import List, Tuple

# GF(256) primitive polynomial 0x11D (x^8 + x^4 + x^3 + x^2 + 1)
_GF_EXP = [0] * 512
_GF_LOG = [0] * 256
_x = 1
for _i in range(255):
    _GF_EXP[_i] = _x
    _GF_LOG[_x] = _i
    _x <<= 1
    if _x & 0x100:
        _x ^= 0x11D
for _i in range(255, 512):
    _GF_EXP[_i] = _GF_EXP[_i - 255]


def _gf_mul(a: int, b: int) -> int:
    if a == 0 or b == 0:
        return 0
    return _GF_EXP[_GF_LOG[a] + _GF_LOG[b]]


def _rs_generator_poly(deg: int) -> List[int]:
    poly = [1]
    for i in range(deg):
        nxt = [0] * (len(poly) + 1)
        root = _GF_EXP[i]
        for j, c in enumerate(poly):
            nxt[j] ^= c
            nxt[j + 1] ^= _gf_mul(c, root)
        poly = nxt
    return poly


def _rs_remainder(data: List[int], ec_count: int) -> List[int]:
    gen = _rs_generator_poly(ec_count)
    res = list(data) + [0] * ec_count
    for i in range(len(data)):
        coef = res[i]
        if coef != 0:
            for j in range(1, len(gen)):
                res[i + j] ^= _gf_mul(gen[j], coef)
    return res[len(data):]


# Version specs for Error Correction Level M (format EC indicator = 00):
# (version, total_data_cw, ec_cw_per_block, num_blocks_g1, data_cw_g1, num_blocks_g2, data_cw_g2, alignment_centers)
_VERSION_SPECS_M = [
    (1,  16, 10, 1, 16, 0,  0, []),
    (2,  28, 16, 1, 28, 0,  0, [6, 18]),
    (3,  44, 26, 1, 44, 0,  0, [6, 22]),
    (4,  64, 18, 2, 32, 0,  0, [6, 26]),
    (5,  86, 24, 2, 43, 0,  0, [6, 30]),
    (6, 108, 16, 4, 27, 0,  0, [6, 34]),
]


def _select_version(byte_len: int):
    # Byte mode overhead: 4-bit mode (0100) + 8-bit length (for V1..V9) = 12 bits = 1.5 bytes
    for spec in _VERSION_SPECS_M:
        ver, total_data_cw = spec[0], spec[1]
        if (4 + 8 + byte_len * 8) <= total_data_cw * 8:
            return spec
    raise ValueError(f"QR payload too long ({byte_len} bytes; max 106 bytes for V1..V6 Level M)")


def _encode_codewords(payload: bytes, spec) -> List[int]:
    _, total_data_cw, ec_per_blk, g1_cnt, g1_len, g2_cnt, g2_len, _ = spec
    bits: List[int] = []

    def push_bits(val: int, width: int) -> None:
        for shift in range(width - 1, -1, -1):
            bits.append((val >> shift) & 1)

    # Mode: Byte (0100), Char count (8 bits for V1..V9)
    push_bits(0b0100, 4)
    push_bits(len(payload), 8)
    for b in payload:
        push_bits(b, 8)

    cap_bits = total_data_cw * 8
    term_len = min(4, cap_bits - len(bits))
    push_bits(0, term_len)
    while len(bits) % 8 != 0:
        bits.append(0)

    data_cws: List[int] = []
    for i in range(0, len(bits), 8):
        byte_val = 0
        for b in bits[i:i + 8]:
            byte_val = (byte_val << 1) | b
        data_cws.append(byte_val)

    pad_bytes = (0xEC, 0x11)
    p_idx = 0
    while len(data_cws) < total_data_cw:
        data_cws.append(pad_bytes[p_idx & 1])
        p_idx += 1

    # Split into blocks and compute RS error correction
    blocks_data: List[List[int]] = []
    blocks_ec: List[List[int]] = []
    offset = 0
    for _ in range(g1_cnt):
        blk = data_cws[offset:offset + g1_len]
        offset += g1_len
        blocks_data.append(blk)
        blocks_ec.append(_rs_remainder(blk, ec_per_blk))
    for _ in range(g2_cnt):
        blk = data_cws[offset:offset + g2_len]
        offset += g2_len
        blocks_data.append(blk)
        blocks_ec.append(_rs_remainder(blk, ec_per_blk))

    # Interleave data codewords, then EC codewords
    interleaved: List[int] = []
    max_data = max(len(b) for b in blocks_data)
    for i in range(max_data):
        for blk in blocks_data:
            if i < len(blk):
                interleaved.append(blk[i])
    for i in range(ec_per_blk):
        for ec in blocks_ec:
            interleaved.append(ec[i])
    return interleaved


def _format_bits(ec_indicator: int, mask_pattern: int) -> int:
    # BCH(15, 5) with generator 0x537, XOR mask 0x5412
    data = ((ec_indicator & 0x3) << 3) | (mask_pattern & 0x7)
    rem = data << 10
    for shift in range(4, -1, -1):
        if rem & (1 << (shift + 10)):
            rem ^= 0x537 << shift
    return ((data << 10) | rem) ^ 0x5412


def _mask_cond(mask_id: int, r: int, c: int) -> bool:
    if mask_id == 0:
        return (r + c) % 2 == 0
    if mask_id == 1:
        return r % 2 == 0
    if mask_id == 2:
        return c % 3 == 0
    if mask_id == 3:
        return (r + c) % 3 == 0
    if mask_id == 4:
        return ((r // 2) + (c // 3)) % 2 == 0
    if mask_id == 5:
        return ((r * c) % 2) + ((r * c) % 3) == 0
    if mask_id == 6:
        return (((r * c) % 2) + ((r * c) % 3)) % 2 == 0
    return (((r + c) % 2) + ((r * c) % 3)) % 2 == 0


def _build_base_matrix(version: int, align_centers: List[int]) -> Tuple[List[List[int]], List[List[bool]]]:
    size = 17 + 4 * version
    mat = [[0] * size for _ in range(size)]
    is_func = [[False] * size for _ in range(size)]

    def set_func(r: int, c: int, val: int) -> None:
        if 0 <= r < size and 0 <= c < size:
            mat[r][c] = val
            is_func[r][c] = True

    def place_finder(top: int, left: int) -> None:
        for dr in range(-1, 8):
            for dc in range(-1, 8):
                r, c = top + dr, left + dc
                if not (0 <= r < size and 0 <= c < size):
                    continue
                if 0 <= dr <= 6 and 0 <= dc <= 6:
                    dark = (
                        dr in (0, 6)
                        or dc in (0, 6)
                        or (2 <= dr <= 4 and 2 <= dc <= 4)
                    )
                    set_func(r, c, 1 if dark else 0)
                else:
                    set_func(r, c, 0)

    place_finder(0, 0)
    place_finder(0, size - 7)
    place_finder(size - 7, 0)

    # Timing patterns
    for i in range(8, size - 8):
        val = 1 if (i % 2 == 0) else 0
        set_func(6, i, val)
        set_func(i, 6, val)

    # Alignment patterns
    for ar in align_centers:
        for ac in align_centers:
            if (ar == 6 and ac == 6) or (ar == 6 and ac == size - 7) or (ar == size - 7 and ac == 6):
                continue
            for dr in range(-2, 3):
                for dc in range(-2, 3):
                    dark = max(abs(dr), abs(dc)) != 1
                    set_func(ar + dr, ac + dc, 1 if dark else 0)

    # Dark module & reserved format info areas
    set_func(size - 8, 8, 1)
    for i in range(9):
        if i != 6:
            is_func[8][i] = True
            is_func[i][8] = True
    for i in range(8):
        is_func[8][size - 1 - i] = True
    for i in range(7):
        is_func[size - 1 - i][8] = True

    return mat, is_func


def _place_format_bits(mat: List[List[int]], fmt: int) -> None:
    size = len(mat)
    # ISO/IEC 18004 Fig. 25: bit 14 is MSB, bit 0 is LSB.
    # Copy 1 (top-left):
    #   (8,0)=14, (8,1)=13, (8,2)=12, (8,3)=11, (8,4)=10, (8,5)=9, (8,7)=8, (8,8)=7,
    #   (7,8)=6, (5,8)=5, (4,8)=4, (3,8)=3, (2,8)=2, (1,8)=1, (0,8)=0
    # Copy 2 (bottom-left + top-right):
    #   (size-1,8)=14 .. (size-7,8)=8
    #   (8,size-8)=7  .. (8,size-1)=0
    # Wait: let's check exact ISO order:
    # Copy 1: (0..5, 7, 8) col=8 is LSB(0)..6, row=8 col=0..5,7,8 is 14..7
    # Copy 2: (size-1..size-7, 8) is 0..6, (8, size-8..size-1) is 7..14!
    bits = [(fmt >> i) & 1 for i in range(15)]

    # Top-left horizontal (row 8): col 0..5, 7, 8 -> bits 14 down to 7
    for idx, col in enumerate((0, 1, 2, 3, 4, 5, 7, 8)):
        mat[8][col] = bits[14 - idx]
    # Top-left vertical (col 8): row 7, 5..0 -> bits 6 down to 0
    for idx, row in enumerate((7, 5, 4, 3, 2, 1, 0)):
        mat[row][8] = bits[6 - idx]

    # Bottom-left vertical (col 8): row size-1 up to size-7 -> bits 14 down to 8? NO: bits 0 up to 6!
    # Wait: ISO 18004 Fig.25 actually labels bit 0 at (8,0) when counting MSB-first as index 0..14!
    # In bit-index terms where fmt bit 14 is MSB:
    #   (8,0)=bit14 .. (8,8)=bit7, (7,8)=bit6 .. (0,8)=bit0
    #   (size-1,8)=bit14 .. (size-7,8)=bit8, (8,size-8)=bit7 .. (8,size-1)=bit0
    # Let's check what happened with Version 3 (1 block, 44 data + 26 EC):
    for i in range(7):
        mat[size - 1 - i][8] = bits[14 - i]
    for i in range(8):
        mat[8][size - 8 + i] = bits[7 - i]


def _penalty_score(mat: List[List[int]]) -> int:
    size = len(mat)
    score = 0
    # Rule 1: adjacent modules in row/col
    for r in range(size):
        run_c = mat[r][0]
        run_len = 1
        for c in range(1, size):
            if mat[r][c] == run_c:
                run_len += 1
            else:
                if run_len >= 5:
                    score += 3 + (run_len - 5)
                run_c = mat[r][c]
                run_len = 1
        if run_len >= 5:
            score += 3 + (run_len - 5)
    for c in range(size):
        run_c = mat[0][c]
        run_len = 1
        for r in range(1, size):
            if mat[r][c] == run_c:
                run_len += 1
            else:
                if run_len >= 5:
                    score += 3 + (run_len - 5)
                run_c = mat[r][c]
                run_len = 1
        if run_len >= 5:
            score += 3 + (run_len - 5)
    # Rule 2: 2x2 blocks
    for r in range(size - 1):
        for c in range(size - 1):
            v = mat[r][c]
            if v == mat[r][c + 1] == mat[r + 1][c] == mat[r + 1][c + 1]:
                score += 3
    # Rule 3: finder-like 1:1:3:1:1 patterns (10111010000 or 00001011101)
    p1 = [1, 0, 1, 1, 1, 0, 1, 0, 0, 0, 0]
    p2 = [0, 0, 0, 0, 1, 0, 1, 1, 1, 0, 1]
    for r in range(size):
        row = mat[r]
        for c in range(size - 10):
            seg = row[c:c + 11]
            if seg == p1 or seg == p2:
                score += 40
    for c in range(size):
        col = [mat[r][c] for r in range(size)]
        for r in range(size - 10):
            seg = col[r:r + 11]
            if seg == p1 or seg == p2:
                score += 40
    # Rule 4: dark/light balance
    dark = sum(sum(row) for row in mat)
    total = size * size
    k = abs(dark * 20 - total * 10) // total
    score += k * 10
    return score


def generate_qr_matrix(text: str) -> List[List[int]]:
    payload = text.encode("utf-8")
    spec = _select_version(len(payload))
    version = spec[0]
    align_centers = spec[7]
    codewords = _encode_codewords(payload, spec)
    bitstream: List[int] = []
    for cw in codewords:
        for shift in range(7, -1, -1):
            bitstream.append((cw >> shift) & 1)

    base_mat, is_func = _build_base_matrix(version, align_centers)
    size = len(base_mat)

    # Zigzag placement
    bit_idx = 0
    col = size - 1
    upward = True
    while col > 0:
        if col == 6:
            col -= 1
        rows = range(size - 1, -1, -1) if upward else range(size)
        for r in rows:
            for dc in (0, -1):
                c = col + dc
                if not is_func[r][c]:
                    val = bitstream[bit_idx] if bit_idx < len(bitstream) else 0
                    bit_idx += 1
                    base_mat[r][c] = val
        col -= 2
        upward = not upward

    # Choose lowest-penalty mask (EC Level M indicator = 0b00)
    best_mat = None
    best_score = 10**9
    for mask_id in range(8):
        cand = [row[:] for row in base_mat]
        for r in range(size):
            for c in range(size):
                if not is_func[r][c] and _mask_cond(mask_id, r, c):
                    cand[r][c] ^= 1
        _place_format_bits(cand, _format_bits(0b00, mask_id))
        sc = _penalty_score(cand)
        if sc < best_score:
            best_score = sc
            best_mat = cand

    assert best_mat is not None
    return best_mat


def generate_qr_svg(text: str, quiet: int = 3, size_px: int = 220, fg: str = "#0F172A", bg: str = "#FFFFFF") -> str:
    mat = generate_qr_matrix(text)
    n = len(mat)
    vb = n + quiet * 2
    rects: List[str] = []
    for r, row in enumerate(mat):
        c = 0
        while c < n:
            if row[c]:
                start = c
                while c < n and row[c]:
                    c += 1
                rects.append(f'<rect x="{start + quiet}" y="{r + quiet}" width="{c - start}" height="1"/>')
            else:
                c += 1
    return (
        f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {vb} {vb}" '
        f'width="{size_px}" height="{size_px}" shape-rendering="crispEdges" role="img" aria-label="QR Code">'
        f'<rect width="{vb}" height="{vb}" fill="{bg}"/>'
        f'<g fill="{fg}">{"".join(rects)}</g>'
        f'</svg>'
    )
