"""Animated "town smog" GLB models for the Studio 3D layer (custom model, Z-up).

Each model is a neighbourhood of stove chimneys: many small plumes scattered over an area, rising a
little and bending with the wind, feeding a low, wide haze that sits over the houses. Higher levels have
more chimneys, a wider, thicker and darker haze.
"""
import json, math, random, struct, sys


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


def build(name, chimneys, area, plume_h, haze, haze_r, haze_h, haze_z, color, seed,
          puffs_per_chimney=4, period_real=6.0, wind=2.5):
    random.seed(seed)
    speed = 5  # Studio plays model animations at 5x (DEFAULT_ANIMATIONS)
    period = period_real * speed
    steps = 48
    g = Gltf()
    verts, faces = icosphere(2)
    flat = [c for p in verts for c in p]
    pos = g.add(flat, 'f', len(verts), 5126, 'VEC3', 34962, ([-1, -1, -1], [1, 1, 1]))
    nrm = g.add(flat, 'f', len(verts), 5126, 'VEC3', 34962)
    idx = g.add([i for tri in faces for i in tri], 'H', len(faces) * 3, 5123, 'SCALAR', 34963)
    times = [period * k / steps for k in range(steps + 1)]
    tacc = g.add(times, 'f', len(times), 5126, 'SCALAR', None, ([0.0], [period]))
    nodes, channels, samplers = [], [], []

    def animate(track):
        tr, sc = [], []
        for t in times:
            (x, y, z), (sx, sy, sz) = track(t / period)
            tr += [x, y, z]
            sc += [sx, sy, sz]
        a_t = g.add(tr, 'f', len(times), 5126, 'VEC3')
        a_s = g.add(sc, 'f', len(times), 5126, 'VEC3')
        samplers.extend([{'input': tacc, 'output': a_t, 'interpolation': 'LINEAR'},
                         {'input': tacc, 'output': a_s, 'interpolation': 'LINEAR'}])
        node = len(nodes)
        channels.extend([{'sampler': len(samplers) - 2, 'target': {'node': node, 'path': 'translation'}},
                         {'sampler': len(samplers) - 1, 'target': {'node': node, 'path': 'scale'}}])
        nodes.append({'mesh': 0, 'translation': tr[:3], 'scale': sc[:3]})

    # Chimneys scattered over a disc; each sends small puffs up, bent downwind, into the haze.
    for c in range(chimneys):
        a, rr = random.uniform(0, 2 * math.pi), area * math.sqrt(random.random())
        cx, cy = rr * math.cos(a), rr * math.sin(a)
        h = plume_h * random.uniform(0.7, 1.2)
        base_phase = random.random()
        for p in range(puffs_per_chimney):
            phase = base_phase + p / puffs_per_chimney

            def track(u, cx=cx, cy=cy, h=h, phase=phase):
                life = (u + phase) % 1.0
                env = math.sin(math.pi * life) ** 0.6
                r = (0.5 + 1.3 * life) * env
                x = cx + wind * life ** 1.6
                y = cy + 0.25 * math.sin(2 * math.pi * life + cx)
                z = 0.4 + h * life ** 0.8
                return (x, y, z), (r, r, r * 0.9)

            animate(track)

    # Haze: wide, flat puffs over the area that drift with the wind and breathe, looping smoothly.
    for i in range(haze * 3):
        a, rr = random.uniform(0, 2 * math.pi), area * 0.9 * math.sqrt(random.random())
        hx, hy = rr * math.cos(a) + wind * 0.6, rr * math.sin(a)
        # lumpy, billowing cloud: lower puffs flatter and wider, upper ones rounder
        hz = haze_h + random.uniform(-0.5, 1.0) * haze_z * 1.6
        rad = haze_r * 0.55 * random.uniform(0.6, 1.25)
        ph = random.uniform(0, 2 * math.pi)

        def track(u, hx=hx, hy=hy, hz=hz, rad=rad, ph=ph):
            w = 2 * math.pi * u
            x = hx + 0.6 * math.sin(w + ph)
            y = hy + 0.4 * math.cos(w + ph)
            breathe = 1 + 0.12 * math.sin(w * 2 + ph)
            return (x, y, hz + 0.3 * math.sin(w + ph)), (rad * breathe, rad * 0.85 * breathe, rad * 0.6 * breathe)

        animate(track)

    puffs = len(nodes)
    nodes.append({'name': name, 'children': list(range(puffs))})
    doc = {
        'asset': {'version': '2.0', 'generator': 'make_town_smoke.py'},
        'scene': 0, 'scenes': [{'nodes': [puffs]}], 'nodes': nodes,
        'meshes': [{'primitives': [{'attributes': {'POSITION': pos, 'NORMAL': nrm}, 'indices': idx, 'material': 0}]}],
        'materials': [{'name': 'smoke', 'pbrMetallicRoughness': {
            'baseColorFactor': color + [1.0], 'metallicFactor': 0.0, 'roughnessFactor': 1.0}}],
        'animations': [{'name': 'smog', 'channels': channels, 'samplers': samplers}],
        'buffers': [{'byteLength': len(g.buf)}], 'bufferViews': g.views, 'accessors': g.accs,
    }
    buf = g.buf
    while len(buf) % 4:
        buf.append(0)
    js = json.dumps(doc, separators=(',', ':')).encode()
    js += b' ' * ((4 - len(js) % 4) % 4)
    out = struct.pack('<III', 0x46546C67, 2, 12 + 8 + len(js) + 8 + len(buf))
    out += struct.pack('<II', len(js), 0x4E4F534A) + js + struct.pack('<II', len(buf), 0x004E4942) + bytes(buf)
    return out, puffs


# Six levels of hourly PM2.5 (µg/m³): 25–35, 35–50, 50–75, 75–100, 100–150, ≥ 150.
LEVELS = {
    'smog-1': dict(chimneys=5, area=4.0, plume_h=3.0, haze=3, haze_r=2.5, haze_h=3.2, haze_z=0.9,
                   color=[0.86, 0.86, 0.86], seed=11),
    'smog-2': dict(chimneys=8, area=5.0, plume_h=3.5, haze=5, haze_r=3.0, haze_h=3.6, haze_z=1.1,
                   color=[0.74, 0.74, 0.75], seed=12),
    'smog-3': dict(chimneys=12, area=6.0, plume_h=4.0, haze=8, haze_r=3.6, haze_h=4.0, haze_z=1.4,
                   color=[0.60, 0.59, 0.60], seed=13),
    'smog-4': dict(chimneys=16, area=7.0, plume_h=4.5, haze=11, haze_r=4.2, haze_h=4.4, haze_z=1.7,
                   color=[0.48, 0.47, 0.46], seed=14),
    'smog-5': dict(chimneys=20, area=8.0, plume_h=5.0, haze=15, haze_r=4.8, haze_h=4.8, haze_z=2.0,
                   color=[0.37, 0.35, 0.34], seed=15),
    'smog-6': dict(chimneys=26, area=9.0, plume_h=5.5, haze=20, haze_r=5.4, haze_h=5.2, haze_z=2.4,
                   color=[0.26, 0.24, 0.23], seed=16),
}

if __name__ == '__main__':
    outdir = sys.argv[1]
    for n, spec in LEVELS.items():
        data, puffs = build(n, **spec)
        with open(f'{outdir}/{n}.glb', 'wb') as f:
            f.write(data)
        print(n, puffs, 'puffs', len(data), 'bytes')
