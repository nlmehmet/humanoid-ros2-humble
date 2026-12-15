"""Export a trusted, locally trained walking actor for NumPy-only simulation."""
import argparse
from pathlib import Path
from tempfile import TemporaryDirectory

import numpy as np
from stable_baselines3 import PPO
import torch

from scripts.ankle_policy import load_actor, predict


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('checkpoint', type=Path)
    parser.add_argument('output', type=Path)
    args = parser.parse_args()
    torch.set_num_threads(1)
    model = PPO.load(args.checkpoint, device='cpu')
    policy = model.policy
    layers = [*policy.mlp_extractor.policy_net, policy.action_net]
    if [type(x) for x in layers] != [torch.nn.Linear, torch.nn.Tanh,
                                     torch.nn.Linear, torch.nn.Tanh, torch.nn.Linear]:
        raise ValueError('Unexpected policy architecture')
    arrays = [p.detach().cpu().numpy() for layer in layers for p in layer.parameters()]
    with TemporaryDirectory() as tmp:
        path = Path(tmp) / 'actor.npz'
        np.savez(path, **{f'p{i}': a for i, a in enumerate(arrays)})
        params = load_actor(path)
        observations = np.random.default_rng(27).uniform(-2, 2, (2048, 8)).astype('f')
        expected = model.predict(observations, deterministic=True)[0]
        actual = np.asarray([predict(params, obs) for obs in observations])
        np.testing.assert_allclose(actual, expected, rtol=0, atol=2e-6)
        print('2048 observations; max action difference', np.max(np.abs(expected-actual)))
        with args.output.open('xb') as stream:
            stream.write(path.read_bytes())


if __name__ == '__main__':
    main()
