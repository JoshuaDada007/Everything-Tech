FROM public.ecr.aws/lambda/python:3.12

# Install Chrome dependencies
RUN dnf install -y \
    atk cups-libs gtk3 libXcomposite libXdamage \
    libXrandr libgbm libxkbcommon alsa-lib nss \
    nspr pango unzip \
    && dnf clean all

# Download Chrome and ChromeDriver
RUN curl -sS https://googlechromelabs.github.io/chrome-for-testing/last-known-good-versions-with-downloads.json \
    -o /tmp/chrome.json \
    && CHROME_URL=$(python -c "import json; print(next(x['url'] for x in json.load(open('/tmp/chrome.json'))['channels']['Stable']['downloads']['chrome'] if x['platform'] == 'linux64'))") \
    && DRIVER_URL=$(python -c "import json; print(next(x['url'] for x in json.load(open('/tmp/chrome.json'))['channels']['Stable']['downloads']['chromedriver'] if x['platform'] == 'linux64'))") \
    && curl -Lo /tmp/chrome.zip "$CHROME_URL" \
    && curl -Lo /tmp/chromedriver.zip "$DRIVER_URL" \
    && unzip -q /tmp/chrome.zip -d /opt/ \
    && unzip -q /tmp/chromedriver.zip -d /opt/ \
    && mv /opt/chrome-linux64 /opt/chrome \
    && mv /opt/chromedriver-linux64 /opt/chromedriver \
    && chmod +x /opt/chrome/chrome /opt/chromedriver/chromedriver \
    && rm -f /tmp/chrome.json /tmp/chrome.zip /tmp/chromedriver.zip

COPY requirements.txt ${LAMBDA_TASK_ROOT}

RUN pip install --no-cache-dir -r requirements.txt

COPY tech_jobs.py lambda_function.py ${LAMBDA_TASK_ROOT}

CMD ["lambda_function.lambda_handler"]