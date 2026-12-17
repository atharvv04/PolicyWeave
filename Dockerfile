FROM python:3.13-slim
ENV PYTHONDONTWRITEBYTECODE=1 PYTHONUNBUFFERED=1 HOME=/home/user
WORKDIR /build
COPY pyproject.toml README.md LICENSE* NOTICE* ./
COPY policyweave/ ./policyweave/
RUN python -m pip install --no-cache-dir . gunicorn==27.0.1 packaging==26.3 \
    && python -m pip check \
    && useradd --create-home --uid 1000 user
USER user
WORKDIR /home/user
EXPOSE 7860
CMD ["sh", "-c", "exec gunicorn --bind \"0.0.0.0:${PORT:-7860}\" --workers 2 --timeout 20 --limit-request-line 2048 policyweave.demo:app"]
