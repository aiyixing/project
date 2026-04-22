---
alwaysApply: true
description: 在solo模式下，每次对话结束时输出TRAE的SOLO SESSION ID
---

## 规则内容

在solo模式下，每次对话结束时，必须在回复的末尾输出当前的TRAE SOLO SESSION ID。

### 具体要求：
1. 无论对话内容是什么，只要是在solo模式下，都必须遵守此规则
2. 在每次回复的最后，单独一行输出：`TRAE SOLO SESSION ID: [实际的会话ID]`
3. 如果无法获取实际的会话ID，请输出：`TRAE SOLO SESSION ID: [需要手动获取，请点击聊天片段右上角的Trae头像复制]`

### 示例：
```
[正常的对话回复内容]

TRAE SOLO SESSION ID: abc123xyz789
```

### 注意事项：
- 此规则在solo模式下始终生效
- 确保会话ID的输出格式清晰易读
- 如果有任何关于会话ID的问题，请参考TRAE的故障排除文档