# From an encoder to twenty steps

Start each session by predicting one number, tracing its units through the named source files and testing the prediction against the recorded signals. Work from the [release report](release.md) for setup. The exercises below work without a running simulator. The answer key follows the lab sequence.

## A · Make a joint move

1. [Graph](lessons/01-graph.md) and [first installation](lessons/humble-control.md). Find the controller spawners in [simulate.launch.py](../src/joint_lab/launch/simulate.launch.py). Trace the trajectory topic to a claimed command interface, then find the feedback topic in [measure.py](../scripts/measure.py). A command expresses intent. Which observation would distinguish an inactive controller from a stalled simulator?
2. [Frames, mass and inertia](lessons/02-mechanics.md). In [swing.urdf.xacro](../src/joint_lab/urdf/swing.urdf.xacro) separate the joint origin, visual origin and mass centre. Draw +x forward, +y left and +z upward. Predict the sign of the tip x displacement for +0.5 rad about +y with a downward 0.30 m link. Then estimate the effect of doubling length on angular acceleration at fixed torque and mass.
3. [Feedback](lessons/03-feedback.md) and [measured acceptance](lessons/acceptance.md). Draw the error band before looking at the results. If two consecutive errors are +0.03 and −0.03 rad, compare signed mean and RMS. Why also check dwell?

## B · Leave the fixed base

4. [Two-link geometry](lessons/04-leg.md). Follow [leg.inverse](../scripts/leg.py) from radius to the positive-knee solution. Compute the angles for x = 0 and z = −0.55 m. Substitute in forward(). Which direction becomes hard to control near full extension?
5. [Free biped](lessons/05-biped.md). Inspect [posture](../scripts/walk.py) and [body dimensions](../src/joint_lab/urdf/body.xacro). Explain why the two pitch rotations are cancelled at the ankle and why an encoder-only reconstruction can miss a sliding stance foot.
6. [Sensors](lessons/06-sensors.md). Read [Alignment.sample](../scripts/alignment.py) and the force balance in [estimate](../scripts/observations.py). Given ankle stamps 102 and 100 ms, with sole reports at 94 and 89 ms respectively, predict validity if those are the only buffered samples. Predict the vertical acceleration correction for a hypothetical 0.5 kg foot accelerating upward at 2 m/s².

## C · Decide what the measurements support

7. [Pressure and support](lessons/07-support.md). Draw the hull of two rectangular soles. Move 20 N of a 100 N total from right to left starting from equal loads at ±80 mm. Compute the new lateral CoP. Explain what a missing margin means when only two points survive.
8. [Pendulum dynamics](lessons/08-dynamics.md). Start with acceleration equal to g/h times displacement from fixed pressure p. For ω = √(g/h), differentiate ξ = x + v/ω and substitute to show why the pressure boundary matters. Estimate the capture offset at h = 0.60 m and v = 0.036 m/s.
9. [Gait](lessons/09-gait.md) and [continuous extension](lessons/13-continuous.md). Trace one interior step through [stride.plan](../scripts/stride.py). Predict maximum swing progress speed relative to the ground and compare with nominal pelvis speed. Why can a moving pelvis coexist with nearly static support?
10. [Control](lessons/10-control.md). Compare [Lab.send](../scripts/experiment.py) with [effort.py](../scripts/effort.py). Calculate the pitch trim for 0.06 rad and 0.2 rad/s. Does tracking alone establish that the motors could deliver the required torque?
11. [Recovery](lessons/11-recovery.md). Read [Trial.pulses](../scripts/qualification.py) alongside the [evidence](release.md). Compare the pitch threshold with measured peaks. If a 1 ms pulse of 1600 N were the only external horizontal force on the complete robot, estimate the change in velocity. Explain a recorded entry of zero.
12. [Visualization](lessons/12-visualization.md). In the saved traces identify a right knee peak and the corresponding change in vertical force. Find the next left stance position in the support trace. Which frame would you select to verify forward travel?

## Answer key and discussion

1. Advancing JointState timestamps show simulation progress when the broadcaster is active. Check controller state and command subscriptions separately. If both stop, inspect the Gazebo clock and process before diagnosing the actuator.
2. Rotating (0,0,−L) gives x = −L sin q ≈ −0.144 m. For a slender rod hinged at one end I ≈ mL²/3. Doubling length roughly quarters τ/I. A finite width adds a small term.
3. The mean cancels to zero. RMS is √((0.0009 + 0.0009)/2) = 0.03 rad. A single crossing might be overshoot. Require a continuous interval in band and check the sample spacing.
4. Knee = 2 acos(0.55/0.60) ≈ 0.8223 rad, hip ≈ −0.4111 rad. Horizontal contributions cancel. Vertical position is −0.60 cos(0.4111). At straight extension the Jacobian loses radial authority.
5. Hip + knee + ankle equals zero for a flat nominal foot. Joint angles describe relative motion, so translation common to every link is invisible. Compose the world and model transforms before measuring slip.
6. The common epoch is 100 ms. The first pair is 8 ms apart and the second 11 ms, so only the first qualifies. Add 1 N in the world vertical force balance. An unpaired measurement gives no reliable evidence of support.
7. The new loads are 70 and 30 N. The weighted position is +32 mm. Two points form a segment with no positive area. The code returns NaN for an undefined planar margin.
8. ξ̇ = v + ω(x − p) = ω(ξ − p). With fixed p the difference grows exponentially. The offset is about 8.9 mm. Changing height, angular momentum or the support location alters the prediction.
9. At half swing the quintic derivative is 1.875. A 0.18 m displacement in 1.30 s gives 0.260 m/s peak horizontal foot speed versus 0.036 m/s nominal pelvis speed. The COM projection can stay within support while moving slowly.
10. The trim is 0.15 × 0.06 + 0.003 × 0.2 = 0.0096 rad, below the 0.04 rad clamp. Position tracking cannot supply a motor power or saturation audit.
11. J/M = 1.6/10.82 ≈ 0.148 m/s. Contact reactions invalidate the isolated-body assumption. Entry zero means the observed pitch stayed in band throughout. A deadline failure still belongs in the denominator.
12. Look for right load near zero, left support and a rising right knee. Use the Gazebo world frame or the composed world coordinates in the CSV. Torso-fixed RViz is useful for articulation.

**Capstone.** Regenerate the transfer table with replay.py. Count the rows lacking instantaneous bilateral force, inspect the raw traces and defend the narrowest claim supported by both measures. A good answer separates measured forward progress, intermittent force estimates, continuous commands and the separate question of whether momentum is essential.
