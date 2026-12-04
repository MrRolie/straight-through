FROM python:3.12-slim@sha256:2f17fc044b579bab302c2e8054d3a686e2cb9a83de48e70534b94cd8ebbe06a9
RUN pip install --no-cache-dir "psycopg[binary]==3.2.13" "psycopg-binary==3.2.13" "typing_extensions==4.16.0" && pip freeze > /requirements.lock
WORKDIR /app
COPY desk.py calc.py statutes.py termination.py termination_statement.py election.py readings.py recompute.py second.py straight.py printed.py verify_call.py member_status.py ./
ENV PYTHONDONTWRITEBYTECODE=1
CMD ["python", "-u", "desk.py"]
