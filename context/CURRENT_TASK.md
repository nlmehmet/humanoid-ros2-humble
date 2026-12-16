# Native Gazebo keyboard control

At `9e2e2c4` the wheeled Fortress GUI accepts held W/S, arrow keys, left and right steering and Space. Previously only the panel accepted keyboard input and a blurred tab could retain control. The plugin now sends direction states through the isolated bridge. Background tabs yield the browser lease.

Local GUI testing measured 0.507 m forward after ↑ and 0.444 m backward after ↓. Release and Space both braked in under 0.55 simulated seconds. Both the isolated GUI test and headless Chrome test exited cleanly. All 14 wheel and 8 teleoperation checks passed. See [the guide](../docs/wheels.md) for commands and evidence. The updated shortcut target started the GUI and the live run showed motion in both directions and steering. For subsequent changes, retest switching between the panel and the Gazebo view.

# Desktop demonstration

The Windows shortcut targets the wheeled launcher. In the live GUI test on the cylindrical robot, the center moved from 0 to 0.90048 m, then reversed to −0.01680 m and stopped. The launcher now reconnects when another copy holds the simulation lock. A repeat launch with browser opening suppressed found the correct panel on 8766.

# Cylindrical robot

At `44468ed`, the round wheeled model, Chrome demo and manual driving tests passed in graphical and headless Fortress on local WSL. The [guide](../docs/wheels.md) links both summaries and the recorded motion. All 32 deterministic checks passed. Walking was unchanged. The timed reversal ended within 16 mm of the origin in both trials. Use measured distance feedback if precise docking becomes a goal.

# Wheeled arm update

At `c5286e6` the startup and reset poses use neutral shoulders and both elbows at −π/2 rad. Another local simulator occupied port 8766 on the first launch. At `6984f3d` a second panel could bind to 8767 during the occupied-port check. The Windows launcher in headless mode, nine wheel tests, eight teleop tests and the full Chrome drive sequence passed locally with [measured angles](../evidence/wheels/elbows.json). No changes to the walking install.

# Wheeled humanoid checkpoint

Branch `feature/wheeled-humanoid` in a separate clone of `ba195b6`. [Protocol](../docs/wheels-protocol.md) committed at `8ecf546`. Model and launch at `a6d0539`, first live drive at `62f1a53`, Windows GUI check at `ab0290f`. A corrected browser harness and brighter floor are covered in the [guide](../docs/wheels.md). At `acbf4a8` both GUI and fresh headless archive builds passed live drive and stop checks on local Ubuntu 22.04 WSL. All 29 deterministic checks passed, together with the analytical leg checks and both archived replays. See [evidence](../evidence/wheels/). Hardware and cloud CI remain unverified. Next verify a real gamepad and compare wheel odometry to world pose on a curved route.

# Live control checkpoint

Branch `feature/gazebo-teleop` builds on integrated `e8861fd`. [Protocol](../docs/teleop-protocol.md) at `8cff8f3` preceded the [shared helper changes](../scripts/qualification.py) at `e018922`. The fixed regression completed 20 transfers over 1.76771 m. All 14 sampled motion references matched the baseline after correcting one missing argument.

[Live controller and browser checks](../docs/teleop.md) at `1b4c3c3` built in a clean local WSL checkout. All 21 deterministic tests, kinematics checks and archived replays passed. A developmental 30-transfer run included one early timeout. See [measured results](../docs/teleop-results.md) for the limits and the pull request for the repeat with stricter stop assertions. Next verify the mapping and unplug behavior on a physical standard gamepad. Keep the release and original launchers available. No hardware control or dynamic walking claim.

At `17fc2d4` [headless CI](https://github.com/nlmehmet/humanoid-ros2-humble/actions/runs/49729278498) passed. A direct GUI shutdown in a development run exposed a wait for missing joint timestamps. The steady-clock fix raised the expected timeout in an isolated no-world test. See [PR 10](https://github.com/nlmehmet/humanoid-ros2-humble/pull/10) for the final run and current status.

At `26323dc` a 742 ms sensor gap preceded a rejected landing on step 25. With buffered telemetry, the [mixed test](../docs/teleop-results.md#buffered-run-on-the-pr) completed all 30 transfers, including a live reversal. Peak stance slip was 6.29 mm. Keep the force checks in place. Next repeat under varied host load and verify input with a physical gamepad.

# Integrated simulation checkpoint

The integration combines v0.1.0 (2132c99) through its descendants, AI locomotion (b196204), whole-body motion (6138b12) and wrench validation (a4b8096). [Commands, results and limits](../docs/integrated.md) describe the local Ubuntu 22.04 run of the merged source before committing. Earlier branch checkpoints follow for historical context.

- Local build and tests passed with scripts/build, scripts/check_geometry.py, scripts/leg.py, scripts/check_wrenches.py and scripts/check_actor.py. Both archived transfer tables reproduced with scripts/replay.py.
- In the AI environment, 11 unit tests passed and the twelve walking trials reproduced 240 validated steps. In the separate motion environment, scripts/physics.py matched the reference 13/14 with stock joint limits and 14/14 with --flex. The floor recovery requires experimental joint limits and omits self-contact.
- Both headless and graphical walks completed 20 transfers using the seed 27 policy. Next compare paired runs with and without the learned correction, then investigate negative load estimates and contact geometry gaps before making stability claims.

# AI branch checkpoint · assisted walking

On `feature/ai-locomotion`, [protocol](../docs/ai-walk-protocol.md) at `c38c7fd` preceded tuning. Timed standing at `bd400d0` settled in 28/30 cases without world velocity and 29/30 with it. The two quiet cases still showed slight tilt.

- Cloud Debian 13, CPU Python 3.12.14. [Code and commands](../docs/ai-walking.md) at `28e40f0` trained seeds 17 and 27 for 49,152 steps each. All 12 walks passed with [240 measured steps](../evidence/ai-walk/steps.csv). Maximum stance displacement was 4.70 mm across controllers. Both reference controllers also passed. The learned residual reduced peak tilt with a small tracking tradeoff. Early development trials exceeded the slip limit. The walking model assumes reflected motor inertia, which needs sensitivity testing.
- At `28e40f0`, `python -m unittest ai.test_balance ai.test_walking -v` passed 11 tests. The two standing evaluations reproduced all 155 original and 124 timed rows byte for byte. `python scripts/leg.py` passed 361 round trips and four invalid cases. The two archived transfer tables matched using the replay command below. Package and standalone imports agreed at 2,501 reference times. [Headless CI](https://github.com/nlmehmet/humanoid-ros2-humble/actions/runs/49163321474) passed the earlier `82a2fdc` revision. Check the latest PR run separately.
- Next vary lateral pushes, timing and motor inertia on the same learned controllers. Do not claim dynamic walking or transfer the policy to hardware. The ROS controller remains classical.

# Previous checkpoint · standing balance

Branch `feature/ai-locomotion` starts at main `49c1a88`. The classical Gazebo pipeline is unchanged. See the [protocol and commands](../docs/AI_ROADMAP.md), [trial table](../evidence/ai-balance.csv) and [lesson](../docs/lessons/15-ai-balance.md).

- Cloud Debian 13, Python 3.12.14, CPU. Training code `6bbb084` ran 32,768 steps for each of seeds 7, 17 and 27. Evaluation `950493d` added the sagittal pitch trim baseline. Fixed, trim and PPO settled in 14, 12 and 18–19 of the same 20 randomized trials. All controllers failed both 4.8 N s grid cases. The learned correction introduced a small quiet-stance bias. Checkpoints stay local.
- From a clean checkout of `950493d`, `python -m unittest ai.test_balance -v` passed all six tests. Retraining seed 17 and evaluating it alongside fixed and trim reproduced all 93 corresponding CSV rows byte for byte. `python scripts/leg.py` passed 361 round trips and four rejection cases. For each of `36ed6fb` and `43bce33`, `python scripts/replay.py evidence/<revision> replay.csv` followed by `diff -q replay.csv evidence/<revision>/transfers.csv` matched.
- The cloud command `timeout 420 scripts/install` reached the time limit while fetching the ROS image. No new cloud Fortress result from this checkout. Use the pull request checks for the separate ROS regression suite.
- Next compare policies with and without world velocity, varying pulse time and including quiet episodes. Keep the existing limits. Test independent force measurements before feedback from pressure estimates. No learned walking or ROS inference yet.

# Cloud release checkpoint · v0.1.0

Read the [report](../docs/release.md), [evidence](../evidence/43bce33/summary.txt), [reproduction and owner checklist](../docs/handoff.md) and [study guide](../docs/study.md). Release status, exact merge hash and final CI belong on the [GitHub release](https://github.com/nlmehmet/humanoid-ros2-humble/releases/tag/v0.1.0).

The final simulator source 43bce33 passed six deterministic tests, three 20-step runs (1.764–1.770 m), three routine sweeps and three isolated 2.4 N s trials. Three 3.2 N s trials missed recovery. The two complete walking batches passed offline replay. No stale process remained in the isolated test container. No dynamic walking claim. Local review, license choice and cleanup remain with the owner.

For a rebuild use scripts/install and scripts/validate from the tag. Do not advance to hardware or assume the pressure estimate can close a balance loop. A future research direction is independent force and moment validation.

## Historical development log

36ed6fb in the retained Docker image passed scripts/test continuous in pilot 5. Measured 20 swings, 1.76944 m, 0.035184 m/s and 0.010263 rad RMS. Five deterministic geometry, sequencing and synchronization checks passed with the new test file. See docs/release-protocol.md for pilot failures and the transfer metric review. Next run scripts/campaign on fresh worlds, retain every result, interpret momentum and contact estimates, validate CI and prepare the study and release package. No claim of dynamic walking.

36ed6fb campaign in /lab — 3/3 routine sweeps passed. One 2400 N trial lost synchronization at 2.877 s. Two recovered at 1.516 and 1.994 s. All three 3200 N trials failed the pitch deadline. To tolerate packet gaps use a deeper DDS queue and search buffered force pairs inside the existing 80 ms freshness and 10 ms skew bounds. The five deterministic cases including a forced missing pair passed in a fresh /paired build. Repeat on fresh worlds and keep both campaigns.

36ed6fb first batch complete — all three 20-step walks passed, 1.7645–1.7689 m in 50.294–50.309 s. The [summary](../evidence/36ed6fb/summary.txt) retains every exit including lost ankle synchronization and the three failed 3200 N pushes. The transfer table was reconstructed from matched CSV times. CI run 49136832924 passed 0255cf9. Repeat at 3960ffd.

3960ffd first fresh walk aborted in static calibration with no fresh ankle pair. The queue depth of ten can hold about 100 ms at 100 Hz, longer than the freshness budget. Restore the original depth of one while retaining bounded stamped history in Alignment. Preserve the failed run. Requalify on clean launches.

3960ffd batch complete — one walk pass, two synchronization aborts, three routine passes, 3/3 recovery at 2.4 N s and 0/3 at 3.2 N s. [Second batch](../evidence/3960ffd/summary.txt). Fresh build at 2c1ac52 passed five deterministic tests. Repeat the same campaign before release.

2c1ac52 — CI 49137533205 passed and PR #6 merged as 3f1ec8b. First walk passed, second stopped on missing fresh pair in step seven. New hypothesis: the joint clock can advance before bridge callbacks. Allow two force periods of waiting for a valid pair before taking the pose snapshot, with the same age and skew constraints. Test a fresh batch after this change.

[2c1ac52 results](../evidence/2c1ac52/summary.txt) — 2/3 walks and 2/3 routine sweeps passed. The third routine trial also stopped on synchronization. Three 2.4 N s recoveries and three 3.2 N s deadline misses. At ac166fe, run scripts/campaign in the clean /callback build. The six deterministic tests including both sides of the deadline passed with the 5093040 test file.

ac166fe first walk passed at 1.77097 m, then the second controller spawner timed out. Found an orphaned previous Gazebo process. Stopped this batch before any second-run observations. Use an init process, dedicated transport partitions and bounded shutdown before the next fresh campaign. [Partial evidence](../evidence/ac166fe/summary.txt).

## Local graphical follow-up

[Local evidence](../evidence/local-v0.1.0/README.md) for 2132c99cdb9d267054149d7a5cbd7036f5f20aa5 records a successful GUI run and replay of 20 transfers over 1.77695 m. The contact margin was undefined in 2,043 walking samples. Owner sign-off and any cleanup remain separate. Preserve the tagged baseline.

## Experimental whole-body branch

Source ce430df passed 13 of 14 headless MuJoCo motion checks on Debian 13. Supine recovery failed. See [lesson 13](../docs/lessons/13-whole-body.md) for reproduction, scope and next experiments. The optional Gazebo wholebody path is unverified.

## Mobility retest

Source 8aaaa72 improved running, hop clearance and dynamic travel. Two complete headless runs each gave stock 13/14 and experimental 14/14. Stock recovery sits up only. See [lesson 14](../docs/lessons/14-mobility.md) for overlap measurements and the remaining collision, geometry and Gazebo work.

## Wrench validation branch

Started `feature/humanoid-wrench-validation` from `2132c99`. On Debian Cloud, `python3 scripts/check_wrenches.py` passed four analytic cases. `scripts/replay.py` reproduced the `36ed6fb` and `43bce33` transfer tables. The [lesson](../docs/lessons/14-wrench-validation.md) records the reference loads and the remaining need for independently recorded simulator forces and moments.
