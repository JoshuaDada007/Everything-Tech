from faulthandler import is_enabled

from selenium import webdriver
from selenium.common import NoSuchElementException, StaleElementReferenceException
from selenium.webdriver.chrome.options import Options
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC
from selenium.webdriver.common.by import By
import random

import json
import boto3

from botocore.exceptions import ClientError
from decimal import Decimal
from boto3.dynamodb.conditions import Key



chrome_options = Options()

chrome_options.add_argument("--start-maximized")
chrome_options.add_argument("--disable-notifications")

driver = webdriver.Chrome(options=chrome_options)

dynamodb = boto3.resource('dynamodb', region_name='us-east-2')

dynamodb_table = dynamodb.Table('hackathons')
count = 1

status_check_path = '/status'
employee_path = '/employee'
employees_path = '/employees'



def build_response(status_code, body):

    return {

        'statusCode': status_code,

        'headers': {
            'Content-Type': 'application/json'
        },

        'body': json.dumps(body, cls=DecimalEncoder)
    }

def get_employee(job_id):

    try:

        # Retrieve employee using partition key
        response = dynamodb_table.get_item(
            Key={'job_id': job_id}
        )

        return build_response(200, response.get('Item'))

    except ClientError as e:

        print('Error:', e)

        return build_response(400, e.response['Error']['Message'])

# ==========================================
# GET ALL EMPLOYEES
# ==========================================

def get_employees():

    try:

        # Initialize scan parameters
        # scan_params = {}

        return build_response(
            200,
            scan_dynamo_records()
        )

    except ClientError as e:

        print('Error:', e)

        return build_response(400, e.response['Error']['Message'])

# ==========================================
# SCAN DYNAMODB RECORDS
# ==========================================

def scan_dynamo_records():
    employees = []
    scan_params = {}

    while True:
        response = dynamodb_table.scan(**scan_params)

        employees.extend(response.get('Items', []))

        if 'LastEvaluatedKey' not in response:
            break

        scan_params['ExclusiveStartKey'] = response['LastEvaluatedKey']

    return {'employees': employees}

# ==========================================
# CREATE EMPLOYEE
# ==========================================

def save_employee(request_body):

    try:

        # Insert employee into DynamoDB
        dynamodb_table.put_item(Item=request_body)

        body = {
            'Operation': 'SAVE',
            'Message': 'SUCCESS',
            'Item': request_body
        }

        return build_response(200, body)

    except ClientError as e:

        print('Error:', e)

        return build_response(400, e.response['Error']['Message'])

# ==========================================
# UPDATE EMPLOYEE - ONE ATTRIBUTE AT A TIME
# ==========================================

def modify_employee(job_id, update_key, update_value):

    try:

        # Update one employee attribute
        response = dynamodb_table.update_item(

            # Identify employee using partition key
            Key={'job_id': job_id},

            # Specify the attribute to update
            UpdateExpression='SET #attribute = :value',

            # Map placeholder to actual attribute name
            ExpressionAttributeNames={
                '#attribute': update_key
            },

            # Provide the new attribute value
            ExpressionAttributeValues={
                ':value': update_value
            },

            # Return updated attributes
            ReturnValues='UPDATED_NEW'
        )

        body = {
            'Operation': 'UPDATE',
            'Message': 'SUCCESS',
            'UpdatedAttributes': response.get('Attributes', {})
        }

        return build_response(200, body)

    except ClientError as e:

        print('Error:', e)

        return build_response(400, e.response['Error']['Message'])

# ==========================================
# DELETE EMPLOYEE
# ==========================================

def delete_employee(job_id):

    try:

        response = dynamodb_table.delete_item(

            # Identify employee using partition key
            Key={'job_id': job_id},

            # Return previous employee information
            ReturnValues='ALL_OLD'
        )

        body = {
            'Operation': 'DELETE',
            'Message': 'SUCCESS',
            'Item': response.get('Attributes', {})
        }

        return build_response(200, body)

    except ClientError as e:

        print('Error:', e)

        return build_response(400, e.response['Error']['Message'])

# ==========================================
# DECIMAL ENCODER
# ==========================================

class DecimalEncoder(json.JSONEncoder):

    def default(self, obj):

        if isinstance(obj, Decimal):

            # Check if Decimal is a whole number
            if obj % 1 == 0:

                return int(obj)

            else:

                return float(obj)

        # Let the base class handle other objects
        return super(DecimalEncoder, self).default(obj)



def lambda_handler(event, context):

    # Print incoming request to CloudWatch Logs
    print('Request event:', event)

    response = None

    try:

        # Extract HTTP method and path
        http_method = event.get('httpMethod')
        path = event.get('path')

        # GET /status
        if http_method == 'GET' and path == status_check_path:

            response = build_response(200, 'Service is operational')

        # GET /employee?employeeid=123
        elif http_method == 'GET' and path == employee_path:

            job_id = event['queryStringParameters']['job_id']

            response = get_employee(job_id)

        # GET /employees
        elif http_method == 'GET' and path == employees_path:

            response = get_employees()

        # POST /employee
        elif http_method == 'POST' and path == employee_path:

            response = save_employee(json.loads(event['body']))

        # PATCH /employee
        elif http_method == 'PATCH' and path == employee_path:

            body = json.loads(event['body'])

            response = modify_employee(
                body['job_id'],
                body['updateKey'],
                body['updateValue']
            )

        # DELETE /employee
        elif http_method == 'DELETE' and path == employee_path:

            body = json.loads(event['body'])

            response = delete_employee(body['job_id'])

        # Unknown method or path
        else:

            response = build_response(404, '404 Not Found')

    except Exception as e:

        print('Error:', e)

        response = build_response(400, 'Error processing request')

    return response


event = {
                'httpMethod': 'GET',
                
                'path': '/employees'
            }
response = lambda_handler(event, None)


###################
# Hackathon Scraper
###################

try:
    my_list = []
    driver.get("https://github.com/Hack-HQ/hackhq")

    WebDriverWait(driver, 100).until(
        EC.presence_of_all_elements_located((By.TAG_NAME, 'table'))
    )

    WebDriverWait(driver, 100).until(
        EC.presence_of_all_elements_located((By.TAG_NAME, 'thead'))
    )

    rows = driver.find_elements(By.TAG_NAME, 'table')[1].find_elements(By.TAG_NAME, 'tr')

    event = {}

    for index in range(1, len(rows)):

        try:

            # Find the rows again for each iteration
            rows = driver.find_elements(By.TAG_NAME, 'table')[1].find_elements(By.TAG_NAME, 'tr')

            data = rows[index].find_elements(By.TAG_NAME, 'td')

            link = data[7].find_element(By.TAG_NAME, 'a').get_attribute('href')

            event = {
                'job_id': str(count),
                'status': data[0].text,
                'host': data[1].text,
                'hackathon': data[2].text,
                'format': data[3].text,
                'location': data[4].text,
                'prize': data[5].text,
                'url': link
            }

            my_list.append(event)
            count += 1

            print(event)

        except StaleElementReferenceException:

            print(f"Row {index} became stale. Retrying...")

            # Locate the row again
            rows = driver.find_elements(By.TAG_NAME, 'table')[1].find_elements(By.TAG_NAME, 'tr')

            data = rows[index].find_elements(By.TAG_NAME, 'td')

            link = data[7].find_element(By.TAG_NAME, 'a').get_attribute('href')

            event = {
                'job_id': str(count),
                'status': data[0].text,
                'host': data[1].text,
                'hackathon': data[2].text,
                'format': data[3].text,
                'location': data[4].text,
                'prize': data[5].text,
                'url': link
            }

            my_list.append(event)
            count += 1

            print(event)

    # for list in my_list:


    #     event = {
    #         'httpMethod': 'POST',
    #         'body': json.dumps(list),
    #         'path': '/employee'
    #     }

    #     response = lambda_handler(event, None)

except StaleElementReferenceException as e:
    print(e)