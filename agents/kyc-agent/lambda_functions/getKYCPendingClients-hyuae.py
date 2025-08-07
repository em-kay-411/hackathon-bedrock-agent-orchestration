import json
import boto3
from datetime import datetime

# Initialize DynamoDB resources
dynamodb = boto3.resource('dynamodb')
kyc_status_table = dynamodb.Table('kyc_status')

def get_all_in_progress_clients():
    # This assumes 'overall_status' is a key in a GSI or can be scanned
    response = kyc_status_table.scan()
    all_clients = response.get('Items', [])

    in_progress_clients = []
    for client in all_clients:
        if client.get('overall_status') == 'in_progress':
            schedule_str = client.get('next_review_schedule')
            try:
                schedule_date = datetime.strptime(schedule_str, "%Y-%m-%d") if schedule_str else datetime.max
            except Exception:
                schedule_date = datetime.max
            client['parsed_schedule'] = schedule_date
            in_progress_clients.append(client)

    sorted_clients = sorted(in_progress_clients, key=lambda x: x['parsed_schedule'])
    return sorted_clients

def get_in_progress_kyc_updates(event):
    print("INFO : Getting in-progress clients with upcoming review schedule")

    sorted_clients = get_all_in_progress_clients()
    response_data = [
        {
            'client_id': client.get('client_id'),
            'overall_status': client.get('overall_status'),
            'next_review_schedule': client.get('next_review_schedule')
        }
        for client in sorted_clients[:5]  # return top 5 closest upcoming reviews
    ]

    return {
        'TEXT': {
            'body': json.dumps(response_data)
        }
    }

def lambda_handler(event, context):
    print("Request received", event)
    try:
        response = get_in_progress_kyc_updates(event)

        function_response = {
            'actionGroup': event['actionGroup'],
            'function': event['function'],
            'functionResponse': {
                'responseBody': response
            },
        }

        return {
            'messageVersion': '1.0',
            'response': function_response
        }

    except Exception as e:
        print(f"ERROR : {str(e)}")
        response_body = {
            'TEXT': {
                'body': f'Error: {str(e)}'
            }
        }
        return {
            'messageVersion': '1.0',
            'response': {
                'actionGroup': event['actionGroup'],
                'function': event['function'],
                'functionResponse': {
                    'responseBody': response_body
                },
            }
        }
