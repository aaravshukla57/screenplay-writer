FROM node:20-alpine
WORKDIR /app
COPY package.json ./
RUN npm install --production && npm install express node-fetch
COPY . .
RUN npm run build
EXPOSE 3000
CMD ["node", "server.js"]
