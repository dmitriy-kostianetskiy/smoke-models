"""An air-quality sensor on a pole, for the Studio 3D layer (custom model, Z-up).

One model per PM2.5 level. The lamp on top blinks in the level's colour, from green to bright red, and
blinks faster the worse the air is. Clean air (level 0) has gulls circling the sensor; levels 1-6 wrap
it in smoke that rises thicker, higher and darker with PM2.5.

    python3 make_sensor.py <outdir> [sensor-0 ... sensor-6]
"""
import json, math, random, struct, sys

from make_birds import Gltf, icosphere, qaxis, qmul, two_sided, cylinder
from make_house_smoke import box

SPEED = 5  # Studio plays model animations at 5x
# the sensor stands behind its data point (+y is north), so the point stays visible in front of it
OFFSET_Y = 4.0

POLE_TOP = 9.0
HW, HD, HH = 1.6, 1.3, 3.2            # housing half-width, half-depth, height
HOUSING_Z = POLE_TOP
LAMP_Z = HOUSING_Z + HH + 1.3          # lamp centre
LAMP_R = 1.1

WHITE = [0.94, 0.95, 0.96]
GREY = [0.55, 0.58, 0.62]
DARK = [0.14, 0.15, 0.18]
PANEL = [0.10, 0.18, 0.38]


class Model(Gltf):
    def __init__(self):
        super().__init__()
        self.materials, self.meshes, self.nodes = [], [], []
        self.channels, self.samplers = [], []

    def material(self, name, rgb, emissive=None):
        m = {'name': name, 'pbrMetallicRoughness': {'baseColorFactor': rgb + [1.0], 'metallicFactor': 0.0,
                                                     'roughnessFactor': 0.8}}
        if emissive:
            m['emissiveFactor'] = emissive
        self.materials.append(m)
        return len(self.materials) - 1

    def mesh(self, *prims):
        self.meshes.append({'primitives': list(prims)})
        return len(self.meshes) - 1

    def node(self, **kw):
        self.nodes.append(kw)
        return len(self.nodes) - 1

    def flat(self, tris, mat):
        """Faces given as point triples, one normal per face."""
        verts, norms, idx = [], [], []
        for a, b, c in tris:
            u = [b[i] - a[i] for i in range(3)]
            v = [c[i] - a[i] for i in range(3)]
            n = [u[1] * v[2] - u[2] * v[1], u[2] * v[0] - u[0] * v[2], u[0] * v[1] - u[1] * v[0]]
            l = math.sqrt(sum(x * x for x in n)) or 1
            k = len(verts)
            verts += [a, b, c]
            norms += [tuple(x / l for x in n)] * 3
            idx.append((k, k + 1, k + 2))
        return self.primitive(verts, norms, idx, mat)

    def sphere(self, r, mat, sub=2, center=(0, 0, 0)):
        sv, sf = icosphere(sub)
        return self.primitive([tuple(center[i] + p[i] * r for i in range(3)) for p in sv], sv, sf, mat)

    def channel(self, node, path, times, values, typ):
        t = self.add(times, 'f', len(times), 5126, 'SCALAR', None, ([min(times)], [max(times)]))
        out = self.add([c for v in values for c in v], 'f', len(values), 5126, typ)
        self.samplers.append({'input': t, 'output': out, 'interpolation': 'LINEAR'})
        self.channels.append({'sampler': len(self.samplers) - 1, 'target': {'node': node, 'path': path}})

    def glb(self, root_name, roots):
        root = self.node(name=root_name, children=roots)
        doc = {
            'asset': {'version': '2.0', 'generator': 'make_sensor.py'},
            'scene': 0, 'scenes': [{'nodes': [root]}], 'nodes': self.nodes, 'meshes': self.meshes,
            'materials': self.materials,
            'animations': [{'name': 'live', 'channels': self.channels, 'samplers': self.samplers}],
            'buffers': [{'byteLength': len(self.buf)}], 'bufferViews': self.views, 'accessors': self.accs,
        }
        buf = self.buf
        while len(buf) % 4:
            buf.append(0)
        js = json.dumps(doc, separators=(',', ':')).encode()
        js += b' ' * ((4 - len(js) % 4) % 4)
        out = struct.pack('<III', 0x46546C67, 2, 12 + 8 + len(js) + 8 + len(buf))
        out += struct.pack('<II', len(js), 0x4E4F534A) + js + struct.pack('<II', len(buf), 0x004E4942) + bytes(buf)
        return out


def sensor(m, lamp_rgb, blink_real):
    """Pole, housing with vents, solar panel and the blinking lamp. Returns the node ids."""
    white, grey, dark = m.material('housing', WHITE), m.material('metal', GREY), m.material('vents', DARK)
    panel = m.material('panel', PANEL)
    lens_off = m.material('lamp-off', [c * 0.35 for c in lamp_rgb])
    # Studio's renderer ignores emissiveFactor without a texture, so the lit lamp's base colour goes past 1
    # to stay bright in shade.
    lens_on = m.material('lamp-on', [min(c * 2.0, 2.4) for c in lamp_rgb], emissive=lamp_rgb)

    parts = []
    # base plate and pole
    parts.append(m.flat(box(-1.2, -1.2, 0, 1.2, 1.2, 0.4), grey))
    parts.append(m.primitive(*cylinder(12, 0.28, 0.24, 0.4, POLE_TOP), grey))
    # housing, its cap and the vents on the front and sides
    z0, z1 = HOUSING_Z, HOUSING_Z + HH
    parts.append(m.flat(box(-HW, -HD, z0, HW, HD, z1, bottom=True), white))
    parts.append(m.flat(box(-HW - 0.25, -HD - 0.25, z1, HW + 0.25, HD + 0.25, z1 + 0.3, bottom=True), white))
    vents = []
    for k in range(4):
        z = z0 + 0.5 + k * 0.55
        y = -HD - 0.03
        vents += [((-HW + 0.35, y, z), (HW - 0.35, y, z), (HW - 0.35, y, z + 0.22)),
                  ((-HW + 0.35, y, z), (HW - 0.35, y, z + 0.22), (-HW + 0.35, y, z + 0.22))]
        for x, s in ((HW + 0.03, 1), (-HW - 0.03, -1)):
            a, b = (x, -s * (HD - 0.3), z), (x, s * (HD - 0.3), z)
            c, d = (x, s * (HD - 0.3), z + 0.22), (x, -s * (HD - 0.3), z + 0.22)
            vents += [(a, b, c), (a, c, d)]
    parts.append(m.flat(vents, dark))
    # solar panel on an arm at the back, tilted to the south
    parts.append(m.flat(box(-0.12, HD, z0 + 1.2, 0.12, HD + 1.0, z0 + 1.45), grey))
    pz, py0, py1 = z0 + 1.45, HD + 0.2, HD + 2.4
    tilt = 0.9
    a, b = (-1.5, py0, pz + tilt), (1.5, py0, pz + tilt)
    c, d = (1.5, py1, pz), (-1.5, py1, pz)
    parts.append(m.flat([(a, d, c), (a, c, b), (a, b, c), (a, c, d)], panel))  # both sides
    # lamp socket
    parts.append(m.primitive(*cylinder(12, 0.5, 0.45, z1 + 0.3, LAMP_Z - 0.4), dark))
    body = m.node(mesh=m.mesh(*parts))

    lamp_off = m.node(mesh=m.mesh(m.sphere(LAMP_R, lens_off)), translation=[0, 0, LAMP_Z])
    lamp_on = m.node(mesh=m.mesh(m.sphere(LAMP_R, lens_on)), translation=[0, 0, LAMP_Z])
    # blink: flashes on bigger than the dark lens, shrinks a little while lit, then goes off for the
    # second half of the period; the edges are short ramps
    T = blink_real * SPEED
    e = T * 0.03
    times = [0, e, T * 0.5 - e, T * 0.5, T - e, T]
    big, lit, off = (1.55,) * 3, (1.3,) * 3, (0.01,) * 3
    m.channel(lamp_on, 'scale', times, [off, big, lit, off, off, off], 'VEC3')
    return [body, lamp_off, lamp_on]


def smoke(m, puffs, rgb, height, r0, r1, spread, period_real, seed):
    """Puffs rising from a ring around the sensor, swirling and spreading out; the middle stays clear
    enough to see the lamp."""
    random.seed(seed)
    T = period_real * SPEED
    S = 48
    mat = m.material('smoke', rgb)
    puff = m.mesh(m.sphere(1.0, mat, sub=3))
    times = [T * k / S for k in range(S + 1)]
    out = []
    for i in range(puffs):
        phase = i / puffs
        a0 = 2 * math.pi * random.random()
        R0 = random.uniform(3.2, 4.6)
        swirl = random.uniform(0.6, 1.1)
        tr, sc = [], []
        for t in times:
            l = (t / T + phase) % 1.0
            env = math.sin(math.pi * l) ** 0.7
            r = (r0 + (r1 - r0) * l) * env
            a = a0 + swirl * l
            R = R0 + spread * l
            tr.append((R * math.cos(a), R * math.sin(a), height * l + r0 * 0.5))
            sc.append((r, r, r * 0.9))
        n = m.node(mesh=puff, translation=list(tr[0]), scale=list(sc[0]))
        m.channel(n, 'translation', times, tr, 'VEC3')
        m.channel(n, 'scale', times, sc, 'VEC3')
        out.append(n)
    return out


def birds(m, period_real=12.0, flaps=22, steps=96):
    """Gulls circling the sensor above the lamp (the ones from make_birds.py, at this model's scale)."""
    BODY = m.material('gull', [0.97, 0.97, 0.97])
    WING = m.material('wing', [0.62, 0.66, 0.72])
    TIP = m.material('tip', [0.06, 0.06, 0.07])
    BEAK = m.material('beak', [0.98, 0.74, 0.12])
    period = period_real * SPEED
    sv, sf = icosphere(2)
    body_v = [(x * 0.55, y * 0.16, z * 0.15) for x, y, z in sv]
    body_n = [(x / 0.55, y / 0.16, z / 0.15) for x, y, z in sv]
    body_n = [tuple(c / math.sqrt(sum(k * k for k in n)) for c in n) for n in body_n]
    beak = ([(0.52, 0.05, 0.02), (0.52, -0.05, 0.02), (0.52, 0.0, -0.05), (0.72, 0.0, 0.0)],
            [(-1, 0, 0.3), (-1, 0, 0.3), (-1, 0, -1), (1, 0, 0)],
            [(0, 3, 1), (1, 3, 2), (2, 3, 0), (0, 1, 2)])
    body_mesh = m.mesh(m.primitive(body_v, body_n, sf, BODY), m.primitive(*beak, BEAK))

    def wing(side):
        pts = [(0.22, 0.0, 0.0), (-0.22, 0.0, 0.0), (0.12, 0.55 * side, 0.03), (-0.20, 0.55 * side, 0.03),
               (0.0, 0.85 * side, 0.01), (-0.20, 0.85 * side, 0.01)]
        inner = two_sided(pts, [(0, 1, 2), (1, 3, 2), (2, 3, 4), (3, 5, 4)])
        outer = two_sided([pts[4], pts[5], (-0.18, 1.15 * side, -0.02)], [(0, 1, 2)])
        return m.mesh(m.primitive(*inner, WING), m.primitive(*outer, TIP))

    wing_l, wing_r = wing(1), wing(-1)
    tail = m.mesh(m.primitive(*two_sided([(-0.45, 0.0, 0.0), (-0.85, 0.22, 0.0), (-0.85, -0.22, 0.0)],
                                         [(0, 1, 2)]), BODY))
    flock = [dict(radius=5.5, height=LAMP_Z + 3.0, phase=0.0, dir=1, size=2.3, flap=0.0),
             dict(radius=7.0, height=LAMP_Z + 4.5, phase=2.3, dir=1, size=2.0, flap=0.4),
             dict(radius=4.8, height=LAMP_Z + 6.0, phase=4.4, dir=-1, size=1.8, flap=0.7)]
    times = [period * k / steps for k in range(steps + 1)]
    wsteps = flaps * 6
    wtimes = [period * k / wsteps for k in range(wsteps + 1)]
    out = []
    for b in flock:
        r, h, phase, d = b['radius'], b['height'], b['phase'], b['dir']
        parts = [m.node(mesh=body_mesh), m.node(mesh=wing_l), m.node(mesh=wing_r), m.node(mesh=tail)]
        bird = m.node(children=parts, scale=[b['size']] * 3)
        tr, rot = [], []
        for t in times:
            a = d * 2 * math.pi * t / period + phase
            tr.append((r * math.cos(a), r * 0.85 * math.sin(a), h + 0.6 * math.sin(2 * a + phase)))
            yaw = math.atan2(r * 0.85 * math.cos(a) * d, -r * math.sin(a) * d)
            rot.append(qmul(qaxis((0, 0, 1), yaw), qaxis((1, 0, 0), -0.35 * d)))
        for i in range(1, len(rot)):
            if sum(p * q for p, q in zip(rot[i - 1], rot[i])) < 0:
                rot[i] = tuple(-c for c in rot[i])
        m.nodes[bird].update(translation=list(tr[0]), rotation=list(rot[0]))
        m.channel(bird, 'translation', times, tr, 'VEC3')
        m.channel(bird, 'rotation', times, rot, 'VEC4')
        wl, wr = [], []
        for t in wtimes:
            u = t / period
            beat = (u * flaps + b['flap']) % 1.0
            glide = 0.25 if (u * 3 + phase) % 1.0 < 0.3 else 1.0
            ang = (0.15 + 0.55 * math.cos(2 * math.pi * beat)) * glide + 0.08
            wl.append(qaxis((1, 0, 0), ang))
            wr.append(qaxis((1, 0, 0), -ang))
        m.channel(parts[1], 'rotation', wtimes, wl, 'VEC4')
        m.channel(parts[2], 'rotation', wtimes, wr, 'VEC4')
        out.append(bird)
    return out


def hexrgb(h):
    return [int(h[i:i + 2], 16) / 255 for i in (1, 3, 5)]


def build(name, lamp, blink, smoke_spec=None):
    m = Model()
    nodes = sensor(m, hexrgb(lamp), blink)
    nodes += smoke(m, **smoke_spec) if smoke_spec else birds(m)
    return m.glb(name, [m.node(name='sensor', children=nodes, translation=[0, OFFSET_Y, 0])])


# Levels follow the map's PM2.5 bins (µg/m³): < 25, 25-35, 35-50, 50-75, 75-100, 100-150, >= 150.
# Lamp colours run from green to bright red; the blink period (seconds) shortens as the air gets worse.
SPECS = {
    'sensor-0': dict(lamp='#22e05a', blink=2.0),
    'sensor-1': dict(lamp='#a6e83a', blink=1.5, smoke_spec=dict(puffs=6, rgb=[0.90, 0.90, 0.90], height=6, r0=0.6, r1=1.5, spread=1.0, period_real=5.0, seed=21)),
    'sensor-2': dict(lamp='#ffe23a', blink=1.1, smoke_spec=dict(puffs=8, rgb=[0.78, 0.78, 0.79], height=8, r0=0.7, r1=1.9, spread=1.4, period_real=4.6, seed=22)),
    'sensor-3': dict(lamp='#ffa126', blink=0.8, smoke_spec=dict(puffs=10, rgb=[0.66, 0.66, 0.66], height=10, r0=0.8, r1=2.3, spread=1.8, period_real=4.2, seed=23)),
    'sensor-4': dict(lamp='#ff6a1f', blink=0.55, smoke_spec=dict(puffs=13, rgb=[0.54, 0.53, 0.53], height=12, r0=0.9, r1=2.7, spread=2.2, period_real=3.9, seed=24)),
    'sensor-5': dict(lamp='#ff3018', blink=0.35, smoke_spec=dict(puffs=16, rgb=[0.42, 0.41, 0.41], height=14, r0=1.0, r1=3.1, spread=2.6, period_real=3.6, seed=25)),
    'sensor-6': dict(lamp='#ff0000', blink=0.22, smoke_spec=dict(puffs=20, rgb=[0.30, 0.29, 0.29], height=16, r0=1.1, r1=3.5, spread=3.0, period_real=3.3, seed=26)),
}

if __name__ == '__main__':
    outdir = sys.argv[1]
    names = sys.argv[2:] or list(SPECS)
    for n in names:
        data = build(n, **SPECS[n])
        with open(f'{outdir}/{n}.glb', 'wb') as f:
            f.write(data)
        print(n, len(data), 'bytes')
