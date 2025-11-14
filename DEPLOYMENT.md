# Azure AI Agent Connectivity Test - Deployment Guide

This guide explains how to build and deploy the connectivity test container to Azure Container Instances (ACI) within a VNet to test private network connectivity to Azure AI Foundry Agent Service.

## Prerequisites

1. **Azure Resources**:
   - Azure AI Foundry project with a deployed model
   - Azure VNet with appropriate subnet configuration (as per the reference architecture)
   - Azure Container Registry (ACR) to store the container image
   - Private Endpoints configured for Azure AI Foundry services

2. **Local Tools**:
   - Azure CLI installed and configured
   - Docker installed locally

3. **Required Information**:
   - Azure AI Foundry project endpoint (format: `https://<AIFoundryResourceName>.services.ai.azure.com/api/projects/<ProjectName>`)
   - Model deployment name
   - VNet name and resource group
   - Subnet name for ACI deployment (must have delegation to `Microsoft.App/environments`)
   - Container Registry name

## Step 1: Build and Push the Container Image

### Login to Azure and ACR

```bash
# Login to Azure
az login

# Login to Azure Container Registry
az acr login --name <your-acr-name>
```

### Build and Push the Image

```bash
# Set variables
$ACR_NAME = "<your-acr-name>"
$IMAGE_NAME = "ai-agent-connectivity-test"
$IMAGE_TAG = "latest"

# Build the Docker image
docker build -t ${ACR_NAME}.azurecr.io/${IMAGE_NAME}:${IMAGE_TAG} .

# Push to ACR
docker push ${ACR_NAME}.azurecr.io/${IMAGE_NAME}:${IMAGE_TAG}
```

## Step 2: Deploy to Azure Container Instances in VNet

### Option A: Deploy with Managed Identity (Recommended)

```bash
# Set variables
$RESOURCE_GROUP = "<your-resource-group>"
$ACI_NAME = "ai-agent-test-aci"
$ACR_NAME = "<your-acr-name>"
$IMAGE_NAME = "ai-agent-connectivity-test"
$IMAGE_TAG = "latest"
$VNET_NAME = "<your-vnet-name>"
$SUBNET_NAME = "<your-agent-subnet-name>"  # Should have Microsoft.App/environments delegation
$LOCATION = "<your-location>"  # e.g., eastus, westus2

# Create a managed identity
$IDENTITY_NAME = "ai-agent-test-identity"
az identity create --name $IDENTITY_NAME --resource-group $RESOURCE_GROUP

# Get the identity details
$IDENTITY_ID = az identity show --name $IDENTITY_NAME --resource-group $RESOURCE_GROUP --query id -o tsv
$IDENTITY_CLIENT_ID = az identity show --name $IDENTITY_NAME --resource-group $RESOURCE_GROUP --query clientId -o tsv

# Assign the managed identity appropriate RBAC roles to your AI Foundry project
# This should be done via the Azure Portal or additional az role assignment commands

# Get subnet ID
$SUBNET_ID = az network vnet subnet show `
  --resource-group $RESOURCE_GROUP `
  --vnet-name $VNET_NAME `
  --name $SUBNET_NAME `
  --query id -o tsv

# Deploy ACI with managed identity
az container create `
  --name $ACI_NAME `
  --resource-group $RESOURCE_GROUP `
  --image ${ACR_NAME}.azurecr.io/${IMAGE_NAME}:${IMAGE_TAG} `
  --registry-login-server ${ACR_NAME}.azurecr.io `
  --acr-identity $IDENTITY_ID `
  --assign-identity $IDENTITY_ID `
  --subnet $SUBNET_ID `
  --location $LOCATION `
  --cpu 1 `
  --memory 1.5 `
  --restart-policy Never `
  --environment-variables `
    PROJECT_ENDPOINT="<your-project-endpoint>" `
    MODEL_DEPLOYMENT_NAME="<your-model-deployment-name>" `
    MANAGED_IDENTITY_CLIENT_ID=$IDENTITY_CLIENT_ID
```

### Option B: Deploy with ACR Authentication Only

If you don't need managed identity for the AI Foundry connection (e.g., testing with other auth methods):

```bash
# Create ACR credentials
$ACR_USERNAME = az acr credential show --name $ACR_NAME --query username -o tsv
$ACR_PASSWORD = az acr credential show --name $ACR_NAME --query passwords[0].value -o tsv

# Deploy ACI
az container create `
  --name $ACI_NAME `
  --resource-group $RESOURCE_GROUP `
  --image ${ACR_NAME}.azurecr.io/${IMAGE_NAME}:${IMAGE_TAG} `
  --registry-login-server ${ACR_NAME}.azurecr.io `
  --registry-username $ACR_USERNAME `
  --registry-password $ACR_PASSWORD `
  --subnet $SUBNET_ID `
  --location $LOCATION `
  --cpu 1 `
  --memory 1.5 `
  --restart-policy Never `
  --environment-variables `
    PROJECT_ENDPOINT="<your-project-endpoint>" `
    MODEL_DEPLOYMENT_NAME="<your-model-deployment-name>"
```

## Step 3: Connect to the Container and Run the Test

### Exec into the Container

```bash
az container exec `
  --name $ACI_NAME `
  --resource-group $RESOURCE_GROUP `
  --exec-command "/bin/bash"
```

### Run the Connectivity Test

Once inside the container:

```bash
# Verify environment variables are set
echo $PROJECT_ENDPOINT
echo $MODEL_DEPLOYMENT_NAME

# Run the connectivity test
python test_agent_connectivity.py
```

### Alternative: Set Environment Variables Manually (if not set during deployment)

```bash
export PROJECT_ENDPOINT="https://<your-foundry-resource>.services.ai.azure.com/api/projects/<project-name>"
export MODEL_DEPLOYMENT_NAME="<your-model-deployment>"

# If using managed identity
export MANAGED_IDENTITY_CLIENT_ID="<your-managed-identity-client-id>"

# Run the test
python test_agent_connectivity.py
```

## Step 4: Review Test Results

The test script will output color-coded results showing:

- ✓ **Green**: Successful operations
- ⚠ **Yellow**: Warnings (e.g., public IP detected instead of private)
- ✗ **Red**: Errors or failures

### Expected Output for Successful Private Network Connection:

```
================================================================================
Azure AI Agent Connectivity Test
Testing connectivity to private network resources
================================================================================

[INFO] 2025-11-10 10:30:15 - Validating environment variables...
[SUCCESS] 2025-11-10 10:30:15 - All required environment variables are set
[INFO] 2025-11-10 10:30:15 - PROJECT_ENDPOINT: https://...
[INFO] 2025-11-10 10:30:15 - MODEL_DEPLOYMENT_NAME: gpt-4

[INFO] 2025-11-10 10:30:16 - Testing network connectivity to Azure AI Foundry endpoint...
[INFO] 2025-11-10 10:30:16 - Resolving hostname: ...
[SUCCESS] 2025-11-10 10:30:16 - Hostname resolved to: 172.16.x.x
[SUCCESS] 2025-11-10 10:30:16 - ✓ Endpoint resolves to private IP address (Private Link enabled)

[INFO] 2025-11-10 10:30:17 - Setting up Azure authentication...
[SUCCESS] 2025-11-10 10:30:17 - Azure credential configured successfully

[INFO] 2025-11-10 10:30:18 - Creating AIProjectClient...
[SUCCESS] 2025-11-10 10:30:18 - ✓ AIProjectClient created successfully

[INFO] 2025-11-10 10:30:19 - Testing agent creation...
[SUCCESS] 2025-11-10 10:30:20 - ✓ Agent created successfully - ID: asst_xxx...

[INFO] 2025-11-10 10:30:21 - Testing thread creation...
[SUCCESS] 2025-11-10 10:30:21 - ✓ Thread created successfully - ID: thread_xxx...

[INFO] 2025-11-10 10:30:22 - Testing message creation and agent run...
[SUCCESS] 2025-11-10 10:30:22 - ✓ Message created - ID: msg_xxx...
[SUCCESS] 2025-11-10 10:30:25 - ✓ Run completed with status: completed
[SUCCESS] 2025-11-10 10:30:25 - ✓ Agent response: Connection test successful...

================================================================================
[SUCCESS] 2025-11-10 10:30:26 - ✓✓✓ ALL TESTS PASSED ✓✓✓
[SUCCESS] 2025-11-10 10:30:26 - Azure AI Agent connectivity to private network resources verified!
================================================================================
```

## Step 5: Troubleshooting

### Common Issues

1. **DNS Resolution Fails**:
   - Verify Private DNS Zone is linked to your VNet
   - Check that the Private Endpoint is correctly configured

2. **Authentication Fails**:
   - Verify Managed Identity has proper RBAC roles (Azure AI User role at project scope)
   - Check that identity is assigned to the ACI

3. **Subnet Delegation Error**:
   - Ensure the subnet has delegation to `Microsoft.App/environments`
   - Verify subnet has sufficient IP addresses available

4. **Container Doesn't Start**:
   - Check ACI logs: `az container logs --name $ACI_NAME --resource-group $RESOURCE_GROUP`
   - Verify ACR authentication is correct

### View Container Logs

```bash
az container logs --name $ACI_NAME --resource-group $RESOURCE_GROUP
```

### Check Container Status

```bash
az container show --name $ACI_NAME --resource-group $RESOURCE_GROUP --query "{Status:instanceView.state,IP:ipAddress.ip}"
```

## Step 6: Cleanup

```bash
# Delete the container instance
az container delete --name $ACI_NAME --resource-group $RESOURCE_GROUP --yes

# Delete the managed identity (if created)
az identity delete --name $IDENTITY_NAME --resource-group $RESOURCE_GROUP

# Delete the image from ACR (optional)
az acr repository delete --name $ACR_NAME --image ${IMAGE_NAME}:${IMAGE_TAG} --yes
```

## Network Architecture Reference

This deployment follows the private network architecture pattern shown in the Azure AI Foundry samples. The VNet should have:

- **Agent Subnet**: For Container Apps/ACI with delegation to `Microsoft.App/environments`
  - Address prefix: `172.16.0.0/24` or `192.168.0.0/24`
  
- **Private Endpoint Subnet**: For Private Endpoints to Azure services
  - Address prefix: `172.16.101.0/24` or `192.168.1.0/24`

Private Endpoints should be configured for:
- Azure AI Foundry project resources
- Azure OpenAI services
- Azure Storage (if using file tools)
- Azure Key Vault (if used)

## Security Best Practices

1. **Use Managed Identity**: Prefer managed identity over connection strings or keys
2. **Network Isolation**: Deploy in a subnet with appropriate Network Security Groups
3. **Least Privilege**: Grant only necessary RBAC roles
4. **Private Endpoints**: Ensure all Azure services use Private Link
5. **Container Registry**: Use ACR with managed identity authentication

## Additional Resources

- [Azure AI Foundry Agent Service Documentation](https://learn.microsoft.com/en-us/azure/ai-foundry/agents/)
- [Azure Container Instances VNet Integration](https://learn.microsoft.com/en-us/azure/container-instances/container-instances-vnet)
- [Private Network Setup for Azure AI Foundry](https://github.com/azure-ai-foundry/foundry-samples/tree/main/samples/microsoft/infrastructure-setup/15-private-network-standard-agent-setup)
