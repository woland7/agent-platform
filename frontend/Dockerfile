FROM node:22-bookworm-slim

WORKDIR /app/frontend

COPY frontend/package.json frontend/package-lock.json* ./
RUN if [ -f package-lock.json ]; then npm ci; else npm install; fi

COPY frontend /app/frontend

CMD ["npm", "run", "dev", "--", "--host", "0.0.0.0", "--port", "5173"]
