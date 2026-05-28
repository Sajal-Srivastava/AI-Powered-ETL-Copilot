FROM node:20-alpine

WORKDIR /app

RUN apk add --no-cache curl

COPY react-app/package*.json ./
RUN npm install

COPY react-app/ .

EXPOSE 5173

HEALTHCHECK --interval=30s --timeout=10s --retries=3 \
    CMD curl -f http://localhost:5173 || exit 1

CMD ["npm", "run", "dev"]
