@echo off
setlocal
title Wheeled humanoid - Gazebo Fortress
set "WH_MODE=gui"
if /I "%~1"=="headless" set "WH_MODE=headless"
if /I "%~1"=="rviz" set "WH_MODE=rviz"
echo Wheeled humanoid  /  ROS 2 Humble  /  Gazebo Fortress
echo Keep this window open. The drive panel opens when the robot is ready.
echo Click the Gazebo view or the panel, then hold W or Up to drive.
echo Hold S or Down for reverse. Release to brake. Space stops.
echo Click Forward and back in the panel to replay the demo.
echo If needed, open the local address printed after startup.
echo.
powershell.exe -NoLogo -NoProfile -Command "& wsl.exe -d Humanoid-v010 -u robot --exec /home/robot/robotics/wheeled-humanoid/scripts/run_wheels $env:WH_MODE | ForEach-Object { Write-Host $_; if ($env:WH_NO_BROWSER -ne '1') { if ($_ -eq 'Open http://127.0.0.1:8766/ in one browser tab') { Start-Process 'http://127.0.0.1:8766/' } elseif ($_ -eq 'Open http://127.0.0.1:8767/ in one browser tab') { Start-Process 'http://127.0.0.1:8767/' } } }; exit $LASTEXITCODE"
set "result=%errorlevel%"
if "%result%"=="73" goto running
if not "%result%"=="0" (
  echo The session stopped with code %result%.
  if not "%WH_NO_BROWSER%"=="1" pause
)
exit /B %result%

:running
echo Connecting to the current Gazebo session...
powershell.exe -NoLogo -NoProfile -Command "function Test-WheelPanel($address) { try { $page = Invoke-WebRequest -UseBasicParsing -TimeoutSec 2 -Uri $address; return ($page.Content.Contains('<h1>Wheeled humanoid</h1>') -and $page.Content.Contains('id=' + [char]34 + 'trip' + [char]34)) } catch { return $false } }; if (Test-WheelPanel 'http://127.0.0.1:8766/') { Write-Host 'Active panel http://127.0.0.1:8766/'; if ($env:WH_NO_BROWSER -ne '1') { Start-Process 'http://127.0.0.1:8766/' }; exit 0 }; if (Test-WheelPanel 'http://127.0.0.1:8767/') { Write-Host 'Active panel http://127.0.0.1:8767/'; if ($env:WH_NO_BROWSER -ne '1') { Start-Process 'http://127.0.0.1:8767/' }; exit 0 }; exit 1"
if not errorlevel 1 exit /B 0
echo The running session is still starting or closing. Wait a moment and try again.
if not "%WH_NO_BROWSER%"=="1" pause
exit /B 1
