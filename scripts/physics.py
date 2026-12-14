"""Free-base MuJoCo experiments with the project URDF."""

from math import pi
from stride import PERIOD
from pathlib import Path
import tempfile, xml.etree.ElementTree as ET
import mujoco as mj
import numpy as np
import xacro
from motions import command, DURATION, LEVELS

# Optional leg design experiment, in radians. Never change the stock URDF.
FLEX_LIMITS = {"thigh": (-2.45, 1.0), "shin": (0.0, 2.75), "ankle": (-1.4, 1.0)}


def build(mode, flex=False):
    folder = Path(__file__).resolve().parents[1] / "src/joint_lab/urdf"
    with tempfile.TemporaryDirectory() as tmp:
        path = Path(tmp) / "robot.xacro"
        path.write_text(
            (folder / "humanoid.urdf.xacro")
            .read_text()
            .replace("body.xacro", str(folder / "body.xacro"))
            .replace("$(find joint_lab)", str(folder.parent))
        )
        root = ET.fromstring(xacro.process_file(str(path)).toxml())
        root.append(ET.fromstring('<link name="world"/>'))
        root.append(
            ET.fromstring(
                '<joint name="base" type="floating"><parent link="world"/><child link="torso"/></joint>'
            )
        )
        if flex:
            for side in ("left", "right"):
                for part, (lo, hi) in FLEX_LIMITS.items():
                    limit = root.find(f"joint[@name='{side}_{part}_joint']/limit")
                    limit.set("lower", str(lo))
                    limit.set("upper", str(hi))
        model = mj.MjModel.from_xml_string(ET.tostring(root, encoding="unicode"))
        xml = str(path.with_suffix(".xml"))
        mj.mj_saveLastXML(xml, model)
        tree = ET.parse(xml)
    world = tree.find("worldbody")
    ET.SubElement(
        world, "geom", type="plane", size="0 0 .1", contype="2", conaffinity="1"
    )
    for i, h in enumerate(LEVELS.get(mode, [])[1:], 1):
        ET.SubElement(
            world,
            "geom",
            type="box",
            pos=f"{i*.27} 0 {h/2}",
            size=f".135 1 {h/2}",
            contype="2",
            conaffinity="1",
        )
    for g in world.iterfind(".//body/geom"):
        g.set("conaffinity", "2")
    actuators = ET.SubElement(tree.getroot(), "actuator")
    for j in world.iter("joint"):
        if j.get("type") != "free":
            j.set("armature", ".025")
            ET.SubElement(
                actuators,
                "position",
                joint=j.get("name"),
                kp="1500",
                kv="17",
                forcerange="-20 20",
            )
    ET.SubElement(
        tree.getroot(),
        "option",
        integrator="implicitfast",
        timestep=".001",
        cone="elliptic",
    )
    return mj.MjModel.from_xml_string(ET.tostring(tree.getroot(), encoding="unicode"))


# Optimized sagittal poses: shoulder, elbow, hip, knee, ankle.
# Raise the trunk, plant the feet, then extend both legs.
FLEX_FRAMES = [
    [-0.48613, -0.78533, -0.09679, 0.0, -1.4],
    [0.28272, -2.0, -1.71066, 0.49666, -1.4],
    [0.81318, -1.82224, -1.78196, 0.23085, 0.27183],
    [0.64477, 0.0, -2.27063, 2.75, 1.0],
    [0.28381, -0.40926, -2.45, 2.75, -0.62586],
    [0.66759, -0.12814, -1.34037, 1.77878, -0.76525],
    [-0.37456, -0.04975, -0.16669, 0.25397, -0.06976],
    [0.0, 0.0, -0.41114, 0.82228, -0.41114],
]


def flex_recovery(names, t):
    q = command(names, "recover", 0.0)
    phase = min(max(t / 0.64, 0), len(FLEX_FRAMES))
    k = min(int(phase), len(FLEX_FRAMES) - 1)
    for side in ("left", "right"):
        for j, part in enumerate(("shoulder", "forearm", "thigh", "shin", "ankle")):
            idx = names.index(f"{side}_{part}_joint")
            start = q[idx] if k == 0 else FLEX_FRAMES[k - 1][j]
            q[idx] = start + (FLEX_FRAMES[k][j] - start) * (phase - k)
    return q


def trial(mode, flex=False):
    m = build(mode, flex)
    d = mj.MjData(m)
    names = [m.joint(i).name for i in range(1, m.njnt)]
    d.qpos[2] = 0.611
    d.qpos[7:] = command(names, mode, 0)
    if mode == "recover":
        d.qpos[2] = 0.13
        d.qpos[3:7] = [0.70710678, 0, -0.70710678, 0]
    log = []
    feet = [m.body(side + "_foot").id for side in ("left", "right")]
    speed = 0.0
    for i in range(int((DURATION[mode] + 2) * 1000)):
        t = i * 0.001 - 1
        ref = (
            flex_recovery(names, t)
            if flex and mode == "recover"
            else command(names, mode, t)
        )
        if i % 10 == 0:
            if np.any(ref < m.jnt_range[1:, 0]) or np.any(ref > m.jnt_range[1:, 1]):
                raise ValueError(f"{mode} out of joint range at {t}")
        rate = 0.0023 if mode == "run" else 0.0026
        d.ctrl[:] = ref if i == 0 else d.ctrl + np.clip(ref - d.ctrl, -rate, rate)
        mj.mj_step(m, d)
        if t >= 0:
            speed = max(speed, float(np.max(np.abs(d.qvel[6:]))))
        if i % 10 == 0:
            r = d.body("torso").xmat
            bodies = m.geom_bodyid[d.contact.geom.flatten()]
            contact = sum(1 << k for k, b in enumerate(feet) if b in bodies)
            # Vertical extent of the oriented foot boxes relative to the ankle.
            sole = min(
                d.xpos[b, 2]
                - np.abs(d.xmat[b, 6:8]) @ [0.12, 0.07]
                - 0.06 * max(0, d.xmat[b, 8])
                for b in feet
            )
            outside = 0
            if mode == "dynamic" and contact in (1, 2):
                b = feet[contact - 1]
                local = np.linalg.solve(
                    d.xmat[b].reshape(3, 3)[:2, :2],
                    d.subtree_com[m.body("torso").id, :2]
                    - d.xpos[b, :2]
                    + 0.06 * d.xmat[b, [2, 5]],
                )
                outside = max(abs(local[0]) - 0.12, abs(local[1]) - 0.07)
            log.append(
                [
                    t,
                    *d.qpos[:3],
                    np.arctan2(r[3], r[0]),
                    r[8],
                    contact,
                    *d.qpos[7:],
                    sole,
                    outside,
                ]
            )
            if mode != "recover" and r[8] < 0.6:
                break
    a = np.array(log)
    return a, names, speed


def metrics(mode, flex=False):
    a, names, speed = trial(mode, flex)
    a = a[a[:, 0] >= 0]
    t, x, y, z, _, up, c = a[-1, :7]
    yaw = np.degrees(np.unwrap(a[:, 4])[-1])

    def trace(link):
        return a[:, 7 + names.index(link + "_joint")]

    stable = (
        speed <= 3
        and t >= DURATION[mode] + 0.98
        and up > 0.98
        and c == 3
        and np.min(a[-50:, 5]) > 0.98
    )
    contacts = a[:, 6]

    def bouts(code):
        return sum(
            len(part) >= 4 and part[0] == code
            for part in np.split(contacts, np.where(np.diff(contacts) != 0)[0] + 1)
        )

    left, right, flight = map(bouts, (1, 2, 0))
    swing = trace("left_shoulder")
    other = trace("right_shoulder")
    active = (a[:, 0] > 2.5) & (a[:, 0] < DURATION[mode] - 2.5)
    if mode in ("forward", "backward", "dynamic"):
        phase = a[active, 0] * pi / (0.75 if mode == "dynamic" else PERIOD)
        direction = -1 if mode == "backward" else 1
        expected = (-direction * np.cos(phase), np.sin(phase), np.sin(2 * phase))
        signals = (swing, trace("neck_yaw"), trace("head"))
        synced = (
            len(phase) > 10
            and np.corrcoef(swing[active], other[active])[0, 1] < -0.95
            and all(
                np.corrcoef(v[active], w)[0, 1] > 0.9 for v, w in zip(signals, expected)
            )
        )
        goal = (
            synced
            and direction * x > {"forward": 1.5, "backward": 0.5, "dynamic": 1.2}[mode]
            and min(left, right)
            >= int(DURATION[mode] / (0.75 if mode == "dynamic" else PERIOD) / 2)
        )
        # Confirm the expected support foot during each planned swing.
        period = 0.75 if mode == "dynamic" else PERIOD
        centers = [
            np.argmin(abs(a[:, 0] - (i + 0.5) * period))
            for i in range(round(DURATION[mode] / period))
        ]
        matches = sum(contacts[k] == 1 + i % 2 for i, k in enumerate(centers))
        print("Mid-swing support matches", matches, "of", len(centers))
        goal = goal and matches == len(centers)
        if mode == "dynamic":
            print(
                "Single support samples with projected COM beyond foot by over 5 mm",
                sum(a[:, -1] > 0.005),
            )
    elif mode in ("left", "right"):
        goal = (
            y * (1 if mode == "left" else -1) > 0.15
            and abs(x) < 0.05
            and min(left, right) >= 3
        )
    elif mode.startswith("turn"):
        goal = abs(yaw - float(mode[4:])) < 4 and np.hypot(x, y) < 0.08
    elif mode in LEVELS:
        goal = (
            x > 0.25 * (len(LEVELS[mode]) - 1)
            and abs(z - 0.609 - LEVELS[mode][-1]) < 0.01
        )
    elif mode == "squat":
        goal = min(a[:, 3]) < 0.49 and z > 0.6
    elif mode == "wave":
        goal = all(
            np.ptp(trace(side + "_upper_arm")[(a[:, 0] > 1) & (a[:, 0] < 5)]) > 0.5
            for side in ("left", "right")
        )
    elif mode == "jump":
        print(
            "Small hop, peak lower sole height (mm)",
            round(float(max(a[:, -2]) * 1000), 2),
        )
        goal = flight >= 1 and max(a[:, -2]) > 0.006 and abs(x) < 0.05
    elif mode == "recover":
        print(
            "Final torso tilt from upright (deg)",
            round(float(np.degrees(np.arccos(np.clip(up, -1, 1)))), 2),
        )
        goal = z > 0.59 and np.min(a[-300:, 5]) > 0.98 and np.min(a[-300:, 3]) > 0.59
    else:
        print("Peak running clearance (mm)", round(float(max(a[:, -2]) * 1000), 2))
        goal = (
            flight >= 6
            and min(left, right) >= 3
            and x > 0.70
            and abs(y) < 0.06
            and max(a[:, -2]) > 0.006
        )
    print(
        f'{mode:9} {("OK" if stable and goal else "FAIL"):4} {t:5.2f} {x:7.3f} {y:7.3f} {z:6.3f} {yaw:7.2f} {left:3} {right:3} {flight:3} {speed:6.2f}',
        flush=True,
    )
    if mode == "forward":
        print(
            "Measured peak-to-peak degrees",
            {
                k: round(float(np.degrees(np.ptp(trace(k)))), 2)
                for k in ("left_shoulder", "right_shoulder", "neck_yaw", "head")
            },
        )
    return stable and goal


if __name__ == "__main__":
    import sys

    print("Mode      Task  End_s    X_m     Y_m    Z_m Yaw_deg   L   R Air rad/s")
    args = sys.argv[1:]
    flex = "--flex" in args
    if flex:
        args.remove("--flex")
    print("Model", "experimental extended leg ranges" if flex else "original URDF")
    results = [metrics(mode, flex) for mode in args or DURATION]
    sys.exit(0 if all(results) else 1)
