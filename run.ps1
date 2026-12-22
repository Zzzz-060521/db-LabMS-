<#
  启动智能图书馆管理系统（PowerShell 版）
      .\run.ps1            直接启动
      .\run.ps1 -Reset     重置演示数据后启动
  首次运行若提示脚本被禁止，先执行：
      Set-ExecutionPolicy -Scope Process -ExecutionPolicy Bypass
#>
param([switch]$Reset)

Set-Location $PSScriptRoot

$py = if (Test-Path ".venv\Scripts\python.exe") { ".venv\Scripts\python.exe" } else { "python" }
if (-not (Test-Path ".venv\Scripts\python.exe")) {
    Write-Host "[提示] 没找到 .venv，使用系统 Python。若缺依赖请先：" -ForegroundColor Yellow
    Write-Host "       python -m venv .venv; .venv\Scripts\pip install -r requirements.txt" -ForegroundColor Yellow
}

if ($Reset) {
    Write-Host "正在重置演示数据..." -ForegroundColor Cyan
    & $py init_data.py --reset
}

Write-Host ""
Write-Host "  浏览器打开： http://127.0.0.1:5000" -ForegroundColor Green
Write-Host "  管理员 admin/admin123    学生 2023000001/123456"
Write-Host "  Ctrl+C 停止服务"
Write-Host ""

Start-Job -ScriptBlock {
    Start-Sleep -Seconds 4
    Start-Process "http://127.0.0.1:5000"
} | Out-Null

& $py app.py