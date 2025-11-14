# Quick deployment script for Azure Container Instance
# This script automates the build and deployment process

# Configuration - UPDATE THESE VALUES
$ACR_NAME = "<your-acr-name>"
$RESOURCE_GROUP = "<your-resource-group>"
$ACI_NAME = "ai-agent-test-aci"
$IMAGE_NAME = "ai-agent-connectivity-test"
$IMAGE_TAG = "latest"
$VNET_NAME = "<your-vnet-name>"
$SUBNET_NAME = "<your-agent-subnet-name>"
$LOCATION = "<your-location>"

# Azure AI Project Configuration
$AZURE_SUBSCRIPTION_ID = "<your-subscription-id>"
$AI_RESOURCE_GROUP = "<your-ai-resource-group>"  # Can be same as $RESOURCE_GROUP or different
$PROJECT_NAME = "agentsca-projecteqhn"
$MODEL_DEPLOYMENT_NAME = "gpt-4.1-mini"
$IDENTITY_NAME = "ai-agent-test-identity"

Write-Host "Azure AI Agent Connectivity Test - Deployment Script" -ForegroundColor Cyan
Write-Host "======================================================" -ForegroundColor Cyan
Write-Host ""

# Verify Azure CLI is logged in
Write-Host "Checking Azure CLI login status..." -ForegroundColor Yellow
$account = az account show 2>$null
if (-not $account) {
    Write-Host "Not logged in to Azure. Please run 'az login' first." -ForegroundColor Red
    exit 1
}
Write-Host "✓ Logged in to Azure" -ForegroundColor Green
Write-Host ""

# Build the Docker image
Write-Host "Building Docker image..." -ForegroundColor Yellow
docker build -t ${ACR_NAME}.azurecr.io/${IMAGE_NAME}:${IMAGE_TAG} .
if ($LASTEXITCODE -ne 0) {
    Write-Host "✗ Docker build failed" -ForegroundColor Red
    exit 1
}
Write-Host "✓ Docker image built successfully" -ForegroundColor Green
Write-Host ""

# Login to ACR
Write-Host "Logging in to Azure Container Registry..." -ForegroundColor Yellow
az acr login --name $ACR_NAME
if ($LASTEXITCODE -ne 0) {
    Write-Host "✗ ACR login failed" -ForegroundColor Red
    exit 1
}
Write-Host "✓ Logged in to ACR" -ForegroundColor Green
Write-Host ""

# Push image to ACR
Write-Host "Pushing image to Azure Container Registry..." -ForegroundColor Yellow
docker push ${ACR_NAME}.azurecr.io/${IMAGE_NAME}:${IMAGE_TAG}
if ($LASTEXITCODE -ne 0) {
    Write-Host "✗ Docker push failed" -ForegroundColor Red
    exit 1
}
Write-Host "✓ Image pushed to ACR" -ForegroundColor Green
Write-Host ""

# Create managed identity
Write-Host "Creating managed identity..." -ForegroundColor Yellow
az identity create --name $IDENTITY_NAME --resource-group $RESOURCE_GROUP --output none
$IDENTITY_ID = az identity show --name $IDENTITY_NAME --resource-group $RESOURCE_GROUP --query id -o tsv
$IDENTITY_CLIENT_ID = az identity show --name $IDENTITY_NAME --resource-group $RESOURCE_GROUP --query clientId -o tsv
Write-Host "✓ Managed identity created: $IDENTITY_CLIENT_ID" -ForegroundColor Green
Write-Host ""

# Get subnet ID
Write-Host "Getting subnet information..." -ForegroundColor Yellow
$SUBNET_ID = az network vnet subnet show `
  --resource-group $RESOURCE_GROUP `
  --vnet-name $VNET_NAME `
  --name $SUBNET_NAME `
  --query id -o tsv
if (-not $SUBNET_ID) {
    Write-Host "✗ Failed to get subnet ID" -ForegroundColor Red
    exit 1
}
Write-Host "✓ Subnet found: $SUBNET_ID" -ForegroundColor Green
Write-Host ""

# Deploy ACI
Write-Host "Deploying Azure Container Instance..." -ForegroundColor Yellow
az container create `
  --name $ACI_NAME `
  --resource-group $RESOURCE_GROUP `
  --image ${ACR_NAME}.azurecr.io/${IMAGE_NAME}:${IMAGE_TAG} `
  --acr-identity $IDENTITY_ID `
  --assign-identity $IDENTITY_ID `
  --subnet $SUBNET_ID `
  --location $LOCATION `
  --cpu 1 `
  --memory 1.5 `
  --restart-policy Never `
  --environment-variables `
    AZURE_SUBSCRIPTION_ID=$AZURE_SUBSCRIPTION_ID `
    AZURE_RESOURCE_GROUP=$AI_RESOURCE_GROUP `
    PROJECT_NAME=$PROJECT_NAME `
    MODEL_DEPLOYMENT_NAME=$MODEL_DEPLOYMENT_NAME `
    MANAGED_IDENTITY_CLIENT_ID=$IDENTITY_CLIENT_ID

if ($LASTEXITCODE -ne 0) {
    Write-Host "✗ ACI deployment failed" -ForegroundColor Red
    exit 1
}
Write-Host "✓ ACI deployed successfully" -ForegroundColor Green
Write-Host ""

Write-Host "======================================================" -ForegroundColor Cyan
Write-Host "Deployment Complete!" -ForegroundColor Green
Write-Host "======================================================" -ForegroundColor Cyan
Write-Host ""
Write-Host "To connect to the container and run the test:" -ForegroundColor Yellow
Write-Host "  az container exec --name $ACI_NAME --resource-group $RESOURCE_GROUP --exec-command '/bin/bash'" -ForegroundColor White
Write-Host ""
Write-Host "Inside the container, run:" -ForegroundColor Yellow
Write-Host "  python test_agent_connectivity.py" -ForegroundColor White
Write-Host ""
Write-Host "To view logs:" -ForegroundColor Yellow
Write-Host "  az container logs --name $ACI_NAME --resource-group $RESOURCE_GROUP" -ForegroundColor White
Write-Host ""
Write-Host "IMPORTANT: Remember to assign the Azure AI User role to the managed identity!" -ForegroundColor Yellow
Write-Host "  Identity Client ID: $IDENTITY_CLIENT_ID" -ForegroundColor White
Write-Host ""
