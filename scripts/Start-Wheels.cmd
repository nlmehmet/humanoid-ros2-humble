@echo off
setlocal
title Wheeled humanoid - Gazebo Fortress
set "WH_MODE=gui"
if /I "%~1"=="headless" set "WH_MODE=headless"
if /I "%~1"=="rviz" set "WH_MODE=rviz"
echo Wheeled humanoid  /  ROS 2 Humble  /  Gazebo Fortress
echo Keep this window open. The drive panel opens when the robot is ready.
echo W/S drive. A/D or Q/E steer. Space brakes. End simulation closes this session.
echo If needed, open the local address printed after startup.
echo.
powershell.exe -NoLogo -NoProfile -Command "& wsl.exe -d Humanoid-v010 -u robot --exec /home/robot/robotics/wheeled-humanoid/scripts/run_wheels $env:WH_MODE | ForEach-Object { Write-Host $_; if ($env:WH_NO_BROWSER -ne '1') { if ($_ -eq 'Open http://127.0.0.1:8766/ in one browser tab') { Start-Process 'http://127.0.0.1:8766/' } elseif ($_ -eq 'Open http://127.0.0.1:8767/ in one browser tab') { Start-Process 'http://127.0.0.1:8767/' } } }; exit $LASTEXITCODE"
set "result=%errorlevel%"
if "%result%"=="73" echo Use the panel address in the running wheeled session.
if not "%result%"=="0" (
  echo The session stopped with code %result%.
  if not "%WH_NO_BROWSER%"=="1" pause
)
exit /B %result%
