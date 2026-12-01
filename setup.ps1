param([switch]$Run)
$ErrorActionPreference = 'Stop'
Set-Location $PSScriptRoot
$runnerArgs = @('setup_env.py')
if ($Run) { $runnerArgs += '--run' }
if (Get-Command py -ErrorAction SilentlyContinue) {
    foreach ($version in @('-3.13', '-3.14', '-3.12', '-3.11')) {
        $found = $false
        try {
            & py $version -c 'import sys; sys.exit(0 if sys.maxsize > 2**32 else 1)' 2>$null
            $found = ($LASTEXITCODE -eq 0)
        } catch { $found = $false }
        if ($found) {
            & py $version @runnerArgs
            exit $LASTEXITCODE
        }
    }
}
if (Get-Command python -ErrorAction SilentlyContinue) {
    & python @runnerArgs
    exit $LASTEXITCODE
}
throw 'Install 64-bit Python 3.13 or 3.14 from python.org and run this command again.'
