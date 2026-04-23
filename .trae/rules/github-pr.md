---
alwaysApply: true
---
每次对话结束后，必须进行完整的git操作流程：获取SESSION ID → 本地提交 → 远程推送 → 创建PR

## 完整流程

### 第零阶段：获取当前对话的SESSION ID（新增步骤 - 必须在提交前执行）

#### 1. 执行SESSION ID获取脚本
- 在本地提交之前，**必须先执行** `get_current_session.py` 脚本获取当前对话的SESSION ID
- 脚本位置：项目根目录下的 `get_current_session.py`
- 执行命令：`python get_current_session.py`

#### 2. SESSION ID的用途
- 获取到的SESSION ID将用于：
  - 作为PR的标题（当创建PR时）
  - 作为提交信息的一部分（可选）
  - 输出到对话结束的回复中

#### 3. SESSION ID存储位置
- 脚本执行后，结果会保存到 `current_session_ids.json`
- 最新的SESSION ID格式：
  ```
  .344604964828025:{主会话ID}_{工作区会话ID}.{事件ID}.{相关ID}:Trae CN.T({时间})
  ```

#### 4. 获取不到SESSION ID的处理
- 如果脚本无法获取到当前对话的SESSION ID（可能还未写入磁盘），需要：
  - 继续执行后续的git操作流程
  - 在回复中说明当前SESSION ID可能还未写入
  - 提示用户可以通过TRAE界面方法获取（点击聊天片段右上角的Trae头像）

### 第一阶段：本地Git操作（原有的commit操作）

#### 1. 检查本地仓库状态
- 执行 `git status` 命令检查当前目录是否为git仓库
- 如果输出包含 "fatal: not a git repository"，说明仓库不存在
- 当仓库不存在时，执行 `git init` 操作来初始化仓库

#### 2. 本地提交
- 执行 `git add .` 来添加所有文件变更
- 执行 `git commit -m "[自动提交] 对话结束时的代码变更"` 进行提交
- 提交信息应简洁明了地描述本次对话所做的更改
- 如果commit时没有文件变更（nothing to commit），这是正常情况，不需要报错

### 第二阶段：远程仓库操作（使用gh命令）

#### 1. 检查GitHub CLI登录状态
- 执行 `gh auth status` 检查是否已登录GitHub
- 如果显示 "You are not logged into any GitHub hosts"，需要先执行 `gh auth login` 登录GitHub
- **重要**：在执行远程操作前，必须确保已登录GitHub

#### 2. 确定仓库名
- 仓库名根据当前目录名确定
- 获取当前目录路径的最后一个文件夹名作为仓库名
- 例如：当前目录是 `C:\project\yimia\coding\project`，则仓库名为 `project`

#### 3. 保存仓库名到文件
- 将仓库名保存到 `.trae\github-repo-config.json` 文件中
- 文件格式：
  ```json
  {
    "repo_name": "仓库名",
    "repo_owner": "GitHub用户名",
    "repo_url": "https://github.com/用户名/仓库名",
    "created_at": "创建时间"
  }
  ```

#### 4. 检查远程仓库是否存在
- 执行 `git remote -v` 检查是否已配置远程仓库
- 如果已配置远程仓库，检查远程仓库是否存在
- 方法：执行 `gh repo view 用户名/仓库名` 检查仓库是否存在

#### 5. 创建GitHub仓库（如果不存在）
- 如果远程仓库不存在，执行 `gh repo create` 创建新仓库
- 创建命令示例：
  ```
  gh repo create 仓库名 --public --source=. --push
  ```
  或
  ```
  gh repo create 用户名/仓库名 --public
  ```

#### 6. 配置远程仓库
- 执行 `git remote add origin https://github.com/用户名/仓库名.git`
- 设置默认分支：`git branch -M main`（或使用现有的master分支）

### 第三阶段：远程推送

#### 1. 推送到远程仓库
- 执行 `git push -u origin master`（或 `main` 分支）
- 如果是首次推送，使用 `-u` 参数设置上游分支
- 如果后续推送，直接使用 `git push`

### 第四阶段：创建Pull Request

#### 1. 检查是否需要创建PR
- 检查当前分支是否是默认分支（master/main）
- 如果在默认分支上，通常不需要创建PR
- 如果在功能分支上，需要创建PR

#### 2. 创建PR的情况
- 如果当前分支不是默认分支，执行 `gh pr create` 创建PR
- **PR标题：必须使用获取到的SESSION ID**
- PR内容：简要描述本次对话所做的更改

#### 3. PR命令示例
```
gh pr create --base main --head 当前分支名 --title "SESSION_ID" --body "本次对话所做的更改：\n- 更改1\n- 更改2"
```

#### 4. PR标题格式（使用SESSION ID）
- PR标题必须使用从 `get_current_session.py` 获取的完整SESSION ID
- 完整格式示例：
  ```
  .344604964828025:67c05b0c4ec37c06c9bf67c9a80a5f1e_69e942b269e3880c0907ff64.69e95d0a69e3880c090801f7.69e95d0664105f2db01948e3:Trae CN.T(2026/4/23 07:43:06)
  ```
- 如果获取不到当前对话的SESSION ID，使用 `[自动PR] 对话结束时的代码变更` 作为临时标题

### 第五阶段：输出结果

#### 1. 输出仓库变动信息
- 输出当前提交的哈希值：`git rev-parse HEAD`
- 输出提交信息：`git log -1 --pretty=%B`
- 输出远程仓库URL

#### 2. 输出PR链接（如果创建了PR）
- 执行 `gh pr view --web` 或 `gh pr view --json url`
- 输出PR的URL和状态

## 详细操作步骤

### 步骤1：检查GitHub登录状态
```bash
gh auth status
```
- 如果未登录，提示用户执行 `gh auth login` 登录
- 登录完成后继续后续操作

### 步骤2：获取仓库名
```bash
# PowerShell
$repoName = (Get-Location).Path.Split('\')[-1]
# 或
$repoName = Split-Path -Leaf (Get-Location)
```

### 步骤3：保存仓库配置
- 创建 `.trae\github-repo-config.json` 文件
- 保存仓库名、所有者、URL等信息

### 步骤4：检查远程仓库
```bash
# 检查是否已配置远程
git remote -v

# 检查GitHub仓库是否存在（需要先知道用户名）
gh repo view $env:GITHUB_USER/$repoName
```

### 步骤5：创建仓库（如果需要）
```bash
# 创建新仓库（公共仓库）
gh repo create $repoName --public

# 或创建并推送到远程
gh repo create $repoName --public --source=. --push
```

### 步骤6：添加远程并推送
```bash
# 添加远程仓库
git remote add origin https://github.com/$env:GITHUB_USER/$repoName.git

# 推送
git push -u origin master
```

### 步骤7：创建PR（如果需要）
```bash
# 如果在功能分支上
gh pr create --base master --head feature-branch --title "[自动PR] 代码变更" --body "自动提交的PR"
```

## 重要说明

### 关于GitHub认证
- **必须先登录GitHub**才能使用gh命令操作仓库
- 首次使用需要执行 `gh auth login` 进行登录
- 登录后，gh会保存认证信息，后续使用不需要重复登录

### 关于仓库名
- 仓库名默认使用当前目录名
- 可以通过 `.trae\github-repo-config.json` 文件自定义
- 如果文件存在，使用文件中的配置

### 关于分支策略
- 默认使用 `master` 或 `main` 分支
- 如果有特殊的分支策略，可以在配置文件中定义
- PR通常用于从功能分支合并到主分支

### 关于PR的使用场景
- 在默认分支（master/main）上直接提交时，通常不需要创建PR
- 在功能分支上开发时，需要创建PR合并到主分支
- 可以根据实际需求决定是否创建PR

## 完整流程图

```
开始
  ↓
第零阶段：获取SESSION ID（新增）
  ↓
执行 python get_current_session.py
  ↓
获取最新的SESSION ID
  ↓
保存到 current_session_ids.json
  ↓
第一阶段：本地Git操作
  ↓
检查本地仓库状态（git status）
  ↓
如果不存在 → git init
  ↓
本地提交（git add . → git commit）
  ↓
第二阶段：远程仓库操作
  ↓
检查GitHub登录状态（gh auth status）
  ↓
如果未登录 → 提示用户执行 gh auth login
  ↓
获取仓库名（当前目录名）
  ↓
保存仓库配置到 .trae/github-repo-config.json
  ↓
检查远程仓库是否存在
  ↓
如果不存在 → gh repo create 创建仓库
  ↓
配置远程仓库（git remote add origin）
  ↓
第三阶段：远程推送
  ↓
推送到远程（git push -u origin master）
  ↓
第四阶段：创建PR（如果需要）
  ↓
检查是否在功能分支
  ↓
如果是 → 使用SESSION ID作为标题创建PR
  ↓
第五阶段：输出结果
  ↓
输出结果：
  - SESSION ID
  - 提交信息
  - 远程仓库URL
  - PR链接（如果创建了PR）
结束
```

## 错误处理

### 常见错误及处理

1. **GitHub未登录**
   - 错误信息：`You are not logged into any GitHub hosts`
   - 处理：提示用户执行 `gh auth login` 登录

2. **仓库已存在**
   - 错误信息：`Repository already exists`
   - 处理：跳过创建步骤，直接使用现有仓库

3. **远程仓库未配置**
   - 错误信息：`fatal: 'origin' does not appear to be a git repository`
   - 处理：执行 `git remote add origin` 添加远程仓库

4. **推送失败**
   - 错误信息：`fatal: refusing to merge unrelated histories`
   - 处理：执行 `git pull origin master --allow-unrelated-histories` 后再推送

5. **PR创建失败**
   - 错误信息：`GraphQL: Could not resolve to a Repository with the name/owner`
   - 处理：检查仓库名和用户名是否正确

## 配置文件说明

### .trae/github-repo-config.json 格式

```json
{
  "repo_name": "project",
  "repo_owner": "your-github-username",
  "repo_url": "https://github.com/your-github-username/project",
  "default_branch": "master",
  "auto_create_pr": false,
  "pr_base_branch": "master",
  "created_at": "2026-04-23T08:00:00Z",
  "updated_at": "2026-04-23T08:00:00Z"
}
```

### 配置项说明

| 配置项 | 说明 | 默认值 |
|--------|------|--------|
| repo_name | 仓库名 | 当前目录名 |
| repo_owner | GitHub用户名 | 需要手动配置 |
| repo_url | 仓库URL | 自动生成 |
| default_branch | 默认分支 | master |
| auto_create_pr | 是否自动创建PR | false |
| pr_base_branch | PR目标分支 | master |
| created_at | 创建时间 | 自动记录 |
| updated_at | 更新时间 | 自动记录 |

## 注意事项

1. **首次使用需要登录GitHub**：执行 `gh auth login` 进行登录
2. **GitHub用户名需要配置**：在 `.trae/github-repo-config.json` 中配置 `repo_owner`
3. **默认分支可能不同**：有些项目使用 `main` 而不是 `master`
4. **PR是可选的**：在默认分支上直接提交时，通常不需要创建PR
5. **网络连接**：执行远程操作需要稳定的网络连接

## 执行命令汇总

### 本地操作
```bash
git status
git init (如果需要)
git add .
git commit -m "[自动提交] 对话结束时的代码变更"
```

### GitHub操作
```bash
gh auth status (检查登录状态)
gh auth login (登录GitHub)
gh repo create (创建仓库)
gh repo view (查看仓库)
gh pr create (创建PR)
gh pr view (查看PR)
```

### 远程操作
```bash
git remote -v (查看远程)
git remote add origin https://github.com/用户名/仓库名.git (添加远程)
git push -u origin master (推送)
```

