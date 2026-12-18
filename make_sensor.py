"""An air-quality monitoring station, for the Studio 3D layer (custom model, Z-up).

The sensor is a small monitoring station: a white cabinet with PM inlets on the roof and a weather mast.
One model per US AQI category of PM2.5. The lamp on top of the mast blinks in the category's EPA colour, and
blinks faster the worse the air is. Good air (aqi-0) has gulls circling the station; the other categories
wrap it in smoke that rises thicker, higher and darker.

    python3 make_sensor.py <outdir> [aqi-0 ... aqi-5]
"""
import json, math, random, struct, sys

from make_birds import Gltf, icosphere, qaxis, qmul, two_sided, cylinder
from make_house_smoke import box

SPEED = 5  # Studio plays model animations at 5x
# the sensor stands right on its data point
OFFSET_Y = 0.0

# monitoring station: a white cabinet with PM inlets on the roof and a weather mast with the lamp on top
CW, CD, CH = 2.4, 1.7, 3.4             # cabinet half-width, half-depth, height
MAST_X, MAST_Y = 1.6, 1.0              # mast stands on the roof's back-right corner
MAST_TOP = 11.0
LAMP_Z = MAST_TOP + 1.0                # lamp centre
LAMP_R = 1.0

WHITE = [0.94, 0.95, 0.96]
GREY = [0.55, 0.58, 0.62]
METAL = [0.75, 0.77, 0.80]
DARK = [0.14, 0.15, 0.18]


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


def tube(m, r, z0, z1, mat, x=0.0, y=0.0, n=14, caps=True):
    """Upright cylinder at (x, y) with flat caps."""
    v, nrm, t = cylinder(n, r, r, z0, z1)
    v = [(px + x, py + y, pz) for px, py, pz in v]
    prims = [m.primitive(v, nrm, t, mat)]
    if caps:
        ring = [(x + r * math.cos(2 * math.pi * k / n), y + r * math.sin(2 * math.pi * k / n)) for k in range(n)]
        tris = []
        for k in range(n):
            a, b = ring[k], ring[(k + 1) % n]
            tris.append(((x, y, z1), (a[0], a[1], z1), (b[0], b[1], z1)))
            tris.append(((x, y, z0), (b[0], b[1], z0), (a[0], a[1], z0)))
        prims.append(m.flat(tris, mat))
    return prims


def sensor(m, lamp_rgb, blink_real):
    """Air-quality monitoring station: white cabinet with an air conditioner, two PM sampling inlets on
    the roof, and a weather mast with a spinning anemometer, a wind vane and the blinking lamp on top.
    Returns the node ids."""
    white, grey, metal, dark = (m.material('cabinet', WHITE), m.material('grey', GREY),
                                m.material('metal', METAL), m.material('dark', DARK))
    lens_off = m.material('lamp-off', [c * 0.35 for c in lamp_rgb])
    # Studio's renderer ignores emissiveFactor without a texture, so the lit lamp's base colour goes past 1
    # to stay bright in shade.
    lens_on = m.material('lamp-on', [min(c * 1.25, 1.6) for c in lamp_rgb], emissive=lamp_rgb)

    parts = []
    # concrete pad and the cabinet with a slightly wider roof
    parts.append(m.flat(box(-CW - 0.5, -CD - 0.5, 0, CW + 0.5, CD + 0.5, 0.25), grey))
    parts.append(m.flat(box(-CW, -CD, 0.25, CW, CD, CH), white))
    parts.append(m.flat(box(-CW - 0.15, -CD - 0.15, CH, CW + 0.15, CD + 0.15, CH + 0.2, bottom=True), white))
    # door on the front (-y): dark seams and a handle
    y = -CD - 0.02
    seams = []
    for (x0, z0, x1, z1) in ((-1.6, 0.5, -1.5, 3.0), (0.1, 0.5, 0.2, 3.0), (-1.6, 2.95, 0.2, 3.05),
                             (-1.6, 0.45, 0.2, 0.55), (-0.25, 1.6, -0.1, 2.1)):
        seams += [((x0, y, z0), (x1, y, z0), (x1, y, z1)), ((x0, y, z0), (x1, y, z1), (x0, y, z1))]
    parts.append(m.flat(seams, dark))
    # air conditioner on the right side, with a dark fan grille
    parts.append(m.flat(box(CW, -0.9, 1.0, CW + 0.7, 0.9, 2.6), metal))
    xg = CW + 0.72
    grille = []
    for k in range(16):
        a0, a1 = 2 * math.pi * k / 16, 2 * math.pi * (k + 1) / 16
        grille.append(((xg, 0, 1.8), (xg, 0.6 * math.cos(a0), 1.8 + 0.6 * math.sin(a0)),
                       (xg, 0.6 * math.cos(a1), 1.8 + 0.6 * math.sin(a1))))
    parts.append(m.flat(grille, dark))
    # two PM sampling inlets: a pipe with a round head and a rain cap
    for x in (-1.3, -0.1):
        z = CH + 0.2
        parts += tube(m, 0.14, z, z + 2.2, metal, x=x, y=-0.3, caps=False)
        parts += tube(m, 0.5, z + 2.2, z + 2.75, metal, x=x, y=-0.3)
        parts += tube(m, 0.32, z + 2.75, z + 2.95, dark, x=x, y=-0.3)
        parts += tube(m, 0.68, z + 2.95, z + 3.15, metal, x=x, y=-0.3)
    # weather mast with a cross arm, the wind vane on one end, the anemometer on the other
    parts += tube(m, 0.16, CH + 0.2, MAST_TOP, metal, x=MAST_X, y=MAST_Y)
    arm_z = MAST_TOP - 1.6
    parts.append(m.flat(box(MAST_X - 1.8, MAST_Y - 0.07, arm_z - 0.07, MAST_X + 1.8, MAST_Y + 0.07, arm_z + 0.07), metal))
    parts += tube(m, 0.06, arm_z, arm_z + 0.8, metal, x=MAST_X - 1.7, y=MAST_Y, caps=False)
    parts += tube(m, 0.06, arm_z, arm_z + 0.7, metal, x=MAST_X + 1.7, y=MAST_Y, caps=False)
    vz = arm_z + 0.8
    vx = MAST_X - 1.7
    vane = [((vx - 0.9, MAST_Y, vz - 0.05), (vx + 0.0, MAST_Y, vz - 0.05), (vx - 0.9, MAST_Y, vz + 0.45))]
    vane += [(a, c, b) for a, b, c in vane]
    vane += [((vx, MAST_Y - 0.05, vz), (vx + 0.8, MAST_Y, vz), (vx, MAST_Y + 0.05, vz)),
             ((vx, MAST_Y + 0.05, vz), (vx + 0.8, MAST_Y, vz), (vx, MAST_Y - 0.05, vz))]
    parts.append(m.flat(vane, dark))
    # lamp socket on the mast top
    parts += tube(m, 0.45, MAST_TOP, LAMP_Z - 0.5, dark)
    body = m.node(mesh=m.mesh(*parts))

    # anemometer: three cups on arms, spinning
    arms = []
    for k in range(3):
        a = 2 * math.pi * k / 3
        ca, sa = math.cos(a), math.sin(a)
        p = lambda r, w, z: (r * ca - w * sa, r * sa + w * ca, z)
        arms += [(p(0, -0.04, 0), p(0.75, -0.04, 0), p(0.75, 0.04, 0)), (p(0, -0.04, 0), p(0.75, 0.04, 0), p(0, 0.04, 0))]
    cup_prims = [m.flat(arms, metal)]
    for k in range(3):
        a = 2 * math.pi * k / 3
        cup_prims.append(m.sphere(0.22, dark, sub=1, center=(0.75 * math.cos(a), 0.75 * math.sin(a), 0)))
    anemo = m.node(mesh=m.mesh(*cup_prims), translation=[MAST_X + 1.7, MAST_Y, arm_z + 0.7])
    spin_T = 1.2 * SPEED
    times = [spin_T * k / 6 for k in range(7)]
    m.channel(anemo, 'rotation', times, [qaxis((0, 0, 1), 2 * math.pi * k / 6) for k in range(7)], 'VEC4')

    lamp_off = m.node(mesh=m.mesh(m.sphere(LAMP_R, lens_off)), translation=[MAST_X, MAST_Y, LAMP_Z])
    lamp_on = m.node(mesh=m.mesh(m.sphere(LAMP_R, lens_on)), translation=[MAST_X, MAST_Y, LAMP_Z])
    # blink: flashes on bigger than the dark lens, shrinks a little while lit, then goes off for the
    # second half of the period; the edges are short ramps
    T = blink_real * SPEED
    e = T * 0.03
    times = [0, e, T * 0.5 - e, T * 0.5, T - e, T]
    big, lit, off = (1.55,) * 3, (1.3,) * 3, (0.01,) * 3
    m.channel(lamp_on, 'scale', times, [off, big, lit, off, off, off], 'VEC3')
    return [body, anemo, lamp_off, lamp_on]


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


# Levels follow the US AQI categories for PM2.5 (µg/m³, truncated to 0.1): Good 0-9.0, Moderate 9.1-35.4,
# Unhealthy for sensitive groups 35.5-55.4, Unhealthy 55.5-125.4, Very unhealthy 125.5-225.4, Hazardous >= 225.5.
# The lamp blinks in the EPA colour of the category, faster the worse the air is (period in seconds).
SPECS = {
    'aqi-0': dict(lamp='#00e400', blink=2.0),
    'aqi-1': dict(lamp='#ffff00', blink=1.4, smoke_spec=dict(puffs=6, rgb=[0.90, 0.90, 0.90], height=6, r0=0.6, r1=1.5, spread=1.0, period_real=5.0, seed=21)),
    'aqi-2': dict(lamp='#ff7e00', blink=0.9, smoke_spec=dict(puffs=9, rgb=[0.74, 0.74, 0.75], height=9, r0=0.75, r1=2.1, spread=1.6, period_real=4.4, seed=22)),
    'aqi-3': dict(lamp='#ff0000', blink=0.55, smoke_spec=dict(puffs=13, rgb=[0.56, 0.55, 0.55], height=12, r0=0.9, r1=2.7, spread=2.2, period_real=3.9, seed=24)),
    'aqi-4': dict(lamp='#8f3f97', blink=0.33, smoke_spec=dict(puffs=16, rgb=[0.42, 0.41, 0.41], height=14, r0=1.0, r1=3.1, spread=2.6, period_real=3.6, seed=25)),
    'aqi-5': dict(lamp='#7e0023', blink=0.2, smoke_spec=dict(puffs=20, rgb=[0.30, 0.29, 0.29], height=16, r0=1.1, r1=3.5, spread=3.0, period_real=3.3, seed=26)),
}

if __name__ == '__main__':
    outdir = sys.argv[1]
    names = sys.argv[2:] or list(SPECS)
    for n in names:
        data = build(n, **SPECS[n])
        with open(f'{outdir}/{n}.glb', 'wb') as f:
            f.write(data)
        print(n, len(data), 'bytes')
