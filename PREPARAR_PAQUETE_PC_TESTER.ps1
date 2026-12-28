param(
    [string]$Since,
    [string]$OutputDirectory,
    [switch]$Preview
)

$ErrorActionPreference = "Stop"

$root = (Resolve-Path -LiteralPath $PSScriptRoot).Path
$gitRoot = (& git -C $root rev-parse --show-toplevel).Trim()
if ($LASTEXITCODE -ne 0 -or -not $gitRoot) {
    throw "No se pudo identificar la raiz Git del proyecto."
}
$gitRoot = (Resolve-Path -LiteralPath $gitRoot).Path

if ($root -ne $gitRoot) {
    throw "Ejecuta este script desde la raiz del repositorio."
}

if ([string]::IsNullOrWhiteSpace($Since)) {
    $Since = Read-Host (
        "Ingresa la fecha de la ultima version copiada al beta tester (AAAA-MM-DD)"
    )
}

$cutoff = [datetime]::MinValue
$validDate = [datetime]::TryParseExact(
    $Since.Trim(),
    "yyyy-MM-dd",
    [Globalization.CultureInfo]::InvariantCulture,
    [Globalization.DateTimeStyles]::None,
    [ref]$cutoff
)

if (-not $validDate) {
    throw "Fecha invalida para -Since: '$Since'. Usa AAAA-MM-DD."
}
$cutoff = $cutoff.Date

$gitCutoff = $cutoff.ToString(
    "yyyy-MM-ddTHH:mm:sszzz",
    [Globalization.CultureInfo]::InvariantCulture
)
$baseline = & git -C $root log -1 --before=$gitCutoff --format=%H
if ($LASTEXITCODE -ne 0) {
    throw "No se pudo consultar el historial Git."
}
$baseline = ($baseline | Select-Object -First 1).Trim()
if (-not $baseline) {
    throw "No hay un commit anterior a $($cutoff.ToString('yyyy-MM-dd')); no se puede calcular el cambio desde esa fecha."
}

$candidates = @{}
$committedPaths = & git -C $root diff --name-only "$baseline..HEAD"
if ($LASTEXITCODE -ne 0) {
    throw "No se pudieron obtener los archivos confirmados desde la fecha de corte."
}

foreach ($relativePath in $committedPaths) {
    if ($relativePath) {
        $relativePath = $relativePath.Replace("/", "\")
        $candidates[$relativePath] = $true
    }
}

$workingTree = & git -C $root status --short --untracked-files=all
if ($LASTEXITCODE -ne 0) {
    throw "No se pudo consultar el estado del arbol de trabajo."
}

foreach ($line in $workingTree) {
    if ($line.Length -lt 4) {
        continue
    }

    $relativePath = $line.Substring(3).Trim()
    if ($relativePath -match " -> ") {
        $relativePath = ($relativePath -split " -> ")[-1]
    }
    $relativePath = $relativePath.Trim('"').Replace("/", "\")
    $fullPath = Join-Path $root $relativePath

    if (
        (Test-Path -LiteralPath $fullPath -PathType Leaf) -and
        (Get-Item -LiteralPath $fullPath).LastWriteTime -ge $cutoff
    ) {
        $candidates[$relativePath] = $true
    }
}

$excludedPattern = '(^|\\)(\.git|\.venv|venv|node_modules|__pycache__|dist|build|backups?|tests|dashboard_images|license_manager)(\\|$)|(^|\\)fusiona\.db($|-)|\.(db|sqlite|sqlite3)(-(wal|shm|journal))?$|\.(pyc|pyo|bak|tmp|log|pem|key|p12|pfx)$|(^|\\)\.env($|\.)|(^|\\)(FUSIONA_AUDITORIA_AVANCE[^\\]*\.txt|Bitacora\.txt)$'
$pathsToCopy = @()
$excludedPaths = @()

foreach ($relativePath in ($candidates.Keys | Sort-Object)) {
    if ($relativePath -in @(
        "PREPARAR_PAQUETE_PC_TESTER.ps1",
        "PREPARAR_BETA.bat"
    )) {
        continue
    }

    $isBetaLicensePublicKey = (
        $relativePath -eq "app\keys\license_public_key.pem"
    )
    if (($relativePath -match $excludedPattern) -and -not $isBetaLicensePublicKey) {
        $excludedPaths += $relativePath
        continue
    }

    $fullPath = Join-Path $root $relativePath
    if (Test-Path -LiteralPath $fullPath -PathType Leaf) {
        $resolvedFile = (Resolve-Path -LiteralPath $fullPath).Path
        if (-not $resolvedFile.StartsWith(
            $root.TrimEnd("\") + "\",
            [StringComparison]::OrdinalIgnoreCase
        )) {
            throw "Ruta fuera del repositorio detectada: $relativePath"
        }
        $pathsToCopy += $relativePath
    }
}

if (-not $pathsToCopy.Count) {
    throw "No hay archivos modificados desde $($cutoff.ToString('yyyy-MM-dd')) para incluir."
}

if (-not $OutputDirectory) {
    $stamp = Get-Date -Format "yyyyMMdd_HHmmss"
    $OutputDirectory = Join-Path (
        Split-Path -Parent $root
    ) "FUSIONA_PC_TESTER_$stamp"
}

$outputFullPath = [IO.Path]::GetFullPath($OutputDirectory)
if (
    $outputFullPath.StartsWith(
        $root.TrimEnd("\") + "\",
        [StringComparison]::OrdinalIgnoreCase
    ) -or
    $outputFullPath -eq $root
) {
    throw "La carpeta de salida debe estar fuera del repositorio."
}

if (Test-Path -LiteralPath $outputFullPath) {
    throw "La carpeta de salida ya existe y no sera sobrescrita: $outputFullPath"
}

Write-Host "Corte: $($cutoff.ToString('yyyy-MM-dd'))"
Write-Host "Archivos incluidos: $($pathsToCopy.Count)"
Write-Host "Archivos excluidos (datos locales, pruebas, documentacion y artefactos): $($excludedPaths.Count)"
Write-Host "Destino: $outputFullPath"
$pathsToCopy | ForEach-Object { Write-Host "  $_" }

if ($Preview) {
    Write-Host "Vista previa solamente; no se copio ningun archivo."
    exit 0
}

$stagingPath = "$outputFullPath.staging-$PID"
if (Test-Path -LiteralPath $stagingPath) {
    throw "La carpeta temporal de preparacion ya existe: $stagingPath"
}

try {
    New-Item -ItemType Directory -Path $stagingPath | Out-Null

    foreach ($relativePath in $pathsToCopy) {
        $destination = Join-Path $stagingPath $relativePath
        $destinationParent = Split-Path -Parent $destination
        if (-not (Test-Path -LiteralPath $destinationParent)) {
            New-Item -ItemType Directory -Path $destinationParent -Force |
                Out-Null
        }

        Copy-Item `
            -LiteralPath (Join-Path $root $relativePath) `
            -Destination $destination
    }

    $instructions = @"
PAQUETE DE CAMBIOS FUSIONA PARA PC TESTER
Corte desde: $($cutoff.ToString('yyyy-MM-dd'))

Este paquete contiene solo archivos modificados de aplicacion.
No contiene fusiona.db ni bases SQLite, datos del tester,
backups, archivos WAL/SHM/journal, caches Python, entornos
virtuales, pruebas automatizadas, bitacoras ni imagenes de
verificacion del dashboard (data\dashboard_images).

Antes de copiar:
1. Cerrar FUSIONA en la PC tester.
2. Hacer una copia de seguridad de la base de datos existente
   de esa PC y conservarla fuera de esta carpeta.
3. Copiar los archivos del paquete respetando sus carpetas.
4. Si el sistema pregunta por fusiona.db, NO reemplazarla.
   Este paquete no debe contener ninguna base de datos.
5. Iniciar FUSIONA y verificar los datos existentes del tester.

La carpeta preserva la estructura relativa del proyecto.
Las imagenes del dashboard se dibujan al abrir la UI; los PNG
en data\dashboard_images son solo copias de verificacion
generadas por la version developer y se excluyen del paquete.
"@
    Set-Content `
        -LiteralPath (Join-Path $stagingPath "INSTRUCCIONES_PC_TESTER.txt") `
        -Value $instructions `
        -Encoding UTF8

    $databaseFiles = Get-ChildItem `
        -LiteralPath $stagingPath `
        -File `
        -Recurse |
        Where-Object {
            $_.Name -match '(^fusiona\.db($|-))|(\.(db|sqlite|sqlite3)(-(wal|shm|journal))?$)'
        }
    if ($databaseFiles) {
        throw "Se detecto una base de datos en el paquete; se cancela la preparacion."
    }

    Move-Item -LiteralPath $stagingPath -Destination $outputFullPath
}
catch {
    if (Test-Path -LiteralPath $stagingPath) {
        Remove-Item -LiteralPath $stagingPath -Recurse -Force
    }
    throw
}

Write-Host ""
Write-Host "Paquete preparado sin incluir ni reemplazar la base de datos:"
Write-Host $outputFullPath
