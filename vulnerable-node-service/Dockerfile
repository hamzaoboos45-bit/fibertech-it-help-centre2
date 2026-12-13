# استخدام الإصدار المصاب عمداً
FROM node:24.22.0-bookworm-slim
WORKDIR /app
COPY package*.json ./
RUN npm install
COPY . .
EXPOSE 5001
CMD ["npm", "start"]