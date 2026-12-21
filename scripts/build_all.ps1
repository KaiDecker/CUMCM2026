$ErrorActionPreference = "Stop"
$projectRoot = Resolve-Path (Join-Path $PSScriptRoot "..")
$venvPython = Join-Path $projectRoot ".venv\Scripts\python.exe"
$pythonCommand = Get-Command python -ErrorAction SilentlyContinue

if (Test-Path $venvPython) {
    $python = $venvPython
}
elseif ($pythonCommand) {
    $python = $pythonCommand.Source
}
else {
    throw "Python 3.11 or newer was not found."
}

$previousPythonPath = $env:PYTHONPATH
$env:PYTHONPATH = Join-Path $projectRoot "src"

function Invoke-Checked {
    param(
        [Parameter(Mandatory = $true)][string]$Executable,
        [Parameter(Mandatory = $true)][string[]]$Arguments
    )
    & $Executable @Arguments
    if ($LASTEXITCODE -ne 0) {
        throw "Command failed with exit code ${LASTEXITCODE}: $Executable $($Arguments -join ' ')"
    }
}

Push-Location $projectRoot
try {
    Invoke-Checked -Executable $python -Arguments @("-m", "validation.a_data_audit")
    Invoke-Checked -Executable $python -Arguments @("scripts\run_models.py")
    Invoke-Checked -Executable $python -Arguments @("-m", "validation.a_solution_checks")
    Invoke-Checked -Executable $python -Arguments @("-m", "validation.a_supplement_checks")
    Invoke-Checked -Executable $python -Arguments @("-m", "validation.a_stopping_and_biot_checks")
    Invoke-Checked -Executable $python -Arguments @("scripts\build_figures.py")
    Invoke-Checked -Executable $python -Arguments @("scripts\build_tables.py")
    Invoke-Checked -Executable $python -Arguments @("-m", "validation.a_export_checks")
    Invoke-Checked -Executable $python -Arguments @("-m", "validation.a_q4_mapping_audit")
    Invoke-Checked -Executable $python -Arguments @("scripts\verify_outputs.py")
    Invoke-Checked -Executable $python -Arguments @("-m", "unittest", "discover", "-s", "tests", "-p", "test_*.py", "-v")

    $nodeCommand = Get-Command node -ErrorAction SilentlyContinue
    $diagramManifest = Get-Content "diagrams\manifest.json" -Raw | ConvertFrom-Json
    if ($nodeCommand -and (Test-Path "node_modules\playwright") -and $diagramManifest.diagrams.Count -gt 0) {
        Invoke-Checked -Executable $nodeCommand.Source -Arguments @("scripts\render_diagrams.cjs")
    }
    elseif ($diagramManifest.diagrams.Count -gt 0) {
        Write-Warning "Diagram sources are registered, but Playwright is not installed. Run npm install."
    }
}
finally {
    Pop-Location
    $env:PYTHONPATH = $previousPythonPath
}
