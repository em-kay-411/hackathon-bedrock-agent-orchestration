import json
import boto3
from boto3.dynamodb.conditions import Key
from datetime import datetime

# Initialize DynamoDB resources
dynamodb = boto3.resource('dynamodb')
kyc_status_table = dynamodb.Table('kyc_status')
kyc_documents_table = dynamodb.Table('kyc_documents')

def get_kyc_status_by_client_id(client_id):
    response = kyc_status_table.query(
        IndexName='client_id-index',
        KeyConditionExpression=Key('client_id').eq(client_id)
    )
    return response.get('Items', [])

def get_kyc_documents_by_client_id(client_id):
    response = kyc_documents_table.query(
        IndexName='client_id-index',
        KeyConditionExpression=Key('client_id').eq(client_id)
    )
    return response.get('Items', [])

def get_kyc_updates(event):
    print("INFO : Getting client")
    parameters = event.get("parameters", {})
    client_id = next((item['value'] for item in parameters if item['name'] == 'client_id'), None)
    print(f"INFO : Client ID : {client_id}")
    if not client_id:
        return {
            'TEXT': {
                'body': {
                    'error': "Client ID is required."
                }
            }
        }

    status = get_kyc_status_by_client_id(client_id)
    if len(status) == 0:
        return {
            'TEXT': {
                'body': {
                    'error': 'Client not found'
                }
            }
        }

    kyc_status = status[0]
    response_data = {
        'overall_status': kyc_status.get('overall_status'),
        'completeness_percentage': kyc_status.get('completeness_percentage'),
        'risk_assessment_score': kyc_status.get('risk_assessment_score'),
        'compliance_rating': kyc_status.get('compliance_rating'),
        'missing_documents': kyc_status.get('missing_documents', [])
    }

    # Get documents and sort by expiry date
    documents = get_kyc_documents_by_client_id(client_id)
    for doc in documents:
        if 'expiry_date' in doc:
            try:
                doc['parsed_expiry'] = datetime.strptime(doc['expiry_date'], "%Y-%m-%d")
            except Exception as e:
                doc['parsed_expiry'] = datetime.max
        else:
            doc['parsed_expiry'] = datetime.max

    sorted_docs = sorted(documents, key=lambda x: x['parsed_expiry'])
    top_docs = [{'document_type': doc.get('document_type')} for doc in sorted_docs[:2]]

    response_data['expiring_documents'] = top_docs

    return {
        'TEXT': {
            'body': json.dumps(response_data)
        }
    }

def lambda_handler(event, context):
    print("Request received", event)
    try:
        response = get_kyc_updates(event)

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
