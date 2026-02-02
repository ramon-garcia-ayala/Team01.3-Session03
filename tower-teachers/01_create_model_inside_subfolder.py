from specklepy.api.client import SpeckleClient
from specklepy.api.credentials import get_default_account
from specklepy.core.api.inputs.model_inputs import CreateModelInput

# 1. Initialize and Authenticate
# Ensure you are logged in via Speckle Manager or provide a token directly
client = SpeckleClient(host="https://app.speckle.systems")
account = get_default_account()
client.authenticate_with_account(account)

# 2. Define the Project ID and the New Model Name
# The project ID from your URL: https://app.speckle.systems/projects/128262a20c
project_id = "128262a20c"

# To place the model inside "homework" -> "session03", prefix the name with the path
# Change "my-new-model" to whatever you want your model to be called
new_model_name = "homework/session03/Team_01.3"

# 3. Create the Model
model_input = CreateModelInput(
    project_id=project_id,
    name=new_model_name,
    description="New model created via specklepy in session03",
    visibility="Private"
)

try:
    new_model = client.model.create(model_input)
    print(f"Successfully created model '{new_model.name}'")
    print(f"Model ID: {new_model.id}")
    print(f"URL: https://app.speckle.systems/projects/{project_id}/models/{new_model.id}")
except Exception as e:
    print(f"Error creating model: {e}")