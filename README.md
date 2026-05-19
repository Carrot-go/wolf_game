# Werewolf Multi-Agent Arena

一个多智能体狼人杀推演项目，用于实验不完全信息博弈中的角色协作、欺骗、发言、投票和胜负判定。

## Features

- 多角色 Agent：狼人、村民、预言家、女巫、猎人、守卫
- 信息隔离：`GameState` 保存完整真相，Agent 只能访问自己的 `VisibleState`
- 双模式 Agent：规则策略 Agent 和 LLM Agent
- 实时观战：FastAPI WebSocket 后端 + React/Vite 前端
- 结构化事件日志：记录夜晚行动、发言、投票、死亡和胜负结果
- 单元测试：覆盖角色阵营、胜负规则和可见状态隔离

## Project Structure

```text
backend/
  agents/      Agent 接口、规则 Agent、LLM Agent
  engine/      游戏状态、阶段推进、规则判定、角色定义
  server/      FastAPI + WebSocket 观战服务
  utils/       日志、配置和编码工具
frontend/
  src/         React 观战界面
tests/         后端规则与状态测试
```

## Setup

```bash
pip install -r requirements.txt
cd frontend
npm install
```

如果使用 LLM 模式，复制 `.env.example` 为 `.env` 并填入：

```text
DEEPSEEK_API_KEY=your_api_key_here
```

## Run

命令行运行一局规则 Agent：

```bash
python -m backend.main
```

命令行运行 LLM Agent：

```bash
python -m backend.main --llm
```

启动观战服务：

```bash
cd frontend
npm run build
cd ..
python -m backend.server.server
```

然后打开 `http://localhost:8000`。

## Test

```bash
pytest
```

## Roadmap

- 完整实现猎人开枪、平票处理、死亡类型等规则细节
- 引入长期记忆、反思和结构化 JSON 决策
- 增加 tournament runner 和胜率、投票准确率、非法输出率等评测指标
- 将前端升级为 Agent observability dashboard
