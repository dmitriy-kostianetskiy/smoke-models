"""Animated "clean air" GLB for the Studio 3D layer (custom model, Z-up): a few gulls (white body, grey wings with black tips, yellow beak) circling
above the point, flapping and banking into the turn. One loop takes `period_real` seconds.

    python3 make_birds.py <outdir>
"""
import json, math, struct, sys

SPEED = 5  # Studio plays model animations at 5x (DEFAULT_ANIMATIONS)
BODY, WING, TIP, BEAK = range(4)  # materials


def material(name, rgb):
    return {'name': name, 'doubleSided': True,
            'pbrMetallicRoughness': {'baseColorFactor': rgb + [1.0], 'metallicFactor': 0.0, 'roughnessFactor': 0.9}}


def qmul(a, b):
    ax, ay, az, aw = a
    bx, by, bz, bw = b
    return (aw * bx + ax * bw + ay * bz - az * by,
            aw * by - ax * bz + ay * bw + az * bx,
            aw * bz + ax * by - ay * bx + az * bw,
            aw * bw - ax * bx - ay * by - az * bz)


def qaxis(axis, angle):
    s = math.sin(angle / 2)
    return (axis[0] * s, axis[1] * s, axis[2] * s, math.cos(angle / 2))


def icosphere(sub):
    t = (1 + 5 ** 0.5) / 2
    v = [(-1, t, 0), (1, t, 0), (-1, -t, 0), (1, -t, 0), (0, -1, t), (0, 1, t), (0, -1, -t), (0, 1, -t),
         (t, 0, -1), (t, 0, 1), (-t, 0, -1), (-t, 0, 1)]
    v = [tuple(c / math.sqrt(sum(x * x for x in p)) for c in p) for p in v]
    f = [(0, 11, 5), (0, 5, 1), (0, 1, 7), (0, 7, 10), (0, 10, 11), (1, 5, 9), (5, 11, 4), (11, 10, 2),
         (10, 7, 6), (7, 1, 8), (3, 9, 4), (3, 4, 2), (3, 2, 6), (3, 6, 8), (3, 8, 9), (4, 9, 5), (2, 4, 11),
         (6, 2, 10), (8, 6, 7), (9, 8, 1)]
    for _ in range(sub):
        cache, nf = {}, []

        def mid(a, b):
            k = (min(a, b), max(a, b))
            if k not in cache:
                p = [(v[a][i] + v[b][i]) / 2 for i in range(3)]
                n = math.sqrt(sum(x * x for x in p))
                v.append(tuple(x / n for x in p))
                cache[k] = len(v) - 1
            return cache[k]

        for a, b, c in f:
            ab, bc, ca = mid(a, b), mid(b, c), mid(c, a)
            nf += [(a, ab, ca), (b, bc, ab), (c, ca, bc), (ab, bc, ca)]
        f = nf
    return v, f


class Gltf:
    def __init__(self):
        self.buf, self.views, self.accs = bytearray(), [], []

    def add(self, data, fmt, count, ctype, typ, target=None, minmax=None):
        while len(self.buf) % 4:
            self.buf.append(0)
        off = len(self.buf)
        self.buf.extend(struct.pack('<%d%s' % (len(data), fmt), *data))
        view = {'buffer': 0, 'byteOffset': off, 'byteLength': len(self.buf) - off}
        if target:
            view['target'] = target
        self.views.append(view)
        acc = {'bufferView': len(self.views) - 1, 'componentType': ctype, 'count': count, 'type': typ}
        if minmax:
            acc['min'], acc['max'] = minmax
        self.accs.append(acc)
        return len(self.accs) - 1

    def primitive(self, verts, normals, tris, material):
        lo = [min(p[i] for p in verts) for i in range(3)]
        hi = [max(p[i] for p in verts) for i in range(3)]
        pos = self.add([c for p in verts for c in p], 'f', len(verts), 5126, 'VEC3', 34962, (lo, hi))
        nrm = self.add([c for p in normals for c in p], 'f', len(normals), 5126, 'VEC3', 34962)
        idx = self.add([i for t in tris for i in t], 'H', len(tris) * 3, 5123, 'SCALAR', 34963)
        return {'attributes': {'POSITION': pos, 'NORMAL': nrm}, 'indices': idx, 'material': material}


def build(birds, period_real=10.0, flaps=18, steps=96):
    period = period_real * SPEED
    g = Gltf()

    # Body: an ellipsoid along +x (forward), with a small head bump at the front.
    sv, sf = icosphere(2)
    body_v = [(x * 0.55, y * 0.16, z * 0.15) for x, y, z in sv]
    body_n = [(x / 0.55, y / 0.16, z / 0.15) for x, y, z in sv]
    body_n = [tuple(c / math.sqrt(sum(k * k for k in n)) for c in n) for n in body_n]
    # Wings: swept, tapering; grey inner part (root to elbow) and black tip, like a gull.
    def wing(side):
        root_lead, root_trail = (0.22, 0.0, 0.0), (-0.22, 0.0, 0.0)
        elbow_lead, elbow_trail = (0.12, 0.55 * side, 0.03), (-0.20, 0.55 * side, 0.03)
        tip_lead, tip_trail = (0.0, 0.85 * side, 0.01), (-0.20, 0.85 * side, 0.01)
        tip = (-0.18, 1.15 * side, -0.02)
        up = (0, 0, 1)

        def strip(pts, tris):
            if side < 0:
                tris = [(a, c, b) for a, b, c in tris]
            return pts, [up] * len(pts), tris

        inner = strip([root_lead, root_trail, elbow_lead, elbow_trail, tip_lead, tip_trail],
                      [(0, 1, 2), (1, 3, 2), (2, 3, 4), (3, 5, 4)])
        outer = strip([tip_lead, tip_trail, tip], [(0, 1, 2)])
        return [g.primitive(*inner, WING), g.primitive(*outer, TIP)]

    # Beak: a small yellow wedge in front of the head.
    beak = ([(0.52, 0.05, 0.02), (0.52, -0.05, 0.02), (0.52, 0.0, -0.05), (0.72, 0.0, 0.0)],
            [(-1, 0, 0.3), (-1, 0, 0.3), (-1, 0, -1), (1, 0, 0)],
            [(0, 3, 1), (1, 3, 2), (2, 3, 0), (0, 1, 2)])
    meshes = [{'primitives': [g.primitive(body_v, body_n, sf, BODY), g.primitive(*beak, BEAK)]}]
    for side in (1, -1):
        meshes.append({'primitives': wing(side)})
    tail = [(-0.45, 0.0, 0.0), (-0.85, 0.22, 0.0), (-0.85, -0.22, 0.0)]
    meshes.append({'primitives': [g.primitive(tail, [(0, 0, 1)] * 3, [(0, 1, 2)], BODY)]})

    times = [period * k / steps for k in range(steps + 1)]
    t_body = g.add(times, 'f', len(times), 5126, 'SCALAR', None, ([0.0], [period]))
    wsteps = flaps * 6
    wtimes = [period * k / wsteps for k in range(wsteps + 1)]
    t_wing = g.add(wtimes, 'f', len(wtimes), 5126, 'SCALAR', None, ([0.0], [period]))

    nodes, channels, samplers = [], [], []

    def channel(node, path, tacc, values, typ):
        out = g.add([c for v in values for c in v], 'f', len(values), 5126, typ)
        samplers.append({'input': tacc, 'output': out, 'interpolation': 'LINEAR'})
        channels.append({'sampler': len(samplers) - 1, 'target': {'node': node, 'path': path}})

    bird_nodes = []
    for b in birds:
        r, h, phase, direction = b['radius'], b['height'], b['phase'], b['dir']
        flap_phase = b.get('flap_phase', 0.0)
        body = len(nodes)
        nodes.append({'mesh': 0})
        wl = body + 1
        nodes.append({'mesh': 1})
        wr = body + 2
        nodes.append({'mesh': 2})
        tl = body + 3
        nodes.append({'mesh': 3})
        bird = len(nodes)
        nodes.append({'children': [body, wl, wr, tl], 'scale': [b['size']] * 3})
        bird_nodes.append(bird)

        tr, rot = [], []
        for t in times:
            u = t / period
            a = direction * 2 * math.pi * u + phase
            # slightly oval path that rises and dips a little
            x, y = r * math.cos(a), r * 0.8 * math.sin(a)
            z = h + 0.6 * math.sin(2 * a + phase)
            vx, vy = -r * math.sin(a) * direction, r * 0.8 * math.cos(a) * direction
            yaw = math.atan2(vy, vx)
            bank = -0.35 * direction  # lean into the turn
            q = qmul(qaxis((0, 0, 1), yaw), qaxis((1, 0, 0), bank))
            tr.append((x, y, z))
            rot.append(q)
        # keep quaternions on one hemisphere so interpolation takes the short way
        for i in range(1, len(rot)):
            if sum(p * q for p, q in zip(rot[i - 1], rot[i])) < 0:
                rot[i] = tuple(-c for c in rot[i])
        nodes[bird]['translation'] = list(tr[0])
        nodes[bird]['rotation'] = list(rot[0])
        channel(bird, 'translation', t_body, tr, 'VEC3')
        channel(bird, 'rotation', t_body, rot, 'VEC4')

        # flapping: a quick downstroke and a slower upstroke; glide for a few beats every loop
        wl_rot, wr_rot = [], []
        for k, t in enumerate(wtimes):
            u = t / period
            beat = (u * flaps + flap_phase) % 1.0
            glide = 0.25 if (u * 3 + phase) % 1.0 < 0.3 else 1.0
            ang = (0.15 + 0.55 * math.cos(2 * math.pi * beat)) * glide + 0.08
            wl_rot.append(qaxis((1, 0, 0), ang))
            wr_rot.append(qaxis((1, 0, 0), -ang))
        nodes[wl]['rotation'] = list(wl_rot[0])
        nodes[wr]['rotation'] = list(wr_rot[0])
        channel(wl, 'rotation', t_wing, wl_rot, 'VEC4')
        channel(wr, 'rotation', t_wing, wr_rot, 'VEC4')

    root = len(nodes)
    nodes.append({'name': 'birds', 'children': bird_nodes})
    doc = {
        'asset': {'version': '2.0', 'generator': 'make_birds.py'},
        'scene': 0, 'scenes': [{'nodes': [root]}], 'nodes': nodes, 'meshes': meshes,
        'materials': [
            material('body', [0.97, 0.97, 0.97]),
            material('wing', [0.62, 0.66, 0.72]),
            material('tip', [0.06, 0.06, 0.07]),
            material('beak', [0.98, 0.74, 0.12]),
        ],
        'animations': [{'name': 'fly', 'channels': channels, 'samplers': samplers}],
        'buffers': [{'byteLength': len(g.buf)}], 'bufferViews': g.views, 'accessors': g.accs,
    }
    buf = g.buf
    while len(buf) % 4:
        buf.append(0)
    js = json.dumps(doc, separators=(',', ':')).encode()
    js += b' ' * ((4 - len(js) % 4) % 4)
    out = struct.pack('<III', 0x46546C67, 2, 12 + 8 + len(js) + 8 + len(buf))
    out += struct.pack('<II', len(js), 0x4E4F534A) + js + struct.pack('<II', len(buf), 0x004E4942) + bytes(buf)
    return out


BIRDS = [
    dict(radius=2.6, height=4.5, phase=0.0, dir=1, size=1.6, flap_phase=0.0),
    dict(radius=3.6, height=5.8, phase=2.3, dir=1, size=1.4, flap_phase=0.4),
    dict(radius=2.0, height=7.0, phase=4.4, dir=-1, size=1.2, flap_phase=0.7),
]

if __name__ == '__main__':
    data = build(BIRDS)
    with open(f'{sys.argv[1]}/birds.glb', 'wb') as f:
        f.write(data)
    print('birds', len(data), 'bytes')
