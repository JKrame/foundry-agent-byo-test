# Quick Reference: Running the Test Script

## Option 1: Using Individual Parameters (Recommended)

### In bash/sh (inside container):
```bash
export AZURE_SUBSCRIPTION_ID="<your-subscription-id>"
export AZURE_RESOURCE_GROUP="<your-resource-group>"
export PROJECT_NAME="agentsca-projecteqhn"
export MODEL_DEPLOYMENT_NAME="gpt-4.1-mini"

python test_agent_connectivity.py
```

### One-liner in bash/sh:
```bash
AZURE_SUBSCRIPTION_ID="<sub-id>" AZURE_RESOURCE_GROUP="<rg>" PROJECT_NAME="agentsca-projecteqhn" MODEL_DEPLOYMENT_NAME="gpt-4.1-mini" python test_agent_connectivity.py
```

### In PowerShell (local testing):
```powershell
$env:AZURE_SUBSCRIPTION_ID="<your-subscription-id>"
$env:AZURE_RESOURCE_GROUP="<your-resource-group>"
$env:PROJECT_NAME="agentsca-projecteqhn"
$env:MODEL_DEPLOYMENT_NAME="gpt-4.1-mini"

python test_agent_connectivity.py
```

## Option 2: Using PROJECT_ENDPOINT (Legacy - Not Recommended)

The SDK doesn't support endpoint-only initialization. You must use individual parameters.

## Example with Real Values

```bash
export AZURE_SUBSCRIPTION_ID="12345678-1234-1234-1234-123456789abc"
export AZURE_RESOURCE_GROUP="my-ai-rg"
export PROJECT_NAME="agentsca-projecteqhn"
export MODEL_DEPLOYMENT_NAME="gpt-4.1-mini"

python test_agent_connectivity.py
```

## What You Need

From your endpoint URL: `https://agentscaeqhn.services.ai.azure.com/api/projects/agentsca-projecteqhn`

You need:
- **AZURE_SUBSCRIPTION_ID**: Your Azure subscription ID
- **AZURE_RESOURCE_GROUP**: The resource group containing your AI Foundry project
- **PROJECT_NAME**: `agentsca-projecteqhn` (the project name from the URL)
- **MODEL_DEPLOYMENT_NAME**: `gpt-4.1-mini` (already set)

## Finding Your Values

```bash
# Get your subscription ID
az account show --query id -o tsv

# List your resource groups to find the right one
az group list --query "[].name" -o table

# The project name is in your endpoint URL
# https://agentscaeqhn.services.ai.azure.com/api/projects/[PROJECT_NAME]
```
