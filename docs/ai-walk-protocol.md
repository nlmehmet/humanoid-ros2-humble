# Balance and assisted walking · MuJoCo experiment protocol

Freeze these checks before development trials. Keep the original standing protocol and Gazebo regression separate.

## Standing

Train paired PPO policies with seed 17 and 32,768 control steps, with and without world x velocity. Vary pulse start from 0.30 to 1.30 s in 20 ms increments. Include 20% quiet training trials. Compare both against fixed targets and the original pitch trim on one quiet case and 30 new signed pulses sampled uniformly within ±4.8 N s, with randomized onset, using evaluation seed 2041. Use the [standing limits](AI_ROADMAP.md). Also report quiet tilt.

## Walking

Use the real 20-joint model, free base, gravity and floor contacts. Supply a kinematic reference and compare zero ankle correction, classical feedback and PPO feedback on the same reference. Train without access to evaluation cases. Use 20 commanded alternating swings, starting with right. Time the whole walk, excluding initial stance preparation and a one-second final hold. No assistance to the floating base or resetting between steps.

- Check every control interval for torso height ≥0.53 m and tilt ≤0.15 rad, including the hold. Abort and report failures. Check nominal joint RMS ≤0.08 rad.
- For every step require actual swing foot sole-centre clearance ≥20 mm together with unloading below 5 N and opposite load above 50 N. Require forward swing advance ≥25 mm, both feet loaded to at least 5 N after the swing, and maximum horizontal stance displacement ≤10 mm from the start of the step.
- Require actual base advance ≥0.60 m at mean speed ≥0.03 m/s. Report completed steps, distance, peak tilt, stance motion, load transitions and all failed checks. These are simulator contact forces. Do not reuse estimated pressure as feedback.
- Compare a quiet walk and forward/backward 0.8 N s pulses during single support, 100 ms long starting 1.20 s into step five. Retain every qualification run. Use separate development runs for reference tuning. Interpret movement conservatively as assisted stepping.
