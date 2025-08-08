import json
import boto3
import uuid

# Bedrock Runtime client
bedrock = boto3.client(service_name="bedrock-agent-runtime")

# Environment variables (set these in Lambda console)
BEDROCK_AGENT_ID = "UPWBMMZFXT"
BEDROCK_AGENT_ALIAS_ID = "Y5MZ7AY9JQ"

# Required fields for Bedrock agent
REQUIRED_FIELDS = [
    "task_id", "advisor_id", "client_id", "task_category",
    "task_title", "task_description",
    "tags", "intent"
]

def lambda_handler(event, context):
    try:
        # Parse task object from request body
        if isinstance(event.get("body"), str):
            task_object = json.loads(event["body"])
        else:
            task_object = event.get("body", {})

        # Extract only required fields
        filtered_task = {field: task_object.get(field) for field in REQUIRED_FIELDS}

        # Check for missing required fields
        missing = [field for field, value in filtered_task.items() if value is None]
        if missing:
            return {
                "statusCode": 400,
                "body": json.dumps({"error": f"Missing required field(s): {', '.join(missing)}"})
            }
        session_id = str(uuid.uuid4())
        # Call Bedrock Agent with only required fields
        response = bedrock.invoke_agent(
            agentId=BEDROCK_AGENT_ID,
            agentAliasId=BEDROCK_AGENT_ALIAS_ID,
            sessionId=session_id,  # Can be unique per request/user
            inputText=json.dumps(filtered_task)   # Send only required fields as JSON
        )

        # Gather streaming output into final text
        final_text = ""
        for event_stream in response["completion"]:
            if "chunk" in event_stream:
                final_text += event_stream["chunk"]["bytes"].decode("utf-8")

        # Return to UI
        return {
            "statusCode": 200,
            "body": json.dumps({
                "agent_response": final_text
            })
        }

    except Exception as e:
        return {
            "statusCode": 500,
            "body": json.dumps({"error": str(e)})
        }
