# Decisions

- ROS 2 Humble is mandatory for this project.
- Ubuntu 22.04 and Gazebo Fortress 6.18.0 are verified in the retained Humble image.
- English is the project language.
- Develop incrementally and favor low-resource simulation.
- Public GitHub repository; sanitize all published content.
- License and asset redistribution rights must be resolved before importing third-party code or assets.
- Codex Cloud is the primary development environment. Use headless simulation where feasible and local Gazebo/RViz for graphical verification. The local computer being unavailable is not a reason to stop independent cloud work.
- GitHub is the shared source of truth. Synchronize reviewed commits between cloud and local execution; preserve evidence of which environment and revision were tested.
- If Codex Cloud cannot execute compatible ROS/Gazebo dependencies, investigate CI or supported containers and record the limitation. Never substitute a successful build or static check for a physics test.

Start with position control and use simulated timestamps for settling. Keep the cart baseline and the original joint experiment independently reproducible.

Use a quasi-static step with an explicit transfer over each stance foot. Keep full-body world pose checks separate from the analytical leg reconstruction.

Use confirmed load transfer between steps. Keep standard pushes through 1.6 N s in CI and the 2.4 and 3.2 N s sweep as an explicit experiment. Preserve the original position-controlled regressions.

Describe the 43bce33 result as slow continuous classical stepping. Keep the 1.6 N s routine envelope, fixed effort rig and baseline regression. Limit pressure estimates to diagnostics. Isolate repeated launches using Docker init, unique simulator partitions and explicit process-group shutdown.
