# ============================================================
# 前端 Dockerfile - 高中信息技术智能辅导系统
# 多阶段构建：Node.js 构建 → Nginx 部署
# ============================================================

# ---- 阶段1：构建 ----
FROM node:20-alpine AS builder

WORKDIR /app

# 复制依赖文件
COPY package.json package-lock.json* ./

# 安装依赖
RUN npm install

# 复制源代码
COPY . .

# 构建生产版本（跳过 TypeScript 类型检查，直接用 vite build）
RUN npx vite build

# ---- 阶段2：部署 ----
FROM nginx:alpine

# 复制构建产物
COPY --from=builder /app/dist /usr/share/nginx/html

# 复制 Nginx 配置
COPY nginx.conf /etc/nginx/conf.d/default.conf

# 暴露端口
EXPOSE 80

CMD ["nginx", "-g", "daemon off;"]
