#!/usr/bin/env python3
"""Printed-form claims in vendored receipts must carry evidence that contradicts the manuscript.

Why: the F11 near-miss. The audit published "the paper contradicts its own 6% anchor" from PDF
text extraction; pdftotext dropped a Symbol-font glyph and manufactured an arctan^2 the page never
printed. `agreement: false` in prose is the cheapest claim a pilot can make and the hardest for a
reader to audit, so the gate grades the evidence, not the sentence.

Rules over every `printed_form` claim in the JSON receipts under each --check pilot root
(vendored bytes only, so a clean clone without live pilot dirs grades identically):
  PRINTED-CLAIM-UNVERIFIED        active contradiction missing crop / crop_sha256 /
                                  visual_verified_by / pages / anchor; retracted without `erratum`
  PRINTED-CLAIM-STALE             declared crop absent, digest != crop_sha256, or over 256 KiB
  PRINTED-CLAIM-NO-CONTRADICTION  agreement is false, yet anchor.expr at anchor.args reproduces
                                  anchor.printed_pct within anchor.tol_rel - the math agrees
  PRINTED-CLAIM-EXTRACTOR         active contradiction without extractor provenance, or a vendored
                                  extractor text whose digest SHA256SUMS contradicts
  vacuous pass                    a pilot with no printed_form block carries no printed-form claim

The evaluator is a restricted ast walk over BinOp / UnaryOp / Constant / Name / Call with
{pi, atan, arctan, abs, sqrt}; eval() is never called, so a receipt can only ever ask for
arithmetic on its own pinned numbers.

Exit: 0 clean | 7 a printed-form claim violates the rules | 2 bad usage
"""
import argparse, ast, hashlib, json, math, pathlib, sys

CROP_CAP = 262144
FUNCS = {'atan': math.atan, 'arctan': math.atan, 'abs': abs, 'sqrt': math.sqrt}
CONSTS = {'pi': math.pi}
NON_ARG = {'expr', 'printed_pct', 'tol_rel', 'args'}
REQUIRED_SIGNOFF = ('crop', 'crop_sha256', 'visual_verified_by', 'pages', 'anchor')
REQUIRED_EXTRACTOR = ('tool', 'text_sha256', 'symbol_font_warnings')


def _ev(node, args):
    """One arithmetic node over pinned bindings; anything else raises."""
    if isinstance(node, ast.Expression):
        return _ev(node.body, args)
    if isinstance(node, ast.Constant):
        v = node.value
        if isinstance(v, bool) or not isinstance(v, (int, float)):
            raise ValueError('non-numeric constant')
        return float(v)
    if isinstance(node, ast.Name):
        if node.id in args:
            return float(args[node.id])
        if node.id in CONSTS:
            return CONSTS[node.id]
        raise ValueError('unknown name ' + node.id)
    if isinstance(node, ast.BinOp):
        l, r = _ev(node.left, args), _ev(node.right, args)
        if isinstance(node.op, ast.Add): return l + r
        if isinstance(node.op, ast.Sub): return l - r
        if isinstance(node.op, ast.Mult): return l * r
        if isinstance(node.op, ast.Div): return l / r
        if isinstance(node.op, ast.Pow): return l ** r
        if isinstance(node.op, ast.Mod): return l % r
        raise ValueError('unsupported operator')
    if isinstance(node, ast.UnaryOp):
        v = _ev(node.operand, args)
        if isinstance(node.op, ast.USub): return -v
        if isinstance(node.op, ast.UAdd): return v
        raise ValueError('unsupported unary operator')
    if isinstance(node, ast.Call):
        if (not isinstance(node.func, ast.Name) or node.func.id not in FUNCS
                or node.keywords
                or any(isinstance(a, ast.Starred) for a in node.args)):
            raise ValueError('unsupported call')
        return float(FUNCS[node.func.id](*[_ev(a, args) for a in node.args]))
    raise ValueError('unsupported syntax')


def anchor_pct(anchor):
    """The anchor expression recomputed as a percent, or None when it cannot be evaluated."""
    expr = anchor.get('expr')
    args = dict(anchor.get('args') or {})
    args.update({k: v for k, v in anchor.items()
                 if k not in NON_ARG and isinstance(v, (int, float)) and not isinstance(v, bool)})
    if not isinstance(expr, str) or not isinstance(anchor.get('printed_pct'), (int, float)):
        return None
    try:
        return 100.0 * _ev(ast.parse(expr, mode='eval'), args)
    except Exception:
        return None


def reproduces(anchor):
    calc, printed, tol = anchor_pct(anchor), anchor.get('printed_pct'), anchor.get('tol_rel')
    if calc is None or not isinstance(printed, (int, float)) or not isinstance(tol, (int, float)):
        return False
    diff = abs(calc - float(printed))
    return diff <= float(tol) * abs(printed) if printed else diff <= float(tol)


def _sums(pilot_root):
    out = {}
    p = pilot_root / 'SHA256SUMS'
    if p.is_file():
        for line in p.read_text(encoding='utf-8').splitlines():
            h, _, rel = line.partition('  ')
            out[rel.strip()] = h
    return out


def check_claim(claim, pilot_root, sums):
    v = []
    cid = str(claim.get('id', '<no-id>'))
    status = claim.get('status')
    disagree = claim.get('agreement') is False
    if status == 'retracted' and not str(claim.get('erratum') or '').strip():
        v.append(('UNVERIFIED', cid, 'retracted without a dated erratum'))
    if status == 'active' and disagree:
        missing = [k for k in REQUIRED_SIGNOFF if not claim.get(k)]
        if missing:
            v.append(('UNVERIFIED', cid, 'active contradiction missing ' + ','.join(missing)))
    crop, want = claim.get('crop'), claim.get('crop_sha256')
    if crop or want:
        if not (crop and want):
            v.append(('STALE', cid, 'crop declared without crop_sha256 or the reverse'))
        else:
            f = pilot_root / str(crop)
            if not f.is_file():
                v.append(('STALE', cid, 'vendored crop absent ' + str(crop)))
            else:
                data = f.read_bytes()
                if hashlib.sha256(data).hexdigest() != str(want):
                    v.append(('STALE', cid, 'crop digest != pinned crop_sha256'))
                if len(data) > CROP_CAP:
                    v.append(('STALE', cid, 'crop %d bytes over %d cap' % (len(data), CROP_CAP)))
    if disagree and isinstance(claim.get('anchor'), dict) and reproduces(claim['anchor']):
        v.append(('NO-CONTRADICTION', cid, 'anchor reproduces the printed percent; agreement is false'))
    ex = claim.get('extractor') if isinstance(claim.get('extractor'), dict) else {}
    if status == 'active' and disagree:
        lacking = [k for k in REQUIRED_EXTRACTOR if not ex.get(k)]
        if lacking:
            v.append(('EXTRACTOR', cid, 'active contradiction missing extractor.' + ','.join(lacking)))
        elif (sums and isinstance(ex.get('text'), str) and (pilot_root / ex['text']).is_file()
              and hashlib.sha256((pilot_root / ex['text']).read_bytes()).hexdigest() != ex.get('text_sha256')):
            v.append(('EXTRACTOR', cid, 'extractor text bytes contradict pinned text_sha256'))
    return v


def check_pilot(pilot_root):
    """(violations, n_claims) for one vendored pilot root; imports cleanly from six_pilot_vendor."""
    pilot_root = pathlib.Path(pilot_root)
    sums, viol, n = _sums(pilot_root), [], 0
    for f in sorted(pilot_root.rglob('*.json')):
        if f.name in ('pin.json', 'SHA256SUMS'):
            continue
        if b'printed_form' not in f.read_bytes():
            continue
        where = str(f.relative_to(pilot_root))
        try:
            doc = json.loads(f.read_text(encoding='utf-8'))
        except Exception:
            viol.append(('UNVERIFIED', where, 'receipt carrying printed_form does not parse'))
            continue
        pf = doc.get('printed_form') if isinstance(doc, dict) else None
        for claim in (pf if isinstance(pf, list) else [pf] if isinstance(pf, dict) else []):
            n += 1
            for code, cid, detail in check_claim(claim, pilot_root, sums):
                viol.append((code, '%s#%s' % (where, cid), detail))
    return viol, n


def main():
    ap = argparse.ArgumentParser(prog='printed_form_check.py')
    ap.add_argument('--check', nargs='+', required=True, metavar='PILOT_DIR',
                    help='vendored pilot roots (directories holding run/receipts/*.json)')
    a = ap.parse_args()
    viol, claims, pilots = [], 0, 0
    for raw in a.check:
        root = pathlib.Path(raw)
        if not root.is_dir():
            viol.append(('MISSING-PATH', raw, 'not a pilot directory'))
            continue
        pilots += 1
        got, n = check_pilot(root)
        claims += n
        viol += got
    for code, where, detail in viol:
        print('PRINTED-CLAIM-%s %s: %s' % (code, where, detail))
    print('printed_form_check: %s pilots=%d claims=%d violations=%d'
          % ('FAIL' if viol else 'OK', pilots, claims, len(viol)))
    return 7 if viol else 0


if __name__ == '__main__':
    sys.exit(main())
