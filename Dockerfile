FROM python:3.13-alpine
RUN apk add --no-cache nginx
WORKDIR /app
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt
COPY bible-podcast.py reading_plan.json ./
COPY docker/nginx.conf /etc/nginx/http.d/default.conf
COPY docker/index.html /srv/podcast/index.html
ENV OUTPUT_DIR=/srv/podcast PYTHONUNBUFFERED=1
EXPOSE 80
CMD ["sh", "-c", "python bible-podcast.py --loop & exec nginx -g 'daemon off;'"]
