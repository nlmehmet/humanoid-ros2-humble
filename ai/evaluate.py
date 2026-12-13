"""Evaluate fixed posture, classical pitch trim and trained policies under identical torso pulses."""
import argparse
import csv
from pathlib import Path

import numpy as np
import torch
from stable_baselines3 import PPO

from .balance import Balance, TimedBalance


def fixed(obs):
    return np.zeros(1, np.float32)


def trim(obs):
    # The sagittal term in scripts/experiment.py applied to a straight stance.
    pitch, rate = .05 * obs[0], obs[1]
    target = np.clip(.15 * pitch + .003 * rate, -.04, .04)
    return np.array([target / .04], np.float32)


def controllers(runs):
    yield 'fixed', fixed
    yield 'trim', trim
    for run in runs:
        model = PPO.load(run / 'policy.zip', device='cpu')
        def predict(obs, policy=model):
            if policy.observation_space.shape == (3,):
                obs = obs[[0, 1, 3]]
            return policy.predict(obs, deterministic=True)[0]
        yield run.name, predict


def evaluate(env, policy, impulse, **options):
    obs, _ = env.reset(options={'impulse': impulse, **options})
    tilts, rates = [], []
    while True:
        action = policy(obs)
        obs, _, failed, timed_out, info = env.step(action)
        tilts.append(info['tilt'])
        rates.append(abs(info['pitch_rate']))
        if failed or timed_out:
            break
    settled = not failed and max(tilts[-20:]) <= .015 and max(rates[-20:]) <= .1
    return dict(impulse_Ns=impulse, steps=len(tilts), failed=int(failed),
                settled=int(settled), peak_rad=round(max(tilts), 8),
                rms_rad=round(float(np.sqrt(np.mean(np.square(tilts)))), 8))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('runs', nargs='+', type=Path, help='directories produced by ai.train')
    parser.add_argument('--csv', type=Path, default=Path('ai-runs/results.csv'))
    parser.add_argument('--timed', action='store_true', help='vary pulse onset and include a quiet case')
    args = parser.parse_args()
    torch.set_num_threads(1)
    env = TimedBalance(velocity=True) if args.timed else Balance()
    grid = [0., *[sign*x for x in (1.6, 2.4, 3.2, 4., 4.8) for sign in (-1, 1)]]
    random = np.random.default_rng(1001).uniform(-env.max_impulse, env.max_impulse, 20)
    groups = [('grid', grid), ('random', random)]
    if args.timed:
        rng = np.random.default_rng(2041)
        groups = [('quiet', [0.]), ('timed', rng.uniform(-env.max_impulse, env.max_impulse, 30))]
        starts = rng.integers(15, 66, 30)
    rows = []
    if len({'fixed', 'trim', *(run.name for run in args.runs)}) != len(args.runs) + 2:
        parser.error('use unique run names other than fixed or trim')
    for label, policy in controllers(args.runs):
        for group, pulses in groups:
            batch = []
            for i, impulse in enumerate(pulses):
                options = {'start': int(starts[i])} if args.timed else {}
                result = evaluate(env, policy, impulse, **options)
                batch.append(dict(controller=label, group=group, **options, **result))
            rows.extend(batch)
            print(label, group, len(batch), 'episodes, failures', sum(r['failed'] for r in batch),
                  'settled', sum(r['settled'] for r in batch),
                  'mean peak (rad)', round(np.mean([r['peak_rad'] for r in batch]), 5))
    args.csv.parent.mkdir(parents=True, exist_ok=True)
    with args.csv.open('w', newline='') as output:
        writer = csv.DictWriter(output, fieldnames=rows[0], lineterminator='\n')
        writer.writeheader()
        writer.writerows(rows)


if __name__ == '__main__':
    main()
