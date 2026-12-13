"""Recompute qualification observables from the archived numeric data, without ROS."""
import csv
from pathlib import Path
import sys

import numpy as np


def load(path):
    return np.genfromtxt(path, names=True, delimiter=',', dtype=None, encoding='utf8')


def replay(directory, name, writer):
    rows = load(directory / (name+'.csv.gz'))
    pairs = load(directory / (name+'-support.csv.gz'))
    stand = rows[rows['phase'] == 'stand'][-1]
    start = rows[rows['phase'] == 'bend'][-1]
    walk = rows[rows['phase'] == 'walk']
    np.testing.assert_array_equal(walk['time'], pairs['time'])
    if len(rows[rows['phase'] == 'hold']) == 0 or set(pairs['step']) != set(range(1, 21)):
        raise ValueError('Incomplete walk')
    elapsed = walk['time'][-1]-start['time']
    travel = walk['x'][-1]-start['x']
    rms = np.sqrt(np.mean(walk['rms']**2))
    print(name, 'seconds, travel, speed, RMS, min z, max tilt',
          elapsed, travel, travel/elapsed, rms, min(rows['z']),
          np.hypot(rows['pitch'], rows['roll']).max())
    print('static weight, margin, CoP radius, CP offset',
          stand['left_fz']+stand['right_fz'], stand['margin'],
          np.hypot(stand['cop_x'], stand['cop_y']),
          np.hypot(stand['cp_x']-stand['com_x'], stand['cp_y']-stand['com_y']))
    print('samples, skew, neither paired, undefined margin, undefined CoP, fraction vx>0',
          len(pairs), pairs['skew'].max(), sum(pairs['paired_l']+pairs['paired_r'] == 0),
          sum(~np.isfinite(walk['margin'])), sum(~np.isfinite(walk['cop_x'])),
          np.mean(pairs['vx'] > 0))
    np.testing.assert_allclose(walk['cp_x'], walk['com_x']+pairs['vx']*np.sqrt(walk['com_z']/9.81))
    np.testing.assert_allclose(walk['cp_y'], walk['com_y']+pairs['vy']*np.sqrt(walk['com_z']/9.81))
    # Approximate the flat, unrotated stance sole only during clear swing.
    # This is a diagnostic bound, never a replacement for the contact hull.
    for field in ('com', 'cp', 'cop'):
        offsets = []
        for swing, stance in [('left', 'right'), ('right', 'left')]:
            use = (walk[swing+'_z'] > .02) & (walk[stance+'_fz'] > 50)
            dx = np.abs(walk[field+'_x'] - pairs[stance+'_x'])
            dy = np.abs(walk[field+'_y'] - pairs[stance+'_y'])
            offsets.extend(np.minimum(.12-dx, .07-dy)[use])
        print(field, 'nominal stance rectangle, count, outside, median margin',
              len(offsets), sum(np.array(offsets) < 0), np.nanmedian(offsets))
    for i in range(1, 21):
        mask = pairs['step'] == i
        p, w = pairs[mask], walk[mask]
        swing = 'right' if i % 2 else 'left'
        height = w[swing+'_z']
        cleared = np.flatnonzero(height > .02)
        if not len(cleared):
            raise ValueError('No clearance')
        instant = ((w['left_fz'] >= 5) & (w['right_fz'] >= 5)
                   & (p['paired_l'] == 1) & (p['paired_r'] == 1))
        # Report the final sample of each transfer interval, including braking.
        end, foot = w[-1], p[-1]
        values = [foot['time'], max(height), end['com_x'], end['com_y'], end['margin'],
                  end['cop_x'], end['cop_y'], end['cp_x'], end['cp_y'], foot['vx'], foot['vy'],
                  10.82*foot['vx'], 10.82*foot['vy']]
        writer.writerow([name, i, swing, int(instant[cleared[-1]:].sum()),
                         *[f'{x:.8g}' for x in values]])


if __name__ == '__main__':
    folder = Path(sys.argv[1])
    with open(sys.argv[2], 'w', newline='') as out:
        table = csv.writer(out, lineterminator='\n')
        table.writerow('run step swing instant_samples time lift com_x com_y margin cop_x cop_y '
                       'cp_x cp_y vx vy px py'.split())
        for index in range(1, 4):
            replay(folder, f'continuous-{index}', table)
