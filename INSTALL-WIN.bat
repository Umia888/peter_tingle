@echo off
chcp 65001 >nul
cd /d "%~dp0"

if not exist "agent\SKILL.md" (
  echo ERROR: agent\SKILL.md not found. Re-download the zip.
  pause
  exit /b 1
)

if not exist ".cursor\skills" mkdir ".cursor\skills"
if not exist ".github\skills" mkdir ".github\skills"
if not exist ".claude\skills" mkdir ".claude\skills"
if not exist ".github" mkdir ".github"

mkdir ".cursor\skills\peter_tingle" 2>nul
mkdir ".github\skills\peter_tingle" 2>nul
mkdir ".claude\skills\peter_tingle" 2>nul

for %%D in (.cursor\skills\peter_tingle .github\skills\peter_tingle .claude\skills\peter_tingle) do (
  copy /Y "agent\SKILL.md" "%%D\"
  copy /Y "agent\reference.md" "%%D\"
  copy /Y "agent\examples.md" "%%D\"
  copy /Y "agent\guide.html" "%%D\"
  if exist "%%D\formats" rmdir /S /Q "%%D\formats"
  if exist "%%D\scripts" rmdir /S /Q "%%D\scripts"
  xcopy /E /I /Y "agent\formats" "%%D\formats\"
  xcopy /E /I /Y "agent\scripts" "%%D\scripts\"
)
if exist "agent\copilot-instructions.md" copy /Y "agent\copilot-instructions.md" ".github\copilot-instructions.md"

echo.
echo Done! Agent skill installed to .cursor, .github, and .claude skills folders.
echo Your writing files are in the 用户请点这里 folder.
echo Open this folder in Cursor, VS Code, or Claude Code, then use Agent.
pause
