FROM python:3.8-slim

WORKDIR /app

COPY requirements.txt /app/requirements.txt
RUN pip install --no-cache-dir -r requirements.txt

COPY . /app

# build:
# docker build -t "svfn/coss-spy:0.0.x" ./crawling/
# docker push "svfn/coss-spy:0.0.x"

CMD ["python", "main.py"]
