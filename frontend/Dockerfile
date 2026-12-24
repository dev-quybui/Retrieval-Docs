FROM node:20-alpine

WORKDIR /app

# Cài pnpm (dùng corepack có sẵn trong Node 20)
RUN corepack enable && corepack prepare pnpm@latest --activate

# Copy file lock và package trước để tận dụng cache layer
COPY package.json pnpm-lock.yaml pnpm-workspace.yaml ./
RUN pnpm install --frozen-lockfile

# Copy toàn bộ source
COPY . .

# Truyền biến môi trường lúc build
ARG NEXT_PUBLIC_API_URL=http://localhost:8000/api
ENV NEXT_PUBLIC_API_URL=$NEXT_PUBLIC_API_URL

# Build Next.js
RUN pnpm run build

EXPOSE 3000

CMD ["pnpm", "start"]
