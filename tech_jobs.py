from selenium import webdriver
from selenium.common import NoSuchElementException
from selenium.webdriver.chrome.options import Options
from selenium.webdriver.chrome.service import Service
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC
from selenium.webdriver.common.by import By

import boto3
import tempfile

# ==========================================
# DYNAMODB CONFIGURATION
# ==========================================

dynamodb = boto3.resource(
    'dynamodb',
    region_name='us-east-2'
)

dynamodb_table = dynamodb.Table('tech-jobs')


# ==========================================
# CLEAR DYNAMODB TABLE
# ==========================================

def clear_table():

    print("Clearing existing tech jobs...")

    scan_params = {
        'ProjectionExpression': 'job_id'
    }

    deleted_count = 0

    while True:
        response = dynamodb_table.scan(**scan_params)

        with dynamodb_table.batch_writer() as batch:
            for item in response.get('Items', []):
                batch.delete_item(
                    Key={'job_id': item['job_id']}
                )
                deleted_count += 1

        if 'LastEvaluatedKey' not in response:
            break

        scan_params['ExclusiveStartKey'] = response['LastEvaluatedKey']

    print(f"Successfully deleted {deleted_count} existing jobs.")


# ==========================================
# SCRAPE TECH JOBS
# ==========================================

def scrape_tech_jobs():

    chrome_options = Options()

    chrome_options.binary_location = "/opt/chrome/chrome"

    chrome_options.add_argument("--headless=new")
    chrome_options.add_argument("--no-sandbox")
    chrome_options.add_argument("--disable-dev-shm-usage")
    chrome_options.add_argument("--disable-notifications")
    chrome_options.add_argument("--disable-gpu")
    chrome_options.add_argument("--window-size=1920,1080")

    # Lambda-specific Chrome configuration
    chrome_options.add_argument("--single-process")
    chrome_options.add_argument("--no-zygote")
    chrome_options.add_argument(
        f"--user-data-dir={tempfile.mkdtemp(prefix='chrome-')}"
    )

    service = Service("/opt/chromedriver/chromedriver")

    driver = webdriver.Chrome(
        service=service,
        options=chrome_options
    )

    count = 1
    all_listings = []

    try:

        # ==========================================
        # SUMMER INTERNSHIP SCRAPER
        # ==========================================

        driver.get(
            "https://github.com/aprameyak/2027-tech-jobs/blob/main/SUMMER.md"
        )

        print("Chrome launched successfully!")
        print("Page title:", driver.title)

        WebDriverWait(driver, 100).until(
            EC.presence_of_all_elements_located(
                (By.TAG_NAME, "table")
            )
        )

        table = driver.find_element(By.TAG_NAME, "table")
        t_body = table.find_element(By.TAG_NAME, "tbody")
        rows = t_body.find_elements(By.TAG_NAME, 'tr')

        print("This is the length of rows")
        print("#####################")
        print(len(rows))

        for row in rows:

            if count >= 1500:
                break

            data = row.find_elements(By.TAG_NAME, "td")

            link = data[4].find_element(
                By.TAG_NAME, 'a'
            ).get_attribute("href")

            posting = {
                'job_id': str(count),
                'job_type': 'Summer 2027 Internships',
                'company': data[0].text,
                'role': data[1].text,
                'location': data[2].text,
                'education': data[3].text,
                'url': link,
                'date': data[5].text
            }

            all_listings.append(posting)

            print(posting)

            count += 1

        print("This is the length of summer listings")
        print(len(all_listings))

        # ==========================================
        # CO-OP SCRAPER
        # ==========================================

        driver.get(
            "https://github.com/aprameyak/2027-tech-jobs/blob/main/OFFCYCLE.md"
        )

        WebDriverWait(driver, 100).until(
            EC.presence_of_all_elements_located(
                (By.TAG_NAME, 'table')
            )
        )

        element = driver.find_element(By.TAG_NAME, "table")
        body = driver.find_element(By.TAG_NAME, 'tbody')
        rows = body.find_elements(By.TAG_NAME, 'tr')

        print("This is the length of offcycle job roles")
        print(len(rows))

        for row in rows:

            if count >= 2000:
                break

            data = row.find_elements(By.TAG_NAME, "td")

            link = data[5].find_element(
                By.TAG_NAME, 'a'
            ).get_attribute("href")

            postings = {
                'job_id': str(count),
                'job_type': 'Internships / Co-ops',
                'company': data[0].text,
                'role': data[1].text,
                'location': data[2].text,
                'season': data[3].text,
                'education': data[4].text,
                'date': data[6].text,
                'url': link
            }

            all_listings.append(postings)

            count += 1

            print(postings)

        # ==========================================
        # NEW GRAD SCRAPER
        # ==========================================

        driver.get(
            "https://github.com/aprameyak/2027-tech-jobs/blob/main/NEWGRAD.md"
        )

        WebDriverWait(driver, 100).until(
            EC.presence_of_all_elements_located(
                (By.TAG_NAME, 'table')
            )
        )

        element = driver.find_element(By.TAG_NAME, "table")
        body = driver.find_element(By.TAG_NAME, 'tbody')
        rows = body.find_elements(By.TAG_NAME, 'tr')

        print("This is the length of newgrad job roles")
        print(len(rows))

        for row in rows:

            if count >= 2500:
                break

            data = row.find_elements(By.TAG_NAME, "td")

            link = data[5].find_element(
                By.TAG_NAME, 'a'
            ).get_attribute("href")

            postings = {
                'job_id': str(count),
                'job_type': 'New Grad',
                'company': data[0].text,
                'role': data[1].text,
                'location': data[2].text,
                'season': data[3].text,
                'education': data[4].text,
                'date': data[6].text,
                'url': link
            }

            all_listings.append(postings)

            count += 1

            print(postings)

        # ==========================================
        # REFRESH DYNAMODB
        # ==========================================

        if not all_listings:
            raise Exception(
                "No job listings were scraped. Existing table preserved."
            )

        print("Total listings scraped:", len(all_listings))

        clear_table()

        with dynamodb_table.batch_writer() as batch:

            for job in all_listings:
                batch.put_item(Item=job)

        print("Successfully saved all new tech jobs.")

        return {
            'statusCode': 200,
            'message': 'Tech jobs refreshed successfully',
            'total_jobs': len(all_listings)
        }

    finally:
        driver.quit()