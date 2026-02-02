import sys
import requests # <--- We will use this directly
from specklepy.api.client import SpeckleClient
from specklepy.api.credentials import get_default_account
from specklepy.transports.server import ServerTransport
from specklepy.api import operations

# ------------------------------------------------------------------
# 1. ROBUST HELPER FUNCTIONS (Pure HTTP)
# These functions use standard requests, bypassing SpeckleClient issues.
# ------------------------------------------------------------------

def manual_graphql_request(url, token, query, variables):
    headers = {
        "Authorization": f"Bearer {token}",
        "Content-Type": "application/json"
    }
    
    response = requests.post(
        f"{url}/graphql",
        json={"query": query, "variables": variables},
        headers=headers
    )
    
    if response.status_code != 200:
        print(f"Server error {response.status_code}: {response.text}")
        return None
        
    return response.json()

def get_referenced_object_id_robust(url, token, stream_id, commit_id):
    query = """
    query Stream($streamId: String!, $commitId: String!) {
      stream(id: $streamId) {
        commit(id: $commitId) {
          referencedObject
        }
      }
    }
    """
    data = manual_graphql_request(url, token, query, {"streamId": stream_id, "commitId": commit_id})
    
    if not data or "data" not in data or not data["data"]["stream"]["commit"]:
        print("Error: Could not find commit. Check IDs.")
        return None
        
    return data["data"]["stream"]["commit"]["referencedObject"]

def create_commit_robust(url, token, stream_id, object_id, message, branch_name):
    query = """
    mutation CommitCreate($input: CommitCreateInput!) {
      commitCreate(commit: $input)
    }
    """
    variables = {
        "input": {
            "streamId": stream_id,
            "branchName": branch_name,
            "objectId": object_id,
            "message": message
        }
    }
    
    data = manual_graphql_request(url, token, query, variables)
    
    if not data or "data" not in data:
        print("Error creating commit:", data)
        return None
        
    return data["data"]["commitCreate"]

# ------------------------------------------------------------------
# 2. MAIN SCRIPT
# ------------------------------------------------------------------

def fork_speckle_project():
    # --- CONFIGURATION ---
    source_stream_id = "128262a20c"
    source_commit_id = "6fcf730fc6"
    
    destination_stream_id = "128262a20c"
    destination_model_id = "8107aed226" # Destination Branch/Model
    
    commit_message = "Forked geometry via Python (Nuclear Option)"

    # --- AUTHENTICATION ---
    account = get_default_account()
    if not account:
        print("No local Speckle account found.")
        return

    # Extract raw credentials
    server_url = account.serverInfo.url
    auth_token = account.token
    
    print(f"Authenticated as: {account.userInfo.name}")
    print(f"Server: {server_url}")

    # --- STEP 1: FIND OBJECT ID (Using Requests) ---
    print(f"Fetching commit {source_commit_id}...")
    
    obj_id = get_referenced_object_id_robust(server_url, auth_token, source_stream_id, source_commit_id)
    
    if not obj_id:
        return # Stop if we can't find it

    print(f"Found Geometry Object ID: {obj_id}")

    # --- STEP 2: DOWNLOAD GEOMETRY (Using SpecklePy Operations) ---
    # We still need SpeckleClient just to initialize the Transport
    client = SpeckleClient(host=server_url)
    client.authenticate_with_account(account)
    
    source_transport = ServerTransport(client=client, stream_id=source_stream_id)
    
    print("Downloading geometry (Operations)...")
    try:
        base_object = operations.receive(obj_id=obj_id, remote_transport=source_transport)
    except Exception as e:
        print(f"Critical Error during download: {e}")
        return

    print("Geometry downloaded.")

    # --- STEP 3: UPLOAD GEOMETRY (Using SpecklePy Operations) ---
    destination_transport = ServerTransport(client=client, stream_id=destination_stream_id)
    
    print("Uploading geometry...")
    try:
        new_obj_id = operations.send(base=base_object, transports=[destination_transport])
    except Exception as e:
        print(f"Critical Error during upload: {e}")
        return

    # --- STEP 4: CREATE COMMIT (Using Requests) ---
    print("Creating new commit record...")
    
    new_commit_id = create_commit_robust(
        url=server_url,
        token=auth_token,
        stream_id=destination_stream_id,
        object_id=new_obj_id,
        message=commit_message,
        branch_name=destination_model_id
    )

    if new_commit_id:
        print("------------------------------------------------")
        print("SUCCESS!")
        print(f"New Commit Created: {new_commit_id}")
        print(f"View it here: {server_url}/projects/{destination_stream_id}/models/{destination_model_id}")
    else:
        print("Failed to create commit.")

if __name__ == "__main__":
    fork_speckle_project()