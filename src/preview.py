"""The link preview: CAD spelled with a ball bearing, link bars with hex bolts and a profiled hole."""
from math import cos, radians, sin, tan

import numpy as np
from PIL import Image

from geometry import B, C, M, arc, at, ball, extr, plus, ring, steel, teal
from render import picture

SIZE = (1200, 630)
TURN = 24
FLOOR = 24  # height of the letter centres


def bearing():
    wedge = extr([(0,0)]+arc(0,0,60,-40,40,8), 30, -5)
    parts = [(at(ring(24,19.6,9)-wedge, 0, FLOOR), steel), (at(ring(12.4,7.5,9)-wedge, 0, FLOOR), steel)]
    for a in np.radians(np.linspace(58, 302, 9)):
        parts.append((ball(3.7, 16*cos(a), FLOOR+16*sin(a), 4.5, 40), teal))
    return parts


def bar(p, q, width, z, height):
    s = plus([C(width/2, height, *p, z), C(width/2, height, *q, z)])
    for end in (p, q):
        s -= C(1.9, height+2, *end, z-1)
    return s


def linkage():
    top, left, right = (0,43.5), (-16,4.5), (16,4.5)
    a, b = (-10.24,18.54), (10.24,18.54)
    parts = [(bar(left, top, 9, 0, 4), steel), (bar(right, top, 9, 4, 4), steel),
             (bar(a, b, 7.5, 8, 3.5), steel), (C(3,4,*a,4)-C(1.9,6,*a,3), steel)]
    for x, y, z in [(*a,11.5), (*b,11.5), (*top,8)]:
        parts.append((at(M.cylinder(3,3.5,-1,6),x,y,z)+C(1.8,12,x,y,z-11.5), teal))
    return parts


def profile_d(r, flat, height, z=0):
    return at(C(r,height) ^ B(60,60,height+4,flat+30,0,-2), 0, FLOOR, z)


def profiled_hole():
    return [(profile_d(24,-12,8)-profile_d(14,-4.5,12,-2), None)]


def preview():
    triangles, colours, x = [], [], 0
    for letter in (bearing(), linkage(), profiled_hole()):
        lo = min(s.bounding_box()[0] for s,_ in letter)
        hi = max(s.bounding_box()[3] for s,_ in letter)
        # Step each letter back so that the row stays level in the angled view.
        back = tan(radians(TURN))*(x+(hi-lo)/2)
        for solid, colour in letter:
            mesh = solid.rotate((90,0,0)).translate((x-lo, back, 0)).to_mesh()
            t = mesh.vert_properties[:,:3][mesh.tri_verts]
            c = np.full(len(t), steel if colour is None else colour, np.uint8)
            if colour is None:
                n = np.cross(t[:,1]-t[:,0], t[:,2]-t[:,0])
                n /= np.maximum(1e-9, np.linalg.norm(n, axis=1)[:,None])
                centre = t.mean(1)
                u, v = centre[:,0]-(x-lo), centre[:,2]-FLOOR
                c[(abs(n[:,1]) < .2) & (np.hypot(u,v) < 15.4) & (u > -8)] = teal
            triangles.append(t)
            colours.append(c)
        x += hi-lo-2
    triangles, colours = np.concatenate(triangles).astype("f"), np.concatenate(colours)
    order = np.argsort(colours, kind="stable")
    image = picture(0, triangles[order], colours[order], [], None, size=(2*SIZE[0],2*SIZE[1]),
                    angles=(TURN,17), margin=(420,300), blur=26)[0]
    page = Image.new("RGBA", image.size, "#fafbfc")
    page.alpha_composite(image)
    return page.convert("RGB").resize(SIZE, Image.Resampling.LANCZOS)
