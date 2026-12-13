# Error log

2026-12-13 — Adding packages.ros.org to the restricted network resolved the Jammy index HTTP 403. A ROS CLI daemon fault during readiness polling was avoided by querying ListControllers directly. See the [reproduction steps and results](../docs/lessons/humble-control.md).

For each issue, record sanitized reproduction steps, expected and actual results, root cause, fix and verification. Never publish secrets or private machine logs.
