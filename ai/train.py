"""Train an ankle policy with a bounded, repeatable CPU budget."""
import argparse
from pathlib import Path

import torch
from stable_baselines3 import PPO
from stable_baselines3.common.monitor import Monitor

from .balance import Balance, TimedBalance


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--seed', type=int, default=7)
    parser.add_argument('--rollouts', type=int, default=64, help='512 control steps each')
    parser.add_argument('--output', type=Path, default=None)
    parser.add_argument('--task', choices=['stand', 'velocity', 'imu', 'walk'], default='stand')
    args = parser.parse_args()
    if args.rollouts < 1:
        parser.error('rollouts must be positive')
    prefix = '' if args.task == 'stand' else args.task + '-'
    args.output = args.output or Path(f'ai-runs/{prefix}seed{args.seed}')
    torch.set_num_threads(1)
    args.output.mkdir(parents=True, exist_ok=False)
    if args.task == 'walk':
        from .walking import Walking
        task = Walking()
    elif args.task == 'stand':
        task = Balance()
    else:
        task = TimedBalance(velocity=args.task == 'velocity')
    env = Monitor(task, str(args.output / 'episodes'))
    try:
        policy = PPO('MlpPolicy', env, seed=args.seed, device='cpu', n_steps=512,
                     batch_size=64, n_epochs=6, learning_rate=0.001, gamma=.98,
                     policy_kwargs=dict(net_arch=[32, 32], log_std_init=-1.),
                     verbose=1)
        policy.learn(total_timesteps=512 * args.rollouts, log_interval=8)
        policy.save(args.output / 'policy.zip')
    finally:
        env.close()


if __name__ == '__main__':
    main()
