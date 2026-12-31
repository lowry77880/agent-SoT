"""Phase 5 Slice 1: Rigid 3D coordinate frames, unit conversion, and exact primitive geometry (stdlib only)."""
import math
from .core import SotError
from .units_builtin import BUILTIN_UNITS

SUPPORTED_PRIMITIVE_TYPES = frozenset({"box", "cylinder", "cone", "sphere"})
_EPS = 1e-9
_ORTHO_TOL = 1e-5
_AXIS_INDEX = {"x": 0, "y": 1, "z": 2}


def _length_scale(unit):
    if not isinstance(unit, str) or not unit.strip():
        raise SotError("[INV-19.invalid_frame] length unit must be a non-empty string")
    u = unit.strip()
    meta = BUILTIN_UNITS.get(u)
    if meta is None:
        for rec in BUILTIN_UNITS.values():
            if u in (rec.get("aliases") or []):
                meta = rec
                break
    if meta is None or meta.get("dimension") != "length":
        raise SotError(f"[INV-19.invalid_frame] unsupported length unit '{unit}'")
    return float(meta["scale"])


def to_metres(val, unit, label="length"):
    if isinstance(val, bool) or not isinstance(val, (int, float)) or not math.isfinite(val):
        raise SotError(f"[INV-19.invalid_dimension] {label} must be a finite number")
    return float(val) * _length_scale(unit)


def vec3_to_metres(vec, unit, label="vector"):
    if not isinstance(vec, (list, tuple)) or len(vec) != 3:
        raise SotError(f"[INV-19.invalid_frame] {label} must be a 3-element numeric array [x, y, z]")
    scale = _length_scale(unit)
    out = []
    for c in vec:
        if isinstance(c, bool) or not isinstance(c, (int, float)) or not math.isfinite(c):
            raise SotError(f"[INV-19.invalid_frame] {label} elements must be finite numbers")
        out.append(float(c) * scale)
    return out


def vec3_raw(vec, label="vector"):
    if not isinstance(vec, (list, tuple)) or len(vec) != 3:
        raise SotError(f"[INV-19.invalid_frame] {label} must be a 3-element numeric array [x, y, z]")
    out = []
    for c in vec:
        if isinstance(c, bool) or not isinstance(c, (int, float)) or not math.isfinite(c):
            raise SotError(f"[INV-19.invalid_frame] {label} elements must be finite numbers")
        out.append(float(c))
    return out


def v_add(a, b):
    return [a[0] + b[0], a[1] + b[1], a[2] + b[2]]


def v_sub(a, b):
    return [a[0] - b[0], a[1] - b[1], a[2] - b[2]]


def v_scale(a, s):
    return [a[0] * s, a[1] * s, a[2] * s]


def v_dot(a, b):
    return a[0] * b[0] + a[1] * b[1] + a[2] * b[2]


def v_cross(a, b):
    return [
        a[1] * b[2] - a[2] * b[1],
        a[2] * b[0] - a[0] * b[2],
        a[0] * b[1] - a[1] * b[0],
    ]


def v_norm(a):
    return math.sqrt(v_dot(a, a))


def v_unit(a, label="direction"):
    n = v_norm(a)
    if n < _EPS:
        raise SotError(f"[INV-19.invalid_dimension] {label} must be non-zero")
    return [a[0] / n, a[1] / n, a[2] / n]


def mat3_identity():
    return [[1.0, 0.0, 0.0], [0.0, 1.0, 0.0], [0.0, 0.0, 1.0]]


def mat3_mul(a, b):
    return [
        [sum(a[i][k] * b[k][j] for k in range(3)) for j in range(3)]
        for i in range(3)
    ]


def mat3_vec(m, v):
    return [
        m[0][0] * v[0] + m[0][1] * v[1] + m[0][2] * v[2],
        m[1][0] * v[0] + m[1][1] * v[1] + m[1][2] * v[2],
        m[2][0] * v[0] + m[2][1] * v[1] + m[2][2] * v[2],
    ]


def mat3_T(m):
    return [[m[j][i] for j in range(3)] for i in range(3)]


def mat3_det(m):
    return (
        m[0][0] * (m[1][1] * m[2][2] - m[1][2] * m[2][1])
        - m[0][1] * (m[1][0] * m[2][2] - m[1][2] * m[2][0])
        + m[0][2] * (m[1][0] * m[2][1] - m[1][1] * m[2][0])
    )


def validate_rotation_matrix(m):
    if not isinstance(m, (list, tuple)) or len(m) != 3:
        raise SotError("[INV-19.non_rigid_transform] rotation matrix must be 3x3")
    mat = []
    for row in m:
        if not isinstance(row, (list, tuple)) or len(row) != 3:
            raise SotError("[INV-19.non_rigid_transform] rotation matrix must be 3x3")
        r = []
        for c in row:
            if isinstance(c, bool) or not isinstance(c, (int, float)) or not math.isfinite(c):
                raise SotError("[INV-19.non_rigid_transform] rotation matrix entries must be finite numbers")
            r.append(float(c))
        mat.append(r)
    det = mat3_det(mat)
    if det < 0:
        raise SotError(f"[INV-19.non_rigid_transform] mirroring transform rejected (det={det:.6f})")
    if abs(det - 1.0) > _ORTHO_TOL:
        raise SotError(f"[INV-19.non_rigid_transform] scaling/non-rigid transform rejected (det={det:.6f})")
    prod = mat3_mul(mat3_T(mat), mat)
    for i in range(3):
        for j in range(3):
            target = 1.0 if i == j else 0.0
            if abs(prod[i][j] - target) > _ORTHO_TOL:
                raise SotError("[INV-19.non_rigid_transform] rotation matrix is not orthonormal (scale/shear rejected)")
    return mat


def euler_deg_to_mat3(angles):
    rx, ry, rz = [math.radians(a) for a in vec3_raw(angles, "euler_deg")]
    cx, sx = math.cos(rx), math.sin(rx)
    cy, sy = math.cos(ry), math.sin(ry)
    cz, sz = math.cos(rz), math.sin(rz)
    Rx = [[1.0, 0.0, 0.0], [0.0, cx, -sx], [0.0, sx, cx]]
    Ry = [[cy, 0.0, sy], [0.0, 1.0, 0.0], [-sy, 0.0, cy]]
    Rz = [[cz, -sz, 0.0], [sz, cz, 0.0], [0.0, 0.0, 1.0]]
    return mat3_mul(Rz, mat3_mul(Ry, Rx))


def quat_to_mat3(q):
    if not isinstance(q, (list, tuple)) or len(q) != 4:
        raise SotError("[INV-19.non_rigid_transform] quaternion must be [x, y, z, w]")
    vals = []
    for c in q:
        if isinstance(c, bool) or not isinstance(c, (int, float)) or not math.isfinite(c):
            raise SotError("[INV-19.non_rigid_transform] quaternion entries must be finite numbers")
        vals.append(float(c))
    n = math.sqrt(sum(c * c for c in vals))
    if n < _EPS:
        raise SotError("[INV-19.non_rigid_transform] quaternion cannot be zero")
    x, y, z, w = [c / n for c in vals]
    return [
        [1 - 2 * (y * y + z * z), 2 * (x * y - z * w), 2 * (x * z + y * w)],
        [2 * (x * y + z * w), 1 - 2 * (x * x + z * z), 2 * (y * z - x * w)],
        [2 * (x * z - y * w), 2 * (y * z + x * w), 1 - 2 * (x * x + y * y)],
    ]


def parse_rotation(rot):
    """Parse and validate a rigid rotation spec into a canonical 3x3 proper rotation matrix."""
    if rot is None or rot == {}:
        return mat3_identity()
    if not isinstance(rot, dict):
        raise SotError("[INV-19.non_rigid_transform] rotation must be an object")
    for forbidden in ("scale", "scaling", "mirror", "reflection", "shear"):
        if forbidden in rot:
            raise SotError(f"[INV-19.non_rigid_transform] '{forbidden}' is forbidden; only rigid transforms allowed")
    allowed = {"euler_deg", "quaternion", "matrix"}
    unknown = sorted(k for k in rot if k not in allowed)
    if unknown:
        raise SotError(f"[INV-19.non_rigid_transform] unknown rotation key(s): {', '.join(unknown)}")
    present = [k for k in ("matrix", "quaternion", "euler_deg") if k in rot]
    if len(present) > 1:
        raise SotError("[INV-19.non_rigid_transform] specify only one of matrix, quaternion, or euler_deg")
    if not present:
        return mat3_identity()
    key = present[0]
    if key == "matrix":
        return validate_rotation_matrix(rot["matrix"])
    if key == "quaternion":
        return validate_rotation_matrix(quat_to_mat3(rot["quaternion"]))
    return validate_rotation_matrix(euler_deg_to_mat3(rot["euler_deg"]))


def compose_tf(tf_parent, tf_local):
    Rp, tp = tf_parent
    Rl, tl = tf_local
    return mat3_mul(Rp, Rl), v_add(mat3_vec(Rp, tl), tp)


def transform_point(tf, pt):
    R, t = tf
    return v_add(mat3_vec(R, pt), t)


def transform_dir(tf, d):
    return mat3_vec(tf[0], d)


def collect_frames(st):
    """Return {frame_id: frame_data} for all active coord_frame entities in state."""
    out = {}
    for eid, ent in (st.get("entities") or {}).items():
        if ent.get("kind") == "coord_frame":
            d = ent.get("data") if isinstance(ent.get("data"), dict) else {}
            out[eid] = d
    return out


def resolve_frame_transform(frames, frame_id):
    """Resolve frame_id to (R_world, t_world, chain_frame_ids) or raise INV-19 error."""
    if not frame_id or frame_id not in frames:
        raise SotError(f"[INV-19.invalid_frame] unknown coordinate frame '{frame_id}'")
    chain = []
    seen = set()
    cur = frame_id
    while cur is not None:
        if cur in seen:
            raise SotError(f"[INV-19.frame_cycle] coordinate frame cycle detected involving '{cur}'")
        if cur not in frames:
            raise SotError(f"[INV-19.invalid_frame] frame '{frame_id}' references unknown ancestor '{cur}'")
        seen.add(cur)
        chain.append(cur)
        cur = frames[cur].get("parent_frame")
    tf = (mat3_identity(), [0.0, 0.0, 0.0])
    for fid in reversed(chain):
        fd = frames[fid]
        R = fd.get("rotation_matrix") or mat3_identity()
        t = fd.get("translation_m") or [0.0, 0.0, 0.0]
        tf = compose_tf(tf, (R, t))
    return tf[0], tf[1], list(reversed(chain))


def shape_to_world(shape, tf):
    """Derive world-space primitive descriptor and AABB from a local primitive shape and rigid transform."""
    stype = shape.get("type")
    if stype not in SUPPORTED_PRIMITIVE_TYPES:
        return {"type": stype or "unknown", "supported": False, "id": shape.get("id")}
    offset = shape.get("offset_m") or [0.0, 0.0, 0.0]
    center = transform_point(tf, offset)
    R = tf[0]
    axes = [[R[r][c] for r in range(3)] for c in range(3)]
    if stype == "sphere":
        r = float(shape["radius_m"])
        aabb = ([center[i] - r for i in range(3)], [center[i] + r for i in range(3)])
        return {"type": "sphere", "supported": True, "id": shape.get("id"), "center": center, "radius": r, "aabb": aabb}
    if stype == "box":
        sx, sy, sz = [float(x) for x in shape["size_m"]]
        hx, hy, hz = sx * 0.5, sy * 0.5, sz * 0.5
        ext = [
            abs(axes[0][i]) * hx + abs(axes[1][i]) * hy + abs(axes[2][i]) * hz
            for i in range(3)
        ]
        aabb = ([center[i] - ext[i] for i in range(3)], [center[i] + ext[i] for i in range(3)])
        return {
            "type": "box", "supported": True, "id": shape.get("id"),
            "center": center, "axes": axes, "half": [hx, hy, hz], "aabb": aabb,
        }
    axis_name = shape.get("axis", "z")
    ax = axes[_AXIS_INDEX.get(axis_name, 2)]
    h = float(shape["height_m"])
    if stype == "cylinder":
        r = float(shape["radius_m"])
        ext = [
            0.5 * h * abs(ax[i]) + r * math.sqrt(max(0.0, 1.0 - ax[i] * ax[i]))
            for i in range(3)
        ]
        aabb = ([center[i] - ext[i] for i in range(3)], [center[i] + ext[i] for i in range(3)])
        return {
            "type": "cylinder", "supported": True, "id": shape.get("id"),
            "center": center, "axis": ax, "radius": r, "height": h, "aabb": aabb,
        }
    # cone (frustum)
    rb = float(shape["bottom_radius_m"])
    rt = float(shape["top_radius_m"])
    rmax = max(rb, rt)
    ext = [
        0.5 * h * abs(ax[i]) + rmax * math.sqrt(max(0.0, 1.0 - ax[i] * ax[i]))
        for i in range(3)
    ]
    aabb = ([center[i] - ext[i] for i in range(3)], [center[i] + ext[i] for i in range(3)])
    return {
        "type": "cone", "supported": True, "id": shape.get("id"),
        "center": center, "axis": ax, "bottom_radius": rb, "top_radius": rt, "height": h, "aabb": aabb,
    }


def capsule_world(p0, p1, radius, seg_id=None):
    lo = [min(p0[i], p1[i]) - radius for i in range(3)]
    hi = [max(p0[i], p1[i]) + radius for i in range(3)]
    return {"type": "capsule", "supported": True, "id": seg_id, "p0": p0, "p1": p1, "radius": radius, "aabb": (lo, hi)}


def aabb_overlap(a, b, margin=0.0):
    (alo, ahi), (blo, bhi) = a, b
    for i in range(3):
        if ahi[i] + margin < blo[i] - _EPS or bhi[i] + margin < alo[i] - _EPS:
            return False
    return True


def _support(prim, d, inflate=0.0):
    dn = v_norm(d)
    du = [d[0] / dn, d[1] / dn, d[2] / dn] if dn > _EPS else [1.0, 0.0, 0.0]
    t = prim["type"]
    if t == "sphere":
        return v_add(prim["center"], v_scale(du, prim["radius"] + inflate))
    if t == "box":
        p = list(prim["center"])
        for ax, h in zip(prim["axes"], prim["half"]):
            sgn = 1.0 if v_dot(ax, du) >= 0.0 else -1.0
            p = v_add(p, v_scale(ax, sgn * h))
        return v_add(p, v_scale(du, inflate)) if inflate > 0 else p
    if t == "cylinder":
        ax = prim["axis"]
        h2 = prim["height"] * 0.5
        proj = v_dot(du, ax)
        base = v_add(prim["center"], v_scale(ax, h2 if proj >= 0.0 else -h2))
        perp = v_sub(du, v_scale(ax, proj))
        pn = v_norm(perp)
        if pn > _EPS:
            base = v_add(base, v_scale(perp, prim["radius"] / pn))
        return v_add(base, v_scale(du, inflate)) if inflate > 0 else base
    if t == "cone":
        ax = prim["axis"]
        h2 = prim["height"] * 0.5
        proj = v_dot(du, ax)
        perp = v_sub(du, v_scale(ax, proj))
        pn = v_norm(perp)
        perp_u = v_scale(perp, 1.0 / pn) if pn > _EPS else [0.0, 0.0, 0.0]
        p_bot = v_add(v_add(prim["center"], v_scale(ax, -h2)), v_scale(perp_u, prim["bottom_radius"]))
        p_top = v_add(v_add(prim["center"], v_scale(ax, h2)), v_scale(perp_u, prim["top_radius"]))
        best = p_top if v_dot(p_top, du) >= v_dot(p_bot, du) else p_bot
        return v_add(best, v_scale(du, inflate)) if inflate > 0 else best
    if t == "capsule":
        end = prim["p1"] if v_dot(prim["p1"], du) >= v_dot(prim["p0"], du) else prim["p0"]
        return v_add(end, v_scale(du, prim["radius"] + inflate))
    raise SotError(f"[INV-21.invalid_check_record] unsupported primitive type '{t}' in GJK")


def _same_dir(a, b):
    return v_dot(a, b) > 0.0


def _handle_simplex(simplex, d):
    if len(simplex) == 2:
        a, b = simplex[1], simplex[0]
        ab = v_sub(b, a)
        ao = v_scale(a, -1.0)
        if _same_dir(ab, ao):
            d[:] = v_cross(v_cross(ab, ao), ab)
            if v_norm(d) < _EPS:
                # origin lies on segment AB
                return True
        else:
            simplex[:] = [a]
            d[:] = ao
        return False
    if len(simplex) == 3:
        a, b, c = simplex[2], simplex[1], simplex[0]
        ab, ac, ao = v_sub(b, a), v_sub(c, a), v_scale(a, -1.0)
        abc = v_cross(ab, ac)
        if _same_dir(v_cross(abc, ac), ao):
            if _same_dir(ac, ao):
                simplex[:] = [c, a]
                d[:] = v_cross(v_cross(ac, ao), ac)
            else:
                simplex[:] = [b, a]
                return _handle_simplex(simplex, d)
        elif _same_dir(v_cross(ab, abc), ao):
            simplex[:] = [b, a]
            return _handle_simplex(simplex, d)
        else:
            if _same_dir(abc, ao):
                d[:] = abc
            else:
                simplex[:] = [b, c, a]
                d[:] = v_scale(abc, -1.0)
        return False
    # Tetrahedron (4 points)
    a, b, c, dd = simplex[3], simplex[2], simplex[1], simplex[0]
    ab, ac, ad, ao = v_sub(b, a), v_sub(c, a), v_sub(dd, a), v_scale(a, -1.0)
    abc = v_cross(ab, ac)
    acd = v_cross(ac, ad)
    adb = v_cross(ad, ab)
    if _same_dir(abc, ao):
        simplex[:] = [c, b, a]
        return _handle_simplex(simplex, d)
    if _same_dir(acd, ao):
        simplex[:] = [dd, c, a]
        return _handle_simplex(simplex, d)
    if _same_dir(adb, ao):
        simplex[:] = [b, dd, a]
        return _handle_simplex(simplex, d)
    return True


def primitives_intersect(pa, pb, min_gap=0.0):
    """Exact GJK intersection test between two convex world primitives (with optional clearance gap)."""
    if not pa.get("supported") or not pb.get("supported"):
        return None
    if not aabb_overlap(pa["aabb"], pb["aabb"], margin=min_gap):
        return False
    infl_a = max(0.0, float(min_gap)) * 0.5
    infl_b = max(0.0, float(min_gap)) * 0.5
    ca = pa.get("center") or v_scale(v_add(pa["p0"], pa["p1"]), 0.5)
    cb = pb.get("center") or v_scale(v_add(pb["p0"], pb["p1"]), 0.5)
    d = v_sub(ca, cb)
    if v_norm(d) < _EPS:
        d = [1.0, 0.0, 0.0]

    def mink(direction):
        return v_sub(_support(pa, direction, infl_a), _support(pb, v_scale(direction, -1.0), infl_b))

    pt = mink(d)
    simplex = [pt]
    d = v_scale(pt, -1.0)
    if v_norm(d) < _EPS:
        return True
    for _ in range(48):
        if v_norm(d) < _EPS:
            return True
        a = mink(d)
        if v_dot(a, d) < -1e-7:
            return False
        simplex.append(a)
        if _handle_simplex(simplex, d):
            return True
    return False


def discretize_arc_capsules(seg, radius, max_chord_err=1e-3):
    """Convert a world-space arc segment into conservative swept capsules (padded by sagitta)."""
    p0, p1 = seg["start"], seg["end"]
    c = seg["center"]
    n = v_unit(seg["normal"], "arc normal")
    r0 = v_sub(p0, c)
    r1 = v_sub(p1, c)
    rad = v_norm(r0)
    if rad < _EPS:
        return [capsule_world(p0, p1, radius, seg.get("segment_id"))]
    u = v_scale(r0, 1.0 / rad)
    v = v_cross(n, u)
    cos_a = max(-1.0, min(1.0, v_dot(r0, r1) / (rad * max(_EPS, v_norm(r1)))))
    sin_a = v_dot(v, v_scale(r1, 1.0 / max(_EPS, v_norm(r1))))
    angle = math.atan2(sin_a, cos_a)
    if angle <= 0.0:
        angle += 2.0 * math.pi
    steps = max(4, min(64, int(math.ceil(angle / max(0.05, 2.0 * math.acos(max(0.0, 1.0 - max_chord_err / max(rad, max_chord_err))))))))
    dtheta = angle / steps
    sagitta = rad * (1.0 - math.cos(dtheta * 0.5))
    eff_r = radius + sagitta
    pts = [p0]
    for i in range(1, steps):
        th = dtheta * i
        pt = v_add(c, v_add(v_scale(u, rad * math.cos(th)), v_scale(v, rad * math.sin(th))))
        pts.append(pt)
    pts.append(p1)
    return [capsule_world(pts[i], pts[i + 1], eff_r, f"{seg.get('segment_id')}#{i}") for i in range(steps)]
