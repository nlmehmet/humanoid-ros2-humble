"""Render actual MuJoCo states from the unperturbed walk at 4× speed."""
import argparse
from pathlib import Path
import subprocess

import mujoco as mj
import numpy as np
import torch
from stable_baselines3 import PPO

from .walking import Walking


def draw(renderer, env, camera):
    renderer.update_scene(env.data, camera=camera)
    # Visual-only floor markers spaced every 25 cm. No physics geoms are added.
    scene = renderer.scene
    for i in range(-4, 12):
        geom = scene.geoms[scene.ngeom]
        mj.mjv_initGeom(geom, mj.mjtGeom.mjGEOM_BOX, np.array([.003, .55, .0005]),
                       np.array([i * .25, 0., 0.]), np.eye(3).ravel(),
                       np.array([.27, .42, .51, 1.], np.float32))
        scene.ngeom += 1
    return renderer.render()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('run', type=Path)
    parser.add_argument('output', type=Path, help='new GIF path')
    args = parser.parse_args()
    torch.set_num_threads(1)
    policy = PPO.load(args.run / 'policy.zip', device='cpu')
    env = Walking(full=True)
    obs, _ = env.reset()
    m = env.model
    m.geom_rgba[m.geom('floor').id] = [.14, .21, .28, 1.]
    m.vis.quality.offsamples = 2
    m.vis.headlight.active = 1
    m.vis.headlight.ambient[:] = .65
    m.vis.headlight.diffuse[:] = .65
    camera = mj.MjvCamera()
    camera.lookat[:] = [.87, 0., .57]
    camera.distance, camera.azimuth, camera.elevation = 2.12, 106., -12.
    command = ['ffmpeg', '-n', '-loglevel', 'error', '-f', 'rawvideo', '-pix_fmt', 'rgb24',
               '-s', '512x288', '-framerate', '12.5', '-i', '-',
               '-filter_complex', 'split[a][b];[a]palettegen[p];[b][p]paletteuse=dither=bayer',
               '-loop', '0', str(args.output)]
    with mj.Renderer(m, height=288, width=512) as renderer, subprocess.Popen(
            command, stdin=subprocess.PIPE) as encoder:
        while True:
            action = policy.predict(obs, deterministic=True)[0]
            obs, _, failed, done, _ = env.step(action)
            if env.tick % 16 == 0:
                encoder.stdin.write(draw(renderer, env, camera).tobytes())
            if failed:
                raise RuntimeError('Walk exceeded a safety limit')
            if done:
                break
    if encoder.returncode:
        raise RuntimeError('GIF encoding failed')


if __name__ == '__main__':
    main()
