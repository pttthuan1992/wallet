FROM node:20-alpine
WORKDIR /app
COPY package*.json ./
RUN npm ci
COPY . .
RUN npm run build
# ponytail: vite preview handles BrowserRouter fallback; swap to nginx if serving real traffic
CMD ["npx", "vite", "preview", "--host", "0.0.0.0", "--port", "4173"]
