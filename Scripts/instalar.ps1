<#
.SYNOPSIS
Instalador personalizado todo-en-uno de Map_Coding + herramientas de IA.

.DESCRIPTION
Prepara el entorno Python (.venv), compila la UI si falta, instala las skills
de Map_Coding en ~/.gemini/config/skills (y ~/.claude/skills si existe),
registra el servidor MCP map_coding en ~/.gemini/config/mcp_config.json y,
opcionalmente, genera el Auto-CLI propio para un proyecto destino.
#>
[CmdletBinding()]
param(
    [string]$Proyecto = "",
    [switch]$RecompilarUi
)

$ErrorActionPreference = "Stop"
$Raiz = (Resolve-Path (Join-Path $PSScriptRoot "..")).Path
Set-Location $Raiz

Write-Host "==> Instalando Map_Coding desde $Raiz" -ForegroundColor Cyan

# 1. Entorno virtual Python y dependencias
$PyVenv = Join-Path $Raiz ".venv\Scripts\python.exe"
if (-not (Test-Path $PyVenv)) {
    Write-Host " -> Creando .venv e instalando Backend\requirements.txt..."
    python -m venv (Join-Path $Raiz ".venv")
    & $PyVenv -m pip install --upgrade pip --quiet
    & $PyVenv -m pip install -r (Join-Path $Raiz "Backend\requirements.txt") --quiet
} else {
    Write-Host " -> .venv existente detectado."
}

# 2. UI (React + Vite)
$UiDir = Join-Path $Raiz "Ui"
$UiDist = Join-Path $UiDir "dist\index.html"
if ((Test-Path (Join-Path $UiDir "package.json")) -and ($RecompilarUi -or -not (Test-Path $UiDist))) {
    Write-Host " -> Compilando interfaz web (Ui/)..."
    Push-Location $UiDir
    try {
        if (-not (Test-Path "node_modules")) { npm.cmd ci }
        npm.cmd run build
    } finally {
        Pop-Location
    }
} else {
    Write-Host " -> Interfaz Ui/dist lista."
}

# 3. Skills de IA
$SkillsOrigen = Join-Path $Raiz "skills"
$DestinosSkills = @(Join-Path $env:USERPROFILE ".gemini\config\skills")
if (Test-Path (Join-Path $env:USERPROFILE ".claude")) {
    $DestinosSkills += (Join-Path $env:USERPROFILE ".claude\skills")
}

$Instaladas = @()
if (Test-Path $SkillsOrigen) {
    $Carpetas = Get-ChildItem $SkillsOrigen -Directory | Where-Object { Test-Path (Join-Path $_.FullName "SKILL.md") }
    foreach ($destRoot in $DestinosSkills) {
        New-Item -ItemType Directory -Path $destRoot -Force | Out-Null
        foreach ($sk in $Carpetas) {
            $dest = Join-Path $destRoot $sk.Name
            if (Test-Path $dest) { Remove-Item $dest -Recurse -Force }
            Copy-Item $sk.FullName $dest -Recurse -Force
            if ($Instaladas -notcontains $sk.Name) { $Instaladas += $sk.Name }
        }
    }
    Write-Host (" -> Skills de IA instaladas ({0}): {1}" -f $Instaladas.Count, ($Instaladas -join ", "))
}

# 4. Configuracion MCP (map_coding)
$McpRuta = Join-Path $env:USERPROFILE ".gemini\config\mcp_config.json"
$McpDir = Split-Path $McpRuta -Parent
New-Item -ItemType Directory -Path $McpDir -Force | Out-Null

$Config = [PSCustomObject]@{}
if (Test-Path $McpRuta) {
    $Raw = Get-Content $McpRuta -Raw -Encoding UTF8
    if ($Raw.Trim()) {
        $Config = $Raw | ConvertFrom-Json
    }
}
if (-not $Config.PSObject.Properties["mcpServers"] -or -not $Config.mcpServers) {
    $Config | Add-Member -NotePropertyName "mcpServers" -NotePropertyValue ([PSCustomObject]@{}) -Force
}
$Entry = [PSCustomObject]@{
    command = $PyVenv
    args    = @("-m", "Api.mcp_stdio")
    cwd     = $Raiz
    env     = [PSCustomObject]@{
        PYTHONPATH = $Raiz
    }
}
$Config.mcpServers | Add-Member -NotePropertyName "map_coding" -NotePropertyValue $Entry -Force
$Config | ConvertTo-Json -Depth 10 | Set-Content -Path $McpRuta -Encoding UTF8
Write-Host " -> Servidor MCP map_coding configurado en $McpRuta"

# 5. Auto-CLI opcional para un proyecto destino
if ($Proyecto.Trim()) {
    $ProyectoAbs = (Resolve-Path $Proyecto).Path
    Write-Host " -> Generando Auto-CLI propio para $ProyectoAbs..."
    & $PyVenv -m Api.cli codigo generar-cli --ruta $ProyectoAbs --escribir
}

Write-Host "==> Instalacion personalizada de Map_Coding completada." -ForegroundColor Green
