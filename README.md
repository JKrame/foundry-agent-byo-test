# Azure AI Agent Private Network Connectivity Test

This project provides a Docker container and Python script to test connectivity to Azure AI Foundry Agent Service from within a private network (VNet). It validates that your Azure AI Agent can communicate with private network resources through Private Link and Private Endpoints.

## 📋 Overview

When deploying Azure AI Foundry in a secure, private network configuration, you need to verify that:
- Private DNS resolution works correctly
- Private Endpoints are accessible
- Azure AI Agent Service can reach your private resources
- Authentication works from within the VNet

This test container helps validate all these connectivity requirements.

## 🏗️ Architecture

The solution deploys an Azure Container Instance (ACI) into your VNet that:
1. Tests DNS resolution to verify Private Link is working
2. Authenticates using Azure Managed Identity
3. Creates an Azure AI Agent
4. Runs a simple conversation to validate end-to-end connectivity

## 📁 Files Included

- **`test_agent_connectivity.py`**: Main Python test script with comprehensive connectivity checks
- **`Dockerfile`**: Container image definition for ACI deployment
- **`requirements.txt`**: Python package dependencies
- **`DEPLOYMENT.md`**: Detailed deployment and usage instructions
- **`README.md`**: This file

## 🚀 Quick Start

### Prerequisites

1. Azure AI Foundry project with Private Link configured
2. VNet with proper subnet configuration:
   - Agent subnet with `Microsoft.App/environments` delegation
   - Private Endpoint subnet
3. Azure Container Registry (ACR)
4. Docker and Azure CLI installed locally

### Build and Deploy

```bash
# 1. Build the container image
docker build -t <your-acr>.azurecr.io/ai-agent-connectivity-test:latest .

# 2. Push to Azure Container Registry
az acr login --name <your-acr>
docker push <your-acr>.azurecr.io/ai-agent-connectivity-test:latest

# 3. Deploy to ACI in your VNet (see DEPLOYMENT.md for full command)
az container create --name ai-agent-test --resource-group <rg> ...
```

### Run the Test

```bash
# Connect to the container
az container exec --name ai-agent-test --resource-group <rg> --exec-command "/bin/bash"

# Inside the container, run the test
python test_agent_connectivity.py
```

## 🧪 What the Test Validates

The script performs the following checks:

1. **Environment Validation**: Ensures all required environment variables are set
2. **Network Connectivity**: Tests DNS resolution and verifies private IP addresses
3. **Authentication**: Validates Azure Managed Identity or DefaultAzureCredential
4. **Agent Creation**: Creates an Azure AI Agent
5. **Thread Creation**: Creates a conversation thread
6. **Message & Run**: Sends a message and processes an agent run
7. **Response Validation**: Verifies the agent responds correctly
8. **Cleanup**: Removes test resources

## 📊 Expected Output

Successful test output:
```
================================================================================
Azure AI Agent Connectivity Test
Testing connectivity to private network resources
================================================================================

[SUCCESS] ✓ Endpoint resolves to private IP address (Private Link enabled)
[SUCCESS] ✓ Azure credential configured successfully
[SUCCESS] ✓ AIProjectClient created successfully
[SUCCESS] ✓ Agent created successfully - ID: asst_xxx...
[SUCCESS] ✓ Thread created successfully - ID: thread_xxx...
[SUCCESS] ✓ Run completed with status: completed
[SUCCESS] ✓ Agent response: Connection test successful...

================================================================================
[SUCCESS] ✓✓✓ ALL TESTS PASSED ✓✓✓
[SUCCESS] Azure AI Agent connectivity to private network resources verified!
================================================================================
```

## 🔧 Configuration

### Required Environment Variables

Set these when deploying the ACI or inside the container:

- `PROJECT_ENDPOINT`: Your Azure AI Foundry project endpoint
  - Format: `https://<resource>.services.ai.azure.com/api/projects/<project>`
- `MODEL_DEPLOYMENT_NAME`: Your deployed model name (e.g., `gpt-4`, `gpt-35-turbo`)

### Optional Environment Variables

- `MANAGED_IDENTITY_CLIENT_ID`: Client ID of the user-assigned managed identity
- `AZURE_CLIENT_ID`: For service principal authentication
- `AZURE_TENANT_ID`: Azure tenant ID

## 🔐 Authentication

The test script supports multiple authentication methods (in order of preference):

1. **Managed Identity** (recommended for ACI): Set `MANAGED_IDENTITY_CLIENT_ID`
2. **DefaultAzureCredential**: Tries multiple authentication methods automatically
   - Managed Identity
   - Environment variables
   - Azure CLI credentials

For ACI deployment, assign the managed identity the **Azure AI User** role at the project scope.

## 🌐 Network Requirements

Your VNet should be configured with:

### Subnets

1. **Agent Subnet** (for ACI/Container Apps)
   - Delegation: `Microsoft.App/environments`
   - Example CIDR: `172.16.0.0/24`

2. **Private Endpoint Subnet**
   - No delegation required
   - Example CIDR: `172.16.101.0/24`

### Private Endpoints

Configure Private Endpoints for:
- Azure AI Foundry services
- Azure OpenAI Service
- Azure Storage (if using file tools)
- Azure Key Vault (if applicable)

### Private DNS

Ensure Private DNS zones are linked to your VNet for proper name resolution.

## 🛠️ Troubleshooting

### DNS Resolution Issues

**Problem**: `DNS resolution failed` or resolves to public IP

**Solution**:
- Verify Private DNS Zone is linked to VNet
- Check Private Endpoint configuration
- Ensure DNS queries are going to Azure DNS (168.63.129.16)

### Authentication Failures

**Problem**: `Failed to configure Azure credential`

**Solution**:
- Verify Managed Identity is assigned to ACI
- Check RBAC role assignments (Azure AI User role required)
- Ensure identity has permissions at project scope

### Subnet Delegation Error

**Problem**: ACI deployment fails with subnet error

**Solution**:
- Add delegation to `Microsoft.App/environments` on the subnet
- Ensure subnet has available IP addresses
- Verify no conflicting delegations exist

### Agent Creation Fails

**Problem**: `Failed to create agent`

**Solution**:
- Verify PROJECT_ENDPOINT is correct and includes `/api/projects/<name>`
- Check model deployment name matches your deployment
- Ensure network connectivity to the endpoint

## 📚 Documentation

For detailed deployment instructions, see [DEPLOYMENT.md](DEPLOYMENT.md).

For reference architecture, see the [Azure AI Foundry private network sample](https://github.com/azure-ai-foundry/foundry-samples/tree/main/samples/microsoft/infrastructure-setup/15-private-network-standard-agent-setup).

## 🔗 Related Resources

- [Azure AI Foundry Agent Service Quickstart](https://learn.microsoft.com/en-us/azure/ai-foundry/agents/quickstart)
- [Azure Container Instances VNet Integration](https://learn.microsoft.com/en-us/azure/container-instances/container-instances-vnet)
- [Azure Private Link Documentation](https://learn.microsoft.com/en-us/azure/private-link/)
- [Azure AI Foundry RBAC](https://learn.microsoft.com/en-us/azure/ai-foundry/concepts/rbac-azure-ai-foundry)

## 📝 License

This is a reference implementation for testing purposes.

## 🤝 Contributing

This tool is designed for Azure AI Foundry private network validation. Feel free to extend it with additional connectivity checks as needed.
