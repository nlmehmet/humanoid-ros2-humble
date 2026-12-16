"""Whole-body simulation references. Axes: forward X, left Y, up Z."""

from math import sin, cos, pi, atan2, hypot
if __package__:
    from .leg import inverse
    from .gait import smooth
    from .stride import plan, PERIOD, COUNT
else:
    from leg import inverse
    from gait import smooth
    from stride import plan, PERIOD, COUNT

DURATION = dict(
    forward=COUNT * PERIOD,
    backward=20,
    left=15,
    right=15,
    turn90=30,
    turn180=60,
    squat=5,
    wave=6,
    stairs=16,
    uneven=24,
    recover=12,
    run=4,
    jump=3,
    dynamic=9,
)
SIDES = ("left", "right")
LEVELS = {"stairs": [0, 0.025, 0.050], "uneven": [0, 0.012, 0.004, 0.018]}


def pulse(t, start, peak, end):
    return smooth((t - start) / (peak - start)) * smooth((end - t) / (end - peak))


def leg(setq, side, x, y, z, yaw=0):
    roll = atan2(y, z)
    hip, knee = inverse(x, -hypot(y, z))
    for part, v in zip(
        ("hip_yaw", "hip_roll", "thigh", "shin", "ankle", "foot"),
        (yaw, roll, hip, knee, -hip - knee, -roll),
    ):
        setq(side + "_" + part, v)


def arms(setq, phase, scale, direction=1):
    swing = cos(pi * phase) * direction
    for side, s in zip(SIDES, (1, -1)):
        setq(side + "_shoulder", scale * (0.08 - s * 0.19 * swing))
        setq(side + "_upper_arm", s * 0.07 * scale)
        setq(side + "_forearm", -scale * (0.21 + 0.08 * s * swing))
    setq("neck_yaw", scale * 0.055 * sin(pi * phase))
    setq("head", scale * 0.028 * sin(2 * pi * phase))


def command(names, mode, t):
    duration = DURATION[mode]
    t = min(max(t, 0), duration)
    q = dict.fromkeys(names, 0.0)

    def setq(link, v):
        q[link + "_joint"] = v

    if mode in ("forward", "backward", "dynamic"):
        period = 0.75 if mode == "dynamic" else PERIOD
        phase = t / period
        direction = -1 if mode == "backward" else 1
        shift, feet = plan(phase * PERIOD, round(duration / period))
        for side, (x, lift) in zip(SIDES, feet):
            if mode == "dynamic":
                shift = 0.05 * sin(pi * phase)
                x *= 1.45
                lift *= 0.42
            leg(setq, side, direction * x, -shift, 0.55 - lift)
        arms(setq, phase, smooth(phase) * smooth(duration / period - phase), direction)
    elif mode in ("squat", "wave", "jump", "recover"):
        depth = 0.13 * pulse(t, 0, 2.5, 5) if mode == "squat" else 0
        if mode == "jump":
            depth = (
                0.105 * pulse(t, 0, 1, 1.19)
                - 0.045 * pulse(t, 1.09, 1.19, 1.55)
                + 0.06 * pulse(t, 1.42, 1.58, 2.6)
            )
        for side, s in zip(SIDES, (1, -1)):
            leg(setq, side, 0, 0, 0.55 - depth)
            if mode == "jump":
                leg(setq, side, -0.06 * pulse(t, 0, 1, 1.2), 0, 0.55 - depth)
            if mode == "wave":
                a = smooth(t / 1.4) * smooth((6 - t) / 1.4)
                setq(side + "_shoulder", -0.92 * a)
                setq(side + "_forearm", -1.93 * a)
                setq(side + "_upper_arm", s * a * (0.46 + 0.29 * sin(2 * pi * t)))
            if mode == "recover":
                # Roll the trunk up and brace with both forearms. Hold the
                # supported seat if the feet cannot take the load.
                parts = (
                    "shoulder",
                    "upper_arm",
                    "forearm",
                    "hip_roll",
                    "thigh",
                    "shin",
                    "ankle",
                    "foot",
                )
                frames = (
                    tuple(q[side + "_" + part + "_joint"] for part in parts),
                    (-0.90, 0.12, 0, 0.10, -1, 0, -0.60, 0),
                    (0.70, 0.12, -1.70, 0.10, -1, 0, -0.70, 0),
                    (0.45, 0.12, -0.40, 0.70, -1, 0, -1, 0.60),
                    (0.20, 0.12, 0, 1, -1, 0, -1, 1),
                )
                phase = min(t / 0.6, len(frames) - 1)
                k = min(int(phase), len(frames) - 2)
                for part, lo, hi in zip(parts, frames[k], frames[k + 1]):
                    sign = s if part in ("upper_arm", "hip_roll", "foot") else 1
                    setq(side + "_" + part, sign * (lo + (hi - lo) * (phase - k)))
    elif mode == "run":
        a = smooth(t / 0.5) * smooth((4 - t) / 0.5)
        for side, s in zip(SIDES, (1, -1)):
            phase = pi * t / 0.32
            leg(
                setq,
                side,
                -0.05 * a * s * cos(phase),
                0.024 * a * sin(phase),
                0.55
                + a
                * (
                    -0.04 + 0.014 * cos(2 * phase) - 0.022 * max(0, s * sin(phase)) ** 2
                ),
            )
        arms(setq, t / 0.32, a)
    else:
        terrain = mode in LEVELS
        period = 4 if terrain else 2.5
        phase = t / period
        i = min(int(phase), round(duration / period) - 1)
        u = phase - i
        first = i % 2 == 0
        stance = 1 if first else -1
        if mode == "left":
            stance *= -1
        move = smooth((u - 0.32) / 0.36)
        lift = 0.5 - 0.5 * cos(2 * pi * smooth((u - 0.22) / 0.56))
        shift = 0.071 * stance * sin(pi * u) ** 3
        for side, s in zip(SIDES, (1, -1)):
            swing = s != stance
            offset = (move if swing else 0) + (0 if first or swing else 1)
            delta = offset - 0.5 * move - (0.5 if not first else 0)
            x = y = yaw = 0
            z = 0.55 - 0.038 * lift * swing
            if mode.startswith("turn"):
                yaw = delta * pi / 12
                x = -(s * 0.08 + shift) * sin(yaw)
                y = (s * 0.08 + shift) * (1 - cos(yaw))
            elif terrain:
                move = smooth((u - 0.39) / 0.22)
                offset = (move if swing else 0) + (0 if first or swing else 1)
                z = 0.55 - 0.044 * swing * smooth((u - 0.26) / 0.13) * smooth(
                    (0.74 - u) / 0.13
                )
                levels = LEVELS[mode]
                rise = levels[i // 2 + 1] - levels[i // 2]
                if first:
                    delta = offset - 0.5 * smooth((u - 0.35) / 0.55)
                else:
                    delta = offset - 0.5 - 0.5 * smooth((u - 0.1) / 0.55)
                x = 0.27 * delta
                z -= rise * delta
            else:
                y = (0.06 if mode == "left" else -0.06) * delta
            leg(setq, side, x, y - shift, z, yaw)
    return [q[n] for n in names]
