#!/usr/bin/env python3
"""How the grounds and roof heights were measured from one aerial photograph.

The photograph (October 2023, 5024 x 2584 px) is not included.  Its camera was unknown, so it was solved from
points whose plan position is known from the OpenStreetMap footprint: position, yaw, pitch, roll, focal length,
vertical offset and one radial lens term, by least squares.  Any pixel can then be projected on to the ground,
or read as a height above a known plan point.          python data/survey.py"""
import numpy as np
#        x/100  y/100  z/100   yaw     pitch   roll   f/5000  cy/1000  k1       (feet, building frame; radians)
CAMERA = [-5.248, 6.043, 3.822, -.797, -.530, .061, .919, .070, .090]
W, H = 5024, 2584; C = np.array([W/2, H/2])

def _axes(v):
    y, p, r = v[3:6]; F = np.array([np.cos(y)*np.cos(p), np.sin(y)*np.cos(p), np.sin(p)]); R = np.array([np.sin(y), -np.cos(y), 0]); U = np.cross(R, F)
    return F, np.cos(r)*R+np.sin(r)*U, -np.sin(r)*R+np.cos(r)*U
def project(P, v=CAMERA):
    """feet (n, 3) -> pixels"""
    F, R, U = _axes(v); d = np.asarray(P, float)-np.array(v[:3])*100; z = d@F; q = np.stack([W/2+v[6]*5000*(d@R)/z, H/2+v[7]*1000-v[6]*5000*(d@U)/z], -1)
    e = (q-C)/(W/2); return C+(q-C)*(1+v[8]*(e**2).sum(-1, keepdims=True))
def ground(q, z=0., v=CAMERA):
    """pixels -> feet on the plane at height z"""
    q = np.atleast_2d(np.asarray(q, float)); u = q.copy()
    for _ in range(8): e = (u-C)/(W/2); u = C+(q-C)/(1+v[8]*(e**2).sum(-1, keepdims=True))
    F, R, U = _axes(v); d = F+np.outer((u[:,0]-W/2)/(v[6]*5000), R)-np.outer((u[:,1]-H/2-v[7]*1000)/(v[6]*5000), U); c = np.array(v[:3])*100
    return (c+d*((z-c[2])/d[:,2])[:,None])[:,:2]

if __name__ == '__main__':
    for name, px in (('north pool, coping corners', [(2312,1364),(2668,1190),(2880,1296),(2520,1454)]), ('forecourt lamp posts', [(3203,1132),(3335,1195),(3071,1180),(3198,1241)]), ('fence ends and middle', [(3127,1427),(3368,1309),(3695,1155)])):
        print(name, np.round(ground(px), 1).tolist())
