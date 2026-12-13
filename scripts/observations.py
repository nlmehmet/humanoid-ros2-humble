"""Rigid-body estimates from Fortress poses, sole contacts and ankle sensors."""
from pathlib import Path
import xml.etree.ElementTree as ET

import numpy as np
import xacro
from scipy.spatial.transform import Rotation


def vector(v):
    return np.array([v.x, v.y, v.z])


def rotation(q):
    return Rotation.from_quat([q.x, q.y, q.z, q.w]).as_matrix()


def mass_table(share):
    xml = xacro.process_file(str(Path(share) / 'urdf/humanoid.urdf.xacro'))
    table = {}
    for link in ET.fromstring(xml.toxml()).findall('link'):
        inertia = link.find('inertial')
        mass = float(inertia.find('mass').get('value'))
        offset = np.fromstring(inertia.find('origin').get('xyz'), sep=' ')
        table[link.get('name')] = (mass, offset)
    return table


def hull(points):
    """Counterclockwise convex hull, including point and line degeneracies."""
    points = sorted(set(points))
    if len(points) < 3:
        return points

    def chain(sequence):
        result = []
        for x, y in sequence:
            while len(result) >= 2:
                a, b = result[-2]
                c, d = result[-1]
                if (c-a)*(y-b) > (d-b)*(x-a):
                    break
                result.pop()
            result.append((x, y))
        return result

    return chain(points)[:-1] + chain(reversed(points))[:-1]


def margin(polygon, point):
    if len(polygon) < 3:
        return float('nan')
    x, y = point[:2]
    return min(((c-a)*(y-b) - (d-b)*(x-a)) / np.hypot(c-a, d-b)
               for (a, b), (c, d) in zip(polygon, polygon[1:] + polygon[:1]))


def estimate(table, poses, contacts, wrenches, dynamics=None):
    root = poses['humanoid']
    origin = vector(root.translation)
    basis = rotation(root.rotation)
    total = sum(m for m, _ in table.values())
    com = np.zeros(3)
    feet = []
    forces = []
    points = []
    moment = np.zeros(3)
    for name, (mass, offset) in table.items():
        link = poses[name]
        position = origin + basis @ vector(link.translation)
        axes = basis @ rotation(link.rotation)
        center = position + axes @ offset
        com += mass * center / total
        if name not in ('left_foot', 'right_foot'):
            continue
        side = name.split('_')[0]
        feet.append(position + axes @ [0., 0., -.06])
        for contact in contacts[side].contacts:
            points.extend((p.x, p.y) for p in contact.positions)
        # The baseline assumes static feet. The release observer adds m*a at the COM.
        wrench = wrenches[side].wrench
        reaction = axes @ vector(wrench.force)
        weight = np.array([0., 0., mass * 9.81])
        if dynamics is not None:
            weight += mass * dynamics.acceleration(side, center)
        if contacts[side].contacts:
            forces.append(reaction + weight)
            moment += (axes @ vector(wrench.torque) + np.cross(position, reaction)
                       + np.cross(center, weight))
        else:
            forces.append(np.zeros(3))
    vertical = sum(f[2] for f in forces)
    cop = np.array([-moment[1], moment[0]]) / vertical if vertical > 5 else np.full(2, np.nan)
    return origin, com, np.array(feet), np.array(forces), hull(points), cop
