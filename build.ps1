$ErrorActionPreference = 'Stop'
Set-Location $PSScriptRoot
python -B -m unittest -v
if ($LASTEXITCODE) { throw 'Falha nos testes' }
python -m PyInstaller --noconfirm --onefile --windowed --log-level WARN --name G435-Reparo --distpath bin app.py
if ($LASTEXITCODE) { throw 'Falha na montagem do executável' }
$p = Start-Process -FilePath "$PSScriptRoot\bin\G435-Reparo.exe" -ArgumentList '--autoteste' -PassThru -WindowStyle Hidden
if (!$p.WaitForExit(60000) -or $p.ExitCode -ne 0) { throw 'Falha no autoteste' }
Get-FileHash bin/G435-Reparo.exe
