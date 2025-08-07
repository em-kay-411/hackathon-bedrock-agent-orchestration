import json
import boto3

# Initialize DynamoDB resource
dynamodb = boto3.resource('dynamodb')
clients_table = dynamodb.Table('clients')
advisors_table = dynamodb.Table('advisors')

def get_client(event):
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

    response = clients_table.get_item(Key={'client_id': client_id})
    if 'Item' not in response:
        return {
            'TEXT': {
                'body': {
                    'error' : 'client not found'
                }
            }
        }

    client = response['Item']
    print(f"INFO : Client : {client}")
    return {
            'TEXT': {
                'body': json.dumps(client)
            }
        }

def get_advisor(event):
    print("INFO : Getting advisor")
    parameters = event.get("parameters", {})
    advisor_id = next((item['value'] for item in parameters if item['name'] == 'advisor_id'), None)
    print(f"INFO : Advisor ID : {advisor_id}")
    if not advisor_id:
        return {
            'TEXT': {
                'body': json.dumps(advisor)
            }
        }

    response = advisors_table.get_item(Key={'advisor_id': advisor_id})
    if 'Item' not in response:
        return {
            'TEXT': {
                'body': {
                    'error' : "Advisor not found."
                }
            }
        }

    advisor = response['Item']
    return {
            'TEXT': {
                'body': json.dumps(advisor)
            }
        }

def lambda_handler(event, context):
    print("request received", event, context)
    print(event["function"])
    try:
        parameters = event.get("parameters", {})
        print('got parameters', parameters)

        response = {
            'client' : get_client(event),
            'advisor' : get_advisor(event)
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
