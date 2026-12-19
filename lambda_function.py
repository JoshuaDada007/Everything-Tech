from tech_jobs import scrape_tech_jobs

def lambda_handler(event, context):
    print("Starting tech jobs scraper...")

    try:
        result = scrape_tech_jobs()
        print(result)
        return result

    except Exception as e:
        print("Scraper failed:", e)
        raise