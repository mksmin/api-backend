FROM python:3.13-slim
LABEL authors="mks_min"

RUN --mount=type=cache,target=/root/.cache/pip \
    pip install poetry && poetry config virtualenvs.create false

WORKDIR /backend

COPY poetry.lock pyproject.toml ./
RUN --mount=type=cache,target=/root/.cache/pypoetry,sharing=locked \
    poetry install --no-root --only main

COPY ./app ./app

CMD ["poetry", "run", "python", "app/run.py"]
