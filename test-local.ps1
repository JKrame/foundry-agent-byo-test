# Local testing script for Azure AI Agent connectivity
# This script helps test the Python script locally before deploying to ACI

Write-Host "Azure AI Agent Connectivity Test - Local Test Script" -ForegroundColor Cyan
Write-Host "=====================================================" -ForegroundColor Cyan
Write-Host ""

# Check if Python is installed
Write-Host "Checking Python installation..." -ForegroundColor Yellow
$pythonVersion = python --version 2>&1
if ($LASTEXITCODE -ne 0) {
    Write-Host "✗ Python is not installed or not in PATH" -ForegroundColor Red
    exit 1
}
Write-Host "✓ Python found: $pythonVersion" -ForegroundColor Green
Write-Host ""

# Check if virtual environment exists
if (-not (Test-Path "venv")) {
    Write-Host "Creating virtual environment..." -ForegroundColor Yellow
    python -m venv venv
    Write-Host "✓ Virtual environment created" -ForegroundColor Green
    Write-Host ""
}

# Activate virtual environment
Write-Host "Activating virtual environment..." -ForegroundColor Yellow
& .\venv\Scripts\Activate.ps1
Write-Host "✓ Virtual environment activated" -ForegroundColor Green
Write-Host ""

# Install dependencies
Write-Host "Installing Python dependencies..." -ForegroundColor Yellow
pip install -q -r requirements.txt
if ($LASTEXITCODE -ne 0) {
    Write-Host "✗ Failed to install dependencies" -ForegroundColor Red
    exit 1
}
Write-Host "✓ Dependencies installed" -ForegroundColor Green
Write-Host ""

# Check for environment variables
Write-Host "Checking environment variables..." -ForegroundColor Yellow
$missingVars = @()

if (-not $env:PROJECT_ENDPOINT) {
    $missingVars += "PROJECT_ENDPOINT"
}
if (-not $env:MODEL_DEPLOYMENT_NAME) {
    $missingVars += "MODEL_DEPLOYMENT_NAME"
}

if ($missingVars.Count -gt 0) {
    Write-Host "⚠ Missing environment variables: $($missingVars -join ', ')" -ForegroundColor Yellow
    Write-Host ""
    Write-Host "You can set them now or load from a .env file" -ForegroundColor Yellow
    Write-Host ""
    
    # Check if .env file exists
    if (Test-Path ".env") {
        Write-Host "Found .env file. Would you like to load it? (Y/n): " -ForegroundColor Yellow -NoNewline
        $response = Read-Host
        if ($response -eq "" -or $response -eq "Y" -or $response -eq "y") {
            Get-Content .env | ForEach-Object {
                if ($_ -match '^([^=]+)=(.*)$') {
                    $name = $matches[1].Trim()
                    $value = $matches[2].Trim()
                    if ($value -and -not $value.StartsWith('#')) {
                        Set-Item -Path "env:$name" -Value $value
                        Write-Host "  ✓ Loaded $name" -ForegroundColor Green
                    }
                }
            }
            Write-Host ""
        }
    } else {
        Write-Host "Please set the environment variables manually:" -ForegroundColor Yellow
        Write-Host '  $env:PROJECT_ENDPOINT = "https://..."' -ForegroundColor White
        Write-Host '  $env:MODEL_DEPLOYMENT_NAME = "gpt-4"' -ForegroundColor White
        Write-Host ""
        Write-Host "Or create a .env file from .env.template" -ForegroundColor Yellow
        exit 1
    }
}

# Verify Azure CLI login
Write-Host "Checking Azure CLI authentication..." -ForegroundColor Yellow
$account = az account show 2>$null
if (-not $account) {
    Write-Host "⚠ Not logged in to Azure CLI" -ForegroundColor Yellow
    Write-Host "The script will try to use DefaultAzureCredential" -ForegroundColor Yellow
    Write-Host "Consider running 'az login' for local testing" -ForegroundColor Yellow
} else {
    $accountInfo = $account | ConvertFrom-Json
    Write-Host "✓ Logged in to Azure: $($accountInfo.user.name)" -ForegroundColor Green
}
Write-Host ""

# Run the test
Write-Host "=====================================================" -ForegroundColor Cyan
Write-Host "Running connectivity test..." -ForegroundColor Cyan
Write-Host "=====================================================" -ForegroundColor Cyan
Write-Host ""

python test_agent_connectivity.py

Write-Host ""
Write-Host "=====================================================" -ForegroundColor Cyan
Write-Host "Test completed!" -ForegroundColor Cyan
Write-Host "=====================================================" -ForegroundColor Cyan
