"""A small house whose chimney smokes, for the Studio 3D layer (custom model, Z-up).

The house is the same at every level; the smoke from its chimney grows taller, wider and darker with
PM2.5. Reuses the plume from make_smoke.py, started at the chimney top.
"""
import json, math, random, struct, sys

from make_smoke import icosphere

# house, in model units (Studio's sizeScale multiplies them)
W, D, H = 7.0, 5.0, 4.0          # walls: width (x), depth (y), height
ROOF_UP, EAVE = 2.8, 0.5         # roof ridge above the walls, overhang
CX, CY, CW = 1.8, 0.9, 1.0       # chimney centre and width
CTOP = H + ROOF_UP + 1.4         # chimney top
# the house stands behind its data point (+y is north), so the point stays visible in front of it
OFFSET_Y = 5.0

WALL = [0.93, 0.87, 0.76]
ROOF = [0.62, 0.20, 0.14]
BRICK = [0.45, 0.24, 0.18]
DARK = [0.16, 0.18, 0.22]


def quad(a, b, c, d):
    """Two triangles of a flat face a-b-c-d, counter-clockwise seen from outside."""
    return [(a, b, c), (a, c, d)]


def box(x0, y0, z0, x1, y1, z1, bottom=False):
    p = lambda x, y, z: (x, y, z)
    f = []
    f += quad(p(x0, y0, z0), p(x1, y0, z0), p(x1, y0, z1), p(x0, y0, z1))  # -y (front)
    f += quad(p(x1, y1, z0), p(x0, y1, z0), p(x0, y1, z1), p(x1, y1, z1))  # +y
    f += quad(p(x1, y0, z0), p(x1, y1, z0), p(x1, y1, z1), p(x1, y0, z1))  # +x
    f += quad(p(x0, y1, z0), p(x0, y0, z0), p(x0, y0, z1), p(x0, y1, z1))  # -x
    f += quad(p(x0, y0, z1), p(x1, y0, z1), p(x1, y1, z1), p(x0, y1, z1))  # top
    if bottom:
        f += quad(p(x0, y1, z0), p(x1, y1, z0), p(x1, y0, z0), p(x0, y0, z0))
    return f


def walls():
    x0, x1, y0, y1 = -W / 2, W / 2, -D / 2, D / 2
    f = box(x0, y0, 0, x1, y1, H)[:-2]  # no top, the roof covers it
    # gables under the ridge, which runs along x
    f.append(((x1, y0, H), (x1, y1, H), (x1, 0, H + ROOF_UP)))
    f.append(((x0, y1, H), (x0, y0, H), (x0, 0, H + ROOF_UP)))
    return f


def roof():
    x0, x1 = -W / 2 - EAVE, W / 2 + EAVE
    y0, y1 = -D / 2 - EAVE, D / 2 + EAVE
    zr, ze = H + ROOF_UP, H - EAVE * ROOF_UP / (D / 2)
    t = 0.25  # thickness, so the eaves have an underside
    f = []
    f += quad((x0, y0, ze), (x1, y0, ze), (x1, 0, zr), (x0, 0, zr))      # front slope
    f += quad((x1, y1, ze), (x0, y1, ze), (x0, 0, zr), (x1, 0, zr))      # back slope
    f += quad((x1, y0, ze - t), (x0, y0, ze - t), (x0, 0, zr - t), (x1, 0, zr - t))  # undersides
    f += quad((x0, y1, ze - t), (x1, y1, ze - t), (x1, 0, zr - t), (x0, 0, zr - t))
    f += quad((x0, y0, ze - t), (x1, y0, ze - t), (x1, y0, ze), (x0, y0, ze))  # eave edges
    f += quad((x1, y1, ze - t), (x0, y1, ze - t), (x0, y1, ze), (x1, y1, ze))
    for x, s in ((x1, 1), (x0, -1)):  # roof ends
        a, b, c = (x, y0, ze), (x, y1, ze), (x, 0, zr)
        a2, b2, c2 = (x, y0, ze - t), (x, y1, ze - t), (x, 0, zr - t)
        if s > 0:
            f += quad(a2, a, c, c2) + quad(c2, c, b, b2)
        else:
            f += quad(a, a2, c2, c) + quad(c, c2, b2, b)
    return f


def chimney():
    h = CW / 2
    return box(CX - h, CY - h, H, CX + h, CY + h, CTOP)


def openings():
    """Door and windows, a hair in front of the front and side walls."""
    y = -D / 2 - 0.02
    f = []
    f += quad((-0.6, y, 0.0), (0.6, y, 0.0), (0.6, y, 2.4), (-0.6, y, 2.4))
    for xc in (-2.3, 2.3):
        f += quad((xc - 0.7, y, 1.6), (xc + 0.7, y, 1.6), (xc + 0.7, y, 2.9), (xc - 0.7, y, 2.9))
    x = W / 2 + 0.02
    f += quad((x, -0.7, 1.6), (x, 0.7, 1.6), (x, 0.7, 2.9), (x, -0.7, 2.9))
    return f


def flat_mesh(tris):
    """Positions and normals with one normal per face (flat shading), no indices."""
    pos, nrm = [], []
    for a, b, c in tris:
        u = [b[i] - a[i] for i in range(3)]
        v = [c[i] - a[i] for i in range(3)]
        n = [u[1] * v[2] - u[2] * v[1], u[2] * v[0] - u[0] * v[2], u[0] * v[1] - u[1] * v[0]]
        l = math.sqrt(sum(x * x for x in n)) or 1
        n = [x / l for x in n]
        for p in (a, b, c):
            pos += list(p)
            nrm += n
    return pos, nrm


def build(name, puffs, color, height, r0, r1, drift, period_real, seed):
    random.seed(seed)
    T = period_real * 5  # Studio plays model animations at 5x
    S = 48
    buf = bytearray()
    views, accs = [], []

    def add(data, fmt, count, typ, target=None, minmax=None, ctype=5126):
        while len(buf) % 4:
            buf.append(0)
        off = len(buf)
        buf.extend(struct.pack('<%d%s' % (len(data), fmt), *data))
        view = {'buffer': 0, 'byteOffset': off, 'byteLength': len(buf) - off}
        if target:
            view['target'] = target
        views.append(view)
        acc = {'bufferView': len(views) - 1, 'componentType': ctype, 'count': count, 'type': typ}
        if minmax:
            acc['min'], acc['max'] = minmax
        accs.append(acc)
        return len(accs) - 1

    def bounds(flat):
        xs, ys, zs = flat[0::3], flat[1::3], flat[2::3]
        return [min(xs), min(ys), min(zs)], [max(xs), max(ys), max(zs)]

    materials, meshes = [], []

    def material(n, c):
        materials.append({'name': n, 'pbrMetallicRoughness': {'baseColorFactor': c + [1.0], 'metallicFactor': 0.0, 'roughnessFactor': 1.0}})
        return len(materials) - 1

    def solid(tris, mat):
        pos, nrm = flat_mesh(tris)
        p = add(pos, 'f', len(pos) // 3, 'VEC3', 34962, bounds(pos))
        n = add(nrm, 'f', len(nrm) // 3, 'VEC3', 34962)
        count = len(pos) // 3
        i = add(list(range(count)), 'H', count, 'SCALAR', 34963, ctype=5123)  # deck.gl draws indexed meshes only
        meshes.append({'primitives': [{'attributes': {'POSITION': p, 'NORMAL': n}, 'indices': i, 'material': mat}]})
        return len(meshes) - 1

    # smoke puff: shared smooth sphere
    sv, sf = icosphere(3)
    flat = [c for p in sv for c in p]
    sp = add(flat, 'f', len(sv), 'VEC3', 34962, ([-1, -1, -1], [1, 1, 1]))
    sn = add(flat, 'f', len(sv), 'VEC3', 34962)
    si = add([i for t in sf for i in t], 'H', len(sf) * 3, 'SCALAR', 34963, ctype=5123)
    meshes.append({'primitives': [{'attributes': {'POSITION': sp, 'NORMAL': sn}, 'indices': si, 'material': material('smoke', color)}]})

    house_meshes = [solid(walls(), material('walls', WALL)), solid(roof(), material('roof', ROOF)),
                    solid(chimney(), material('chimney', BRICK)), solid(openings(), material('windows', DARK))]

    times = [T * k / S for k in range(S + 1)]
    tacc = add(times, 'f', len(times), 'SCALAR', None, ([0.0], [T]))
    nodes, channels, samplers = [], [], []
    for i in range(puffs):
        phase = i / puffs
        ox, oy = random.uniform(-0.25, 0.25), random.uniform(-0.25, 0.25)
        wob = random.uniform(0, 2 * math.pi)
        tr, sc = [], []
        for t in times:
            l = (t / T + phase) % 1.0
            env = math.sin(math.pi * l) ** 0.7
            r = (r0 + (r1 - r0) * l) * env
            # starts in the chimney mouth, then spreads and bends with the wind
            x = CX + ox + drift * l ** 1.5 + 0.8 * l * math.sin(wob + 6 * l)
            y = OFFSET_Y + CY + oy + 0.8 * l * math.cos(wob + 5 * l)
            z = CTOP + height * l + r0 * 0.3
            tr += [x, y, z]
            sc += [r, r, r]
        a_t = add(tr, 'f', len(times), 'VEC3')
        a_s = add(sc, 'f', len(times), 'VEC3')
        samplers += [{'input': tacc, 'output': a_t, 'interpolation': 'LINEAR'},
                     {'input': tacc, 'output': a_s, 'interpolation': 'LINEAR'}]
        channels += [{'sampler': len(samplers) - 2, 'target': {'node': i, 'path': 'translation'}},
                     {'sampler': len(samplers) - 1, 'target': {'node': i, 'path': 'scale'}}]
        nodes.append({'name': f'puff{i}', 'mesh': 0, 'translation': tr[:3], 'scale': sc[:3]})
    for m in house_meshes:
        nodes.append({'name': f'house{m}', 'mesh': m, 'translation': [0, OFFSET_Y, 0]})
    nodes.append({'name': name, 'children': list(range(len(nodes)))})

    gltf = {
        'asset': {'version': '2.0', 'generator': 'make_house_smoke.py'},
        'scene': 0, 'scenes': [{'nodes': [len(nodes) - 1]}], 'nodes': nodes,
        'meshes': meshes, 'materials': materials,
        'animations': [{'name': 'rise', 'channels': channels, 'samplers': samplers}],
        'buffers': [{'byteLength': len(buf)}], 'bufferViews': views, 'accessors': accs,
    }
    while len(buf) % 4:
        buf.append(0)
    js = json.dumps(gltf, separators=(',', ':')).encode()
    js += b' ' * ((4 - len(js) % 4) % 4)
    out = struct.pack('<III', 0x46546C67, 2, 12 + 8 + len(js) + 8 + len(buf))
    out += struct.pack('<II', len(js), 0x4E4F534A) + js + struct.pack('<II', len(buf), 0x004E4942) + bytes(buf)
    return out


if __name__ == '__main__':
    outdir = sys.argv[1]
    # six levels for hourly PM2.5 (µg/m³): 25-35, 35-50, 50-75, 75-100, 100-150, >= 150
    specs = {
        'house-smoke-1': dict(puffs=6,  color=[0.88, 0.88, 0.88], height=12, r0=0.5, r1=2.4, drift=2.5, period_real=4.2, seed=11),
        'house-smoke-2': dict(puffs=8,  color=[0.76, 0.76, 0.77], height=17, r0=0.6, r1=3.2, drift=3.5, period_real=3.9, seed=12),
        'house-smoke-3': dict(puffs=10, color=[0.64, 0.64, 0.65], height=22, r0=0.7, r1=4.0, drift=4.5, period_real=3.6, seed=13),
        'house-smoke-4': dict(puffs=12, color=[0.52, 0.51, 0.51], height=27, r0=0.8, r1=5.0, drift=5.5, period_real=3.4, seed=14),
        'house-smoke-5': dict(puffs=15, color=[0.40, 0.39, 0.39], height=32, r0=0.9, r1=6.0, drift=6.5, period_real=3.2, seed=15),
        'house-smoke-6': dict(puffs=18, color=[0.28, 0.27, 0.27], height=38, r0=1.0, r1=7.2, drift=7.5, period_real=3.0, seed=16),
    }
    if len(sys.argv) > 2:
        specs = {n: specs[n] for n in sys.argv[2:]}
    for n, s in specs.items():
        data = build(n, **s)
        open(f'{outdir}/{n}.glb', 'wb').write(data)
        print(n, len(data), 'bytes')
