FROM python:3.12-slim AS wheels
RUN apt-get update && apt-get install -y --no-install-recommends build-essential pkg-config default-libmysqlclient-dev
COPY requirements /requirements
RUN pip wheel --wheel-dir /wheels -c /requirements/dev.lock -r /requirements/dev.txt

FROM python:3.12-slim
ENV PYTHONDONTWRITEBYTECODE=1 PYTHONUNBUFFERED=1
RUN apt-get update && apt-get install -y --no-install-recommends libmariadb3 mariadb-client && apt-get clean
COPY --from=wheels /wheels /wheels
RUN pip install --no-index /wheels/*.whl && pip check
WORKDIR /app
COPY . .
CMD ["python", "manage.py", "runserver", "0.0.0.0:8000"]
