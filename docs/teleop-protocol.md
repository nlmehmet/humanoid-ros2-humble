# Live control test protocol

Scope is the floating base in the isolated, flat Fortress world on the integrated branch.
Run one simulation at a time. Record development aborts separately from qualification.
Use browser events through the loopback interface. Keep the same world alive between
directions and through stops. Never set model poses or drive the base directly.

* Check all six signs on the keyboard and standard gamepad, enable release, neutral
  sticks, lost focus, Space, stale packets and disconnect. Exercise a change of
  direction while walking. Synthetic gamepad events cover software only.
* Measure settled displacement in the initial heading of each segment from Gazebo
  poses. For a full command held through an opening step require at least 25 mm
  along the requested translation or 0.05 rad of signed yaw. For a sustained
  forward to reverse change check both excursions. Do not apply the release's
  20-step endurance or mean-speed claims to short interactive motions.
* When commands cease, finish the current transfer and at most one closing step.
  Require a centered hold within 5.5 simulated seconds of accepting zero and
  under 5 mm horizontal drift and 0.01 rad yaw drift in a subsequent 0.5 s hold.
  Stop accepting input after 0.35 wall seconds of silence. Require neutral to rearm.
* Keep the sensed trial's calibration, synchronization, fall limits (0.15 rad and
  0.53 m), unloaded swing above 20 mm, load and contact window, 10 mm stance
  slip and 0.08 rad RMS tracking limits. Check progress along each swing's
  intended axis, including the closing foot. Record measured step and stop data.
* Run the deterministic regression checks and a fresh fixed integrated walk.
  Record the source revision, execution environment and exact commands. Inspect
  the staged file list for local paths, trained weights and raw logs.
