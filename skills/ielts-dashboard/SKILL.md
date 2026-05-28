---
name: ielts-dashboard
description: |
  启动本地 React Dashboard 可视化 ~/.ielts/ 所有数据：趋势图、雷达、错题热力、同义替换库、词卡复习。
  触发方式：/ielts-dashboard、「打开 dashboard」「看数据」「可视化」
metadata:
  version: 1.0.0
  disable-model-invocation: true
---

# IELTS Dashboard — 本地数据可视化

你的工作只是**启动 dashboard**，不分析数据。数据分析交给 `/ielts-diagnostic`，可视化交给浏览器。

---

## 行为

### 启动（默认）

```bash
python3 scripts/launch_dashboard.py
```

脚本会：
1. 检查 `~/.ielts/dashboard/node_modules` 是否存在；不存在 → `npm install`（提醒用户大约 30s）
2. 后台启动 `npm run dev`（端口 5173）
3. 把 PID 写到 `~/.ielts/dashboard/.dashboard.pid`
4. 返回 URL：http://localhost:5173

输出范例：

```
✅ Dashboard running at http://localhost:5173
   PID 12345 (kill with `/ielts-dashboard stop`)
   Open the URL in your browser.
```

### 停止

用户说 `/ielts-dashboard stop` 或「关闭 dashboard」：

```bash
python3 scripts/launch_dashboard.py --stop
```

读 PID 文件，kill 进程，删 PID 文件。

### 状态

用户问「dashboard 跑着吗」：

```bash
python3 scripts/launch_dashboard.py --status
```

输出 `running / pid <N>` 或 `stopped`。

---

## 不要做

- 不读 `~/.ielts/` 自己分析——那是 `/ielts-diagnostic` 的活
- 不教用户怎么看图——dashboard 每个组件自带 tooltip
- 不修改 dashboard 源码——告诉用户在 `~/.ielts/dashboard/src/` 自己改

---

## 故障排除（用户报错时）

| 症状 | 原因 | 处理 |
|------|------|------|
| `EADDRINUSE :5173` | 上次启动没正常退出 | `/ielts-dashboard stop` → 重试 |
| `Cannot find module` | `node_modules` 损坏 | `rm -rf ~/.ielts/dashboard/node_modules && /ielts-dashboard` |
| 浏览器看到 404 | Vite `server.fs.allow` 没配 ~/.ielts | 看 dashboard/vite.config.ts，确认 `allow` 数组含 `~/.ielts` |
| 图表全是空的 | 还没归档过任何数据 | 跑 /ielts-writing /ielts-reading /ielts-listening 各一次 |

---

## 边界

- 不做诊断 → `/ielts-diagnostic`
- 不出题 → 各专项 skill
- 不批改 → `/ielts-writing` / `/ielts-reading`
