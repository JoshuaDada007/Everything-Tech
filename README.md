# Everything-Tech

Everything-Tech is a tech opportunity discovery app for jobs, events, and hackathons. Its intended flow combines a React frontend, Python/Selenium scrapers, AWS Lambda, API Gateway, DynamoDB, and static delivery through S3 and CloudFront.

> **Repository state:** This checkout currently contains the architecture diagram and Python scraper/handler files. The React frontend source, Dockerfile, and `requirements.txt` are still in the earlier `AWS Lambda` project folder and are not yet part of this repository. The frontend and container instructions below describe the complete project and become runnable here after those files are copied in.

## Architecture

![Everything-Tech AWS architecture](<Serverless Model copy.png>)

1. A developer packages the jobs scraper and its dependencies into a Docker image.
2. The image is pushed to Amazon ECR and used by AWS Lambda.
3. EventBridge Scheduler can invoke the scraper on a recurring schedule.
4. Scrapers collect listings and save records in DynamoDB.
5. API Gateway exposes the jobs, events, and hackathons data to the frontend.
6. The React app is built into static files, stored in S3, and delivered through CloudFront.
7. IAM controls access between services; CloudWatch stores Lambda logs.
8. Route 53 and an ACM certificate can connect a custom domain to CloudFront.

AWS resources are configured in the AWS account rather than provisioned by this repository. Account IDs, resource names, schedules, IAM policies, API mappings, bucket names, and distribution IDs are account-specific.

## Project structure

```text
.
├── README.md
├── Serverless Model copy.png
├── lambda_function.py       # Jobs Lambda handler
├── tech_jobs.py             # Containerized jobs scraper
├── hackathons.py            # Standalone/prototype hackathon scraper and CRUD handler
└── tech-events.py           # Standalone/prototype event scraper and CRUD handler
```

The current jobs Lambda container is defined by a Dockerfile and dependencies file in the earlier `AWS Lambda` project. That Dockerfile copies only `tech_jobs.py` and `lambda_function.py`. The event and hackathon scripts are separate prototypes; they are not included in the jobs container and their employee-style CRUD routes need to match the deployed API Gateway integration before being treated as the production implementation.

## Frontend

The React app uses React Router, Axios, and Lucide icons. It includes:

- **Jobs:** search, education/job-type/season filters, and pagination.
- **Events:** search and date sorting.
- **Hackathons:** search, format filter, and status filter.
- Responsive layouts, light/dark mode, brass-key branding, and loading indicators.

The frontend source is currently under `AWS Lambda/everything-tech/`. Copy that directory into this repository before running these commands.

### Run locally

Requirements: Node.js and npm.

```bash
cd everything-tech
npm ci
npm start
```

Open <http://localhost:3000>. The pages call the API Gateway endpoints currently configured in `src/pages/Jobs.js`, `src/pages/Events.js`, and `src/pages/Hackathons.js`.

Create a production build with:

```bash
npm run build
```

The generated static site is written to `everything-tech/build/`.

### Publish the frontend

1. Upload the contents of `everything-tech/build/` to the frontend S3 bucket.
2. Invalidate the CloudFront distribution so it serves the new assets.
3. Set `index.html` as the CloudFront default root object. For React Router paths such as `/jobs` and `/events`, configure 403/404 responses to serve `/index.html` with a 200 response so direct navigation and refresh work.
4. For a custom domain, point Route 53 records at CloudFront and attach an ACM certificate issued in `us-east-1`.

## Jobs scraper Lambda

The containerized backend uses Python 3.12, Selenium, headless Chrome, and ChromeDriver. `lambda_function.py` calls `scrape_tech_jobs()` from `tech_jobs.py`. The scraper reads summer internship, off-cycle/co-op, and new-grad listings from public GitHub tables and writes them to the `tech-jobs` DynamoDB table in `us-east-2`.

After collecting listings, the scraper clears the current table and batch-writes the new data. If no listings are collected, it raises an error before clearing the table. A write failure after clearing could leave a partial refresh.

### Build and publish the container

Run these commands from the directory containing `Dockerfile`, `requirements.txt`, `tech_jobs.py`, and `lambda_function.py`. Replace the placeholders with the AWS account and ECR repository values. The example targets `linux/amd64`; match the architecture configured for the Lambda function.

```bash
docker build --platform linux/amd64 -t everything-tech-jobs .
aws ecr get-login-password --region us-east-2 \
  | docker login --username AWS --password-stdin ACCOUNT_ID.dkr.ecr.us-east-2.amazonaws.com
docker tag everything-tech-jobs:latest ACCOUNT_ID.dkr.ecr.us-east-2.amazonaws.com/ECR_REPOSITORY:latest
docker push ACCOUNT_ID.dkr.ecr.us-east-2.amazonaws.com/ECR_REPOSITORY:latest
```

Then update the Lambda function to use the pushed image. Give the function enough memory and timeout for Chrome and the scrape. EventBridge Scheduler can invoke the function on the desired schedule.

## APIs and data

The frontend currently calls these API Gateway stage URLs:

| Page | Endpoint | Expected response |
|---|---|---|
| Jobs | `https://0a5gd5xq95.execute-api.us-east-2.amazonaws.com/prod/jobs` | `employees` array; also handles an API Gateway `body` JSON string |
| Events | `https://i90yc7ftvj.execute-api.us-east-2.amazonaws.com/prod/events` | `events` array |
| Hackathons | `https://r9m20sw4z1.execute-api.us-east-2.amazonaws.com/prod/hackathons` | `hackathons` array |

The endpoint URLs are currently hard-coded in the frontend page files. Update them there if the API Gateway stages or URLs change. Confirm that each deployed API returns the array name expected by its page.

The Python sources reference these DynamoDB tables, using `job_id` as the partition key:

| Table | Record types |
|---|---|
| `tech-jobs` | Internships, co-ops/off-cycle roles, and new-grad jobs |
| `tech-events` | Technology conferences and events |
| `hackathons` | Hackathon listings |

Job items include company, role, location, education, job type, season, date, and URL. Event items include date, details, and URL. Hackathon items include status, host, name, format, location, prize, and URL.

## IAM and operations

Use IAM roles with only the permissions each service needs. The jobs Lambda needs access to the `tech-jobs` table and CloudWatch Logs. EventBridge Scheduler needs permission to invoke the Lambda. API Gateway integrations need permission to invoke their handlers, and CloudFront needs access to the S3 origin.

Use CloudWatch Logs to investigate scraper runs and errors. Do not put AWS access keys in source files or container images; use Lambda execution roles in AWS and local AWS profiles for development.

## Other project files

- `tech-events.py` and `hackathons.py` are standalone/prototype implementations. They initialize Selenium at module scope and contain older `/employee` and `/employees` CRUD paths.
- `scraper.py` in the earlier project is a Django-based internship scraper and is not used by the jobs Lambda container.
- The React test file currently contains the Create React App starter assertion and should be replaced with project-specific tests.
