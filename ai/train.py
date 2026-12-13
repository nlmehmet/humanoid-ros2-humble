"""Train an ankle policy with a bounded, repeatable CPU budget."""
import argparse
from pathlib import Path

import torch
from stable_baselines3 import PPO
from stable_baselines3.common.monitor import Monitor

from .balance import Balance


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--seed', type=int, default=7)
    parser.add_argument('--rollouts', type=int, default=64, help='512 control steps each')
    parser.add_argument('--output', type=Path, default=None)
    args = parser.parse_args()
    if args.rollouts < 1:
        parser.error('rollouts must be positive')
    args.output = args.output or Path(f'ai-runs/seed{args.seed}')
    torch.set_num_threads(1)
    args.output.mkdir(parents=True, exist_ok=False)
    env = Monitor(Balance(), str(args.output / 'episodes'))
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
