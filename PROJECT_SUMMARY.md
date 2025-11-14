# Project Summary: Azure AI Agent Private Network Connectivity Test

## Overview

This project provides a complete solution for testing Azure AI Foundry Agent Service connectivity from within a private network (VNet) environment. It's designed to validate that your Azure AI Agent can communicate with private network resources through Private Link and Private Endpoints.

## Files Created

### Core Application Files

1. **`test_agent_connectivity.py`** (Main Script)
   - Comprehensive Python script that tests all aspects of agent connectivity
   - Features:
     - Environment variable validation
     - DNS resolution testing (detects private vs public IPs)
     - Azure authentication (Managed Identity & DefaultAzureCredential)
     - Agent creation, thread management, and message processing
     - Color-coded output for easy result interpretation
     - Automatic cleanup of test resources
   - Exit codes: 0 = success, 1 = failure

2. **`requirements.txt`** (Dependencies)
   - Python package dependencies:
     - `azure-ai-projects` (Azure AI SDK)
     - `azure-identity` (Authentication)
     - `azure-core` (Azure client libraries)
     - Network utilities

3. **`Dockerfile`** (Container Definition)
   - Based on Python 3.11 slim image
   - Includes network diagnostic tools (ping, dns, nettools)
   - Configured to keep container running for interactive testing
   - Environment variables for Python optimization

### Documentation Files

4. **`README.md`** (Quick Start Guide)
   - Project overview and architecture
   - Quick start instructions
   - Configuration reference
   - Troubleshooting guide
   - Links to related documentation

5. **`DEPLOYMENT.md`** (Detailed Deployment Guide)
   - Step-by-step deployment instructions
   - Two deployment options:
     - With Managed Identity (recommended)
     - With ACR authentication only
   - Network architecture requirements
   - Troubleshooting common issues
   - Security best practices
   - Cleanup procedures

### Utility Files

6. **`deploy.ps1`** (PowerShell Deployment Script)
   - Automated deployment script for Windows/PowerShell
   - Handles entire deployment workflow:
     - Docker image build
     - ACR login and push
     - Managed identity creation
     - ACI deployment with VNet integration
   - Includes error handling and progress feedback
   - **Important**: Requires configuration (update variables at top)

7. **`test-local.ps1`** (Local Testing Script)
   - PowerShell script for local development/testing
   - Creates and manages Python virtual environment
   - Installs dependencies automatically
   - Supports .env file for configuration
   - Validates Azure CLI authentication
   - Useful for testing before deploying to ACI

8. **`.env.template`** (Environment Template)
   - Template for environment variables
   - Documents all required and optional variables
   - Copy to `.env` for local testing (don't commit .env)

9. **`.dockerignore`** (Docker Build Optimization)
   - Excludes unnecessary files from Docker build
   - Reduces image size
   - Prevents sensitive files from being included

## Usage Scenarios

### Scenario 1: Deploy to ACI for Private Network Testing (Primary Use Case)

1. Update `deploy.ps1` with your configuration
2. Run: `.\deploy.ps1`
3. Connect to container: `az container exec ...`
4. Run test: `python test_agent_connectivity.py`

### Scenario 2: Local Testing (Development/Debugging)

1. Copy `.env.template` to `.env` and configure
2. Run: `.\test-local.ps1`
3. Script handles virtual environment and dependencies

### Scenario 3: Manual Docker Build and Deploy

1. Build: `docker build -t <image> .`
2. Push: `docker push <image>`
3. Deploy using Azure CLI (see DEPLOYMENT.md)
4. Connect and test

## Network Architecture

The solution expects a VNet with:

### Subnets
- **Agent Subnet**: For ACI/Container Apps
  - Delegation: `Microsoft.App/environments`
  - CIDR: e.g., `172.16.0.0/24`
  
- **Private Endpoint Subnet**: For Private Endpoints
  - CIDR: e.g., `172.16.101.0/24`

### Private Endpoints
Required Private Endpoints:
- Azure AI Foundry project resources
- Azure OpenAI Service
- Azure Storage (if using file tools)
- Azure Key Vault (if applicable)

### Private DNS
- Private DNS zones must be linked to VNet
- Ensures private name resolution

## Authentication Flow

The test script supports multiple authentication methods:

1. **Managed Identity** (preferred for ACI)
   - Set `MANAGED_IDENTITY_CLIENT_ID` environment variable
   - Assign Azure AI User role to identity at project scope

2. **DefaultAzureCredential** (fallback)
   - Tries multiple methods automatically:
     - Managed Identity (in Azure)
     - Environment variables
     - Azure CLI (local testing)

## Test Validation Checklist

The script validates:

- ✓ Environment variables are set correctly
- ✓ DNS resolves to private IP (Private Link working)
- ✓ Authentication succeeds
- ✓ AIProjectClient can be created
- ✓ Agent can be created
- ✓ Thread can be created
- ✓ Messages can be sent
- ✓ Agent runs complete successfully
- ✓ Agent responses are received
- ✓ Resources can be cleaned up

## Expected Test Results

### Success Indicators
- Endpoint resolves to private IP (172.x.x.x or 192.168.x.x)
- All operations marked with ✓ (green checkmarks)
- Final message: "ALL TESTS PASSED"

### Warning Indicators
- Endpoint resolves to public IP (Private Link may not be configured)
- Missing optional environment variables

### Error Indicators
- DNS resolution fails
- Authentication errors
- Agent creation fails
- Network connectivity issues

## Security Considerations

1. **Never commit sensitive data**:
   - Don't commit `.env` files
   - Don't hardcode credentials in scripts

2. **Use Managed Identity**:
   - Preferred for ACI deployments
   - No credentials to manage

3. **Least Privilege**:
   - Only assign necessary RBAC roles
   - Azure AI User role sufficient for testing

4. **Private Network**:
   - Deploy in private subnet
   - Use Private Endpoints for all services
   - Implement Network Security Groups

## Troubleshooting Quick Reference

| Issue | Solution |
|-------|----------|
| DNS resolution fails | Check Private DNS Zone link to VNet |
| Authentication fails | Verify RBAC role assignment |
| Public IP detected | Configure Private Endpoints |
| Subnet delegation error | Add `Microsoft.App/environments` delegation |
| Agent creation fails | Verify PROJECT_ENDPOINT format |
| Container won't start | Check ACR authentication |

## Next Steps After Successful Test

Once connectivity is validated:

1. Deploy your production Azure AI Agent applications
2. Configure additional Private Endpoints as needed
3. Implement monitoring and logging
4. Set up Network Security Groups for enhanced security
5. Document your private network architecture

## Related Azure Documentation

- [Azure AI Foundry Agent Service](https://learn.microsoft.com/en-us/azure/ai-foundry/agents/quickstart)
- [Azure Container Instances VNet Integration](https://learn.microsoft.com/en-us/azure/container-instances/container-instances-vnet)
- [Azure Private Link](https://learn.microsoft.com/en-us/azure/private-link/)
- [Private Network Setup Sample](https://github.com/azure-ai-foundry/foundry-samples/tree/main/samples/microsoft/infrastructure-setup/15-private-network-standard-agent-setup)

## Support

This is a reference implementation for testing and validation purposes. Modify as needed for your specific environment and requirements.
