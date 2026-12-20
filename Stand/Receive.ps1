# Windows PowerShell / PowerShell. Команды на стенд не посылаются.
[CmdletBinding(DefaultParameterSetName='Serial')]
param(
    [Parameter(Mandatory,ParameterSetName='Serial')]
    [ValidatePattern('^COM[1-9][0-9]*$')][string]$Port,
    [Parameter(Mandatory,ParameterSetName='File')][string]$Replay,
    [ValidateRange(0,10000000)][int]$Count=0
)
$ErrorActionPreference='Stop'
$receiver=Join-Path $PSScriptRoot 'tools\digital.py'
if ($Replay) {
    Get-Content -LiteralPath $Replay -Encoding ascii | python -B -u $receiver
    exit $LASTEXITCODE
}
function Read-MeasurementStream {
    $serial=[System.IO.Ports.SerialPort]::new($Port,115200,[System.IO.Ports.Parity]::None,8,[System.IO.Ports.StopBits]::One)
    $serial.ReadTimeout=500
    $serial.NewLine=[string][char]10
    $serial.Encoding=[Text.Encoding]::ASCII
    $n=0
    try {
        $serial.Open()
        while ($Count -eq 0 -or $n -lt $Count) {
            try {
                $line=$serial.ReadLine()
                Write-Output $line.TrimEnd([char]13)
                $n++
            } catch [System.TimeoutException] {
                continue
            }
        }
    } finally {
        $serial.Dispose()
    }
}
Read-MeasurementStream | python -B -u $receiver
exit $LASTEXITCODE

