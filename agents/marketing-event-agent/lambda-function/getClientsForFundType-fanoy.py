import json
import boto3

# Initialize DynamoDB resources
dynamodb = boto3.resource('dynamodb')
clients_table = dynamodb.Table('clients')
preferences_table = dynamodb.Table('personalization_data')
communications_table = dynamodb.Table('communications')

def get_clients_by_fund_type(fund_type):
    response = clients_table.query(
        IndexName='fund_type-index',
        KeyConditionExpression=boto3.dynamodb.conditions.Key('fund_type').eq(fund_type)
    )
    return response.get('Items', [])

def get_communications_by_client_id(client_id):
    response = communications_table.query(
        IndexName='client_id-index',  # Ensure this index exists
        KeyConditionExpression=boto3.dynamodb.conditions.Key('client_id').eq(client_id)
    )
    return response.get('Items', [])

def get_preferences_by_client_id(client_id):
    response = preferences_table.query(
        IndexName='client_id-index',  # Ensure this index exists
        KeyConditionExpression=boto3.dynamodb.conditions.Key('client_id').eq(client_id)
    )
    return response.get('Items', [])

def get_preferences(event):
    print("INFO : Getting client")
    parameters = event.get("parameters", {})
    fund_type = next((item['value'] for item in parameters if item['name'] == 'fund_type'), None)
    print(f"INFO : Fund Type : {fund_type}")

    if not fund_type:
        return {
            'TEXT': {
                'body': {
                    'error': "Fund type is required."
                }
            }
        }

    clients = get_clients_by_fund_type(fund_type)
    if not clients:
        return {
            'TEXT': {
                'body': {
                    'error': 'No clients found for this fund type.'
                }
            }
        }

    all_data = []

    for client in clients:
        client_id = client.get('client_id')
        client_data = {**client}  # Copy of personalization data

        # Get communications data
        communication_data = get_communications_by_client_id(client_id)
        preferences_data = get_preferences_by_client_id(client_id)
        client_data['communications'] = communication_data
        client_data['preferences'] = preferences_data

        # Optionally remove fund_type
        client_data.pop('fund_type', None)

        all_data.append(client_data)

    print(f"INFO : Clients Data : {all_data}")

    return {
        'TEXT': {
            'body': json.dumps(all_data)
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
