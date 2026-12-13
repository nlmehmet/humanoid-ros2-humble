"""Measure free-base walking from contacts, sole trajectories and base motion."""
import argparse
import csv
from pathlib import Path

import mujoco as mj
import numpy as np
import torch
from stable_baselines3 import PPO

from .walking import COUNT, DT, SIDES, TICKS, WALK, Walking


def loads(env):
    """Vertical forces on the feet in world axes, summed over contact points."""
    force = np.zeros(6)
    vertical = np.zeros(env.model.nbody)
    for index, contact in enumerate(env.data.contact):
        mj.mj_contactForce(env.model, env.data, index, force)
        fz = contact.frame[2::3] @ force[:3]
        first, second = env.model.geom_bodyid[contact.geom]
        vertical[first] -= fz
        vertical[second] += fz
    return vertical[env.feet]


def trial(env, label, policy, impulse):
    obs, _ = env.reset(options={'impulse': impulse})
    case = dict(controller=label, impulse_Ns=impulse)
    steps = []
    peak = distance = sideways = max_speed = error = max_slip = 0.
    low = float('inf')
    samples = 0
    d = env.data
    while True:
        t = env.tick
        if t == 0:
            start = d.qpos[:2].copy()
        walking = 0 <= t < WALK
        if walking and t % TICKS == 0:
            stance = t // TICKS % 2
            swing = 1 - stance
            initial = env.soles()[swing, 0]
            clearance = slip = 0.
            unloaded = landed = False
        action = policy.predict(obs, deterministic=True)[0] if policy else np.zeros(2)
        obs, _, failed, done, info = env.step(action, feedback=label != 'open')
        peak = max(peak, info['tilt'])
        low = min(low, info['height'])
        max_speed = max(max_speed, float(np.max(np.abs(d.qvel[6:]))))
        if walking:
            distance, sideways = d.qpos[:2] - start
            samples += 1
            error += info['mse']
            soles = env.soles()
            fz = loads(env)
            slip = max(slip, info['slip'])
            max_slip = max(max_slip, slip)
            clearance = max(clearance, soles[swing, 2])
            if soles[swing, 2] >= .02 and fz[swing] < 5 and fz[stance] > 50:
                unloaded = True
                landed = False
            if unloaded and min(fz) >= 5:
                landed = True
            if env.tick % TICKS == 0:
                advance = soles[swing, 0] - initial
                valid = unloaded and landed and advance >= .025 and slip <= .01
                steps.append(dict(**case, step=len(steps)+1, swing=SIDES[swing],
                                  lift_m=clearance, advance_m=advance, slip_m=slip,
                                  unloaded=int(unloaded), landed=int(landed), valid=int(valid)))
        if failed or done:
            break
    elapsed = samples * DT
    speed = distance / elapsed if samples else 0.
    rms = np.sqrt(error / samples) if samples else float('nan')
    count = sum(s['valid'] for s in steps)
    passed = done and count == COUNT and distance >= .6 and speed >= .03 and rms <= .08
    summary = dict(**case, completed=len(steps), valid=count, fall=int(failed), passed=int(passed),
                   seconds=elapsed, travel_m=distance, lateral_m=sideways, speed_m_s=speed,
                   peak_rad=peak, min_z_m=low, rms_rad=rms, max_slip_m=max_slip,
                   peak_joint_rad_s=max_speed)
    return summary, steps


def write_csv(path, rows):
    with path.open('w', newline='') as stream:
        writer = csv.DictWriter(stream, fieldnames=rows[0], lineterminator='\n')
        writer.writeheader()
        for row in rows:
            writer.writerow({k: round(v, 8) if isinstance(v, float) else v for k, v in row.items()})


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('runs', nargs='+', type=Path, help='one or more walking run directories')
    parser.add_argument('--output', type=Path, default=Path('ai-runs/walk-results'))
    args = parser.parse_args()
    torch.set_num_threads(1)
    policies = {'open': None, 'trim': None}
    for run in args.runs:
        if run.name in policies:
            parser.error('run directories must have unique names other than open and trim')
        policies[run.name] = PPO.load(run / 'policy.zip', device='cpu')
    env = Walking(full=True)
    reports, rows = [], []
    for label, controller in policies.items():
        for pulse in (0., -.8, .8):
            result, steps = trial(env, label, controller, pulse)
            reports.append(result)
            rows.extend(steps)
            print(label, pulse, 'valid steps', result['valid'], 'passed', result['passed'],
                  'travel', round(result['travel_m'], 4), 'max slip', round(result['max_slip_m'], 5),
                  flush=True)
    args.output.mkdir(parents=True, exist_ok=True)
    write_csv(args.output / 'summary.csv', reports)
    if rows:
        write_csv(args.output / 'steps.csv', rows)


if __name__ == '__main__':
    main()
