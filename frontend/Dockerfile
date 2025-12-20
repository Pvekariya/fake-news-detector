# Frontend Dockerfile for fake-news-detector

FROM node:20-alpine

WORKDIR /app

COPY package.json ./
COPY vite.config.js ./
COPY tailwind.config.js ./
COPY postcss.config.cjs ./
COPY src ./src

RUN npm install

EXPOSE 5173

CMD ["npm", "run", "dev", "--", "--host", "0.0.0.0"]
