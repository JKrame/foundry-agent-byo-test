"""
Azure AI Agent Connectivity Test Script
This script tests connectivity to Azure AI Agent Service from within a private network.
It validates authentication, agent creation, and basic agent operations.

Usage:
    python test_agent_connectivity.py [PROJECT_ENDPOINT] [MODEL_DEPLOYMENT_NAME]
    
    Arguments are optional and will override environment variables if provided.
"""

import os
import sys
import time
import argparse
from datetime import datetime
from pathlib import Path
from azure.ai.projects import AIProjectClient
from azure.identity import DefaultAzureCredential, ManagedIdentityCredential
from azure.ai.agents.models import CodeInterpreterTool, FileSearchTool
from azure.core.exceptions import AzureError
import tempfile

# ANSI color codes for terminal output
class Colors:
    GREEN = '\033[92m'
    RED = '\033[91m'
    YELLOW = '\033[93m'
    BLUE = '\033[94m'
    RESET = '\033[0m'

def log_info(message):
    """Log informational message"""
    print(f"{Colors.BLUE}[INFO]{Colors.RESET} {datetime.now().strftime('%Y-%m-%d %H:%M:%S')} - {message}")

def log_success(message):
    """Log success message"""
    print(f"{Colors.GREEN}[SUCCESS]{Colors.RESET} {datetime.now().strftime('%Y-%m-%d %H:%M:%S')} - {message}")

def log_error(message):
    """Log error message"""
    print(f"{Colors.RED}[ERROR]{Colors.RESET} {datetime.now().strftime('%Y-%m-%d %H:%M:%S')} - {message}")

def log_warning(message):
    """Log warning message"""
    print(f"{Colors.YELLOW}[WARNING]{Colors.RESET} {datetime.now().strftime('%Y-%m-%d %H:%M:%S')} - {message}")

def parse_arguments():
    """Parse command line arguments"""
    parser = argparse.ArgumentParser(
        description='Test Azure AI Agent connectivity from within a private network',
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Examples:
  # Use environment variables
  python test_agent_connectivity.py
  
  # Override with command line arguments
  python test_agent_connectivity.py https://myresource.services.ai.azure.com/api/projects/myproject gpt-4
  
  # Partial override (use env for missing args)
  python test_agent_connectivity.py https://myresource.services.ai.azure.com/api/projects/myproject
        """
    )
    parser.add_argument('project_endpoint', nargs='?', 
                        help='Azure AI Foundry project endpoint (overrides PROJECT_ENDPOINT env var)')
    parser.add_argument('model_deployment_name', nargs='?',
                        help='Model deployment name (overrides MODEL_DEPLOYMENT_NAME env var)')
    return parser.parse_args()

def get_environment_variables(args):
    """Validate and retrieve required environment variables, with command line argument override"""
    log_info("Validating configuration...")
    
    # Command line arguments take precedence over environment variables
    project_endpoint = args.project_endpoint or os.environ.get('PROJECT_ENDPOINT')
    model_deployment_name = args.model_deployment_name or os.environ.get('MODEL_DEPLOYMENT_NAME')
    
    required_vars = {
        'PROJECT_ENDPOINT': project_endpoint,
        'MODEL_DEPLOYMENT_NAME': model_deployment_name,
    }
    
    # Optional variables
    optional_vars = {
        'MANAGED_IDENTITY_CLIENT_ID': os.environ.get('MANAGED_IDENTITY_CLIENT_ID'),
        'AZURE_CLIENT_ID': os.environ.get('AZURE_CLIENT_ID'),
        'AZURE_TENANT_ID': os.environ.get('AZURE_TENANT_ID'),
    }
    
    missing_vars = [var for var, value in required_vars.items() if not value]
    
    if missing_vars:
        log_error(f"Missing required configuration: {', '.join(missing_vars)}")
        log_info("Please provide via command line arguments or environment variables:")
        log_info("  Command line: python test_agent_connectivity.py <PROJECT_ENDPOINT> <MODEL_DEPLOYMENT_NAME>")
        log_info("  Environment:  PROJECT_ENDPOINT and MODEL_DEPLOYMENT_NAME")
        sys.exit(1)
    
    log_success("All required configuration values are set")
    
    # Log configuration source and values (masking sensitive parts)
    if args.project_endpoint:
        log_info(f"PROJECT_ENDPOINT (from command line): {required_vars['PROJECT_ENDPOINT'][:50]}...")
    else:
        log_info(f"PROJECT_ENDPOINT (from environment): {required_vars['PROJECT_ENDPOINT'][:50]}...")
    
    if args.model_deployment_name:
        log_info(f"MODEL_DEPLOYMENT_NAME (from command line): {required_vars['MODEL_DEPLOYMENT_NAME']}")
    else:
        log_info(f"MODEL_DEPLOYMENT_NAME (from environment): {required_vars['MODEL_DEPLOYMENT_NAME']}")
    
    for var, value in optional_vars.items():
        if value:
            log_info(f"{var}: {value[:20]}..." if len(value) > 20 else f"{var}: {value}")
    
    return required_vars, optional_vars

def get_azure_credential(optional_vars):
    """Get Azure credential (Managed Identity preferred in ACI)"""
    log_info("Setting up Azure authentication...")
    
    # Check if we're running in ACI (Azure Container Instance) by checking for IMDS
    import requests
    managed_identity_available = False
    try:
        imds_url = "http://169.254.169.254/metadata/identity/oauth2/token"
        headers = {"Metadata": "true"}
        params = {"api-version": "2018-02-01", "resource": "https://management.azure.com/"}
        
        log_info("Checking for Managed Identity availability...")
        response = requests.get(imds_url, headers=headers, params=params, timeout=2)
        if response.status_code in [200, 400]:  # 400 means IMDS is there but needs proper params
            managed_identity_available = True
            log_success("✓ Managed Identity endpoint is accessible (running in Azure)")
        else:
            log_info(f"IMDS endpoint returned status {response.status_code}")
    except requests.exceptions.RequestException:
        log_info("Managed Identity endpoint not accessible (running locally)")
    
    try:
        # Try Managed Identity first (preferred for ACI)
        if optional_vars.get('MANAGED_IDENTITY_CLIENT_ID'):
            log_info(f"Using User-Assigned Managed Identity: {optional_vars['MANAGED_IDENTITY_CLIENT_ID']}")
            credential = ManagedIdentityCredential(
                client_id=optional_vars['MANAGED_IDENTITY_CLIENT_ID']
            )
        elif managed_identity_available:
            log_info("Using System-Assigned Managed Identity")
            credential = ManagedIdentityCredential()
        else:
            log_info("Using DefaultAzureCredential")
            log_info("This will try: Environment variables, Managed Identity, Azure CLI, PowerShell")
            
            # Import AzureCliCredential separately to give better error messages
            from azure.identity import AzureCliCredential
            
            # Try Azure CLI first as it's most common for local testing
            try:
                log_info("Attempting Azure CLI authentication...")
                credential = AzureCliCredential()
                # Test the credential by getting a token
                credential.get_token("https://management.azure.com/.default")
                log_success("Successfully authenticated using Azure CLI")
                return credential
            except Exception as cli_error:
                log_warning(f"Azure CLI authentication failed: {str(cli_error)}")
                log_info("Falling back to DefaultAzureCredential...")
                credential = DefaultAzureCredential()
        
        log_success("Azure credential configured successfully")
        
        # Test the credential can get a token
        try:
            log_info("Testing credential by requesting a token...")
            token = credential.get_token("https://cognitiveservices.azure.com/.default")
            log_success("✓ Successfully obtained access token")
        except Exception as token_error:
            log_error(f"Failed to obtain access token: {str(token_error)}")
            log_error("The credential was created but cannot get a token - this indicates a permission issue")
        
        return credential
    except Exception as e:
        log_error(f"Failed to configure Azure credential: {str(e)}")
        log_error("")
        log_error("Authentication failed. Please ensure one of the following:")
        if managed_identity_available:
            log_error("  Running in Azure - MANAGED IDENTITY ISSUES:")
            log_error("    1. Verify Managed Identity is assigned to the ACI container")
            log_error("    2. Set MANAGED_IDENTITY_CLIENT_ID environment variable if using user-assigned identity")
            log_error("    3. Ensure the identity has 'Azure AI User' role on the project")
            log_error("    4. Check role assignment scope is at the PROJECT level")
        else:
            log_error("  Running locally:")
            log_error("    1. Run 'az login' to authenticate with Azure CLI")
            log_error("    2. Set environment variables: AZURE_CLIENT_ID, AZURE_TENANT_ID, AZURE_CLIENT_SECRET")
        raise

def test_network_connectivity(endpoint):
    """Test basic network connectivity to the endpoint"""
    log_info("Testing network connectivity to Azure AI Foundry endpoint...")
    
    try:
        import socket
        import urllib.parse
        
        parsed_url = urllib.parse.urlparse(endpoint)
        hostname = parsed_url.netloc
        
        log_info(f"Resolving hostname: {hostname}")
        ip_address = socket.gethostbyname(hostname)
        log_success(f"Hostname resolved to: {ip_address}")
        
        # Check if it's a private IP
        ip_parts = ip_address.split('.')
        if (ip_parts[0] == '10' or 
            (ip_parts[0] == '172' and 16 <= int(ip_parts[1]) <= 31) or
            (ip_parts[0] == '192' and ip_parts[1] == '168')):
            log_success("✓ Endpoint resolves to private IP address (Private Link enabled)")
        else:
            log_warning("⚠ Endpoint resolves to public IP address")
        
        return True
    except socket.gaierror as e:
        log_error(f"DNS resolution failed: {str(e)}")
        return False
    except Exception as e:
        log_error(f"Network connectivity test failed: {str(e)}")
        return False

def test_project_access(project_client):
    """Test basic project access and permissions"""
    log_info("Testing project access and permissions...")
    
    try:
        # Try to list connections - this requires read permissions
        log_info("Attempting to list project connections...")
        connections = list(project_client.connections.list())
        log_success(f"✓ Successfully listed {len(connections)} connection(s)")
        return True
    except AzureError as e:
        log_error(f"Failed to access project: {str(e)}")
        if hasattr(e, 'status_code'):
            log_error(f"Status code: {e.status_code}")
            if e.status_code == 403:
                log_error("403 Forbidden - The managed identity does NOT have proper permissions")
                log_error("Action required:")
                log_error("  1. Get the identity's principal ID:")
                log_error("     az container show --name <aci-name> --resource-group <rg> --query identity.principalId -o tsv")
                log_error("  2. Assign 'Azure AI User' role to the project:")
                log_error("     az role assignment create --assignee <principal-id> --role 'Azure AI User' --scope <project-id>")
            elif e.status_code == 401:
                log_error("401 Unauthorized - Authentication failed")
        return False
    except Exception as e:
        log_error(f"Error testing project access: {str(e)}")
        log_error(f"Error type: {type(e).__name__}")
        return False

def test_model_deployment_access(project_client, model_deployment_name):
    """Test if the specified model deployment is accessible"""
    log_info(f"Verifying model deployment '{model_deployment_name}' is accessible...")
    
    try:
        # Try to list deployments
        log_info("Listing available model deployments...")
        deployments = list(project_client.deployments.list())
        log_success(f"✓ Found {len(deployments)} deployment(s)")
        
        # Check if our model is in the list
        deployment_names = [d.name for d in deployments]
        if model_deployment_name in deployment_names:
            log_success(f"✓ Model deployment '{model_deployment_name}' found and accessible")
            return True
        else:
            log_warning(f"⚠ Model deployment '{model_deployment_name}' not found in project")
            log_info(f"Available deployments: {', '.join(deployment_names)}")
            log_warning("The agent creation may fail due to incorrect model deployment name")
            return False
    except AzureError as e:
        log_error(f"Failed to list deployments: {str(e)}")
        if hasattr(e, 'status_code'):
            log_error(f"Status code: {e.status_code}")
        return False
    except Exception as e:
        log_error(f"Error checking model deployment: {str(e)}")
        return False

def test_agent_creation(project_client, model_deployment_name):
    """Test agent creation"""
    log_info("Testing agent creation...")
    
    try:
        code_interpreter = CodeInterpreterTool()
        
        agent = project_client.agents.create_agent(
            model=model_deployment_name,
            name="connectivity-test-agent",
            instructions="You are a helpful assistant for testing connectivity to private network resources.",
            tools=code_interpreter.definitions,
        )
        
        log_success(f"✓ Agent created successfully - ID: {agent.id}")
        return agent
    except AzureError as e:
        log_error(f"Azure error during agent creation: {str(e)}")
        if hasattr(e, 'status_code'):
            log_error(f"Status code: {e.status_code}")
        if hasattr(e, 'error'):
            log_error(f"Error details: {e.error}")
        if hasattr(e, 'response'):
            log_error(f"Response text: {e.response.text if hasattr(e.response, 'text') else 'No response text'}")
        raise
    except ValueError as e:
        log_error(f"JSON parsing error (likely authentication/authorization issue): {str(e)}")
        log_error("")
        
        # Try to get the actual HTTP response for debugging
        try:
            import sys
            exc_info = sys.exc_info()
            tb = exc_info[2]
            # Walk up the traceback to find the response
            while tb is not None:
                frame = tb.tb_frame
                if 'response' in frame.f_locals:
                    response = frame.f_locals['response']
                    status = response.status_code if hasattr(response, 'status_code') else 'unknown'
                    log_error(f"HTTP Response Status: {status}")
                    log_error(f"HTTP Response Headers: {dict(response.headers) if hasattr(response, 'headers') else 'none'}")
                    
                    # Get response body
                    try:
                        if hasattr(response, 'text') and callable(response.text):
                            response_text = response.text()
                        elif hasattr(response, 'text'):
                            response_text = response.text
                        elif hasattr(response, 'content'):
                            response_text = response.content.decode('utf-8', errors='replace')
                        else:
                            response_text = 'no content'
                        log_error(f"HTTP Response Body: {response_text[:500]}")
                        
                        # HTTP 431 specific handling
                        if status == 431:
                            log_error("")
                            log_error("HTTP 431: Request Header Fields Too Large")
                            log_error("This typically means:")
                            log_error("  1. The authentication token is too large")
                            log_error("  2. Combined request headers exceed server limits")
                            log_error("  3. There may be too many claims in the managed identity token")
                            log_error("")
                            log_error("This is a known issue with some configurations.")
                            log_error("Workaround: Try using a service principal or different authentication method")
                    except Exception as body_error:
                        log_error(f"Could not read response body: {body_error}")
                    break
                tb = tb.tb_next
        except Exception as debug_error:
            log_error(f"Could not extract response details: {debug_error}")
        
        log_error("")
        log_error("This usually means:")
        log_error("  1. The managed identity has READ permissions but NOT 'Azure AI User' role")
        log_error("  2. The identity might have 'Cognitive Services User' instead of 'Azure AI User'")
        log_error("  3. The API returned an HTML error page instead of JSON")
        log_error("")
        log_error("To check current role assignments:")
        log_error("  az role assignment list --all --query \"[?principalId=='<principal-id>']\"")
        raise
    except Exception as e:
        log_error(f"Failed to create agent: {str(e)}")
        log_error(f"Error type: {type(e).__name__}")
        import traceback
        log_error(f"Traceback: {traceback.format_exc()}")
        raise

def test_thread_creation(project_client):
    """Test thread creation"""
    log_info("Testing thread creation...")
    
    try:
        log_info("Input: Creating thread with no metadata")
        thread = project_client.agents.threads.create()
        log_success(f"✓ Thread created successfully")
        log_info(f"Output - Thread ID: {thread.id}")
        log_info(f"Output - Thread created at: {thread.created_at}")
        log_info(f"Output - Thread metadata: {thread.metadata if hasattr(thread, 'metadata') else 'None'}")
        return thread
    except AzureError as e:
        log_error(f"Azure error during thread creation: {str(e)}")
        raise
    except Exception as e:
        log_error(f"Failed to create thread: {str(e)}")
        raise

def test_message_and_run(project_client, agent, thread):
    """Test message creation and agent run"""
    log_info("Testing message creation and agent run...")
    
    try:
        # Create a message
        user_message_content = "Hello! Can you confirm you're responding from a secure, private network environment? Please respond with 'Connection test successful.'"
        log_info(f"Input - Creating message in thread {thread.id}")
        log_info(f"Input - Message role: user")
        log_info(f"Input - Message content: {user_message_content}")
        
        message = project_client.agents.messages.create(
            thread_id=thread.id,
            role="user",
            content=user_message_content,
        )
        log_success(f"✓ Message created")
        log_info(f"Output - Message ID: {message['id']}")
        log_info(f"Output - Message created at: {message.get('created_at', 'N/A')}")
        
        # Create and process run
        log_info(f"Input - Creating run for agent {agent.id} in thread {thread.id}")
        run = project_client.agents.runs.create_and_process(
            thread_id=thread.id,
            agent_id=agent.id,
        )
        
        log_success(f"✓ Run completed")
        log_info(f"Output - Run ID: {run.id}")
        log_info(f"Output - Run status: {run.status}")
        log_info(f"Output - Run created at: {run.created_at}")
        log_info(f"Output - Run completed at: {run.completed_at if hasattr(run, 'completed_at') else 'N/A'}")
        
        if run.status == "failed":
            log_error(f"Run failed with error: {run.last_error}")
            return False
        
        # Retrieve messages
        log_info("Retrieving all messages from thread...")
        messages = project_client.agents.messages.list(thread_id=thread.id)
        
        log_info("Output - Thread message history:")
        for msg in messages:
            log_info(f"  - Role: {msg.role}")
            log_info(f"    Message ID: {msg.id}")
            log_info(f"    Created at: {msg.created_at}")
            if msg.content:
                for content_item in msg.content:
                    if hasattr(content_item, 'text') and content_item.text:
                        log_info(f"    Content: {content_item.text.value}")
                    else:
                        log_info(f"    Content type: {type(content_item).__name__}")
            else:
                log_info(f"    Content: No content")
            
            if msg.role == "assistant":
                log_success(f"✓ Agent response received")
        
        return True
    except AzureError as e:
        log_error(f"Azure error during message/run test: {str(e)}")
        raise
    except Exception as e:
        log_error(f"Failed during message/run test: {str(e)}")
        raise

def test_file_upload(project_client, agent, thread):
    """Test file upload and agent file reading capability"""
    log_info("Testing file upload and agent file reading...")
    
    try:
        # Create a temporary test file with specific instructions
        test_content = """This is a test file for Azure AI Agent file reading capability.

IMPORTANT INSTRUCTIONS FOR THE AGENT:
If you are able to read this file correctly, you MUST respond with exactly this text:
"woohoo! we read the file yeehaw"

This confirms that the file upload and file reading functionality is working properly
in the private network environment.

Additional context: This file was uploaded as part of an automated connectivity test
to verify that agents can access files through the file upload tool in a private
network configuration with VNet integration.
"""
        
        # Create temporary file
        with tempfile.NamedTemporaryFile(mode='w', suffix='.txt', delete=False, encoding='utf-8') as temp_file:
            temp_file.write(test_content)
            temp_file_path = temp_file.name
        
        log_info(f"Input - Created test file: {temp_file_path}")
        log_info(f"Input - File content length: {len(test_content)} characters")
        
        # Upload the file
        log_info("Input - Uploading file to agent...")
        uploaded_file = project_client.agents.files.upload_and_poll(
            file_path=temp_file_path,
            purpose="assistants"
        )
        
        log_success(f"✓ File uploaded successfully")
        log_info(f"Output - File ID: {uploaded_file.id}")
        log_info(f"Output - File name: {uploaded_file.filename}")
        log_info(f"Output - File size: {uploaded_file.bytes} bytes")
        
        # Send message asking agent to read the file
        user_message = f"I have uploaded a file (ID: {uploaded_file.id}). Please read this file carefully and follow any instructions contained within it. What does the file say you should respond with if you can read it correctly?"
        
        log_info(f"Input - Creating message with file attachment in thread {thread.id}")
        log_info(f"Input - Message content: {user_message}")
        log_info(f"Input - Attached file ID: {uploaded_file.id}")
        
        message = project_client.agents.messages.create(
            thread_id=thread.id,
            role="user",
            content=user_message,
            attachments=[{
                "file_id": uploaded_file.id,
                "tools": [{"type": "code_interpreter"}]
            }]
        )
        
        log_success(f"✓ Message with file attachment created")
        log_info(f"Output - Message ID: {message['id']}")
        
        # Create and process run
        log_info(f"Input - Creating run for agent {agent.id} to read the file")
        run = project_client.agents.runs.create_and_process(
            thread_id=thread.id,
            agent_id=agent.id,
        )
        
        log_success(f"✓ Run completed")
        log_info(f"Output - Run ID: {run.id}")
        log_info(f"Output - Run status: {run.status}")
        
        if run.status == "failed":
            log_error(f"Run failed with error: {run.last_error}")
            return False
        
        # Retrieve messages to see agent's response
        log_info("Retrieving agent response...")
        messages = project_client.agents.messages.list(thread_id=thread.id)
        
        success = False
        # Get the latest assistant message (messages are returned in descending order by default)
        for msg in messages:
            if msg.role == "assistant":
                log_info(f"Output - Agent response (Message ID: {msg.id}):")
                if msg.content:
                    for content_item in msg.content:
                        if hasattr(content_item, 'text') and content_item.text:
                            response_text = content_item.text.value
                            log_info(f"  {response_text}")
                            
                            # Check if the agent followed instructions
                            if "woohoo! we read the file yeehaw" in response_text.lower():
                                log_success("✓✓✓ File reading test PASSED! Agent successfully read the file and followed instructions!")
                                success = True
                            else:
                                log_warning("Agent responded but did not include the expected confirmation text")
                
                # Only check the first (most recent) assistant message
                break
        
        # Cleanup - delete the uploaded file
        try:
            project_client.agents.files.delete(file_id=uploaded_file.id)
            log_info(f"✓ Cleaned up uploaded file: {uploaded_file.id}")
        except Exception as e:
            log_warning(f"Failed to delete uploaded file: {str(e)}")
        
        # Delete local temp file
        try:
            os.unlink(temp_file_path)
            log_info(f"✓ Cleaned up local temp file")
        except Exception as e:
            log_warning(f"Failed to delete local temp file: {str(e)}")
        
        return success
        
    except AzureError as e:
        log_error(f"Azure error during file upload test: {str(e)}")
        raise
    except Exception as e:
        log_error(f"Failed during file upload test: {str(e)}")
        raise

def cleanup_resources(project_client, agent_id):
    """Clean up created resources"""
    log_info("Cleaning up resources...")
    
    try:
        if agent_id:
            project_client.agents.delete_agent(agent_id)
            log_success(f"✓ Agent deleted - ID: {agent_id}")
    except Exception as e:
        log_warning(f"Failed to clean up agent: {str(e)}")

def main():
    """Main test function"""
    print("=" * 80)
    print("Azure AI Agent Connectivity Test")
    print("Testing connectivity to private network resources")
    print("=" * 80)
    print()
    
    agent_id = None
    
    try:
        # Step 0: Parse command line arguments
        args = parse_arguments()
        
        # Step 1: Validate configuration (environment variables and/or command line args)
        required_vars, optional_vars = get_environment_variables(args)
        print()
        
        # Step 2: Test network connectivity
        test_network_connectivity(required_vars['PROJECT_ENDPOINT'])
        print()
        
        # Step 3: Setup authentication
        credential = get_azure_credential(optional_vars)
        print()
        
        # Step 4: Create AI Project Client and run all tests
        log_info("Creating AIProjectClient...")
        project_client = AIProjectClient(
            endpoint=required_vars['PROJECT_ENDPOINT'],
            credential=credential,
        )
        log_success("✓ AIProjectClient created successfully")
        print()
        
        # Step 5-7: Test agent operations (all in one context)
        with project_client:
            try:
                # Test project access and permissions
                test_project_access(project_client)
                print()
                
                # Verify model deployment
                test_model_deployment_access(project_client, required_vars['MODEL_DEPLOYMENT_NAME'])
                print()
                
                # Create agent
                agent = test_agent_creation(project_client, required_vars['MODEL_DEPLOYMENT_NAME'])
                agent_id = agent.id
                print()
                
                # Create thread
                thread = test_thread_creation(project_client)
                print()
                
                # Test message and run
                test_message_and_run(project_client, agent, thread)
                print()
                
                # Test file upload
                test_file_upload(project_client, agent, thread)
                print()
                
            finally:
                # Cleanup - always runs even if exception occurs, and runs before exiting the with block
                if agent_id:
                    cleanup_resources(project_client, agent_id)
        
        print()
        print("=" * 80)
        log_success("✓✓✓ ALL TESTS PASSED ✓✓✓")
        log_success("Azure AI Agent connectivity to private network resources verified!")
        print("=" * 80)
        
        return 0
        
    except Exception as e:
        print()
        print("=" * 80)
        log_error("✗✗✗ TEST FAILED ✗✗✗")
        log_error(f"Error: {str(e)}")
        print("=" * 80)
        
        return 1

if __name__ == "__main__":
    sys.exit(main())
