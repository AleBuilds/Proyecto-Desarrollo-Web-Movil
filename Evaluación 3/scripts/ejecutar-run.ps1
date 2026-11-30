# Ejecuta UN RUN formal de la validación (Evaluación 3) y deja un paquete de evidencias trazable.
#
# Uso:   powershell -ExecutionPolicy Bypass -File scripts\ejecutar-run.ps1 -Run RUN15
#
# Qué hace (en este orden):
#   1. Registra el hash del commit y si hay cambios sin confirmar (un RUN «formal» exige árbol limpio: -PermitirCambios lo salta y lo anota).
#   2. Detiene la plataforma, restaura los datos (reiniciar_datos_demo.py) -> estado inicial controlado (EIC).
#   3. Inicia todos los servicios guardando sus logs en docs\evidencias\<RUN>\logs\.
#   4. Corre la suite tests\e2e_real contra los procesos reales (E2E_REAL_OBLIGATORIO=1: si el gateway no responde, FALLA, no omite).
#   5. Guarda: ficha de entorno (JSON), salida de pytest, JUnit XML, evidencias .jsonl (rid + estado HTTP por prueba),
#      persistencia (verificar_persistencia.py) y los logs filtrados por cada rid.
#   6. Detiene la plataforma y restaura los datos.
# Tarda varios minutos (la suite espera a que se liberen los límites de tasa reales del gateway).
param(
    [Parameter(Mandatory = $true)][string]$Run,
    [switch]$PermitirCambios
)
$ErrorActionPreference = "Stop"
$raiz = Split-Path -Parent $PSScriptRoot
Set-Location $raiz
. (Join-Path $PSScriptRoot "cargar-env.ps1")
$py = $global:PY

$dir = Join-Path $raiz "docs\evidencias\$Run"
if ((Test-Path $dir) -and -not (Test-Path "$dir\salida-pytest.txt")) {
    # Intento anterior abortado antes de ejecutar las pruebas: no hay resultados que conservar.
    Write-Host "Se elimina la carpeta de un intento abortado de $Run (sin resultados)." -ForegroundColor Yellow
    Remove-Item $dir -Recurse -Force
}
if (Test-Path $dir) { throw "La carpeta $dir ya existe con resultados: use otro identificador de RUN (no se sobrescriben resultados previos)." }
New-Item -ItemType Directory -Force -Path "$dir\logs" | Out-Null

# 1. Versión
$hash = (git -C $raiz rev-parse HEAD).Trim()
$sucio = (git -C $raiz status --porcelain -- . | Where-Object { $_ -notmatch 'docs/evidencias/' -and $_ -notmatch '\.sqlite' })
if ($sucio -and -not $PermitirCambios) {
    Remove-Item $dir -Recurse -Force
    Write-Host "Hay cambios sin confirmar; un RUN formal debe ejecutarse sobre un commit. Haga commit o use -PermitirCambios (queda anotado)." -ForegroundColor Red
    $sucio | Select-Object -First 15 | ForEach-Object { Write-Host "  $_" }
    exit 2
}
$ficha = [ordered]@{
    run = $Run; fecha_hora = (Get-Date).ToString("yyyy-MM-dd HH:mm:ss zzz"); ejecutor = $env:USERNAME
    commit = $hash; cambios_sin_confirmar = [bool]$sucio; python = (& $py --version) -join ""
    sistema = [Environment]::OSVersion.VersionString; estado_inicial = "reiniciar_datos_demo.py (EIC)"
    nota_secretos = "no se guarda .env, cookies ni contrasenas"
}
$ficha | ConvertTo-Json | Set-Content "$dir\ficha-entorno.json" -Encoding utf8

# 2-3. EIC + servicios con logs
& (Join-Path $PSScriptRoot "detener-todo.ps1") | Out-Null
& $py "$raiz\scripts\reiniciar_datos_demo.py"
$env:LOG_DIR = "$dir\logs"
Start-Process powershell -ArgumentList "-ExecutionPolicy", "Bypass", "-File", "`"$raiz\scripts\iniciar-todo.ps1`"" -WindowStyle Minimized   # comillas: la ruta contiene espacios
$ok = $false
for ($i = 0; $i -lt 60; $i++) {
    Start-Sleep -Seconds 2
    try { if ((Invoke-WebRequest http://127.0.0.1:8000/health -UseBasicParsing -TimeoutSec 2).StatusCode -eq 200) { $ok = $true; break } } catch {}
}
if (-not $ok) { throw "El API Gateway no respondió en /health; revise los logs en $dir\logs" }
Start-Sleep -Seconds 5
$env:LOG_DIR = $null

# 4-5. Suite real + persistencia
$env:E2E_REAL_OBLIGATORIO = "1"
$env:E2E_EVIDENCIA_DIR = "$dir"
& $py -m pytest tests\e2e_real -v -p no:cacheprovider --junitxml="$dir\resultado-junit.xml" 2>&1 | Tee-Object -FilePath "$dir\salida-pytest.txt"
$codigo = $LASTEXITCODE
& $py "$raiz\scripts\verificar_persistencia.py" 2>&1 | Out-File "$dir\persistencia-final.txt" -Encoding utf8
& $py "$raiz\scripts\filtrar_logs_por_rid.py" $dir 2>&1 | Out-File "$dir\filtrado-logs.txt" -Encoding utf8

# 6. Cierre
& (Join-Path $PSScriptRoot "detener-todo.ps1") | Out-Null
& $py "$raiz\scripts\reiniciar_datos_demo.py" | Out-Null
$env:E2E_REAL_OBLIGATORIO = $null; $env:E2E_EVIDENCIA_DIR = $null

Write-Host ""
Write-Host "RUN $Run terminado (pytest código $codigo). Evidencias en $dir" -ForegroundColor Cyan
Write-Host "Revise $dir\salida-pytest.txt ANTES de interpretar; copie el resultado observado tal cual a la ficha de ejecución." -ForegroundColor Yellow
exit $codigo
