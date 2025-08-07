import json
import boto3

# Initialize DynamoDB resource
dynamodb = boto3.resource('dynamodb')
preferences_table = dynamodb.Table('personalization_data')

def get_preferences_by_client_id(client_id):
    response = preferences_table.query(
        IndexName='client_id-index',
        KeyConditionExpression=boto3.dynamodb.conditions.Key('client_id').eq(client_id)
    )
    return response.get('Items', [])

def get_preferences(event):
    print("INFO : Getting client")
    parameters = event.get("parameters", {})
    client_id = next((item['value'] for item in parameters if item['name'] == 'client_id'), None)
    print(f"INFO : Client ID : {client_id}")
    if not client_id:
        return {
            'TEXT': {
                'body': {
                    'error' : "Client ID is required."
                }
            }
        }

    response = get_preferences_by_client_id(client_id)
    print(response)
    if len(response) == 0:
        return {
            'TEXT': {
                'body': {
                    'error' : 'client not found'
                }
            }
        }

    client = response[0]
    print(f"INFO : Client : {client}")
    return {
            'TEXT': {
                'body': json.dumps(client)
            }
        }

def lambda_handler(event, context):
    print("request received", event, context)
    print(event["function"])
    try:
        parameters = event.get("parameters", {})
        print('got parameters', parameters)

        response = {
            'preferences' : get_preferences(event),
        }

        response_body = {
            'TEXT': {
                'body': json.dumps(response)
            },
        }    

        function_response = {
            'actionGroup': event['actionGroup'],
            'function' : event['function'],
            'functionResponse' : {
                'responseBody': response_body
            },
        }

        actionResponse = {
            'messageVersion' : '1.0',
            'response': function_response
        }

        return actionResponse

    except Exception as e:
        response_body = {
            'TEXT': {
                'body': f'Error : {e}'
            }
        }

        function_response = {
            'actionGroup': event['actionGroup'],
            'function' : event['function'],
            'functionResponse' : {
                'responseBody': response_body
            },
        }

        actionResponse = {
            'messageVersion' : '1.0',
            'response': function_response
        }

        return actionResponse
