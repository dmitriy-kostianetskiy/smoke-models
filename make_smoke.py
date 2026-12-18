"""Generate animated smoke-plume GLB models for the Studio 3D layer (custom model, Z-up)."""
import json, math, struct, sys, random

def icosphere(sub=1):
    t = (1 + 5 ** 0.5) / 2
    v = [(-1,t,0),(1,t,0),(-1,-t,0),(1,-t,0),(0,-1,t),(0,1,t),(0,-1,-t),(0,1,-t),(t,0,-1),(t,0,1),(-t,0,-1),(-t,0,1)]
    v = [tuple(c / math.sqrt(sum(x*x for x in p)) for c in p) for p in v]
    f = [(0,11,5),(0,5,1),(0,1,7),(0,7,10),(0,10,11),(1,5,9),(5,11,4),(11,10,2),(10,7,6),(7,1,8),
         (3,9,4),(3,4,2),(3,2,6),(3,6,8),(3,8,9),(4,9,5),(2,4,11),(6,2,10),(8,6,7),(9,8,1)]
    for _ in range(sub):
        cache, nf = {}, []
        def mid(a, b):
            k = (min(a,b), max(a,b))
            if k not in cache:
                p = [(v[a][i]+v[b][i])/2 for i in range(3)]
                n = math.sqrt(sum(x*x for x in p)); v.append(tuple(x/n for x in p)); cache[k] = len(v)-1
            return cache[k]
        for a,b,c in f:
            ab, bc, ca = mid(a,b), mid(b,c), mid(c,a)
            nf += [(a,ab,ca),(b,bc,ab),(c,ca,bc),(ab,bc,ca)]
        f = nf
    return v, f

def build(name, puffs, color, height, r0, r1, drift, period_real, seed):
    random.seed(seed)
    SPEED = 5            # Studio plays model animations at 5x (DEFAULT_ANIMATIONS)
    T = period_real * SPEED
    S = 48
    verts, faces = icosphere(3)  # smooth enough that the rims don't look faceted up close
    buf = bytearray()
    views, accs = [], []
    def add(data, fmt, count, ctype, typ, target=None, minmax=None):
        while len(buf) % 4: buf.append(0)
        off = len(buf); buf.extend(struct.pack('<' + fmt * 1, *data) if False else struct.pack('<%d%s' % (len(data), fmt), *data))
        view = {'buffer': 0, 'byteOffset': off, 'byteLength': len(buf) - off}
        if target: view['target'] = target
        views.append(view)
        acc = {'bufferView': len(views)-1, 'componentType': ctype, 'count': count, 'type': typ}
        if minmax: acc['min'], acc['max'] = minmax
        accs.append(acc); return len(accs)-1
    flat = [c for p in verts for c in p]
    pos = add(flat, 'f', len(verts), 5126, 'VEC3', 34962, ([-1,-1,-1],[1,1,1]))
    nrm = add(flat, 'f', len(verts), 5126, 'VEC3', 34962)
    idx = add([i for tri in faces for i in tri], 'H', len(faces)*3, 5123, 'SCALAR', 34963)
    times = [T * k / S for k in range(S + 1)]
    tacc = add(times, 'f', len(times), 5126, 'SCALAR', None, ([0.0],[T]))
    nodes, channels, samplers = [], [], []
    for i in range(puffs):
        phase = i / puffs
        ox, oy = random.uniform(-0.6, 0.6), random.uniform(-0.6, 0.6)
        wob = random.uniform(0, 2*math.pi)
        tr, sc = [], []
        for t in times:
            l = (t / T + phase) % 1.0
            env = math.sin(math.pi * l) ** 0.7
            r = (r0 + (r1 - r0) * l) * env
            x = ox + drift * l ** 1.5 + 0.8 * math.sin(wob + 6 * l)
            y = oy + 0.8 * math.cos(wob + 5 * l)
            z = height * l + r0
            tr += [x, y, z]; sc += [r, r, r]
        a_t = add(tr, 'f', len(times), 5126, 'VEC3')
        a_s = add(sc, 'f', len(times), 5126, 'VEC3')
        samplers += [{'input': tacc, 'output': a_t, 'interpolation': 'LINEAR'},
                     {'input': tacc, 'output': a_s, 'interpolation': 'LINEAR'}]
        channels += [{'sampler': len(samplers)-2, 'target': {'node': i, 'path': 'translation'}},
                     {'sampler': len(samplers)-1, 'target': {'node': i, 'path': 'scale'}}]
        nodes.append({'name': f'puff{i}', 'mesh': 0, 'translation': tr[:3], 'scale': sc[:3]})
    nodes.append({'name': name, 'children': list(range(puffs))})
    gltf = {
        'asset': {'version': '2.0', 'generator': 'make_smoke.py'},
        'scene': 0, 'scenes': [{'nodes': [puffs]}], 'nodes': nodes,
        'meshes': [{'primitives': [{'attributes': {'POSITION': pos, 'NORMAL': nrm}, 'indices': idx, 'material': 0}]}],
        'materials': [{'name': 'smoke', 'pbrMetallicRoughness': {'baseColorFactor': color + [1.0], 'metallicFactor': 0.0, 'roughnessFactor': 1.0}}],
        'animations': [{'name': 'rise', 'channels': channels, 'samplers': samplers}],
        'buffers': [{'byteLength': len(buf)}], 'bufferViews': views, 'accessors': accs,
    }
    while len(buf) % 4: buf.append(0)
    js = json.dumps(gltf, separators=(',', ':')).encode()
    js += b' ' * ((4 - len(js) % 4) % 4)
    out = struct.pack('<III', 0x46546C67, 2, 12 + 8 + len(js) + 8 + len(buf))
    out += struct.pack('<II', len(js), 0x4E4F534A) + js + struct.pack('<II', len(buf), 0x004E4942) + bytes(buf)
    return out

if __name__ == '__main__':
    outdir = sys.argv[1]
    specs = {
        # v1: three levels
        'smoke-light':  dict(puffs=6,  color=[0.85, 0.85, 0.85], height=18, r0=1.2, r1=3.5, drift=3,  period_real=4.0, seed=1),
        'smoke-medium': dict(puffs=10, color=[0.60, 0.60, 0.62], height=28, r0=1.6, r1=5.5, drift=5,  period_real=3.5, seed=2),
        'smoke-heavy':  dict(puffs=16, color=[0.28, 0.27, 0.27], height=40, r0=2.2, r1=8.0, drift=8,  period_real=3.0, seed=3),
        # v3: six levels for hourly PM2.5 (µg/m³): 25-35, 35-50, 50-75, 75-100, 100-150, >= 150
        'smoke-1': dict(puffs=6,  color=[0.88, 0.88, 0.88], height=16, r0=1.0, r1=3.0, drift=3.0, period_real=4.2, seed=11),
        'smoke-2': dict(puffs=8,  color=[0.76, 0.76, 0.77], height=22, r0=1.2, r1=4.0, drift=4.0, period_real=3.9, seed=12),
        'smoke-3': dict(puffs=10, color=[0.64, 0.64, 0.65], height=28, r0=1.5, r1=5.0, drift=5.0, period_real=3.6, seed=13),
        'smoke-4': dict(puffs=12, color=[0.52, 0.51, 0.51], height=33, r0=1.8, r1=6.0, drift=6.0, period_real=3.4, seed=14),
        'smoke-5': dict(puffs=15, color=[0.40, 0.39, 0.39], height=38, r0=2.0, r1=7.0, drift=7.0, period_real=3.2, seed=15),
        'smoke-6': dict(puffs=18, color=[0.28, 0.27, 0.27], height=44, r0=2.3, r1=8.5, drift=8.5, period_real=3.0, seed=16),
    }
    if len(sys.argv) > 2:
        specs = {n: specs[n] for n in sys.argv[2:]}
    for n, s in specs.items():
        data = build(n, **s)
        open(f'{outdir}/{n}.glb', 'wb').write(data)
        print(n, len(data), 'bytes')
