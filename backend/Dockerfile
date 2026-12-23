# ---- build stage ----
FROM node:22-alpine AS build
WORKDIR /srv
COPY package*.json ./
RUN npm install
COPY tsconfig.json nest-cli.json ./
COPY src ./src
RUN npm run build

# ---- runtime stage ----
FROM node:22-alpine
WORKDIR /srv
ENV NODE_ENV=production
COPY package*.json ./
RUN npm install --omit=dev && npm cache clean --force
COPY --from=build /srv/dist ./dist

RUN apk add --no-cache curl
EXPOSE 3001

HEALTHCHECK --interval=20s --timeout=5s --start-period=30s --retries=5 \
  CMD curl -fsS http://localhost:3001/api/health || exit 1

CMD ["node", "dist/main.js"]
