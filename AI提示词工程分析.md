# AI提示词工程分析

## 提示词构建代码位置

提示词构建的核心代码位于：
**文件**: `backend/services/ai_decision_service.py`
**函数**: `call_ai_for_decision()` (第68-275行)
**具体位置**: 第79-107行

```python
def call_ai_for_decision(account: Account, portfolio: Dict, prices: Dict[str, float]) -> Optional[Dict]:
    """Call AI model API to get trading decision"""
    # ... 前置代码 ...
    
    # 提示词构建开始 (第79行)
    prompt = f"""You are a cryptocurrency trading AI. Based on the following portfolio and market data, decide on a trading action.

Portfolio Data:
- Cash Available: ${portfolio['cash']:.2f}
- Frozen Cash: ${portfolio['frozen_cash']:.2f}
- Total Assets: ${portfolio['total_assets']:.2f}
- Current Positions: {json.dumps(portfolio['positions'], indent=2)}

Current Market Prices:
{json.dumps(prices, indent=2)}

Latest Crypto News (CoinJournal):
{news_section}

Analyze the market and portfolio, then respond with ONLY a JSON object in this exact format:
{{
  "operation": "buy" or "sell" or "hold",
  "symbol": "BTC" or "ETH" or "SOL" or "BNB" or "XRP" or "DOGE",
  "target_portion_of_balance": 0.2,
  "reason": "Brief explanation of your decision"
}}

Rules:
- operation must be "buy", "sell", or "hold"
- For "buy": symbol is what to buy, target_portion_of_balance is % of cash to use (0.0-1.0)
- For "sell": symbol is what to sell, target_portion_of_balance is % of position to sell (0.0-1.0)
- For "hold": no action taken
- Keep target_portion_of_balance between 0.1 and 0.3 for risk management
- Only choose symbols you have data for"""
    # ... 后续代码 ...
```

## 提示词设计理念

Open Alpha Arena的AI决策系统核心在于精心设计的提示词工程，它通过结构化的提示词引导AI模型做出合理的交易决策。这种设计遵循了以下几个关键原则：

1. **角色定义**: 明确AI的身份和职责
2. **数据完整性**: 提供所有必要的决策信息
3. **输出约束**: 严格限制输出格式和内容
4. **风险控制**: 内置交易规则和限制

## 提示词结构分析

### 1. 角色定义部分

```python
"You are a cryptocurrency trading AI. Based on the following portfolio and market data, decide on a trading action."
```

**设计要点**:
- 明确AI身份：加密货币交易AI
- 明确任务：基于数据决定交易行动
- 简洁直接，避免歧义

### 2. 数据输入部分

#### 2.1 组合数据
```python
Portfolio Data:
- Cash Available: ${portfolio['cash']:.2f}
- Frozen Cash: ${portfolio['frozen_cash']:.2f}
- Total Assets: ${portfolio['total_assets']:.2f}
- Current Positions: {json.dumps(portfolio['positions'], indent=2)}
```

**设计要点**:
- 提供完整的资金状况信息
- 使用格式化数字，便于AI理解
- 包含持仓详情，支持卖出决策

#### 2.2 市场数据
```python
Current Market Prices:
{json.dumps(prices, indent=2)}
```

**设计要点**:
- 提供所有支持交易对的实时价格
- 使用JSON格式，便于AI解析
- 价格信息是决策的基础

#### 2.3 新闻数据
```python
Latest Crypto News (CoinJournal):
{news_section}
```

**设计要点**:
- 提供市场情绪和事件信息
- 帮助AI理解市场背景
- 增强决策的时效性和相关性

### 3. 输出格式约束

```python
Analyze the market and portfolio, then respond with ONLY a JSON object in this exact format:
{
  "operation": "buy" or "sell" or "hold",
  "symbol": "BTC" or "ETH" or "SOL" or "BNB" or "XRP" or "DOGE",
  "target_portion_of_balance": 0.2,
  "reason": "Brief explanation of your decision"
}
```

**设计要点**:
- **严格格式要求**: "ONLY a JSON object" 防止AI添加额外文本
- **明确字段定义**: 每个字段都有明确的类型和取值范围
- **操作约束**: 限制为三种基本操作
- **交易对约束**: 仅支持预定义的6种加密货币
- **数值范围**: target_portion_of_balance用于风险控制

### 4. 交易规则

```python
Rules:
- operation must be "buy", "sell", or "hold"
- For "buy": symbol is what to buy, target_portion_of_balance is % of cash to use (0.0-1.0)
- For "sell": symbol is what to sell, target_portion_of_balance is % of position to sell (0.0-1.0)
- For "hold": no action taken
- Keep target_portion_of_balance between 0.1 and 0.3 for risk management
- Only choose symbols you have data for
```

**设计要点**:
- **操作定义**: 明确每种操作的含义
- **风险控制**: 限制单次交易比例为10%-30%
- **数据约束**: 只能选择有价格数据的交易对
- **持有选项**: 允许AI选择不交易

## 提示词工程技巧

### 1. 结构化信息呈现

使用清晰的标题和格式化：
```python
Portfolio Data:
Current Market Prices:
Latest Crypto News (CoinJournal):
```

这种结构化方式帮助AI更好地理解和处理信息。

### 2. 数值精度控制

```python
${portfolio['cash']:.2f}  # 保留2位小数
target_portion_of_balance: 0.2  # 示例值
```

统一的数值格式减少AI的解析负担。

### 3. 明确的约束条件

使用"must"、"only"等强制性词汇：
```python
"respond with ONLY a JSON object"
"operation must be"
"Only choose symbols you have data for"
```

### 4. 示例引导

提供具体的输出示例：
```python
{
  "operation": "buy" or "sell" or "hold",
  "symbol": "BTC" or "ETH" or "SOL" or "BNB" or "XRP" or "DOGE",
  "target_portion_of_balance": 0.2,
  "reason": "Brief explanation of your decision"
}
```

## 提示词优化考虑

### 1. 温度参数设置

```python
"temperature": 0.7,
"max_tokens": 1000
```

- 温度0.7：平衡创造性和一致性
- 最大令牌数1000：确保完整响应

### 2. 错误处理机制

系统实现了多层错误处理：

```python
# 1. JSON解析容错
try:
    decision = json.loads(text_content)
except json.JSONDecodeError:
    # 清理和修复尝试
    cleaned_content = text_content.replace('\n', ' ')
    # ... 更多清理操作
    
# 2. 手动提取机制
operation_match = re.search(r'"operation":\s*"([^"]+)"', text_content)
symbol_match = re.search(r'"symbol":\s*"([^"]+)"', text_content)
# ... 更多字段提取
```

### 3. 重试机制

```python
max_retries = 3
for attempt in range(max_retries):
    try:
        response = requests.post(...)
        if response.status_code == 200:
            break
        elif response.status_code == 429:
            # 指数退避 + 随机抖动
            wait_time = (2 ** attempt) + random.uniform(0, 1)
            time.sleep(wait_time)
```

## 提示词效果评估

### 1. 决策质量指标

- **执行率**: 有效决策被成功执行的比例
- **操作分布**: 买入/卖出/持有的比例
- **风险控制**: 目标比例是否在规定范围内
- **交易对选择**: 是否选择了有数据的交易对

### 2. 常见问题及解决方案

#### 问题1: AI返回非JSON格式
**解决方案**:
- 多层解析机制
- 手动提取关键字段
- 清理特殊字符

#### 问题2: 超出风险限制
**解决方案**:
- 明确规则说明
- 参数验证和拒绝
- 记录无效决策

#### 问题3: 选择不支持的交易对
**解决方案**:
- 明确列出支持的交易对
- 验证阶段检查
- 拒绝无效决策

## 提示词改进方向

### 1. 上下文增强

可以考虑添加：
- 历史价格趋势
- 技术指标数据
- 账户历史表现

### 2. 风险模型优化

可以引入：
- 动态风险调整
- 市场波动率考虑
- 相关性分析

### 3. 多时间框架

可以支持：
- 短期和长期信号结合
- 不同时间周期的技术分析
- 市场情绪指标

## 总结

Open Alpha Arena的提示词工程展现了以下优秀实践：

1. **结构化设计**: 清晰的信息层次和格式
2. **明确约束**: 严格的输出格式和规则
3. **容错机制**: 多层错误处理和恢复
4. **风险控制**: 内置的安全交易限制
5. **可扩展性**: 易于修改和优化的设计

这种设计使得AI能够在受控的环境中做出合理的交易决策，同时保持系统的稳定性和可靠性。提示词工程是整个AI交易系统的核心，它直接影响了决策质量和系统表现。