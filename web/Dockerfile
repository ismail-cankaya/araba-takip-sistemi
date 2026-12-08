FROM node:24-alpine AS kurulum
WORKDIR /app
COPY package.json package-lock.json ./
RUN npm ci

FROM node:24-alpine AS derleme
WORKDIR /app
COPY --from=kurulum /app/node_modules ./node_modules
COPY . .
ENV NEXT_TELEMETRY_DISABLED=1
RUN npm run build

FROM node:24-alpine
WORKDIR /app
ENV NODE_ENV=production NEXT_TELEMETRY_DISABLED=1 TZ=Europe/Istanbul PORT=3000 HOSTNAME=0.0.0.0
COPY --from=derleme /app/.next/standalone ./
COPY --from=derleme /app/.next/static ./.next/static
COPY --from=derleme /app/public ./public
EXPOSE 3000
CMD ["node", "server.js"]
