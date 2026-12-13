param([Parameter(ValueFromRemainingArguments=$true)][string[]]$SetupArgs)
& "$PSScriptRoot\lib\Launch-GhSetup.ps1" --mode configure @SetupArgs
exit $LASTEXITCODE
