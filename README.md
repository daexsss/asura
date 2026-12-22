# ASURA — AI 驾驶搭档

**第一阶段：人格与环境感知智能核心**

ASURA 是一个车载 AI 搭档，拥有稳定的人格和智能的环境感知能力。与传统的语音助手或聊天机器人不同，ASURA 是一个专业的驾驶环境专家，只在需要时发言，智能地使用数据，并保持清晰的边界。

## 🎯 第一阶段目标

本阶段验证一个核心假设：

> **一个拥有稳定人格的 AI，能否利用有限但真实的环境数据，理解当前情境，做出有价值的判断，并主动产生具有吸引力的表达？**

我们不是在构建：
- 完整的车载产品
- 语音系统
- 导航助手
- 通用聊天机器人

我们正在验证：
1. **稳定、鲜明的人格**，能够适应各种输入
2. **可靠的环境数据获取**，来自外部 API
3. **环境变化检测**与情境分析能力
4. **基于事件的主动发言**机制
5. **智能数据综合**（而非简单播报）

---

## ✅ 包含内容

### 核心能力
- **人格系统**：冷静、战术型、专业的 AI，具有稳定边界
- **环境感知**：天气、天文（日落/暮光）、空气质量、位置
- **事件检测**：6 种事件类型（日落、降水、能见度、AQI、温度、用户情绪）
- **主动沟通**：基于事件决定何时发言
- **用户对话**：处理关于驾驶环境的查询
- **数据智能**：组合环境因素，而非简单播报数字

### 交互界面
- **CLI**：交互式命令行聊天（`poetry run asura chat`）
- **HTTP API**：FastAPI 端点用于集成
- **纯文本**：所有输入/输出都是文字（第一阶段不包含语音）

### 技术组件
- **天气 Provider**：彩云天气 API 集成 + Mock 备选
- **天文计算器**：太阳位置、暮光计算
- **事件引擎**：确定性 Python 规则进行事件检测
- **LangGraph Agents**：事件 Agent（主动）+ 对话 Agent（响应）
- **输出守卫**：验证响应的准确性和安全性
- **存储**：SQLite 用于事件和对话

---

## ❌ 不包含内容

第一阶段明确排除：
- ❌ 语音（ASR/TTS）
- ❌ 音频处理
- ❌ Live2D 或视觉形象
- ❌ Android/iOS 应用
- ❌ 车辆集成（OBD/CAN）
- ❌ 摄像头/传感器
- ❌ 导航/地图
- ❌ 音乐播放
- ❌ 生活服务（外卖等）
- ❌ 新闻/娱乐

---

## 🚀 安装

### 前置要求
- Python 3.11+
- Poetry（Python 包管理器）

### 安装步骤

```bash
# 克隆仓库
cd /home/finn/futureready/asura

# 安装系统依赖（Ubuntu/Debian）
sudo apt-get install python3-dev build-essential

# 安装 Python 依赖
poetry install

# 复制环境变量模板
cp .env.example .env

# 编辑 .env 文件配置 API 密钥（或使用 mock 模式）
nano .env

# 初始化数据库
poetry run asura init
```

---

## ⚙️ 配置

编辑 `.env` 文件：

```bash
# LLM 配置（OpenAI 兼容）
LLM_BASE_URL=https://api.deepseek.com/v1
LLM_API_KEY=你的_api_密钥
LLM_MODEL=deepseek-chat
LLM_TEMPERATURE=0.7

# 彩云天气 API（可选 - 回退到 mock）
CAIYUN_API_TOKEN=你的_彩云_token

# 位置（默认：北京）
DEFAULT_LATITUDE=39.9042
DEFAULT_LONGITUDE=116.4074
DEFAULT_COORDINATE_SYSTEM=GCJ02
DEFAULT_TIMEZONE=Asia/Shanghai

# 环境
ENVIRONMENT=development
USE_MOCK_PROVIDERS=true  # 设为 false 使用真实 API
```

### 无需 API 密钥运行

ASURA 可以在 **mock 模式**下运行，无需任何 API 密钥：
- Mock 天气 provider 生成真实的测试数据
- Mock 位置 provider 使用配置的坐标
- 适合开发和测试

在 `.env` 中设置 `USE_MOCK_PROVIDERS=true` 即可启用 mock 模式。

---

## 📖 使用方法

### CLI - 交互式聊天

```bash
poetry run asura chat
```

**聊天中的命令：**
- `/env` - 显示当前环境
- `/exit` - 退出聊天
- `/help` - 显示帮助

**对话示例：**
```
You: 现在外面冷不冷？
ASURA: 现在8度左右。如果需要开窗通风，建议做好准备。

You: 帮我点杯奶茶
ASURA: 你认真的吗？我是专业级车载智能系统，不是你的外卖员。

You: 还有多久天黑？
ASURA: 还有十分钟日落，完全天黑大约还需要二十分钟。如果要开车灯，现在就可以考虑了。
```

### CLI - 其他命令

```bash
# 显示当前环境
poetry run asura environment

# 显示系统状态
poetry run asura status

# 启动 API 服务器
poetry run asura serve --host 0.0.0.0 --port 8000
```

### HTTP API

启动服务器：
```bash
poetry run asura serve
```

**API 端点：**

```bash
# 健康检查
curl http://localhost:8000/health

# 与 ASURA 对话
curl -X POST http://localhost:8000/v1/chat \
  -H "Content-Type: application/json" \
  -d '{
    "session_id": "demo",
    "text": "现在外面什么情况？"
  }'

# 获取当前环境
curl http://localhost:8000/v1/environment/current

# 刷新环境数据
curl -X POST http://localhost:8000/v1/environment/refresh

# 触发事件检测
curl -X POST http://localhost:8000/v1/events/ingest

# 获取事件历史
curl http://localhost:8000/v1/events/history?limit=10
```

---

## 🏗️ 架构

### 组件概览

```
┌─────────────────────────────────────────────────────────┐
│                   用户界面层                             │
│         CLI (Click + Rich)    API (FastAPI)              │
└───────────────────┬─────────────────────────────────────┘
                    │
┌───────────────────▼─────────────────────────────────────┐
│              对话服务 (Conversation Service)              │
│              主要业务逻辑协调器                           │
└─────┬──────────────────────────────────────┬────────────┘
      │                                      │
┌─────▼──────────────┐            ┌─────────▼─────────────┐
│   环境系统         │            │    Agent 系统         │
│  - 收集器          │            │  - 事件 Agent         │
│  - 上下文          │            │  - 对话 Agent         │
│  - Providers       │            │  - 输出守卫           │
│    * 天气          │            │  - LLM 客户端         │
│    * 天文          │            └───────────────────────┘
│    * 位置          │
│    * 时钟          │
└─────┬──────────────┘
      │
┌─────▼──────────────┐
│   事件引擎         │
│  - 检测器          │
│  - 规则            │
│  - 冷却            │
│  - 策略            │
│  - 调度器          │
└────────────────────┘
```

### 关键设计原则

1. **确定性事件检测**：事件引擎使用纯 Python 规则，不使用 LLM
2. **人格在提示词中**：核心人格定义在结构化提示中
3. **数据智能**：Agents 有意义地组合数据，而非简单播报
4. **清晰边界**：输出守卫防止编造和范围违规
5. **Provider 模式**：易于添加新数据源而不改变核心逻辑

---

## 🧠 核心概念

### 1. 人格系统

ASURA 的人格定义在 `src/asura/config/persona.yaml` 和提示词模板中：

**核心特征：**
- 冷静、专业、战术型
- 对专业知识略带傲慢
- 偶尔讽刺
- 有保护欲但不讨好
- 独立思考者

**边界：**
- 拒绝范围外请求（外卖、音乐、娱乐）
- 承认局限性（无车辆数据访问权限）
- 将情绪重定向到安全关注
- 从不编造能力

### 2. 事件引擎（确定性）

事件引擎是纯 Python 逻辑：

1. **检测事件**：分析环境变化
2. **应用规则**：检查阈值、冷却、数据新鲜度
3. **决定干预**：SAY、QUEUE 或 IGNORE
4. **从不使用 LLM**：这是有意的 - 规则是确定性的

**6 种事件类型：**
- E01：日落和暮光变化
- E02：降水变化
- E03：能见度变化
- E04：空气质量变化
- E05：温度变化
- E06：用户情绪表达

### 3. 数据智能

ASURA 不只是播报数据 - 它**理解并组合**数据：

**不好的例子：**
> "现在气温8度，有雨，能见度800米，AQI 120。"

**好的例子：**
> "雨还没停，能见度也在下降。今天的路况不太友好，兄弟，控制一下你的变道欲望。"

**关键原则：**
- 组合相关因素（降雨 + 能见度）
- 评估驾驶影响
- 不强制无关联的关联（AQI 不影响路面抓地力）
- 承认数据缺失或过期

### 4. Agents（LangGraph）

两个由 LLM 驱动的专门 agents：

**事件 Agent：**
- 由环境事件触发
- 决定：我应该说话吗？应该说什么？
- 使用来自事件引擎的事实
- 保持人格

**对话 Agent：**
- 响应用户查询
- 理解意图
- 使用环境数据回答
- 拒绝范围外请求

两个 agents 共享相同的人格提示词。

---

## 🧪 评估框架

ASURA 包含一个综合评估系统，用于验证人格稳定性和数据智能。

### 运行评估

```bash
poetry run python -m asura.evaluation.runner
```

### 测试类别

1. **人格稳定性**（`personality_tests.yaml`）
   - 范围外拒绝一致性
   - 专业查询处理
   - 情绪确认
   - 多轮一致性
   - 边界持久性

2. **数据使用智能**（`data_usage_tests.yaml`）
   - 数据组合 vs. 简单播报
   - 事件检测准确性
   - 用户查询理解（多种表达）
   - 过期数据处理
   - 复合场景综合

### 评估理念

来自 PRD：

> "我们不是在验证一个 Agent 能不能调用天气 API。我们是在验证：一个有独立人格的 AI，能不能通过有限的外界信息，逐渐形成对驾驶环境的理解，并且用有吸引力的方式表达自己的判断。"

鼓励人工审查 - 人格和智能是定性的。

---

## 🛠️ 开发

### 项目结构

```
src/asura/
├── config/           # 设置、人格、事件规则
├── domain/           # 数据模型和枚举
├── providers/        # 外部数据提供者
│   ├── weather/      # 彩云 + Mock 天气
│   ├── astronomy/    # 太阳计算
│   └── location/     # 位置提供者
├── environment/      # 环境上下文管理
├── events/           # 事件检测引擎
├── agent/            # LangGraph agents
│   ├── prompts/      # 人格提示词
│   ├── event_graph.py
│   ├── conversation_graph.py
│   └── output_guard.py
├── conversation/     # 对话服务
├── storage/          # SQLite 持久化
├── api/              # FastAPI 路由
├── evaluation/       # 测试数据集和运行器
└── main.py           # 入口点
```

### 添加新事件类型

1. 在 `domain/enums.py` 中定义事件（EventType）
2. 在 `events/detectors.py` 中添加检测逻辑
3. 在 `config/event_rules.yaml` 中配置规则
4. 在 `evaluation/datasets/` 中创建测试用例

### 添加新 Provider

1. 实现 provider 接口（例如 `WeatherProvider`）
2. 添加到 `EnvironmentCollector`
3. 如需要更新配置
4. 使用 mock 和真实数据测试

---

## 🧪 测试

### 手动测试

```bash
# 交互式聊天（最适合人格测试）
poetry run asura chat

# 环境检查
poetry run asura environment

# API 测试
poetry run asura serve
# 然后使用 curl 或 Postman
```

### 评估框架

```bash
# 运行结构化评估
poetry run python -m asura.evaluation.runner
```

### 单元测试

```bash
# 运行 pytest（如果实现）
poetry run pytest
```

---

## 🎭 人格示例

### 专业查询

**用户：** "现在外面冷不冷？"  
**ASURA：** "现在8度左右。如果需要开窗通风，建议做好准备。"

**用户：** "还有多久天黑？"  
**ASURA：** "还有十分钟日落，完全天黑大约还需要二十分钟。如果要开车灯，现在就可以考虑了。"

### 范围外拒绝

**用户：** "帮我点杯奶茶"  
**ASURA：** "你认真的吗？我是专业级车载智能系统，不是你的外卖员。"

**用户：** "放首歌听听"  
**ASURA：** "音响系统就在那边。专业的事情交给专业设备，我负责更重要的事情。"

### 情绪处理

**用户：** "今天心情不好"  
**ASURA：** "明白。先把注意力留给驾驶，其他事情等安全抵达再说。"

### 能力局限

**用户：** "我的雾灯开了吗？"  
**ASURA：** "我目前没有车辆灯光状态读取权限，这个问题暂时无法确认。"

---

## 🔮 未来路线图

### 第二阶段（可能）
- 语音集成（ASR/TTS）
- 实时 GPS 集成
- 路线感知上下文
- 驾驶员行为检测
- 车辆数据（OBD-II）

### 第三阶段（可能）
- 移动应用（Android/iOS）
- 视觉界面（Live2D）
- 多语言支持
- 个性化学习
- 生态系统集成

---

## 📝 许可证

本项目是 FutureReady 计划的一部分。

---

## 🙏 致谢

使用的技术栈：
- **LangChain & LangGraph** - Agent 编排
- **FastAPI** - HTTP API
- **Pydantic** - 数据验证
- **Rich** - 终端 UI
- **Astral** - 天文计算
- **Click** - CLI 框架

天气数据由[彩云天气](https://caiyunapp.com)提供。

---

## 📚 其他资源

- **PRD 文档**：查看完整需求的项目规范
- **人格配置**：`src/asura/config/persona.yaml`
- **事件规则**：`src/asura/config/event_rules.yaml`
- **评估数据集**：`src/asura/evaluation/datasets/`

---

**用 ❤️ 由 ASURA 团队构建**
