@echo off
setlocal
set "PYTHONPATH=%~dp0src\product\python;%PYTHONPATH%"
python -m eu.algites.pltf.modustro.builder.tool.bootstrap %*
exit /b %ERRORLEVEL%
