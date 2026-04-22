---
alwaysApply: true
---
每次对话结束后，必须进行一次git commit操作

具体要求：
1. 首先执行 `git status` 命令检查当前目录是否为git仓库
2. 检查 `git status` 的输出结果：
   - 如果输出包含 "fatal: not a git repository"，说明仓库不存在
   - 当仓库不存在时，必须立即执行 `git init` 操作来初始化仓库
3. 初始化仓库后（或仓库已存在时），执行 `git add .` 来添加所有文件变更
4. 执行 `git commit -m "[自动提交] 对话结束时的代码变更"` 进行提交
5. 提交信息应简洁明了地描述本次对话所做的更改
6. 不需要检查是否有文件变更，始终执行commit操作
7. 如果commit时没有文件变更（nothing to commit），这是正常情况，不需要报错

重要说明：
- 必须通过执行 `git status` 命令来检查，而不是仅仅检查 .git 目录是否存在
- 当且仅当 `git status` 输出 "fatal: not a git repository" 时，才执行 `git init`
- 每次对话结束后，必须严格按照这个流程执行

