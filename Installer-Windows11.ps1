#requires -version 5.1
[CmdletBinding()]
param()

$ErrorActionPreference = 'Stop'

function Write-Step($message) {
  Write-Host "[World Archive Installer] $message" -ForegroundColor Cyan
}

function Ensure-Node {
  if (Get-Command node -ErrorAction SilentlyContinue) {
    Write-Step "Node.js уже установлен: $(node -v)"
    return
  }

  Write-Step "Node.js не найден. Скачиваю и устанавливаю Node.js LTS..."
  $installerUrl = 'https://nodejs.org/dist/v20.19.0/node-v20.19.0-x64.msi'
  $installerPath = Join-Path $env:TEMP 'node-lts-installer.msi'

  Invoke-WebRequest -Uri $installerUrl -OutFile $installerPath
  Start-Process msiexec.exe -ArgumentList "/i `"$installerPath`" /qn /norestart" -Wait

  # Обновляем PATH для текущей сессии
  $env:Path = [System.Environment]::GetEnvironmentVariable('Path', 'Machine') + ';' + [System.Environment]::GetEnvironmentVariable('Path', 'User')

  if (-not (Get-Command node -ErrorAction SilentlyContinue)) {
    throw 'Node.js не удалось установить автоматически. Установите Node.js вручную и запустите скрипт снова.'
  }

  Write-Step "Node.js установлен: $(node -v)"
}

function Install-App {
  $projectRoot = Split-Path -Parent $MyInvocation.MyCommand.Path
  Set-Location $projectRoot

  Write-Step "Устанавливаю зависимости приложения (npm install)..."
  npm install

  Write-Step "Собираю установщик для Windows (npm run dist)..."
  npm run dist

  $releaseDir = Join-Path $projectRoot 'release'
  if (-not (Test-Path $releaseDir)) {
    throw "Папка release не найдена после сборки."
  }

  $installer = Get-ChildItem -Path $releaseDir -Recurse -File |
    Where-Object { $_.Name -match '(setup|installer|nsis)' -and $_.Extension -eq '.exe' } |
    Select-Object -First 1

  if (-not $installer) {
    # fallback: portable exe
    $installer = Get-ChildItem -Path $releaseDir -Recurse -File |
      Where-Object { $_.Extension -eq '.exe' } |
      Select-Object -First 1
  }

  if (-not $installer) {
    throw 'Не удалось найти .exe файл установщика/приложения после сборки.'
  }

  Write-Step "Запускаю установщик: $($installer.FullName)"
  Start-Process -FilePath $installer.FullName
}

try {
  Write-Step 'Старт установки World Archive Studio для Windows 11'
  Ensure-Node
  Install-App
  Write-Step 'Готово. Установщик приложения запущен.'
}
catch {
  Write-Host "Ошибка: $($_.Exception.Message)" -ForegroundColor Red
  exit 1
}
