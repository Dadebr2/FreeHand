// UI chrome only. Messages, code, paths, terminal output and model/provider diagnostics are never translated.
(() => {
  const zh = {
    "Saved connections": "已保存的连接", "Connection name": "连接名称", "Service preset": "服务预设",
    "Context window": "上下文窗口", "Output token limit": "输出 Token 上限",
    "Override model ID": "覆盖模型 ID", "Override reasoning_effort": "覆盖推理强度",
    "Override context_window": "覆盖上下文窗口", "Override max_output_tokens": "覆盖输出 Token 上限",
    "Override request_extra": "覆盖请求参数", "Custom compatible service": "自定义兼容服务",
    "ChatGPT sign-in": "ChatGPT 登录", "Ollama (local)": "Ollama（本地）", "LM Studio (local)": "LM Studio（本地）",
    "Current connection": "当前连接", "Gateway": "网关",
    "Through your gateway": "通过你的网关", "Authentication": "认证方式",
    "Endpoint key": "接口密钥", "Available models": "可用模型",
    "Collapse queued message": "收起排队消息",
    "Waiting messages": "待发送消息", "Queued for after this turn": "排队中，当前轮结束后发送",
    "Waiting to be sent": "等待发送",
    ["This running service cannot queue a separate turn. Your message has not been sent. "
      + "Wait for running tasks to finish, then restart the local service; reloading the window is not enough."]:
      "当前本地服务不支持排队到下一轮，消息尚未发送。请等待正在运行的任务结束后重启本地服务；仅刷新窗口不够。",
    "Confirm Undo": "确认回退", "Confirm": "确认", "Revert file changes": "同时回退文件改动",
    "The conversation will go back to before this message.": "对话将回退到这条消息发送之前。",
    "No file changes to revert.": "没有需要回退的文件改动。",
    "No saved file checkpoint for this message.": "这条消息没有保存文件检查点，仅回退对话。",
    "The file checkpoint is still being saved. Only the conversation will be undone.":
      "文件检查点仍在保存中，本次仅回退对话。",
    "File preview unavailable. Your selection has not changed.": "暂时无法预览文件改动，已保留你的回退选项。",
    "Files are checked again when you confirm.": "确认时会再次检查文件是否可以安全回退。",
    "Some file changes may not be listed. Files are checked again when you confirm.":
      "部分文件改动可能未列出，确认时会再次检查文件是否可以安全回退。",
    "The service returned an invalid file preview.": "本地服务返回的文件预览格式不正确。",
    ["This running service cannot preview this message. You can still choose whether to revert files; "
      + "they will be checked when you confirm."]: "当前本地服务不支持预览这条消息。你仍可选择是否回退文件，确认时会检查。",
    "Another conversation is working in this folder. Only the conversation will be undone.":
      "另一个会话正在使用此目录，本次仅回退对话。",
    "Search": "搜索", "Filter sessions": "筛选会话", "Navigation": "导航",
    "More actions…": "更多操作…", "Export…": "导出…", "Loading changes…": "正在加载改动…",
    "Archived conversations": "已归档会话", "Search in the sidebar": "在侧栏中搜索",
    "Welcome to Freehand": "欢迎使用 Freehand", "Give the model a freehand.": "让模型放手去做。",
    "Your model. Your files. Room to get things done.": "用你选择的模型，在你的文件里，把想法变成成果。",
    "Local file": "本地文件", "Attached files": "附件",
    "Add images or files (or paste, or drop them here)": "添加图片或文件（也可以粘贴或拖入）",
    "Ask anything, or describe a task": "问个问题，或描述你想完成的任务",
    "Each conversation has its own local folder": "每个会话都有自己的本地工作目录",
    "General": "通用", "Tools & connections": "工具与连接", "Workspace & data": "工作区与数据",
    "Application": "应用", "Settings sections": "设置分类", "Settings section": "设置分类",
    "Close settings": "关闭设置", "Workspace": "工作区", "Workspace tools": "工作区工具",
    "Workspace overview": "工作区总览", "Hide terminal": "隐藏终端",
    "Language": "语言", "Font": "字体", "Density": "密度", "Keyboard shortcuts": "快捷键",
    "Settings": "设置", "Account": "账户", "Defaults": "默认选项", "MCP servers": "MCP 服务",
    "Skills": "技能", "About": "关于", "Close": "关闭", "Cancel": "取消", "OK": "确定", "Save": "保存",
    "Remove": "移除", "Delete": "删除", "Replace": "替换", "Continue": "继续", "Open": "打开",
    "Copy path": "复制路径", "Refresh": "刷新", "Copy": "复制", "Download": "下载", "Preview": "预览",
    "Open in app": "用应用打开", "File preview": "文件预览", "Rendered": "预览", "Source": "源码",
    "Show in Finder": "在 Finder 中显示", "Show in folder": "显示所在文件夹",
    "Show rendered HTML": "显示 HTML 渲染结果", "Show HTML source": "显示 HTML 源码",
    "Show rendered Markdown": "显示 Markdown 渲染结果", "Show Markdown source": "显示 Markdown 源码",
    "No project": "无项目", "New session": "新建会话", "New conversation": "新建会话", "Projects": "项目",
    "Conversations": "会话", "Go anywhere": "快速跳转", "Search sessions": "搜索会话", "Quick switcher": "快速切换",
    "Files": "文件", "Git": "Git", "Terminal": "终端", "Activity": "活动", "More…": "更多…",
    "Loading…": "加载中…", "Try again": "重试", "Workbench": "工作台", "Working files": "工作文件",
    "Conversation data": "会话数据", "All files": "全部文件", "Changed files": "改动文件", "Name": "名称",
    "Recently modified": "最近修改", "Folder": "文件夹", "Editor": "编辑器", "Save as…": "另存为…",
    "Feedback": "反馈", "Review feedback": "评审反馈", "Comment / feedback": "评论 / 反馈",
    "Changes": "改动", "History": "历史", "Branches": "分支", "Worktrees": "工作树", "Remotes": "远程仓库",
    "Stage selected": "暂存所选文件", "Unstage": "取消暂存", "Discard unstaged…": "丢弃未暂存改动…",
    "Commit message": "提交说明", "Commit staged": "提交暂存改动", "Staged": "已暂存", "Stashes": "贮藏",
    "Working tree clean": "工作目录干净", "No commits yet.": "还没有提交。", "No stashes": "没有贮藏",
    "Fetch": "获取", "Pull": "拉取", "Push": "推送", "Switch": "切换", "Delete…": "删除…", "Merge…": "合并…",
    "Remove…": "移除…", "Create & switch branch…": "新建并切换分支…", "Add remote…": "添加远程仓库…",
    "Open project": "打开项目", "New isolated worktree…": "新建隔离工作树…",
    "Stash (including untracked)": "贮藏（含未跟踪文件）", "Pop stash": "恢复最近的贮藏",
    "New terminal": "新建终端", "Interrupt": "中断", "Clear screen": "清屏", "Close terminal…": "关闭终端…",
    "Terminal input": "终端输入", "Connect / reload": "连接 / 重载", "Open in browser": "在浏览器中打开",
    "Desktop": "桌面", "Mobile": "手机", "Local development server": "本地开发服务器",
    "Running": "运行中", "Failed / interrupted": "失败 / 中断", "Needs review": "待查看", "All": "全部",
    "Mark reviewed": "标记已查看", "Stop": "停止", "Clean up…": "清理…", "Restore": "恢复",
    "Delete permanently…": "永久删除…", "Trash is empty.": "废纸篓为空。", "No managed workspaces yet.": "暂无托管工作空间。",
    "This month": "本月", "Last 7 days": "最近 7 天", "All time": "全部时间", "Protocol": "协议",
    "Default model": "默认模型", "Custom API endpoint": "自定义 API 地址", "API key environment variable": "API 密钥变量名",
    "Reasoning effort": "推理强度", "Shell timeout (seconds)": "终端命令超时（秒）",
    "Retry wait cap (seconds, optional)": "累计重试等待上限（秒，可选）", "Save defaults": "保存默认配置",
    "HTTP request retries": "HTTP 请求重试次数", "Stream reconnect retries": "流中断重试次数",
    "Stream idle timeout (milliseconds)": "流空闲超时（毫秒）", "Wait for network recovery": "等待网络恢复",
    "On": "开启", "Waiting for network": "正在等待网络恢复", "Retrying request": "正在重试请求",
    "Retrying empty reply": "正在重试空回复", "Reconnecting": "正在重新连接", "Retrying now": "正在重试",
    "Falling back from WebSockets to HTTPS transport.": "正在从 WebSocket 切换到 HTTPS 连接。",
    "Connection interrupted — reconnecting…": "连接中断，正在重新连接…",
    "Gateway JSON (api_base, api_key_env)": "网关配置 JSON（api_base、api_key_env）",
    "Extra request parameters (JSON)": "额外请求参数（JSON）", "Shell environment policy (JSON)": "Shell 环境策略（JSON）",
    "Custom endpoint API key (optional; kept in credential storage)": "自定义服务 API 密钥（可选，保存到凭据库）",
    "Skill name": "技能名称", "New skill": "新建技能", "Save skill": "保存技能", "Edit": "编辑",
    "Import SKILL.md": "导入 SKILL.md", "Install & edit skills": "安装与编辑技能", "Your instructions": "你的指令",
    "Endpoint & gateway": "服务地址与网关", "Language & shortcuts": "语言与快捷键",
    "Service health & recovery": "服务健康与恢复", "System": "跟随系统", "Monospace": "等宽字体", "Serif": "衬线字体",
    "Comfortable": "舒适", "Compact": "紧凑", "Font size": "字号", "Default editor": "默认编辑器",
    "Sidebar": "侧栏", "Reset shortcuts": "重置快捷键", "Press keys…": "按下快捷键…",
    "Copy diagnostics": "复制诊断信息", "Flush drafts": "立即保存草稿", "Export current draft": "导出当前草稿",
    "Restart service…": "重启服务…", "Check for updates": "检查更新", "Configuration: valid": "配置文件有效",
    "Draft storage is connected.": "草稿存储已连接。",
    "Back up and reset invalid configuration": "备份并重置无效配置", "Theme": "主题", "Light": "浅色", "Dark": "深色",
    "Notifications": "通知", "Off": "关闭", "Full": "完整", "Titles": "仅标题", "Model": "模型",
    "Connect": "连接", "Sign out": "退出登录", "Sign in": "登录", "Add a server": "添加服务",
    "Environment (or headers, for an address): NAME=VALUE, separated by spaces": "环境变量（或 HTTP 请求头）：NAME=VALUE，空格分隔",
    "The command that starts it, or its address": "启动命令或服务地址", "Add": "添加", "Pin": "置顶",
    "Unpin": "取消置顶", "Archive": "归档", "Rename": "重命名", "Export": "导出", "Split": "分栏", "Wrap": "折行",
    "Undo these": "撤销这些改动", "Nothing here. Running, failed and unread conversations appear automatically.":
      "暂无任务。运行中、失败和未读会话会自动显示在这里。",
    "Choose New terminal to start a shell in this conversation's folder.": "点击“新建终端”，在当前会话的工作文件夹启动 Shell。",
    "If framing is blocked by the development server, open it in your browser instead.":
      "如果开发服务器禁止内嵌显示，请改用浏览器打开。",
    "Local session estimates, not a provider bill or remaining subscription quota.":
      "本机会话的估算用量，不是服务商账单或订阅剩余额度。",
    "Read only · first 1,000 rows / 100 columns": "只读预览 · 最多显示 1,000 行、100 列",
    "Some models have unknown pricing; totals are incomplete.": "部分模型价格未知，总额不完整。",
    "Sent while the model worked": "在模型工作时发送",
    "Send": "发送",
    "Stopped": "已停止",
    "Loading file…": "正在加载文件…",
    "Could not load this image.": "无法加载此图片。",
    "Show fewer": "收起",
    "No projects yet": "还没有项目",
    "Give the model a freehand!": "放手让模型去做！",
    "Connect a model": "连接模型",
    "One loop, one bash tool, and a transcript the model edits itself.": "一个循环，一个 bash 工具，一份模型自己编辑的记录。",
    "Work in": "工作于",
    "Keys and commands": "快捷键与命令",
    "Revert this file…": "还原此文件…",
    "The diff is long; only its beginning is shown.": "差异较长，仅显示开头部分。",
    "Copy the file's path": "复制文件路径",
    "Use": "使用",
    "Save & use": "保存并使用",
    "Credentials": "凭据",
    "Open the sign-in page": "打开登录页面",
    "Appearance": "外观",
    "Check": "检查",
    "None yet.": "暂无。",
    "File path copied": "已复制文件路径",
    "This document type has no inline preview. Download it or open it with an app instead.":
      "暂不支持预览此类文件，可以下载或使用默认应用打开。",
    "This is a binary file or not UTF-8 text. Download it or open it with an app instead.":
      "此文件是二进制文件或不是 UTF-8 文本，可以下载后查看。",
    "Preview in sidebar": "在侧栏预览", "Browse files": "浏览文件", "Preview unavailable": "暂时无法预览",
    "Previewed files": "已打开的文件",
    "Show PDF controls": "显示 PDF 工具栏", "Hide PDF controls": "隐藏 PDF 工具栏",
    "Open with default app": "用默认应用打开",
    "Open in Preview": "在预览中打开",
    "New session here": "在此新建会话",
    "Copy its path": "复制路径",
    "Remove from the sidebar": "从侧栏移除",
    "Export as a web page": "导出为网页",
    "Export as Markdown": "导出为 Markdown",
    "Add a project…": "添加项目…",
    "What the files changed": "文件改动",
    "Undo those changes": "撤销这些改动",
    "Go back to an earlier message": "回到更早的消息",
    "Look inside the model's context": "查看模型上下文",
    "Copy the last reply": "复制最后一条回复",
    "Copy working directory": "复制工作目录",
    "Copied": "已复制",
    "Copy reply": "复制回复",
    "Show it whole": "完整显示", "Image preview": "图片预览", "Preview image": "预览图片",
    "Previous image": "上一张", "Next image": "下一张",
    "Zoom in": "放大", "Zoom out": "缩小", "Zoom level": "缩放比例", "Actual size": "原始大小",
    "Fit": "适应", "Fit to window": "适应窗口", "Scroll to zoom · Drag to pan · Double-click to fit":
      "滚动缩放 · 拖动查看 · 双击适应窗口",
    "Could not reach the clipboard": "无法访问剪贴板",
    "Nothing to copy yet": "还没有可复制的内容",
    "Moved to the trash": "已移到废纸篓",
    "Key removed": "密钥已移除",
    "Branched into a new chat": "已分支为新会话",
    "Nothing to go back to yet": "还没有可回退的内容",
    "There is no session yet": "还没有会话",
    "No session yet": "还没有会话",
    "No file has changed since your last message": "自你上一条消息以来没有文件改动",
    "Finish signing in in your browser": "请在浏览器中完成登录",
    "Each new session gets its own local work folder. Files stay when you close the app.":
      "每个新会话都有自己的本地工作目录，关闭应用后文件仍会保留。",
    "/ commands · @ files · ! your own shell": "/ 命令 · @ 文件 · ! 你自己的 shell",
    "Enter steers · ⌘Enter queues · Esc stops": "Enter 引导 · ⌘Enter 排队 · Esc 停止",
    "Enter steers · Ctrl+Enter queues · Esc stops": "Enter 引导 · Ctrl+Enter 排队 · Esc 停止",
    "Enter sends for the next step · ⌘Enter queues · Esc stops": "Enter 下一步读入 · ⌘Enter 排队 · Esc 停止",
    "Enter sends for the next step · Ctrl+Enter queues · Esc stops": "Enter 下一步读入 · Ctrl+Enter 排队 · Esc 停止",
    "Enter sends · ⌘Enter queues · Shift+Enter new line": "Enter 发送 · ⌘Enter 排队 · Shift+Enter 换行",
    "Enter sends · Ctrl+Enter queues · Shift+Enter new line": "Enter 发送 · Ctrl+Enter 排队 · Shift+Enter 换行",
    "Queued messages were not sent; they are back in the input.": "排队消息未发送，已放回输入框。",
    "Steer (Enter)": "引导（Enter）",
    "send; while working, steer": "发送；工作时引导",
    "queue until the current turn finishes": "排队，当前任务完成后发送",
    "Esc stops the model · Enter steers it as it works": "Esc 停止模型 · Enter 在其工作时引导它",
    "Esc stops the model · Enter queues a message for its next step": "Esc 停止模型 · Enter 为下一步排队一条消息",
    "Working in another Freehand window or terminal: followed here as it goes": "正在另一个 Freehand 窗口或终端中工作：这里同步显示",
    "Stopping…": "正在停止…",
    "Working": "工作中",
    "Worked": "已完成",
    "Back to latest ↓": "回到最新 ↓",
    "What should the model do?": "希望模型做些什么？",
    "Message to the model": "发给模型的消息",
    "Model and reasoning effort": "模型与推理强度",
    "Attach images or files": "附加图片或文件",
    "Session menu": "会话菜单",
    "Rename (Enter or F2)": "重命名（Enter 或 F2）",
    "Find in this conversation": "在此会话中查找",
    "Appearance & keys": "外观与快捷键",
    "Connections": "连接与参数",
    "Usage": "用量",
    "Workspaces": "工作空间",
    "Trash": "废纸篓",
    "Service health": "服务健康",
    "Install & edit skills": "安装与编辑技能",
    "Activity: running, failed and unread conversations": "活动：运行中、失败和未读的会话",
    "Pinned": "已置顶",
    "New session": "新建会话",
    "Split": "并排",
    "Wrap": "换行",
    "Undo": "撤销",
    "Added": "新增",
    "Changed": "修改",
    "Removed": "删除",
    "Rewind": "回退",
    "Branch": "分支",
    "Pin": "置顶",
    "Unpin": "取消置顶",
    "Archive": "归档",
    "Rename": "重命名",
    "Rename…": "重命名…",
    "Archive…": "归档…",
    "Delete…": "删除…",
    "Show more": "显示更多",
    "Sessions, projects and actions": "会话、项目与操作",
    "Search sessions, projects and actions…": "搜索会话、项目和操作…",
    "Sessions": "会话",
    "Actions": "操作",
    "No title": "无标题",
    "(no title)": "（无标题）",
  };
  // strings with a number or a name in them
  const patterns = [
    [new RegExp("^(?:The files could not be restored: )?Cannot restore files: nested Git repository at "
      + "([\\s\\S]+)\\. The checkpoint does not contain its files or history\\. "
      + "No files were changed; checkpoints were kept\\. "
      + "Restore other files individually or use Git for this repository\\.$"),
    "无法还原文件：此操作会影响内嵌 Git 仓库「$1」。检查点未备份该仓库的文件和历史。"
      + "未改动任何文件，检查点已保留。请单独还原其他文件，或使用 Git 处理此仓库。"],
    [/^Read only · (.+)$/, "只读 · $1"],
    [/^Retrying in (\d+)s$/, "$1 秒后重试"],
    [/^Reconnecting (\d+\/\d+)$/, "正在重新连接 $1"],
    [/^Retrying request (\d+\/\d+)$/, "正在重试请求 $1"],
    [/^Retrying empty reply (\d+\/\d+)$/, "正在重试空回复 $1"],
    [/^Changes since “(.+)”$/, "自“$1”以来的改动"], [/^(\d+) files? · $/, "$1 个文件 · "],
    [/^ since “(.+)”$/, " 自“$1”以来"],
    [/^Worked for (.+)$/, "已工作 $1"], [/^(\d+) commands?$/, "$1 条命令"], [/^(\d+) failed$/, "$1 条失败"],
    [/^(\d+) stopped$/, "$1 条已停止"], [/^Ran (\d+) commands?$/, "运行了 $1 条命令"], [/^· (\d+) failed$/, "· $1 条失败"],
    [/^(\d+) files? changed$/, "$1 个文件有改动"], [/^(\d+) files?$/, "$1 个文件"],
    [/^Show (\d+) more$/, "再显示 $1 个"], [/^(\d+)m$/, "$1 分钟"], [/^(\d+)h$/, "$1 小时"],
  ];
  Object.assign(zh, { "No conversations yet": "还没有会话", "No sessions yet": "还没有会话", "High": "高",
    "Medium": "中", "Low": "低", "Minimal": "最低", "Max": "最高", "Extra high": "极高" });
  // What a walk through every page in Chinese still found in English: page bodies, tooltips, the pickers.
  Object.assign(zh, {
    "Context": "上下文", "Hide the sidebar": "隐藏侧栏", "Close the sidebar": "关闭侧栏",
    "Show the sidebar": "显示侧栏", "New conversation without a project": "新建不属于项目的会话",
    "Add a project": "添加项目", "Add a project: a folder to work in": "添加项目：选择一个工作文件夹",
    "Resize sessions sidebar": "调整侧栏宽度", "Resize details panel": "调整侧边面板宽度",
    "The branch the work is on": "当前工作所在的分支", "Send (Enter)": "发送（Enter）", "Stop (Esc)": "停止（Esc）",
    "Send to the model as it works (Enter)": "在模型工作时发送（Enter）",
    "The model works on this session elsewhere; send once it is done": "模型正在别处处理此会话，完成后再发送",
    "Pin to the top": "置顶", "Search models": "搜索模型", "Models": "模型", "Favorites": "收藏",
    "Recent": "最近使用", "All models": "全部模型", "Loading models…": "正在加载模型…",
    "Other connections' models": "其他连接的模型",
    "This connection lists no models.": "该连接没有提供模型列表。",
    "Add a key or sign in under Settings → Models.": "请前往 设置 → 模型 添加密钥或登录。",
    "This service does not list its models. Type a model's name to use it.":
      "该服务没有提供模型列表。输入模型名称即可使用。",
    "Kept in auth.json in Freehand's home, readable by your account only. A key is never shown again once saved.":
      "保存在 Freehand 主目录的 auth.json 中，仅你的系统账户可读。密钥保存后不会再次显示。",
    "Your ChatGPT plan": "你的 ChatGPT 订阅", "Continue with ChatGPT": "使用 ChatGPT 登录",
    "Add a key": "添加密钥", "Hide other providers": "收起其他服务商", "saved": "已保存",
    "The model's thinking": "模型的思考过程",
    "Shown as text, as one line each to open, or not at all": "以正文显示、折叠为可展开的标题，或完全不显示",
    "Text": "正文", "Hidden": "隐藏", "Conversation": "对话",
    "When a turn ends while you are elsewhere": "一轮结束而你不在此页面时",
    "A system notification": "发送一条系统通知", "Quiet": "静默", "Notify": "通知",
    ["Notifications are blocked for this page: allow them in the browser's settings for this site, then choose "
      + "Notify again."]: "此页面的通知已被阻止：请在浏览器的网站设置中允许通知，然后再次选择“通知”。",
    "This browser cannot show notifications.": "这个浏览器无法显示通知。",
    "Nothing spent in this period.": "这段时间没有花费。",
    "Open in editor": "在编辑器中打开",
    "Automatic compaction": "自动压缩", "Choose how Freehand looks and works.": "选择 Freehand 的外观与操作方式。",
    "Select a shortcut and press new keys. Esc cancels.": "选中一个快捷键后按下新的按键，Esc 取消。",
    "Terminal drawer": "终端抽屉", "Side panel": "侧边面板",
    ["Defaults for new conversations. Existing conversations keep their configuration. Keys stay in Account "
      + "settings or environment variables, never in the endpoint URL."]:
      "新会话的默认配置，已有会话保持各自的配置。密钥只保存在“账户”设置或环境变量中，不会写进服务地址。",
    ["A session is told their names; the model reaches them from bash with `freehand mcp`, and lists a server's "
      + "tools only when it wants them."]:
      "会话只会被告知这些服务的名称；模型在 bash 中通过 `freehand mcp` 访问它们，需要时才列出某个服务的工具。",
    ["Instructions you keep for particular kinds of task, one SKILL.md each. A session is told their names and "
      + "descriptions; the model reads one when the task matches."]:
      "为特定类型任务保存的指令，每个技能一份 SKILL.md。会话会被告知它们的名称和描述，任务匹配时模型才读取。",
    ["Install a local SKILL.md or paste text below. Review it before installing. Only user skills are editable "
      + "here. Project skills stay in their project. No installer is run."]:
      "安装本地的 SKILL.md，或在下方粘贴内容。安装前请先检查。这里只能编辑用户技能，项目技能留在各自的项目中，"
      + "不会运行任何安装程序。",
    ["Time filters include whole sessions last updated in the period, not exact invoice periods. Provider quota "
      + "is not exposed by all APIs; no balance is invented here."]:
      "时间筛选按会话最后更新时间归入整段会话，并非精确的账单周期。并非所有服务都提供额度信息，这里不会估造余额。",
    "Monthly budget (USD, informational; does not stop models)": "每月预算（美元，仅供参考，不会停止模型）",
    "No budget": "未设预算", "Estimated cost over time": "预估费用趋势",
    ["No project folders are persistent, not temporary. Forks can share one folder. Trash still owns its files; "
      + "only unreferenced workspaces can be cleaned."]:
      "无项目会话的文件夹是持久保存的，不是临时目录。分支会话可以共用同一个文件夹；废纸篓中的会话仍占有其文件，"
      + "只有不再被引用的工作空间才能清理。",
    ["Deleted conversations can be restored with their history, attachments and snapshots. Permanent deletion "
      + "does not delete their working files."]:
      "已删除的会话可以连同历史、附件和快照一起恢复。永久删除不会删除它们的工作文件。",
    ["The terminal has the same sessions: `freehand -c` continues the latest one here, `freehand --resume` "
      + "picks one."]: "终端里也是同一批会话：`freehand -c` 继续这里最近的一个，`freehand --resume` 可以挑选。",
    ["Start your dev server in Terminal, then connect here. This does not start commands or proxy credentials. "
      + "Only local servers are allowed."]:
      "先在终端启动开发服务器，再在这里连接。这里不会运行命令，也不会代理凭据，只允许本机服务。",
    "Side-by-side diff": "并排显示差异", "Wrap diff lines": "差异自动换行",
    "↑ ↓ to choose · Enter to open · Esc to close": "↑ ↓ 选择 · Enter 打开 · Esc 关闭",
    "Quick switcher results": "快速切换结果", "Clear": "清屏", "Send Ctrl-C": "发送 Ctrl-C",
    "Clear the screen": "清屏", "Hide the terminal": "隐藏终端", "Dismiss": "关闭提示",
    "Previous match": "上一个匹配", "Next match": "下一个匹配", "Sessions": "会话", "Suggestions": "建议",
    "Details": "详情", "Conversation turns": "会话轮次", "Conversation preview": "会话预览", "Undo": "撤销",
    "Only archived sessions": "只有已归档的会话", "Unarchive": "取消归档",
    "Archived": "已归档", "Unarchived": "已取消归档", "Pinned to the top": "已置顶", "Unpinned": "已取消置顶",
  });
  // the first things a new person meets: connecting a model, and whether a folder is trusted
  Object.assign(zh, {
    "Freehand talks to the model service you choose, with your own account or key.":
      "Freehand 直接连接你选择的模型服务，使用你自己的账户或密钥。",
    "Connect a model to send this. Your message stays here until you do.": "连接一个模型后才能发送，消息会一直留在这里。",
    "Use your ChatGPT plan": "使用你的 ChatGPT 订阅", "Paste an OpenAI API key": "粘贴 OpenAI API 密钥",
    "Billed to your API account": "按你的 API 账户计费", "Paste an Anthropic API key": "粘贴 Anthropic API 密钥",
    "Claude models": "Claude 系列模型", "Other providers": "其他服务商", "More services": "更多服务", "API key": "API 密钥",
    "Pick the service you have an account with to start.": "选择一个你有账户的服务开始。",
    "Freehand talks to the service directly, with your own account or key.":
      "Freehand 直接连接服务，使用你自己的账户或密钥。",
    "DeepSeek, OpenRouter, Gemini, Kimi, Qwen…": "DeepSeek、OpenRouter、Gemini、Kimi、通义千问…",
    "Do you trust the files in this folder?": "你信任这个文件夹里的文件吗？",
    "Yes, I trust this folder": "是，我信任这个文件夹", "No": "否",
    "Its AGENTS.md and project skills are loaded": "会加载其中的 AGENTS.md 和项目技能",
    "Its AGENTS.md and project skills are left out": "不会加载其中的 AGENTS.md 和项目技能",
    ["Either way, commands run with your permissions: Freehand has no sandbox. Use a container for code you do not "
      + "trust."]: "无论如何选择，命令都以你的权限运行：Freehand 没有沙箱。不信任的代码请放在容器中运行。",
    "Delete this session?": "删除这个会话？", "A title for this session.": "为这个会话起个标题。",
  });
  patterns.push(
    [new RegExp("^(.+)\\nEither way, commands run with your permissions: Freehand has no sandbox\\. "
      + "Use a container for code you do not trust\\.$"),
     "$1\n无论如何选择，命令都以你的权限运行：Freehand 没有沙箱。不信任的代码请放在容器中运行。"],
    [new RegExp("^“(.+)”\\nIt is moved to the trash folder in Freehand's home, not erased\\. "
      + "The files it changed stay as they are\\.$"),
     "“$1”\n它会被移到 Freehand 主目录的废纸篓，而不是被抹除。它改动过的文件保持原样。"],
  );
  // what the foot of the page says after an action (said with a capital)
  Object.assign(zh, {
    "Archived: out of the list, and found by search": "已归档：不再显示在列表中，仍可通过搜索找到",
    "Back in the list": "已回到列表", "Pinned to the top of the list": "已置顶", "Restored": "已恢复",
    "Rewound": "已回退", "Nothing to revert": "没有可还原的改动", "Copy saved": "副本已保存",
    "Skill saved": "技能已保存", "Sent in place of the earlier message": "已替换之前的消息并发送",
    "This waits until the model is done": "请等模型完成当前工作", "Open a session to use this file.": "请先打开一个会话再使用此文件。",
    "Still stopping — try again in a moment": "仍在停止中，请稍后再试",
    "Wait for the attached files to finish reading": "请等待附件读取完成",
    "Some attachments could not be added. Remove or reattach the failed files before sending.":
      "部分附件添加失败。请先移除或重新添加失败的文件，再发送消息。",
    "Requires a local file path": "需要本地文件路径",
    "Paths inserted only — file contents are not attached": "仅插入了路径，文件内容没有作为附件",
    "This is the folder Freehand was opened in: it stays": "这是 Freehand 启动时所在的文件夹，会一直保留",
    "This session was deleted (moved to Freehand's trash folder)": "该会话已删除（已移入 Freehand 的废纸篓）",
    "The sign-in could not start": "无法开始登录",
    "Choose a unique modified shortcut. Editing and system shortcuts are reserved.":
      "请选择一个未被占用、带修饰键的快捷键。编辑类和系统快捷键已被保留。",
    "Native shortcut settings could not be updated.": "无法更新系统菜单中的快捷键。",
    "Worktree created. New conversations here have an isolated working folder.":
      "工作树已创建，在这里新建的会话会使用独立的工作文件夹。",
  });
  patterns.push(
    [/^(\d+) files? restored$/, "已恢复 $1 个文件"], [/^Reverted (\d+) files?$/, "已还原 $1 个文件"],
    [/^Model: (.+), for this new session$/, "模型：$1，用于这个新会话"],
    [/^Model: (.+), from your next message$/, "模型：$1，从下一条消息起生效"],
    [/^“(.+)” is done$/, "“$1”已完成"],
    [/^Add to favorites \((.+)\)$/, "加入收藏（$1）"], [/^Remove from favorites \((.+)\)$/, "取消收藏（$1）"],
    [/^Hide the sidebar \((.+)\)$/, "隐藏侧栏（$1）"], [/^Show the sidebar \((.+)\)$/, "显示侧栏（$1）"],
    [/^Sessions, projects and actions \((.+)\)$/, "会话、项目与操作（$1）"],
    // by name: a session called "Rotate the API key" keeps its title
    [new RegExp("^((?:OpenAI|Anthropic|OpenRouter|Google Gemini|DeepSeek|Moonshot Kimi|Alibaba Qwen|Z\\.ai GLM"
      + "|Zhipu GLM|MiniMax|xAI|Groq|Mistral)(?: \\(CN\\))?) API key$"), "$1 API 密钥"],
    [/^More providers \((\d+)\)…$/, "更多服务商（$1）…"],
    [/^New sessions use the (.+) API at (.+)\.$/, "新会话使用 $1 接口，地址为 $2。"],
    [/^New sessions use the (.+) API\.$/, "新会话使用 $1 接口。"],
    [/^No file has changed since “(.+)”\.$/, "自“$1”以来没有文件改动。"],
    [/^\$([\d.,]+) estimated · (\d+) sessions?$/, "预估 $$$1 · $2 个会话"],
    [/^([\d,]+) input tokens · ([\d,]+) output tokens$/, "输入 $1 tokens · 输出 $2 tokens"],
    [/^(.+) in managed workspaces · (.+) disk space available$/, "托管工作空间占用 $1 · 磁盘可用 $2"],
  );
  // the settings window and the side panel, as redrawn: pages of grouped rows, a panel with tabs in its header
  Object.assign(zh, {
    "Shortcuts": "快捷键", "Advanced": "高级", "Tools": "工具", "Data": "数据",
    "Progress updates": "进度汇报",
    ["Restart the local service to use progress updates. Reloading the window only refreshes "
      + "the interface."]: "重启本地服务后即可使用进度汇报，仅重新加载窗口不会更新后端服务。",
    ["Restart the local service to use progress updates. Reloading the window only refreshes "
      + "the interface. Stop and restart freehand web, then reopen its address."]:
      "重启本地服务后即可使用进度汇报。请停止并重新启动 freehand web，然后打开新的地址；仅刷新页面不会更新后端。",
    "Restart required": "需要重启服务",
    "Progress updates saved": "进度汇报设置已保存",
    "Apply progress updates to": "进度汇报应用于",
    "Brief updates before tools, at key findings and when work goes quiet. On by default.":
      "在调用工具前、有重要发现或持续未汇报时简短更新。默认开启。",
    "Next question": "下一问建议", "Enable next-question suggestions?": "开启下一问建议？",
    "Enable suggestions": "开启建议", "Next-question suggestions saved": "下一问建议设置已保存",
    "Apply next-question suggestions to": "下一问建议应用于", "Suggested next message": "下一条消息建议",
    ["A suggested next message after a reply. Tab or → accepts; nothing is sent automatically. Off by default."]:
      "回复后显示一条下一问建议。按 Tab、→ 或点击采用，不会自动发送。默认关闭。",
    ["This may increase your costs. Each suggestion sends recent conversation text to this conversation's "
      + "model in a separate request, not included in its cost counter. Cancelling cannot undo tokens already "
      + "billed. Suggestions never send themselves."]:
      "这可能会增加您的费用。每条建议会通过独立请求，将近期对话文字发给当前会话所用的模型，"
      + "不计入会话内的费用统计。取消无法撤销已计费的 tokens。建议绝不会自动发送。",
    ["Restart the local service to use next-question suggestions. Reloading the window only refreshes "
      + "the interface."]: "重启本地服务后即可使用下一问建议，仅重新加载窗口不会更新后端服务。",
    ["Restart the local service to use next-question suggestions. Reloading the window only refreshes "
      + "the interface. Stop and restart freehand web, then reopen its address."]:
      "重启本地服务后即可使用下一问建议。请停止并重新启动 freehand web，然后打开新的地址；仅刷新页面不会更新后端。",
    "Applies after the current turn": "将在当前轮次结束后生效",
    "This conversation and new ones": "当前会话及新会话",
    "How conversations behave, and when Freehand asks for your attention.": "会话如何运作，以及 Freehand 何时提醒你。",
    "Theme, type and spacing. The theme follows you to every window.": "主题、文字与间距。主题会同步到每个窗口。",
    "Keys for what you do most. Choose one and press the new keys.": "常用操作的快捷键。点击后按下新的组合键。",
    "The services that run your models. Keys stay on this computer.": "运行模型的服务。密钥只保存在这台电脑上。",
    "What happens when a long conversation outgrows the model's context window.":
      "长对话超出模型上下文窗口时的处理方式。",
    "Tools from MCP servers. The model reaches them from bash with freehand mcp.":
      "来自 MCP 服务器的工具。模型通过 bash 中的 freehand mcp 使用它们。",
    "Instructions you keep for particular kinds of task, read by the model when one matches.":
      "为特定任务准备的说明，任务匹配时模型会读取。",
    "What your conversations cost, estimated from the tokens they used.": "根据用量估算的会话花费。",
    "Folders Freehand made so a conversation could work apart from your checkout.":
      "Freehand 为会话单独创建的工作目录，与你的检出互不干扰。",
    "Deleted conversations, with their history, until you delete them for good.": "已删除的会话及其记录，直到你永久删除。",
    "Defaults for new conversations: protocol, endpoint and limits.": "新会话的默认设置：协议、地址与限制。",
    "The model new conversations use, and how Freehand reaches it. Open conversations keep theirs.":
      "新会话使用的模型，以及 Freehand 如何连接它。已打开的会话保持不变。",
    "Sign in or save a key once; every connection to that service uses it. Keys stay on this computer.":
      "登录或保存一次密钥，连接该服务的所有连接都会使用它。密钥保存在本机。",
    "Accounts and keys": "账户与密钥", "More providers": "更多服务商", "Fewer providers": "收起服务商",
    "New conversations": "新会话", "Service": "服务", "Change…": "更改…", "From environment": "来自环境变量",
    "Saved": "已保存", "Signed in": "已登录",
    "New conversations use": "新会话使用", "Default": "默认", "Make default": "设为默认",
    "Save and make default": "保存并设为默认", "Advanced…": "高级…", "Custom endpoint": "自定义地址",
    "Your gateway": "你的网关", "Protocol, endpoint and limits": "协议、地址与限制",
    "New conversations use this service": "新会话使用这个服务",
    "New conversations will use this service": "新会话将使用这个服务",
    "Remove the saved key?": "移除已保存的密钥？", "key removed": "密钥已移除",
    "Pick another service below with Make default. Conversations already open keep the one they started with.":
      "可在下方用“设为默认”换一个服务。已打开的会话继续使用它开始时的服务。",
    "Keys are kept in auth.json in Freehand's home, readable by your account only, and never shown again once saved.":
      "密钥保存在 Freehand 目录的 auth.json 中，仅你的账户可读，保存后不会再显示。",
    "As text, as a title you can open, or not at all":
      "显示为文字、可展开的标题，或不显示",
    "Open files in": "打开文件方式", "The editor that Open in editor uses": "“在编辑器中打开”使用的编辑器",
    "When a reply is ready": "回复完成时",
    "A notification, while you are in another window or conversation": "当你在其他窗口或会话中时发送通知",
    "Notify when a reply is ready": "回复完成时通知",
    ["Notifications are blocked for this page: allow them in the browser's settings for this site, then turn "
      + "this on again."]: "此页面的通知已被阻止：请在浏览器的站点设置中允许通知，然后再次开启。",
    "Servers": "服务器", "No MCP servers yet.": "还没有 MCP 服务器。",
    "How the model refers to it": "模型如何称呼它", "Command or address": "命令或地址",
    "What starts it, or its http(s) address": "启动它的命令，或它的 http(s) 地址", "Environment": "环境变量",
    "NAME=VALUE pairs (headers, for an address)": "NAME=VALUE 形式（地址则为请求头）", "Add server": "添加服务器",
    "Ask the server which tools it offers": "询问服务器提供哪些工具", "Asking…": "正在询问…",
    "It answers, and offers no tools.": "它有响应，但没有提供工具。",
    "From this project": "来自此项目", "Instructions for every conversation": "每个会话的说明",
    "Where things are": "文件位置",
    "The terminal has the same conversations: freehand -c continues the latest one here, freehand --resume picks one.":
      "终端里是同样的会话：freehand -c 继续最近的一个，freehand --resume 选择一个。",
    "No changes yet": "还没有改动", "Nothing changed": "没有改动", "Changes are not tracked here": "这里不跟踪改动",
    "Side by side": "左右对比", "Wrap long lines": "长行换行",
    "Its own folder": "独立目录", "Search projects": "搜索项目", "Choose a project": "选择项目",
    "No project matches": "没有匹配的项目", "New conversation here": "在这里新建会话",
    "Preview a local site": "预览本地网站", "Open a terminal": "打开终端",
    "Load again": "重新加载", "Open in your browser": "在浏览器中打开", "As wide as the panel": "与面板同宽",
    "As wide as a phone": "手机宽度", "Development server URL": "开发服务器地址",
    "Nothing to commit": "没有可提交的内容", "Git actions": "Git 操作",
    "Close (Esc)": "关闭（Esc）", "Show": "显示", "Sort by": "排序",
    "View options and actions": "显示选项与操作", "Folder actions": "文件夹操作", "Filter this folder": "筛选当前文件夹",
  });
  patterns.push(
    [/^(\d+)% left$/, "剩余 $1%"], [/^Resets in (.+)$/, "$1 后重置"], [/^(\d+)h limit$/, "$1 小时限额"],
    [/^(\d+)-day limit$/, "$1 天限额"], [/^Weekly limit$/, "每周限额"],
    [/^(.+) · Through your gateway$/, "$1 · 通过你的网关"],
    [/^(.+) · The (.+) API, at (.+)$/, "$1 · $2 接口，地址 $3"],
    [/^(.+) · The (.+) API$/, "$1 · $2 接口"],
    [/^The (.+) API, through your gateway$/, "$1 接口，经由你的网关"], [/^The (.+) API, at (.+)$/, "$1 接口，地址 $2"],
    [/^The (.+) API$/, "$1 接口"], [/^New conversation in (.+)$/, "在 $1 中新建会话"],
    // a picker group pick, with the connection's name and the model both captured
    [/^New conversations will use (.+) with (.+)$/, "新会话将使用 $1 的 $2"],
    [/^Saved (.+) as (.+)'s default; new conversations will use (.+)$/,
      "$1 已保存为 $2 的默认模型；新会话将使用 $3"],
    [/^New conversations will use (.+)$/, "新会话将使用 $1"], [/^Paste ([A-Z][A-Z0-9_]*)…$/, "粘贴 $1…"],
    [/^(.+) saved; new conversations will use it$/, "$1 已保存，新会话将使用它"],
    [/^Remove (.+)\?$/, "移除 $1？"], [/^(.+) removed$/, "已移除 $1"], [/^(.+) added$/, "已添加 $1"],
    [/^Put every file back as it was since “(.+)”$/, "把所有文件恢复到“$1”之前"],
    [/^No file has changed since “(.+)”\. What the model edits shows up here, to review before you keep it\.$/,
      "自“$1”以来没有文件改动。模型编辑的内容会显示在这里，供你检查后保留。"],
    [/^(.+), given to the model at the start of every conversation$/, "$1，在每个会话开始时交给模型"],
    [/^Not written yet\. Write (.+) and the model reads it at the start of every conversation\.$/,
      "尚未创建。写好 $1 后，模型会在每个会话开始时读取。"],
  );
  // Português do Brasil: static controls plus text returned by the panel helpers.
  const ptBR = {
    "Read public HTTPS pages locally · /browser open URL":
      "Ler páginas HTTPS públicas · /browser open URL",
    "Synthesize supplied URLs with verified excerpts · /research question -- URL [URL ...]":
      "Pedir uma síntese ao modelo com trechos conferidos · /research pergunta -- URL",
    "Preview and manage local scheduled prompts while Desktop runs · /automate help":
      "Preparar e gerenciar tarefas agendadas · /automate help",
    "Set and track the steps for this conversation · /plan help":
      "Organizar as etapas da conversa · /plan help",
    "Define criteria, work on a goal and verify evidence · /goal help":
      "Definir uma meta, executá-la e registrar evidências · /goal help",
    "Pass an explicit summary to another local conversation in this project":
      "Passar um resumo para outra conversa local deste projeto",
    "Save workspace files or list saved checkpoints with --list":
      "Salvar arquivos ou listar pontos de restauração com --list",
    "Preview a checkpoint by ID, then add --apply to restore":
      "Conferir alterações antes de restaurar com --apply",
    "Manage background commands · start, status, output, cancel":
      "Gerenciar comandos em segundo plano",
    "Check staged text and Git identity · --outgoing checks local commits":
      "Conferir a identidade do Git e o conteúdo preparado para publicação",
    "Estimate current context by category":
      "Estimar o uso de contexto por categoria",
    "Summarize older messages using the current model":
      "Pedir ao modelo um resumo das mensagens antigas",
    "Local diagnostics · /doctor --live refreshes the model list":
      "Diagnóstico local · /doctor --live atualiza o catálogo",
    "Save a note for this folder, or use --global":
      "Salvar uma nota da pasta ou usar --global",
    "Find saved notes by keyword":
      "Buscar notas por palavra-chave",
    "Inspect compatible skill bundles or edit local skills":
      "Inspecionar pacotes de skills ou editar skills locais",
    "Search local history or manage notes, proposals and recall preferences":
      "Buscar no histórico e gerenciar notas e preferências",
    "Remove a saved note by number":
      "Remover uma nota pelo número",
    "Parallel workers · /swarm [2-4] goal or /swarm --async [--tools] goal":
      "Usar agentes em paralelo · /swarm [2-4] tarefa ou /swarm --async [--tools] tarefa",
    "Compare models, check usage and configure project profiles · /model-lab help":
      "Comparar modelos, conferir o uso e configurar perfis · /model-lab help",
    "Manage reusable teams · list, save, delete":
      "Gerenciar equipes reutilizáveis",
    "Usage, cache, speed, cost and context edits":
      "Ver uso, cache, velocidade, custos e edições do contexto",
    "prepare a plan, goal, review, handoff, schedule or research":
      "Montar o comando em Ações guiadas",
    "edit and import private skills":
      "Editar e importar skills privadas",
    "search history and manage memory":
      "Pesquisar o histórico e gerenciar a memória",
    "test models and manage project profiles":
      "Testar modelos e gerenciar perfis do projeto",
    "monitor workers and manage teams":
      "Acompanhar agentes e gerenciar equipes",
    "manage this session's background commands":
      "Gerenciar comandos em segundo plano nesta conversa",
    "Send this command directly, without attachments or queuing.":
      "Envie o comando diretamente, sem anexos nem fila.",
    "Use this command without attachments or queuing, when the session is idle.":
      "Envie o comando sem anexos e sem fila quando a conversa estiver livre.",
    "Codex Skills Center": "Central de habilidades do Codex",
    "working": "em andamento",
    "finished since you last looked": "concluída desde a última vez que você olhou",
    "draft in its input": "rascunho no campo de mensagem",
    "pinned": "fixada",
    "Menu of this session": "Menu desta sessão",
    "Active": "Ativa",
    "Existing local copy": "Cópia local existente",
    "Edited locally": "Editada localmente",
    "Local copy missing": "Cópia local ausente",
    "Search Codex skills": "Buscar habilidades do Codex",
    "Skill status": "Status da habilidade",
    "All skills": "Todas as habilidades",
    "Active imports": "Importações ativas",
    "Scan Codex": "Buscar no Codex",
    "Activate a skill to use it as a slash command. Imports stay out of ordinary prompts.":
      "Ative uma habilidade para usá-la como comando iniciado por /. As importações ficam fora dos prompts comuns.",
    "Missing from Codex": "Ausente no Codex",
    "Sync": "Sincronizar",
    "Deactivate": "Desativar",
    "Alias (optional)": "Nome alternativo (opcional)",
    "Activate": "Ativar",
    "Clear activation": "Limpar ativação",
    "Refresh Codex catalog": "Atualizar catálogo do Codex",
    "Scan to find skills available from your local Codex installation.":
      "Busque as habilidades disponíveis na instalação local do Codex.",
    "Loading skills…": "Carregando habilidades…",
    "Scanning Codex…": "Buscando no Codex…",
    "Awaiting first measured call": "Aguardando a primeira chamada com medição",
    "FREEHAND / INSIGHTS": "FREEHAND / ANÁLISE",
    "Close insights": "Fechar painel de análise",
    "Loading insights…": "Carregando análise…",
    "Insights could not be loaded.": "Não foi possível carregar a análise.",
    "Cost estimate": "Custo estimado",
    "USD · based on recorded prices": "USD · com base nos preços registrados",
    "Output rate": "Velocidade da saída",
    "End to end · timed calls with output": "De ponta a ponta · chamadas cronometradas com saída",
    "Input cache hit": "Aproveitamento do cache de entrada",
    "Model calls": "Chamadas ao modelo",
    "Context edits": "Alterações no contexto",
    "No context edit details were recorded for this session.":
      "Nenhum detalhe sobre alterações de contexto foi registrado nesta sessão.",
    "Session insights": "Análise da sessão",
    "Usage and context recorded for this conversation.": "Uso e contexto registrados para esta conversa.",
    "Session overview": "Visão geral da sessão",
    "Usage dashboard": "Painel de uso",
    "Context at last call": "Contexto na última chamada",
    "Last output rate": "Velocidade da última saída",
    "End to end for the latest timed call": "De ponta a ponta na última chamada cronometrada",
    "Cache writes": "Gravações no cache",
    "Input tokens written to cache": "Tokens de entrada gravados no cache",
    "Reported reasoning tokens": "Tokens de raciocínio informados",
    "Preview of items removed from or added to context.": "Prévia dos itens removidos ou adicionados ao contexto.",
    "← All edits": "← Todas as alterações",
    "This context edit is no longer available.": "Esta alteração no contexto não está mais disponível.",
    "No items.": "Nenhum item.",
    "No text preview for this item.": "Não há prévia de texto para este item.",
    "Usage period": "Período de uso",
    "Last 30 days": "Últimos 30 dias",
    "Last 90 days": "Últimos 90 dias",
    "Recorded model calls across local Freehand sessions.":
      "Chamadas a modelos registradas nas sessões locais do Freehand.",
    "Current session": "Sessão atual",
    "With calls in this period": "Com chamadas no período",
    "No recorded usage in this period.": "Nenhum uso registrado no período.",
    "Sessions by token usage": "Sessões por uso de tokens",
    "Session": "Sessão",
    "Tokens": "Tokens",
    "Cache hit": "Aproveitamento do cache",
    "Rate": "Velocidade",
    "Estimated tokens in current history": "Estimativa do histórico atual em tokens",
    "Web preview": "Prévia web",
    "Inbox": "Caixa de entrada",
    "Reply is ready": "Resposta pronta",
    "Reconnecting to the local service…": "Reconectando ao serviço local…",
    "Desktop recovery backup could not be saved. Check disk space.":
      "Não foi possível salvar a cópia de recuperação do aplicativo. Verifique o espaço em disco.",
    ["The app was updated. The local service will switch to the new version when running tasks finish."]:
      "O aplicativo foi atualizado. O serviço local passará à nova versão quando as tarefas em execução terminarem.",
    ["Start your dev server in a terminal, then type its address above. Only addresses on this computer open here."]:
      "Inicie seu servidor de desenvolvimento em um terminal e digite o endereço acima. Só são aceitos "
        + "endereços locais.",
    ["A project folder is yours and is never cleaned up here. A workspace of a conversation in the Trash stays "
      + "until that conversation is deleted for good."]:
      "As pastas dos seus projetos são suas e não são apagadas aqui. A área de trabalho de uma conversa na lixeira "
      + "é mantida até sua exclusão definitiva.",
    ["A conversation counts in the period it was last used in, whole; this is not an invoice. Not every service "
      + "reports its quota, and none is made up here."]:
      "Cada conversa conta por inteiro no período do último uso. Isto não é uma fatura. A cota só aparece quando "
      + "o serviço a informa.",
    ["Restoring brings back the history, attachments and snapshots. Deleting for good does not touch the files "
      + "a conversation changed."]:
      "A restauração recupera o histórico, os anexos e as capturas. A exclusão definitiva não altera os arquivos "
      + "que a conversa modificou.",
    ["Off: the model manages its own context. On: older messages are summarized once the context fills up, "
      + "and the original is archived."]:
      "Desativado: o modelo gerencia seu contexto. Ativado: quando o contexto enche, as mensagens "
        + "antigas são resumidas "
      + "e os originais são arquivados.",
    ["A summary loses detail and costs tokens of its own. A start above the window, less the headroom, "
      + "is capped there."]:
      "Resumir perde detalhes e consome tokens. O limite para iniciar não pode exceder o tamanho da janela "
      + "descontada a margem.",
    ["Use Continue with ChatGPT in Accounts and keys below to sign in. Signing in and choosing a default "
      + "connection are separate steps."]:
      "Use Continuar com o ChatGPT em Contas e chaves abaixo para entrar. Entrar e escolher uma conexão padrão "
      + "são etapas separadas.",
    ["Unspecified sends no tier. Model and effort stay unchanged. Availability and pricing depend on the service; "
      + "Priority/Fast can cost more. ChatGPT plan support is not confirmed. Applies to new conversations only."]:
      "A opção Não especificado omite o nível. O modelo e o esforço não mudam. A disponibilidade e o preço "
      + "dependem do serviço. Prioritário (rápido) pode custar mais. O suporte nos planos do ChatGPT não está "
      + "confirmado. A opção só afeta novas conversas.",
    ["Automatic prefers ChatGPT on OpenAI's own endpoint. Use API key for compatible services, "
      + "or no authentication for a local server."]:
      "O modo automático prioriza o login com ChatGPT no endpoint oficial da OpenAI. Use uma chave da API "
      + "para serviços compatíveis ou deixe sem autenticação para um servidor local.",
    ["Environment first, then saved credentials. Use a separate variable for a custom service to avoid reusing "
      + "another service's key."]:
      "Primeiro o ambiente, depois as credenciais salvas. Use uma variável separada para um serviço personalizado "
      + "para não reutilizar a chave de outro serviço.",
    ["Optional replacement. Stored in auth.json, not config.json. A key from the environment takes priority."]:
      "Substituição opcional. A chave fica em auth.json, nunca em config.json. A chave do ambiente tem prioridade.",
    ["Uses api_base, api_key_env, accounts and optional anthropic_api_base. Overrides the endpoint; "
      + "routes by model name."]:
      "Usa api_base, api_key_env, accounts e, opcionalmente, anthropic_api_base. Substitui o endpoint e roteia "
      + "pelo nome do modelo.",
    "The service's state for a bug report, without your files or keys":
      "Estado do serviço para relatar um erro. Não inclui seus arquivos nem suas chaves.",
    "Running turns stop a restart. Terminals close; conversations and drafts are kept.":
      "Rodadas em execução impedem o reinício. Os terminais fecham, mas as conversas e os rascunhos são mantidos.",
    ["Commands you run often in this project. Run starts one in a terminal of the conversation's folder; nothing "
      + "is sent to the model. They are kept in your Freehand settings, not in the repository."]:
      "Comandos que você executa com frequência neste projeto. Executar inicia o comando no terminal da pasta "
      + "da conversa. Nada é enviado ao modelo. Os comandos ficam nas configurações do Freehand, fora do repositório.",
    "Merge into the main folder…": "Mesclar na pasta principal…",
    "1 command": "1 comando",
    "Ran 1 command": "Executou 1 comando",
    "1 file": "1 arquivo",
    "1 file changed": "1 arquivo alterado",
    "1 file restored": "1 arquivo restaurado",
    "1 model": "1 modelo",
    "1 conversation": "1 conversa",
    "1 models found.": "1 modelo encontrado.",
    "Saved connections": "Conexões salvas",
    "Connection name": "Nome da conexão",
    "Service preset": "Predefinição do serviço",
    "Context window": "Janela de contexto",
    "Output token limit": "Limite de tokens de saída",
    "Override model ID": "Sobrescrever o ID do modelo",
    "Override reasoning_effort": "Sobrescrever reasoning_effort",
    "Override context_window": "Sobrescrever context_window",
    "Override max_output_tokens": "Sobrescrever max_output_tokens",
    "Override request_extra": "Sobrescrever request_extra",
    "Custom compatible service": "Serviço compatível personalizado",
    "ChatGPT sign-in": "Entrar com o ChatGPT",
    "Ollama (local)": "Ollama (local)",
    "LM Studio (local)": "LM Studio (local)",
    "Current connection": "Conexão atual",
    "Gateway": "Gateway",
    "Through your gateway": "Pelo seu gateway",
    "Authentication": "Autenticação",
    "Endpoint key": "Chave do endpoint",
    "Available models": "Modelos disponíveis",
    "Collapse queued message": "Recolher mensagem na fila",
    "Waiting messages": "Mensagens na fila",
    "Queued for after this turn": "Na fila para depois desta rodada",
    "Waiting to be sent": "Aguardando envio",
    ["This running service cannot queue a separate turn. Your message has not been sent. Wait for running "
      + "tasks to finish, then restart the local service; reloading the window is not enough."]:
      "O serviço atual não pode colocar uma rodada separada na fila. Sua mensagem não foi enviada. Espere as "
      + "tarefas em execução terminarem e reinicie o serviço local. Recarregar a janela não basta.",
    "Confirm Undo": "Confirmar ação de desfazer",
    "Confirm": "Confirmar",
    "Revert file changes": "Reverter alterações nos arquivos",
    "The conversation will go back to before this message.": "A conversa voltará ao estado anterior a esta mensagem.",
    "No file changes to revert.": "Nenhuma alteração de arquivo para reverter.",
    "No saved file checkpoint for this message.": "Não há um ponto de restauração dos arquivos para esta mensagem.",
    "The file checkpoint is still being saved. Only the conversation will be undone.":
      "O ponto de restauração dos arquivos ainda está sendo salvo. Apenas a conversa voltará ao estado anterior.",
    "File preview unavailable. Your selection has not changed.":
      "Prévia dos arquivos indisponível. Sua seleção foi mantida.",
    "Files are checked again when you confirm.": "Os arquivos serão verificados novamente ao confirmar.",
    "Some file changes may not be listed. Files are checked again when you confirm.":
      "Algumas alterações podem não estar na lista. Os arquivos serão verificados novamente ao confirmar.",
    "The service returned an invalid file preview.": "O serviço retornou uma prévia de arquivos inválida.",
    ["This running service cannot preview this message. You can still choose whether to revert files; they "
      + "will be checked when you confirm."]:
      "O serviço atual não pode exibir a prévia desta mensagem. Você ainda pode optar por reverter os arquivos. "
      + "Eles serão verificados ao confirmar.",
    "Another conversation is working in this folder. Only the conversation will be undone.":
      "Outra conversa está trabalhando nesta pasta. Apenas a conversa voltará ao estado anterior.",
    "Search": "Buscar",
    "Filter sessions": "Filtrar sessões",
    "Navigation": "Navegação",
    "More actions…": "Mais ações…",
    "Export…": "Exportar…",
    "Loading changes…": "Carregando alterações…",
    "Archived conversations": "Conversas arquivadas",
    "Search in the sidebar": "Buscar na barra lateral",
    "Welcome to Freehand": "Boas-vindas ao Freehand",
    "Give the model a freehand.": "Dê liberdade para o modelo trabalhar.",
    "Your model. Your files. Room to get things done.": "Seu modelo. Seus arquivos. Espaço para trabalhar.",
    "Local file": "Arquivo local",
    "Attached files": "Arquivos anexados",
    "Add images or files (or paste, or drop them here)": "Adicione imagens ou arquivos (cole ou arraste até aqui)",
    "Ask anything, or describe a task": "Faça uma pergunta ou descreva uma tarefa",
    "Each conversation has its own local folder": "Cada conversa tem sua própria pasta local",
    "General": "Geral",
    "Tools & connections": "Ferramentas e conexões",
    "Workspace & data": "Área de trabalho e dados",
    "Application": "Aplicativo",
    "Settings sections": "Seções das configurações",
    "Settings section": "Seção das configurações",
    "Close settings": "Fechar configurações",
    "Workspace": "Área de trabalho",
    "Workspace tools": "Ferramentas da área de trabalho",
    "Workspace overview": "Visão geral da área de trabalho",
    "Hide terminal": "Ocultar terminal",
    "Language": "Idioma",
    "Font": "Fonte",
    "Density": "Densidade",
    "Keyboard shortcuts": "Atalhos de teclado",
    "Settings": "Configurações",
    "Account": "Conta",
    "Defaults": "Padrões",
    "MCP servers": "Servidores MCP",
    "Skills": "Habilidades",
    "About": "Sobre",
    "Close": "Fechar",
    "Cancel": "Cancelar",
    "OK": "OK",
    "Save": "Salvar",
    "Remove": "Remover",
    "Delete": "Excluir",
    "Replace": "Substituir",
    "Continue": "Continuar",
    "Open": "Abrir",
    "Copy path": "Copiar caminho",
    "Refresh": "Atualizar",
    "Copy": "Copiar",
    "Download": "Baixar",
    "Preview": "Visualizar",
    "Open in app": "Abrir no aplicativo",
    "File preview": "Prévia do arquivo",
    "Rendered": "Renderizado",
    "Source": "Código-fonte",
    "Show in Finder": "Mostrar no Finder",
    "Show in folder": "Mostrar na pasta",
    "Show rendered HTML": "Ver HTML renderizado",
    "Show HTML source": "Ver código-fonte HTML",
    "Show rendered Markdown": "Ver Markdown renderizado",
    "Show Markdown source": "Ver código-fonte Markdown",
    "No project": "Sem projeto",
    "New session": "Nova sessão",
    "New conversation": "Nova conversa",
    "Projects": "Projetos",
    "Conversations": "Conversas",
    "Go anywhere": "Ir para…",
    "Search sessions": "Buscar sessões",
    "Quick switcher": "Alternância rápida",
    "Files": "Arquivos",
    "Git": "Git",
    "Terminal": "Terminal",
    "Activity": "Atividade",
    "More…": "Mais…",
    "Loading…": "Carregando…",
    "Try again": "Tentar novamente",
    "Workbench": "Bancada de trabalho",
    "Working files": "Arquivos de trabalho",
    "Conversation data": "Dados da conversa",
    "All files": "Todos os arquivos",
    "Changed files": "Arquivos alterados",
    "Name": "Nome",
    "Recently modified": "Modificados recentemente",
    "Folder": "Pasta",
    "Editor": "Editor",
    "Save as…": "Salvar como…",
    "Feedback": "Comentários",
    "Review feedback": "Revisar comentários",
    "Comment / feedback": "Comentário",
    "Changes": "Alterações",
    "History": "Histórico",
    "Branches": "Branches",
    "Worktrees": "Diretórios de trabalho do Git",
    "Remotes": "Remotos",
    "Stage selected": "Preparar selecionados",
    "Unstage": "Retirar da área de preparação",
    "Discard unstaged…": "Descartar alterações não preparadas…",
    "Commit message": "Mensagem do commit",
    "Commit staged": "Criar commit com alterações preparadas",
    "Staged": "Preparadas",
    "Stashes": "Stashes",
    "Working tree clean": "Diretório de trabalho limpo",
    "No commits yet.": "Ainda não há commits.",
    "No stashes": "Sem stashes",
    "Fetch": "Buscar do remoto",
    "Pull": "Puxar",
    "Push": "Enviar ao remoto",
    "Switch": "Trocar",
    "Delete…": "Excluir…",
    "Merge…": "Mesclar…",
    "Remove…": "Remover…",
    "Create & switch branch…": "Criar e trocar de branch…",
    "Add remote…": "Adicionar remoto…",
    "Open project": "Abrir projeto",
    "New isolated worktree…": "Novo diretório de trabalho isolado…",
    "Stash (including untracked)": "Guardar alterações (inclui arquivos não rastreados)",
    "Pop stash": "Aplicar e remover stash",
    "New terminal": "Novo terminal",
    "Interrupt": "Interromper",
    "Clear screen": "Limpar tela",
    "Close terminal…": "Fechar terminal…",
    "Terminal input": "Entrada do terminal",
    "Connect / reload": "Conectar / recarregar",
    "Open in browser": "Abrir no navegador",
    "Desktop": "Computador",
    "Mobile": "Celular",
    "Local development server": "Servidor de desenvolvimento local",
    "Running": "Em execução",
    "Failed / interrupted": "Falhou ou foi interrompida",
    "Needs review": "A revisar",
    "All": "Todos",
    "Mark reviewed": "Marcar como revisada",
    "Stop": "Parar",
    "Clean up…": "Limpar…",
    "Restore": "Restaurar",
    "Delete permanently…": "Excluir permanentemente…",
    "Trash is empty.": "A lixeira está vazia.",
    "No managed workspaces yet.": "Ainda não há áreas de trabalho gerenciadas.",
    "This month": "Este mês",
    "Last 7 days": "Últimos 7 dias",
    "All time": "Todo o período",
    "Protocol": "Protocolo",
    "Default model": "Modelo padrão",
    "Custom API endpoint": "Endpoint personalizado da API",
    "API key environment variable": "Variável de ambiente da chave da API",
    "Reasoning effort": "Esforço de raciocínio",
    "Shell timeout (seconds)": "Tempo limite do shell (segundos)",
    "Retry wait cap (seconds, optional)": "Espera máxima das novas tentativas (segundos, opcional)",
    "Save defaults": "Salvar padrões",
    "HTTP request retries": "Novas tentativas de requisição HTTP",
    "Stream reconnect retries": "Tentativas de reconexão do fluxo",
    "Stream idle timeout (milliseconds)": "Tempo limite de inatividade do fluxo (milissegundos)",
    "Wait for network recovery": "Aguardar o retorno da rede",
    "On": "Ativado",
    "Waiting for network": "Aguardando a rede",
    "Retrying request": "Tentando a requisição novamente",
    "Retrying empty reply": "Tentando novamente após resposta vazia",
    "Reconnecting": "Reconectando",
    "Retrying now": "Tentando agora",
    "Falling back from WebSockets to HTTPS transport.": "Alternando de WebSockets para HTTPS.",
    "Connection interrupted — reconnecting…": "Conexão interrompida. Reconectando…",
    "Gateway JSON (api_base, api_key_env)": "JSON do gateway (api_base, api_key_env)",
    "Extra request parameters (JSON)": "Parâmetros extras da requisição (JSON)",
    "Shell environment policy (JSON)": "Política do ambiente do shell (JSON)",
    "Custom endpoint API key (optional; kept in credential storage)":
      "Chave da API do endpoint personalizado (opcional; guardada no armazenamento de credenciais)",
    "Skill name": "Nome da habilidade",
    "New skill": "Nova habilidade",
    "Save skill": "Salvar habilidade",
    "Edit": "Editar",
    "Import SKILL.md": "Importar SKILL.md",
    "Install & edit skills": "Instalar e editar habilidades",
    "Your instructions": "Suas instruções",
    "Endpoint & gateway": "Endpoint e gateway",
    "Language & shortcuts": "Idioma e atalhos",
    "Service health & recovery": "Estado e recuperação do serviço",
    "System": "Sistema",
    "Monospace": "Monoespaçada",
    "Serif": "Com serifa",
    "Comfortable": "Confortável",
    "Compact": "Compacta",
    "Font size": "Tamanho da fonte",
    "Default editor": "Editor padrão",
    "Sidebar": "Barra lateral",
    "Reset shortcuts": "Restaurar atalhos",
    "Press keys…": "Pressione as teclas…",
    "Copy diagnostics": "Copiar diagnóstico",
    "Flush drafts": "Gravar rascunhos agora",
    "Export current draft": "Exportar rascunho atual",
    "Restart service…": "Reiniciar serviço…",
    "Check for updates": "Verificar atualizações",
    "Configuration: valid": "Configuração válida",
    "Draft storage is connected.": "O armazenamento de rascunhos está conectado.",
    "Back up and reset invalid configuration": "Fazer backup e restaurar a configuração padrão",
    "Theme": "Tema",
    "Light": "Claro",
    "Dark": "Escuro",
    "Notifications": "Notificações",
    "Off": "Desativado",
    "Full": "Completo",
    "Titles": "Títulos",
    "Model": "Modelo",
    "Connect": "Conectar",
    "Sign out": "Sair da conta",
    "Sign in": "Entrar",
    "Add a server": "Adicionar um servidor",
    "Environment (or headers, for an address): NAME=VALUE, separated by spaces":
      "Variáveis de ambiente (ou cabeçalhos, para um endereço): NOME=VALOR, separados por espaços",
    "The command that starts it, or its address": "Comando de inicialização ou endereço",
    "Add": "Adicionar",
    "Pin": "Fixar",
    "Unpin": "Desafixar",
    "Archive": "Arquivar",
    "Rename": "Renomear",
    "Export": "Exportar",
    "Split": "Dividir",
    "Wrap": "Quebrar linhas",
    "Undo these": "Desfazer estas alterações",
    "Nothing here. Running, failed and unread conversations appear automatically.":
      "Nada por aqui. Conversas em execução, com falhas ou não lidas aparecem automaticamente.",
    "Choose New terminal to start a shell in this conversation's folder.":
      "Selecione Novo terminal para iniciar um shell na pasta desta conversa.",
    "If framing is blocked by the development server, open it in your browser instead.":
      "Se o servidor de desenvolvimento bloquear a incorporação, abra a página no navegador.",
    "Local session estimates, not a provider bill or remaining subscription quota.":
      "Estimativas das sessões locais. Os valores não representam a cobrança do provedor nem a cota disponível "
      + "da assinatura.",
    "Read only · first 1,000 rows / 100 columns": "Somente leitura · primeiras 1.000 linhas e 100 colunas",
    "Some models have unknown pricing; totals are incomplete.":
      "Alguns modelos não têm preços conhecidos. Os totais estão incompletos.",
    "Sent while the model worked": "Enviado enquanto o modelo trabalhava",
    "Send": "Enviar",
    "Stopped": "Interrompido",
    "Loading file…": "Carregando arquivo…",
    "Could not load this image.": "Não foi possível carregar esta imagem.",
    "Show fewer": "Mostrar menos",
    "No projects yet": "Ainda não há projetos",
    "Give the model a freehand!": "Dê liberdade para o modelo trabalhar!",
    "Connect a model": "Conectar um modelo",
    "One loop, one bash tool, and a transcript the model edits itself.":
      "Um ciclo, uma ferramenta Bash e um histórico que o próprio modelo edita.",
    "Work in": "Trabalhar em",
    "Keys and commands": "Teclas e comandos",
    "Revert this file…": "Reverter este arquivo…",
    "The diff is long; only its beginning is shown.": "A comparação é longa. Apenas o início é exibido.",
    "Copy the file's path": "Copiar o caminho do arquivo",
    "Use": "Usar",
    "Save & use": "Salvar e usar",
    "Credentials": "Credenciais",
    "Open the sign-in page": "Abrir a página de login",
    "Appearance": "Aparência",
    "Check": "Verificar",
    "None yet.": "Ainda não há nenhum.",
    "File path copied": "Caminho do arquivo copiado",
    "This document type has no inline preview. Download it or open it with an app instead.":
      "Este tipo de documento não pode ser visualizado aqui. Baixe ou abra em um aplicativo.",
    "This is a binary file or not UTF-8 text. Download it or open it with an app instead.":
      "Este arquivo é binário ou não contém texto UTF-8. Baixe ou abra em um aplicativo.",
    "Preview in sidebar": "Visualizar na barra lateral",
    "Browse files": "Explorar arquivos",
    "Preview unavailable": "Prévia indisponível",
    "Previewed files": "Arquivos em prévia",
    "Show PDF controls": "Mostrar controles de PDF",
    "Hide PDF controls": "Ocultar controles de PDF",
    "Open with default app": "Abrir com o aplicativo padrão",
    "Open in Preview": "Abrir no Pré-Visualização",
    "New session here": "Nova sessão aqui",
    "Copy its path": "Copiar caminho",
    "Remove from the sidebar": "Remover da barra lateral",
    "Export as a web page": "Exportar como página web",
    "Export as Markdown": "Exportar como Markdown",
    "Add a project…": "Adicionar um projeto…",
    "What the files changed": "Alterações nos arquivos",
    "Undo those changes": "Desfazer essas alterações",
    "Go back to an earlier message": "Voltar a uma mensagem anterior",
    "Look inside the model's context": "Ver o contexto do modelo",
    "Copy the last reply": "Copiar a última resposta",
    "Copy working directory": "Copiar diretório de trabalho",
    "Copied": "Copiado",
    "Copy reply": "Copiar resposta",
    "Show it whole": "Mostrar por inteiro",
    "Image preview": "Prévia da imagem",
    "Preview image": "Visualizar imagem",
    "Previous image": "Imagem anterior",
    "Next image": "Próxima imagem",
    "Zoom in": "Ampliar",
    "Zoom out": "Reduzir",
    "Zoom level": "Nível de zoom",
    "Actual size": "Tamanho real",
    "Fit": "Ajustar",
    "Fit to window": "Ajustar à janela",
    "Scroll to zoom · Drag to pan · Double-click to fit":
      "Role para ampliar ou reduzir · Arraste para mover · Clique duas vezes para ajustar",
    "Could not reach the clipboard": "Não foi possível acessar a área de transferência",
    "Nothing to copy yet": "Ainda não há nada para copiar",
    "Moved to the trash": "Movido para a lixeira",
    "Key removed": "Chave removida",
    "Branched into a new chat": "Nova conversa criada a partir desta",
    "Nothing to go back to yet": "Ainda não há para onde voltar",
    "There is no session yet": "Ainda não há uma sessão",
    "No session yet": "Nenhuma sessão ainda",
    "No file has changed since your last message": "Nenhum arquivo mudou desde sua última mensagem",
    "Finish signing in in your browser": "Conclua o login no navegador",
    "Each new session gets its own local work folder. Files stay when you close the app.":
      "Cada nova sessão tem uma pasta de trabalho local. Os arquivos ficam nela ao fechar o aplicativo.",
    "/ commands · @ files · ! your own shell": "/ comandos · @ arquivos · ! seu shell",
    "Enter steers · ⌘Enter queues · Esc stops": "Enter orienta · ⌘Enter põe na fila · Esc interrompe",
    "Enter steers · Ctrl+Enter queues · Esc stops": "Enter orienta · Ctrl+Enter põe na fila · Esc interrompe",
    "Enter sends for the next step · ⌘Enter queues · Esc stops":
      "Enter envia para a próxima etapa · ⌘Enter põe na fila · Esc interrompe",
    "Enter sends for the next step · Ctrl+Enter queues · Esc stops":
      "Enter envia para a próxima etapa · Ctrl+Enter põe na fila · Esc interrompe",
    "Enter sends · ⌘Enter queues · Shift+Enter new line":
      "Enter envia · ⌘Enter põe na fila · Shift+Enter insere uma linha",
    "Enter sends · Ctrl+Enter queues · Shift+Enter new line":
      "Enter envia · Ctrl+Enter põe na fila · Shift+Enter insere uma linha",
    "Queued messages were not sent; they are back in the input.":
      "As mensagens da fila não foram enviadas e voltaram ao campo de entrada.",
    "Steer (Enter)": "Orientar (Enter)",
    "send; while working, steer": "enviar ou orientar durante o trabalho",
    "queue until the current turn finishes": "colocar na fila até o fim da rodada atual",
    "Esc stops the model · Enter steers it as it works": "Esc interrompe o modelo · Enter o orienta durante o trabalho",
    "Esc stops the model · Enter queues a message for its next step":
      "Esc interrompe o modelo · Enter põe a mensagem na fila para a próxima etapa",
    "Working in another Freehand window or terminal: followed here as it goes":
      "Em outra janela ou terminal do Freehand. Acompanhe o progresso aqui.",
    "Stopping…": "Interrompendo…",
    "Working": "Trabalhando",
    "Worked": "Trabalhou",
    "Back to latest ↓": "Voltar ao mais recente ↓",
    "What should the model do?": "O que o modelo deve fazer?",
    "Message to the model": "Mensagem para o modelo",
    "Model and reasoning effort": "Modelo e esforço de raciocínio",
    "Attach images or files": "Anexar imagens ou arquivos",
    "Session menu": "Menu da sessão",
    "Rename (Enter or F2)": "Renomear (Enter ou F2)",
    "Find in this conversation": "Buscar nesta conversa",
    "Appearance & keys": "Aparência e atalhos",
    "Connections": "Conexões",
    "Usage": "Uso",
    "Workspaces": "Áreas de trabalho",
    "Trash": "Lixeira",
    "Service health": "Estado do serviço",
    "Activity: running, failed and unread conversations": "Atividade: conversas em execução, com falhas ou não lidas",
    "Pinned": "Fixadas",
    "Undo": "Desfazer",
    "Added": "Adicionado",
    "Changed": "Alterado",
    "Removed": "Removido",
    "Rewind": "Voltar",
    "Branch": "Branch",
    "Rename…": "Renomear…",
    "Archive…": "Arquivar…",
    "Show more": "Mostrar mais",
    "Sessions, projects and actions": "Sessões, projetos e ações",
    "Search sessions, projects and actions…": "Buscar sessões, projetos e ações…",
    "Sessions": "Sessões",
    "Actions": "Ações",
    "No title": "Sem título",
    "(no title)": "(sem título)",
    "No conversations yet": "Ainda não há conversas",
    "No sessions yet": "Ainda não há sessões",
    "High": "Alto",
    "Medium": "Médio",
    "Low": "Baixo",
    "Minimal": "Mínimo",
    "Max": "Máximo",
    "Extra high": "Muito alto",
    "Context": "Contexto",
    "Hide the sidebar": "Ocultar a barra lateral",
    "Close the sidebar": "Fechar a barra lateral",
    "Show the sidebar": "Mostrar a barra lateral",
    "New conversation without a project": "Nova conversa sem projeto",
    "Add a project": "Adicionar um projeto",
    "Add a project: a folder to work in": "Adicionar um projeto: escolha uma pasta de trabalho",
    "Resize sessions sidebar": "Redimensionar a barra de sessões",
    "Resize details panel": "Redimensionar o painel de detalhes",
    "The branch the work is on": "Branch em que o trabalho está",
    "Send (Enter)": "Enviar (Enter)",
    "Stop (Esc)": "Parar (Esc)",
    "Send to the model as it works (Enter)": "Enviar enquanto o modelo trabalha (Enter)",
    "The model works on this session elsewhere; send once it is done":
      "O modelo trabalha nesta sessão em outro lugar. Envie quando ele terminar.",
    "Pin to the top": "Fixar no topo",
    "Search models": "Buscar modelos",
    "Models": "Modelos",
    "Favorites": "Favoritos",
    "Recent": "Recentes",
    "All models": "Todos os modelos",
    "Loading models…": "Carregando modelos…",
    "Other connections' models": "Modelos de outras conexões",
    "This connection lists no models.": "Esta conexão não lista modelos.",
    "Add a key or sign in under Settings → Models.": "Adicione uma chave ou entre em Configurações → Modelos.",
    "This service does not list its models. Type a model's name to use it.":
      "Este serviço não lista os modelos. Digite o nome de um modelo para usá-lo.",
    ["Kept in auth.json in Freehand's home, readable by your account only. A key is never shown again once "
      + "saved."]:
      "As chaves ficam no auth.json da pasta do Freehand, acessível apenas pela sua conta. Depois de salva, a "
      + "chave não volta a ser exibida.",
    "Your ChatGPT plan": "Seu plano do ChatGPT",
    "Continue with ChatGPT": "Continuar com o ChatGPT",
    "Add a key": "Adicionar uma chave",
    "Hide other providers": "Ocultar outros provedores",
    "saved": "salvo",
    "The model's thinking": "Raciocínio do modelo",
    "Shown as text, as one line each to open, or not at all": "Exibir como texto, como linhas expansíveis ou ocultar",
    "Text": "Texto",
    "Hidden": "Oculto",
    "Conversation": "Conversa",
    "When a turn ends while you are elsewhere": "Quando uma rodada termina enquanto você está em outro lugar",
    "A system notification": "Uma notificação do sistema",
    "Quiet": "Silencioso",
    "Notify": "Notificar",
    ["Notifications are blocked for this page: allow them in the browser's settings for this site, then "
      + "choose Notify again."]:
      "As notificações desta página estão bloqueadas. Permita notificações para este site nas configurações do "
      + "navegador e selecione Notificar novamente.",
    "This browser cannot show notifications.": "Este navegador não pode exibir notificações.",
    "Nothing spent in this period.": "Nenhum gasto neste período.",
    "Open in editor": "Abrir no editor",
    "Automatic compaction": "Compactação automática",
    "Choose how Freehand looks and works.": "Escolha a aparência e o comportamento do Freehand.",
    "Select a shortcut and press new keys. Esc cancels.":
      "Selecione um atalho e pressione as novas teclas. Esc cancela.",
    "Terminal drawer": "Painel do terminal",
    "Side panel": "Painel lateral",
    ["Defaults for new conversations. Existing conversations keep their configuration. Keys stay in Account "
      + "settings or environment variables, never in the endpoint URL."]:
      "Padrões para novas conversas. As existentes mantêm a configuração. Guarde as chaves nas configurações da "
      + "conta ou em variáveis de ambiente, nunca no endereço do endpoint.",
    ["A session is told their names; the model reaches them from bash with `freehand mcp`, and lists a "
      + "server's tools only when it wants them."]:
      "A sessão recebe os nomes. O modelo usa freehand mcp no Bash e lista as ferramentas do servidor quando "
      + "precisa delas.",
    ["Instructions you keep for particular kinds of task, one SKILL.md each. A session is told their names "
      + "and descriptions; the model reads one when the task matches."]:
      "Instruções para tipos específicos de tarefa, uma por SKILL.md. A sessão recebe os nomes e as descrições; "
      + "o modelo lê a instrução quando ela se aplica.",
    ["Install a local SKILL.md or paste text below. Review it before installing. Only user skills are "
      + "editable here. Project skills stay in their project. No installer is run."]:
      "Instale um SKILL.md local ou cole o texto abaixo. Revise antes de instalar. Aqui só é possível editar "
      + "suas próprias habilidades. As do projeto ficam no projeto. Nenhum instalador é executado.",
    ["Time filters include whole sessions last updated in the period, not exact invoice periods. Provider "
      + "quota is not exposed by all APIs; no balance is invented here."]:
      "O filtro inclui sessões inteiras atualizadas no período. Os períodos de cobrança podem ser diferentes. A "
      + "cota aparece apenas quando o provedor a informa.",
    "Monthly budget (USD, informational; does not stop models)":
      "Orçamento mensal (USD, informativo; não interrompe os modelos)",
    "No budget": "Sem orçamento",
    "Estimated cost over time": "Custo estimado ao longo do tempo",
    ["No project folders are persistent, not temporary. Forks can share one folder. Trash still owns its "
      + "files; only unreferenced workspaces can be cleaned."]:
      "Pastas de conversas sem projeto são permanentes. Conversas derivadas podem compartilhar uma pasta. A "
      + "lixeira ainda usa os arquivos. Só é possível limpar áreas de trabalho sem referências.",
    ["Deleted conversations can be restored with their history, attachments and snapshots. Permanent "
      + "deletion does not delete their working files."]:
      "Conversas excluídas podem ser restauradas com o histórico, os anexos e as capturas. A exclusão permanente "
      + "não apaga os arquivos de trabalho.",
    ["The terminal has the same sessions: `freehand -c` continues the latest one here, `freehand --resume` "
      + "picks one."]:
      "O terminal usa as mesmas sessões: freehand -c continua a mais recente desta pasta; freehand --resume "
      + "permite escolher uma.",
    ["Start your dev server in Terminal, then connect here. This does not start commands or proxy "
      + "credentials. Only local servers are allowed."]:
      "Inicie o servidor de desenvolvimento no Terminal e conecte aqui. Só são aceitos servidores locais. A "
      + "conexão não executa comandos nem atua como proxy de credenciais.",
    "Side-by-side diff": "Comparação lado a lado",
    "Wrap diff lines": "Quebrar linhas da comparação",
    "↑ ↓ to choose · Enter to open · Esc to close": "↑ ↓ para escolher · Enter para abrir · Esc para fechar",
    "Quick switcher results": "Resultados da alternância rápida",
    "Clear": "Limpar",
    "Send Ctrl-C": "Enviar Ctrl-C",
    "Clear the screen": "Limpar a tela",
    "Hide the terminal": "Ocultar o terminal",
    "Dismiss": "Dispensar",
    "Previous match": "Ocorrência anterior",
    "Next match": "Próxima ocorrência",
    "Suggestions": "Sugestões",
    "Details": "Detalhes",
    "Conversation turns": "Rodadas da conversa",
    "Conversation preview": "Prévia da conversa",
    "Only archived sessions": "Apenas sessões arquivadas",
    "Unarchive": "Desarquivar",
    "Archived": "Arquivada",
    "Unarchived": "Desarquivada",
    "Pinned to the top": "Fixada no topo",
    "Unpinned": "Desafixada",
    "Freehand talks to the model service you choose, with your own account or key.":
      "O Freehand se conecta ao provedor escolhido com a sua conta ou chave.",
    "Connect a model to send this. Your message stays here until you do.":
      "Conecte um modelo para enviar. Sua mensagem fica aqui até lá.",
    "Use your ChatGPT plan": "Usar seu plano do ChatGPT",
    "Paste an OpenAI API key": "Cole uma chave de API da OpenAI",
    "Billed to your API account": "Cobrado na sua conta de API",
    "Paste an Anthropic API key": "Cole uma chave de API da Anthropic",
    "Claude models": "Modelos Claude",
    "Other providers": "Outros provedores",
    "More services": "Mais serviços",
    "API key": "Chave da API",
    "Pick the service you have an account with to start.": "Escolha um serviço em que você já tenha conta.",
    "Freehand talks to the service directly, with your own account or key.":
      "O Freehand se conecta diretamente ao serviço usando sua conta ou chave.",
    "DeepSeek, OpenRouter, Gemini, Kimi, Qwen…": "DeepSeek, OpenRouter, Gemini, Kimi, Qwen…",
    "Do you trust the files in this folder?": "Você confia nos arquivos desta pasta?",
    "Yes, I trust this folder": "Sim, confio nesta pasta",
    "No": "Não",
    "Its AGENTS.md and project skills are loaded": "O AGENTS.md e as habilidades do projeto serão carregados",
    "Its AGENTS.md and project skills are left out": "O AGENTS.md e as habilidades do projeto serão ignorados",
    ["Either way, commands run with your permissions: Freehand has no sandbox. Use a container for code you "
      + "do not trust."]:
      "Em ambos os casos, os comandos usam suas permissões: o Freehand não tem sandbox. Use um contêiner para "
      + "código em que você não confia.",
    "Delete this session?": "Excluir esta sessão?",
    "A title for this session.": "Um título para esta sessão.",
    "Archived: out of the list, and found by search": "Arquivada: oculta na lista, mas disponível na busca",
    "Back in the list": "De volta à lista",
    "Pinned to the top of the list": "Fixada no topo da lista",
    "Restored": "Restaurada",
    "Rewound": "Conversa revertida",
    "Nothing to revert": "Nada para reverter",
    "Copy saved": "Cópia salva",
    "Skill saved": "Habilidade salva",
    "Sent in place of the earlier message": "Enviada no lugar da mensagem anterior",
    "This waits until the model is done": "Esta mensagem aguarda o modelo terminar",
    "Open a session to use this file.": "Abra uma sessão para usar este arquivo.",
    "Still stopping — try again in a moment": "Ainda interrompendo. Tente novamente em instantes.",
    "Wait for the attached files to finish reading": "Aguarde a leitura dos arquivos anexados",
    "Some attachments could not be added. Remove or reattach the failed files before sending.":
      "Não foi possível adicionar alguns anexos. Remova ou anexe novamente os arquivos com falha antes de "
      + "enviar.",
    "Requires a local file path": "Requer o caminho de um arquivo local",
    "Paths inserted only — file contents are not attached":
      "Apenas os caminhos foram inseridos. O conteúdo dos arquivos não foi anexado.",
    "This is the folder Freehand was opened in: it stays":
      "Esta é a pasta em que o Freehand foi aberto. Ela será mantida.",
    "This session was deleted (moved to Freehand's trash folder)":
      "Esta sessão foi excluída (movida para a lixeira do Freehand)",
    "The sign-in could not start": "Não foi possível iniciar o login",
    "Choose a unique modified shortcut. Editing and system shortcuts are reserved.":
      "Escolha uma combinação única com modificadores. Os atalhos de edição e do sistema são reservados.",
    "Native shortcut settings could not be updated.": "Não foi possível atualizar os atalhos do aplicativo.",
    "Worktree created. New conversations here have an isolated working folder.":
      "Diretório de trabalho criado. Novas conversas aqui terão uma pasta isolada.",
    "Shortcuts": "Atalhos",
    "Advanced": "Avançado",
    "Tools": "Ferramentas",
    "Data": "Dados",
    "Progress updates": "Atualizações de progresso",
    "Restart the local service to use progress updates. Reloading the window only refreshes the interface.":
      "Reinicie o serviço local para usar as atualizações de progresso. Recarregar a janela só atualiza a "
      + "interface.",
    ["Restart the local service to use progress updates. Reloading the window only refreshes the interface. "
      + "Stop and restart freehand web, then reopen its address."]:
      "Para usar as atualizações de progresso, pare e reinicie o freehand web e abra seu endereço novamente. "
      + "Recarregar a janela só atualiza a interface.",
    "Restart required": "É preciso reiniciar",
    "Progress updates saved": "Preferência de progresso salva",
    "Apply progress updates to": "Aplicar as atualizações de progresso a",
    "Brief updates before tools, at key findings and when work goes quiet. On by default.":
      "Mensagens breves antes de usar ferramentas, ao descobrir algo relevante e quando o trabalho fica sem "
      + "notícias. Ativado por padrão.",
    "Next question": "Próxima pergunta",
    "Enable next-question suggestions?": "Ativar sugestões de próxima pergunta?",
    "Enable suggestions": "Ativar sugestões",
    "Next-question suggestions saved": "Preferência de sugestões salva",
    "Apply next-question suggestions to": "Aplicar as sugestões de próxima pergunta a",
    "Suggested next message": "Sugestão de próxima mensagem",
    ["A suggested next message after a reply. Tab or → accepts; nothing is sent automatically. Off by "
      + "default."]:
      "Sugere uma mensagem após a resposta. Aceite com Tab ou →. Nada é enviado automaticamente. Desativado por "
      + "padrão.",
    ["This may increase your costs. Each suggestion sends recent conversation text to this conversation's "
      + "model in a separate request, not included in its cost counter. Cancelling cannot undo tokens already "
      + "billed. Suggestions never send themselves."]:
      "As sugestões podem aumentar seus custos. Cada uma envia trechos recentes da conversa ao modelo atual em "
      + "uma requisição separada, fora do contador de custos da conversa. Cancelar não estorna tokens já cobrados. "
      + "Nenhuma sugestão é enviada como mensagem sem sua ação.",
    ["Restart the local service to use next-question suggestions. Reloading the window only refreshes the "
      + "interface."]:
      "Reinicie o serviço local para usar as sugestões de próxima pergunta. Recarregar a janela só atualiza a "
      + "interface.",
    ["Restart the local service to use next-question suggestions. Reloading the window only refreshes the "
      + "interface. Stop and restart freehand web, then reopen its address."]:
      "Para usar as sugestões de próxima pergunta, pare e reinicie o freehand web e abra seu endereço novamente. "
      + "Recarregar a janela só atualiza a interface.",
    "Applies after the current turn": "Entra em vigor após a rodada atual",
    "This conversation and new ones": "Esta conversa e as novas",
    "How conversations behave, and when Freehand asks for your attention.":
      "Como as conversas funcionam e quando o Freehand chama sua atenção.",
    "Theme, type and spacing. The theme follows you to every window.":
      "Tema, fonte e espaçamento. O tema vale para todas as janelas.",
    "Keys for what you do most. Choose one and press the new keys.":
      "Atalhos para as ações mais usadas. Escolha um e pressione a nova combinação.",
    "The services that run your models. Keys stay on this computer.":
      "Serviços que executam seus modelos. As chaves ficam neste computador.",
    "What happens when a long conversation outgrows the model's context window.":
      "O que acontece quando uma conversa excede a janela de contexto do modelo.",
    "Tools from MCP servers. The model reaches them from bash with freehand mcp.":
      "Ferramentas de servidores MCP. O modelo as usa no Bash com freehand mcp.",
    "Instructions you keep for particular kinds of task, read by the model when one matches.":
      "Instruções para tipos específicos de tarefa. O modelo as lê quando se aplicam.",
    "What your conversations cost, estimated from the tokens they used.":
      "Custo das conversas, estimado pelos tokens usados.",
    "Folders Freehand made so a conversation could work apart from your checkout.":
      "Pastas criadas pelo Freehand para que uma conversa trabalhe fora do seu diretório do Git.",
    "Deleted conversations, with their history, until you delete them for good.":
      "Conversas excluídas e seu histórico, até a exclusão definitiva.",
    "Defaults for new conversations: protocol, endpoint and limits.":
      "Padrões das novas conversas: protocolo, endpoint e limites.",
    "The model new conversations use, and how Freehand reaches it. Open conversations keep theirs.":
      "Modelo das novas conversas e forma de conexão ao serviço. Conversas abertas mantêm seu modelo.",
    "Sign in or save a key once; every connection to that service uses it. Keys stay on this computer.":
      "Entre na conta ou salve uma chave uma vez para todas as conexões do serviço. As chaves ficam neste "
      + "computador.",
    "Accounts and keys": "Contas e chaves",
    "More providers": "Mais provedores",
    "Fewer providers": "Menos provedores",
    "New conversations": "Novas conversas",
    "Service": "Serviço",
    "Change…": "Alterar…",
    "From environment": "Do ambiente",
    "Saved": "Salvo",
    "Signed in": "Sessão iniciada",
    "New conversations use": "Novas conversas usam",
    "Default": "Padrão",
    "Make default": "Definir como padrão",
    "Save and make default": "Salvar e definir como padrão",
    "Advanced…": "Avançado…",
    "Custom endpoint": "Endpoint personalizado",
    "Your gateway": "Seu gateway",
    "Protocol, endpoint and limits": "Protocolo, endpoint e limites",
    "New conversations use this service": "Novas conversas usam este serviço",
    "New conversations will use this service": "Novas conversas usarão este serviço",
    "Remove the saved key?": "Remover a chave salva?",
    "key removed": "chave removida",
    ["Pick another service below with Make default. Conversations already open keep the one they started "
      + "with."]:
      "Escolha outro serviço abaixo com Definir como padrão. Conversas já abertas mantêm o serviço com que "
      + "começaram.",
    ["Keys are kept in auth.json in Freehand's home, readable by your account only, and never shown again "
      + "once saved."]:
      "As chaves ficam no auth.json da pasta do Freehand, acessível apenas pela sua conta. Depois de salvas, "
      + "elas não voltam a ser exibidas.",
    "As text, as a title you can open, or not at all": "Exibir como texto, como título expansível ou ocultar",
    "Open files in": "Abrir arquivos em",
    "The editor that Open in editor uses": "Editor usado pela ação Abrir no editor",
    "When a reply is ready": "Quando uma resposta estiver pronta",
    "A notification, while you are in another window or conversation":
      "Uma notificação enquanto você estiver em outra janela ou conversa",
    "Notify when a reply is ready": "Notificar quando houver uma resposta",
    ["Notifications are blocked for this page: allow them in the browser's settings for this site, then "
      + "turn this on again."]:
      "As notificações desta página estão bloqueadas. Permita notificações para este site nas configurações do "
      + "navegador e ative a opção novamente.",
    "Servers": "Servidores",
    "No MCP servers yet.": "Ainda não há servidores MCP.",
    "How the model refers to it": "Como o modelo se refere a ele",
    "Command or address": "Comando ou endereço",
    "What starts it, or its http(s) address": "Comando de inicialização ou endereço HTTP(S)",
    "Environment": "Ambiente",
    "NAME=VALUE pairs (headers, for an address)": "Pares NAME=VALUE (cabeçalhos, no caso de um endereço)",
    "Add server": "Adicionar servidor",
    "Ask the server which tools it offers": "Perguntar ao servidor quais ferramentas ele oferece",
    "Asking…": "Consultando…",
    "It answers, and offers no tools.": "O servidor responde, mas não oferece ferramentas.",
    "From this project": "Deste projeto",
    "Instructions for every conversation": "Instruções para todas as conversas",
    "Where things are": "Onde encontrar os dados",
    ["The terminal has the same conversations: freehand -c continues the latest one here, freehand --resume "
      + "picks one."]:
      "O terminal usa as mesmas conversas: freehand -c continua a mais recente desta pasta; freehand --resume "
      + "permite escolher uma.",
    "No changes yet": "Ainda não há alterações",
    "Nothing changed": "Nada mudou",
    "Changes are not tracked here": "As alterações não são rastreadas aqui",
    "Side by side": "Lado a lado",
    "Wrap long lines": "Quebrar linhas longas",
    "Its own folder": "Pasta própria",
    "Search projects": "Buscar projetos",
    "Choose a project": "Escolher um projeto",
    "No project matches": "Nenhum projeto encontrado",
    "New conversation here": "Nova conversa aqui",
    "Preview a local site": "Visualizar um site local",
    "Open a terminal": "Abrir um terminal",
    "Load again": "Recarregar",
    "Open in your browser": "Abrir no navegador",
    "As wide as the panel": "Largura do painel",
    "As wide as a phone": "Largura de celular",
    "Development server URL": "URL do servidor de desenvolvimento",
    "Nothing to commit": "Nada para incluir no commit",
    "Git actions": "Ações do Git",
    "Close (Esc)": "Fechar (Esc)",
    "Show": "Mostrar",
    "Sort by": "Ordenar por",
    "View options and actions": "Opções de exibição e ações",
    "Folder actions": "Ações da pasta",
    "Filter this folder": "Filtrar esta pasta",
    "Check again": "Verificar novamente",
    "Connection check": "Verificação da conexão",
    "Check connection": "Verificar conexão",
    "Lists models using the saved address and credentials.": "Lista os modelos do endereço e das credenciais salvos.",
    "Saved · ": "Salvo · ",
    "Checking connection…": "Verificando conexão…",
    "No models listed; a model ID can still be entered manually.":
      "Nenhum modelo listado. Ainda é possível digitar o ID de um modelo.",
    "No conversation yet": "Ainda não há uma conversa",
    "A conversation's files, Git and preview show here. Starting one does not call a model.":
      "Os arquivos, o Git e a prévia de uma conversa aparecem aqui. Iniciar uma conversa não chama um modelo.",
    "Start a conversation": "Iniciar uma conversa",
    "Describe the change you want. It will be added to your draft, not sent automatically.":
      "Descreva a alteração desejada. Seu comentário vai para o rascunho e não é enviado automaticamente.",
    "Feedback added to draft": "Comentário adicionado ao rascunho",
    "Weekly limit": "Limite semanal",
    "Limit": "Limite",
    "Install Codex CLI…": "Instalar Codex CLI…",
    "Install the Codex CLI?": "Instalar o Codex CLI?",
    "Install": "Instalar",
    "Codex CLI was not installed.": "O Codex CLI não foi instalado.",
    "Manage usage ↗": "Gerenciar uso ↗",
    "Unknown model": "Modelo desconhecido",
    "No price": "Sem preço",
    "Nothing here matches.": "Nenhum resultado encontrado.",
    "This folder is empty.": "Esta pasta está vazia.",
    "Open working folder": "Abrir pasta de trabalho",
    "Move to project…": "Mover para projeto…",
    "Detached HEAD": "HEAD destacado",
    "Up to date": "Em dia",
    "No upstream": "Sem branch remoto vinculado",
    "No textual difference.": "Nenhuma diferença textual.",
    "Diff truncated": "Comparação cortada",
    "A blank page? The server may refuse to be framed: open it in your browser.":
      "Página em branco? O servidor pode bloquear a incorporação. Abra a página no navegador.",
    "Start your dev server in a ": "Inicie o servidor de desenvolvimento em um ",
    "Mark all reviewed": "Marcar tudo como revisado",
    "just now": "agora há pouco",
    "Working in another window": "Trabalhando em outra janela",
    "Writing a reply": "Escrevendo uma resposta",
    "Retrying…": "Tentando novamente…",
    "Compacting the context…": "Compactando o contexto…",
    "Working…": "Trabalhando…",
    "Done": "Concluído",
    "Failed": "Falhou",
    "Interrupted": "Interrompido",
    "Idle": "Ocioso",
    "Marked as reviewed": "Marcada como revisada",
    "Nothing running": "Nada em execução",
    "Nothing failed": "Nenhuma falha",
    "All caught up": "Tudo em dia",
    "No conversations": "Nenhuma conversa",
    "Conversations that are working appear here, with what they are doing.":
      "As conversas em andamento aparecem aqui, com o que estão fazendo.",
    "Reviewed ones leave this list; All still has them.": "Conversas revisadas saem desta lista e continuam em Todos.",
    "Space used": "Espaço usado",
    "Folders": "Pastas",
    "Not used by a conversation": "Sem conversa vinculada",
    "Permanently remove workspace": "Remover a área de trabalho permanentemente",
    "No workspaces yet.": "Ainda não há áreas de trabalho.",
    "A project folder is yours and is never cleaned up here. A workspace of a conversation in ":
      "As pastas dos seus projetos são suas e não são limpas aqui. A área de trabalho de uma conversa na ",
    "7 days": "7 dias",
    "This year": "Este ano",
    "Period": "Período",
    "Covered by your plan this month, at API prices": "Coberto pelo seu plano neste mês, a preços de API",
    "Covered by your plan in the last 7 days, at API prices":
      "Coberto pelo seu plano nos últimos 7 dias, a preços de API",
    "Covered by your plan this year, at API prices": "Coberto pelo seu plano neste ano, a preços de API",
    "Spent this month": "Gasto neste mês",
    "Spent in the last 7 days": "Gasto nos últimos 7 dias",
    "Spent this year": "Gasto neste ano",
    "the same days last month": "os mesmos dias do mês passado",
    "the 7 days before": "os 7 dias anteriores",
    "the same days last year": "os mesmos dias do ano passado",
    "Nothing used on this plan in this period.": "Nenhum uso deste plano no período.",
    "Per conversation": "Por conversa",
    "Input tokens": "Tokens de entrada",
    "Output tokens": "Tokens de saída",
    "By model": "Por modelo",
    "Some models have no known price, so the totals leave them out.":
      "Alguns modelos não têm preço conhecido e ficam de fora dos totais.",
    "Plan limits": "Limites do plano",
    "All services": "Todos os serviços",
    "A conversation counts in the period it was last used in, whole; this is not an invoice. Not every ":
      "Cada conversa conta por inteiro no período em que foi usada pela última vez. Isto não é uma fatura. Nem "
      + "todo ",
    "Delete for good?": "Excluir definitivamente?",
    "Delete permanently": "Excluir permanentemente",
    "Restoring brings back the history, attachments and snapshots. Deleting for good does not ":
      "Restaurar recupera o histórico, os anexos e as capturas. Excluir definitivamente não ",
    "Auto": "Automático",
    "Start at (tokens)": "Iniciar em (tokens)",
    "Headroom (tokens)": "Margem (tokens)",
    "Keep recent (tokens)": "Preservar recentes (tokens)",
    "Per-model overrides (JSON)": "Ajustes por modelo (JSON)",
    "When to summarize": "Quando resumir",
    "Start at": "Iniciar em",
    "Tokens in context. Empty: the window, less the headroom":
      "Tokens no contexto. Em branco: tamanho da janela menos a margem.",
    "Headroom": "Margem",
    "Kept free for the model's reply": "Reserva livre para a resposta do modelo",
    "Keep recent": "Preservar recentes",
    "The newest messages, kept word for word": "Mantém o texto original das mensagens mais recentes",
    "Per-model overrides": "Ajustes por modelo",
    "Apply to": "Aplicar a",
    "Context settings saved": "Configurações de contexto salvas",
    "Defaults saved for new conversations": "Padrões salvos para novas conversas",
    "Summarize automatically": "Resumir automaticamente",
    "Off: the model manages its own context. On: older ":
      "Desativado: o modelo gerencia seu contexto. Ativado: mensagens mais antigas ",
    "A summary loses detail and costs tokens of its own. A start above the window, less the headroom, ":
      "O resumo perde detalhes e também consome tokens. Um limite acima do tamanho da janela, descontada a "
      + "margem, ",
    "Back to Models": "Voltar para Modelos",
    "Ready": "Pronto",
    "Needs you to sign in": "É preciso entrar na conta",
    "Needs an API key": "É preciso informar uma chave da API",
    "No model is set up yet. Pick a service below to start.":
      "Nenhum modelo foi configurado. Escolha um serviço abaixo para começar.",
    "Add connection": "Adicionar conexão",
    "Your connections": "Suas conexões",
    "New conversations use this connection": "Novas conversas usam esta conexão",
    "Key": "Chave",
    "Not needed for this service.": "Este serviço não exige chave.",
    "Signed in with your Copilot subscription.": "Sessão iniciada com sua assinatura do Copilot.",
    "Requires the optional official SDK; uses your Copilot subscription.":
      "Requer o SDK oficial opcional e usa sua assinatura do Copilot.",
    "Sign in with GitHub": "Entrar com o GitHub",
    "ChatGPT": "ChatGPT",
    "Signed in with your ChatGPT plan.": "Sessão iniciada com seu plano do ChatGPT.",
    "Sign in with your ChatGPT plan to use it.": "Entre com seu plano do ChatGPT para usá-lo.",
    "Sign in with ChatGPT": "Entrar com o ChatGPT",
    "Google Cloud sign-in": "Entrar no Google Cloud",
    "Found on this computer.": "Encontrado neste computador.",
    "Run `gcloud auth application-default login`, and install freehand-ai[vertex].":
      "Execute gcloud auth application-default login e instale freehand-ai[vertex].",
    "Paste your API key": "Cole sua chave da API",
    "Save key": "Salvar chave",
    "Key saved": "Chave salva",
    "From your environment.": "Do seu ambiente.",
    "Saved on this computer.": "Salvo neste computador.",
    "Paste the key from your account with this service.": "Cole a chave da sua conta neste serviço.",
    "Service default": "Padrão do serviço",
    "Other model…": "Outro modelo…",
    "Model ID": "ID do modelo",
    "Model saved": "Modelo salvo",
    "Model list": "Lista de modelos",
    "Filter models": "Filtrar modelos",
    "Add model ID": "Adicionar ID de modelo",
    "Save list": "Salvar lista",
    "Model list saved": "Lista de modelos salva",
    "Use the service's list": "Usar a lista do serviço",
    "Saved list removed; pickers ask the service again":
      "Lista salva removida. A seleção voltará a consultar o serviço.",
    "Tick the models to offer — up to 1000.": "Marque até 1.000 modelos para disponibilizar.",
    "Each model ID is at most 1000 characters.": "O ID de cada modelo pode ter até 1.000 caracteres.",
    "The list is too large to save.": "A lista é grande demais para salvar.",
    "No saved list to remove": "Nenhuma lista salva para remover",
    "not listed by the service": "não listado pelo serviço",
    "No saved list — pickers ask the service": "Nenhuma lista salva. A seleção consulta o serviço.",
    "Choose a model to start using this connection.": "Escolha um modelo para começar a usar esta conexão.",
    "Loading the models this service offers…": "Carregando os modelos oferecidos pelo serviço…",
    "Choose Other model to type a model ID.": "Selecione Outro modelo para digitar um ID de modelo.",
    "Pick one, or choose Other model to type one.": "Escolha um modelo ou selecione Outro modelo para digitar o ID.",
    "Thinking": "Raciocínio",
    "How hard the model thinks before it answers.": "Quanto o modelo raciocina antes de responder.",
    "Advanced settings": "Configurações avançadas",
    "Delete connection": "Excluir conexão",
    "Delete connection?": "Excluir conexão?",
    "Only this saved connection is removed. Existing conversations and saved keys are kept.":
      "Apenas esta conexão salva será removida. As conversas existentes e as chaves salvas serão mantidas.",
    "Add a connection": "Adicionar uma conexão",
    "Choose the service you have an account with.": "Escolha um serviço em que você tenha conta.",
    "Your Copilot subscription, official SDK": "Sua assinatura do Copilot com o SDK oficial",
    "Your ChatGPT plan, no key": "Seu plano do ChatGPT, sem chave",
    "Runs on this computer": "Executa neste computador",
    "Any compatible endpoint": "Qualquer endpoint compatível",
    "Google Cloud sign-in, no key": "Login do Google Cloud, sem chave",
    "Other services": "Outros serviços",
    "e.g. Work gateway": "Ex.: gateway de trabalho",
    "How it is listed here.": "Como ele aparece na lista.",
    "Address": "Endereço",
    "The service's API address, usually ending in /v1.": "Endereço da API do serviço, geralmente terminado em /v1.",
    "OpenAI compatible": "Compatível com OpenAI",
    "Speaks": "Protocolo",
    "Where it runs on this computer.": "Onde é executado neste computador.",
    "Region": "Região",
    "Where your account's models are enabled, like us-east-1.":
      "Onde os modelos da sua conta estão habilitados, como us-east-1.",
    "Resource": "Recurso",
    "Your resource's name, as it appears in its endpoint address.":
      "Nome do recurso conforme aparece no endereço do endpoint.",
    "Project": "Projeto",
    "Your Google Cloud project's ID, as `gcloud config get project` shows it.":
      "ID do projeto no Google Cloud, conforme mostrado por gcloud config get project.",
    "Deployment": "Implantação",
    "The name the model was given when it was deployed.": "Nome dado ao modelo na implantação.",
    "Already on this computer; leave empty to use it.": "Já está neste computador. Deixe em branco para usar.",
    "Found on this computer; requests are signed with it.":
      "Encontrado neste computador. Usado para assinar as requisições.",
    "Use for new conversations": "Usar para novas conversas",
    "Enter the deployment's name.": "Informe o nome da implantação.",
    "Enter the service's address.": "Informe o endereço do serviço.",
    "Connection added": "Conexão adicionada",
    "Authorize with a GitHub device code. Requires freehand-ai[copilot].":
      "Autorize com um código de dispositivo do GitHub. Requer freehand-ai[copilot].",
    "Opens ChatGPT in your browser to sign in.": "Abre o ChatGPT no navegador para você entrar.",
    "Freehand runs the official Copilot runtime with its ": "O Freehand executa o ambiente oficial do Copilot com seu ",
    "Starting sign-in…": "Iniciando login…",
    "Open sign-in page": "Abrir página de login",
    "Finish signing in in your browser.": "Conclua o login no navegador.",
    "Sign-in timed out. Try again.": "O tempo para entrar se esgotou. Tente novamente.",
    "Shell environment policy": "Política do ambiente do shell",
    "Which variables commands see (JSON)": "Variáveis visíveis aos comandos (JSON)",
    "The shell environment policy must be JSON.": "A política do ambiente do shell precisa estar em JSON.",
    "Saved for new conversations": "Salvo para novas conversas",
    "Commands and network": "Comandos e rede",
    "Command timeout": "Tempo limite do comando",
    "How long one shell command may run": "Tempo máximo de execução de um comando do shell",
    "Request retries": "Novas tentativas de requisição",
    "When a request fails": "Quando uma requisição falha",
    "Reconnects": "Reconexões",
    "When a reply's stream breaks": "Quando o fluxo de uma resposta é interrompido",
    "Silence before reconnecting": "Tempo sem resposta antes de reconectar",
    "Retry wait budget": "Limite de espera para novas tentativas",
    "Optional; excludes request time": "Opcional; não inclui o tempo da requisição",
    "Wait for the network": "Aguardar a rede",
    "Keep retrying while the connection is down": "Continuar tentando enquanto a conexão estiver indisponível",
    "New conversations use these.": "Esses padrões valem para novas conversas.",
    "Discard unsaved changes?": "Descartar alterações não salvas?",
    "The saved connection will not change.": "A conexão salva não será alterada.",
    "Discard changes": "Descartar alterações",
    "Key from environment": "Chave do ambiente",
    "No key needed": "Não exige chave",
    "Sign in below": "Entre abaixo",
    "Needs a key": "Precisa de uma chave",
    "New connection": "Nova conexão",
    "Not saved yet": "Ainda não foi salva",
    "Save or cancel your changes first.": "Primeiro, salve ou cancele as alterações.",
    "Edit this connection": "Editar esta conexão",
    "Cancel changes": "Cancelar alterações",
    "Automatic": "Automático",
    "No authentication": "Sem autenticação",
    "Leave empty to keep the saved key": "Deixe em branco para manter a chave salva",
    "Use Continue with ChatGPT in Accounts and keys below to sign in. ":
      "Use Continuar com o ChatGPT em Contas e chaves abaixo para entrar. ",
    "Any model ID the service offers; empty uses its default.":
      "Qualquer ID de modelo oferecido pelo serviço. Em branco, usa o padrão.",
    "Exact model ID. Custom IDs are welcome; empty uses the service default.":
      "ID exato do modelo. Aceita IDs personalizados. Em branco, usa o padrão do serviço.",
    "A level your model supports, such as low, medium or high.": "Nível aceito pelo modelo, como low, medium ou high.",
    "Inherit connection": "Usar a configuração da conexão",
    "Unspecified (server default)": "Não especificado (padrão do servidor)",
    "Standard (default)": "Padrão",
    "Priority (fast mode)": "Prioritário (modo rápido)",
    "Automatic (auto)": "Automático (auto)",
    "Processing tier": "Nível de processamento",
    ["Unspecified sends no tier. Model and effort stay unchanged. Availability and pricing depend on the "
      + "service; "]:
      "A opção Não especificado omite o nível. O modelo e o esforço são mantidos. A disponibilidade e o preço "
      + "dependem do serviço. ",
    "How Freehand talks to the service": "Como o Freehand se conecta ao serviço",
    "Endpoint": "Endpoint",
    "Empty: the service's own. OpenAI APIs usually include /v1.":
      "Em branco, usa o endereço do serviço. As APIs da OpenAI geralmente incluem /v1.",
    "Automatic prefers ChatGPT on OpenAI's own endpoint. ":
      "O modo automático dá preferência ao ChatGPT no endpoint oficial da OpenAI. ",
    "Key variable": "Variável da chave",
    "Environment first, then saved credentials. ": "Primeiro o ambiente, depois as credenciais salvas. ",
    "From the environment variable": "Da variável de ambiente",
    "Saved on this computer. Paste a new one to replace it.":
      "Salva neste computador. Cole uma nova chave para substituí-la.",
    "Needed before this connection can be used.": "Necessária para usar esta conexão.",
    "Optional replacement. Stored in auth.json, not config.json. ":
      "Substituição opcional. A chave fica no auth.json e não no config.json. ",
    "Remove saved key": "Remover chave salva",
    ["Applied when saving. Shared key variables affect other connections too; environment variables stay "
      + "unchanged."]:
      "A remoção é aplicada ao salvar. Variáveis de chave compartilhadas afetam outras conexões. As variáveis de "
      + "ambiente não mudam.",
    "Tokens available for context. Your entry overrides the connection's catalog defaults.":
      "Tokens disponíveis para contexto. Este valor tem prioridade sobre os padrões do catálogo da conexão.",
    "Maximum tokens per reply. ChatGPT sign-in ignores this setting.":
      "Máximo de tokens por resposta. O login com ChatGPT ignora esta configuração.",
    "Model limits filled in · Saved for this model only. Your entries are kept; service limits may differ.":
      "Limites preenchidos e salvos apenas para este modelo. Seus valores são mantidos. Os limites do serviço "
      + "podem ser diferentes.",
    "This model inherits connection defaults. Empty output uses the runtime default.":
      "Este modelo herda os padrões da conexão. Se o limite de saída estiver vazio, vale o padrão do ambiente de "
      + "execução.",
    "Your manual limits are kept. You can also set limits for individual models below.":
      "Seus limites manuais são mantidos. Você também pode definir limites por modelo abaixo.",
    "Could not read the local catalog. You can still enter limits manually.":
      "Não foi possível ler o catálogo local. Você ainda pode informar os limites manualmente.",
    "No limits in the local catalog. Enter your service's limits, or leave empty for defaults.":
      "O catálogo local não tem limites. Informe os limites do serviço ou deixe em branco para usar os padrões.",
    "Choose or type a model ID to fill limits from the local catalog. No network lookup is needed.":
      "Escolha ou digite um ID de modelo para preencher os limites com o catálogo local. A consulta não usa a "
      + "rede.",
    "Gateway (JSON)": "Gateway (JSON)",
    "Uses api_base, api_key_env, accounts and optional anthropic_api_base. Overrides the endpoint; ":
      "Usa api_base, api_key_env, accounts e, opcionalmente, anthropic_api_base. Sobrescreve o endpoint. ",
    "Chat Completions only. For example: {\"temperature\": 0.7}. Not applied to Responses or Anthropic.":
      "Apenas Chat Completions. Exemplo: {\"temperature\": 0.7}. Não se aplica a Responses ou à Anthropic.",
    "Settings for one model ID of this connection. Empty fields use the connection's own.":
      "Configurações de um ID de modelo nesta conexão. Campos vazios usam os valores da conexão.",
    "Extra parameters (Chat only, JSON)": "Parâmetros extras (só para Chat, JSON)",
    "Remove model override": "Remover ajuste do modelo",
    "Add model override": "Adicionar ajuste por modelo",
    "Choose a model…": "Escolha um modelo…",
    "From this saved connection. You can also type a custom ID below.":
      "Modelos desta conexão salva. Você também pode digitar um ID personalizado abaixo.",
    "Load models": "Carregar modelos",
    "Save connection changes before loading models.": "Salve as alterações da conexão antes de carregar os modelos.",
    "Save this connection before loading models.": "Salve a conexão antes de carregar os modelos.",
    "No models listed. You can still enter a custom ID.":
      "Nenhum modelo listado. Você ainda pode informar um ID personalizado.",
    "The selected model changed. Review its limits and save again.":
      "O modelo selecionado mudou. Revise os limites e salve novamente.",
    "Each override needs a unique model ID.": "Cada ajuste precisa de um ID de modelo exclusivo.",
    "Extra parameters must be valid JSON.": "Os parâmetros extras devem estar em JSON válido.",
    "Use an uppercase key variable, such as CUSTOM_API_KEY.":
      "Use uma variável de chave em maiúsculas, como CUSTOM_API_KEY.",
    "ChatGPT sign-in is only for the official OpenAI Responses endpoint.":
      "O login com o ChatGPT só funciona no endpoint oficial da OpenAI Responses.",
    "Defaults saved, but the key was not saved: ": "Os padrões foram salvos, mas não foi possível salvar a chave: ",
    "Connection saved": "Conexão salva",
    "A known service, or any compatible endpoint.": "Um serviço conhecido ou qualquer endpoint compatível.",
    "Endpoint and authentication": "Endpoint e autenticação",
    "Letters, digits and dashes": "Letras, números e hífens",
    "Write a skill": "Escrever uma habilidade",
    "Review a skill before you save it: conversations follow it.":
      "Revise a habilidade antes de salvar. As conversas seguirão suas instruções.",
    "Your skills": "Suas habilidades",
    "Import…": "Importar…",
    "No skills yet. Write one, or import a SKILL.md.": "Ainda não há habilidades. Escreva uma ou importe um SKILL.md.",
    "System follows your computer's light or dark setting":
      "A opção Sistema segue a configuração clara ou escura do computador",
    "Room between lines of lists and messages": "Espaço entre linhas de listas e mensagens",
    "Of conversations and the message box": "Das conversas e do campo de mensagem",
    "Of Freehand's own words; the model answers in yours": "Dos textos do Freehand. O modelo responde no seu idioma.",
    "Show or hide the sidebar": "Mostrar ou ocultar a barra lateral",
    "Choose, then press the new keys. Esc keeps this one.":
      "Selecione e pressione a nova combinação. Esc mantém o atalho atual.",
    "Restore defaults": "Restaurar padrões",
    "Diagnostics": "Diagnóstico",
    "The service's state for a bug report, without your files or ":
      "Estado do serviço para relatar um erro, sem seus arquivos ou ",
    "The message box": "Campo de mensagem",
    "What you are writing is saved as you type": "O texto é salvo enquanto você digita",
    "Drafts saved": "Rascunhos salvos",
    "Restart the service": "Reiniciar o serviço",
    "Running turns stop a ": "As rodadas em execução param; um ",
    "Updates": "Atualizações",
    "Configuration": "Configuração",
    "Valid": "Válida",
    "Invalid": "Inválida",
    "Back up and reset…": "Fazer backup e redefinir…",
    "Local service": "Serviço local",
    "Status": "Status",
    "Healthy · idle": "Em funcionamento · ocioso",
    "Process": "Processo",
    "Available": "Disponível",
    "Not found": "Não encontrado",
    "Storage": "Armazenamento",
    "Help": "Ajuda",
    "Choose a project first.": "Escolha um projeto primeiro.",
    "Hide the side panel": "Ocultar o painel lateral",
    "Show the side panel: changes, files, Git, preview": "Mostrar o painel lateral: alterações, arquivos, Git e prévia",
    "Git actions…": "Ações do Git…",
    "Project scripts…": "Scripts do projeto…",
    "Committed": "Commit criado",
    "Commit and push?": "Criar commit e enviar?",
    "Commit & push": "Criar commit e enviar",
    "Committed and pushed": "Commit criado e enviado",
    "with the GitHub CLI (gh)": "com o GitHub CLI (gh)",
    "on the repository's web page, where you write it": "na página do repositório, onde você pode escrevê-lo",
    "Open a pull request?": "Abrir um pull request?",
    "Pull request opened": "Pull request aberto",
    "Opened the pull request page": "Página do pull request aberta",
    "Push?": "Enviar ao remoto?",
    "Pushed": "Enviado",
    "Pull?": "Puxar do remoto?",
    "Pulled": "Atualizado a partir do remoto",
    "Merge into the main folder?": "Mesclar na pasta principal?",
    "Merge": "Mesclar",
    "Commit all changes…": "Criar commit com todas as alterações…",
    "View pull request": "Ver pull request",
    "Create pull request…": "Criar pull request…",
    "Open the Git panel": "Abrir o painel do Git",
    "Name (Dev server)": "Nome (servidor de desenvolvimento)",
    "Run in new worktrees": "Executar nos novos diretórios de trabalho",
    "Add a script": "Adicionar um script",
    "Project scripts": "Scripts do projeto",
    "Commands you run often in this ": "Comandos que você executa com frequência neste ",
    "Scripts saved": "Scripts salvos",
    "New worktree": "Novo diretório de trabalho",
    "detached": "destacado",
    "worktree": "diretório de trabalho",
    "Use worktree": "Usar diretório de trabalho",
    "Choose a branch": "Escolher um branch",
    "Search branches": "Buscar branches",
    "No branches match": "Nenhum branch encontrado",
    "No other branches": "Nenhum outro branch",
    "Where the conversation works": "Onde a conversa trabalha",
    "Local": "Local",
    "New worktree from another branch": "Novo diretório de trabalho de outro branch",
    "changed": "alterado",
    "New branch…": "Novo branch…",
    "New branch": "Novo branch",
    "Create": "Criar",
    "Close this terminal": "Fechar este terminal",
    "Exited": "Encerrado",
    "A terminal belongs to a conversation. Send a first message, or create one.":
      "O terminal pertence a uma conversa. Envie a primeira mensagem ou crie uma conversa.",
  };
  const ptPatterns = new Map([
    ["^(?:The files could not be restored: )?Cannot restore files: nested Git repository at ([\\s\\S]+)\\. "
      + "The checkpoint does not contain its files or history\\. No files were changed; checkpoints were "
      + "kept\\. Restore other files individually or use Git for this repository\\.$",
      "Não foi possível restaurar os arquivos: há um repositório Git aninhado em “$1”. O ponto de "
      + "restauração não contém seus arquivos nem seu histórico. Nenhum arquivo foi alterado e os pontos de "
      + "restauração foram mantidos. Restaure os outros arquivos individualmente ou use Git neste repositório."],
    ["^Read only · (.+)$", "Somente leitura · $1"],
    ["^Retrying in (\\d+)s$", "Nova tentativa em $1 s"],
    ["^Reconnecting (\\d+\\/\\d+)$", "Reconectando ($1)"],
    ["^Retrying request (\\d+\\/\\d+)$", "Tentando a requisição novamente ($1)"],
    ["^Retrying empty reply (\\d+\\/\\d+)$", "Tentando novamente após resposta vazia ($1)"],
    ["^Changes since “(.+)”$", "Alterações desde “$1”"],
    ["^(\\d+) files? · $", "$1 arquivos · "],
    ["^ since “(.+)”$", " desde “$1”"],
    ["^Worked for (.+)$", "Trabalhou por $1"],
    ["^(\\d+) commands?$", "$1 comandos"],
    ["^(\\d+) failed$", "$1 com falha"],
    ["^(\\d+) stopped$", "$1 interrompidos"],
    ["^Ran (\\d+) commands?$", "Executou $1 comandos"],
    ["^· (\\d+) failed$", "· $1 com falha"],
    ["^(\\d+) files? changed$", "$1 arquivos alterados"],
    ["^(\\d+) files?$", "$1 arquivos"],
    ["^Show (\\d+) more$", "Mostrar mais $1"],
    ["^(\\d+)m$", "$1 min"],
    ["^(\\d+)h$", "$1 h"],
    ["^(.+)\\nEither way, commands run with your permissions: Freehand has no sandbox\\. Use a container "
      + "for code you do not trust\\.$",
      "$1\nEm ambos os casos, os comandos usam suas permissões: o Freehand não tem sandbox. Use um contêiner "
      + "para código em que você não confia."],
    ["^“(.+)”\\nIt is moved to the trash folder in Freehand's home, not erased\\. The files it changed stay "
      + "as they are\\.$",
      "“$1”\nA sessão vai para a lixeira na pasta do Freehand. Os arquivos que ela alterou ficam como estão."],
    ["^(\\d+) files? restored$", "$1 arquivos restaurados"],
    ["^Reverted (\\d+) files?$", "Arquivos revertidos: $1"],
    ["^Model: (.+), for this new session$", "Modelo: $1, para esta nova sessão"],
    ["^Model: (.+), from your next message$", "Modelo: $1, a partir da sua próxima mensagem"],
    ["^“(.+)” is done$", "“$1” terminou"],
    ["^Add to favorites \\((.+)\\)$", "Adicionar aos favoritos ($1)"],
    ["^Remove from favorites \\((.+)\\)$", "Remover dos favoritos ($1)"],
    ["^Hide the sidebar \\((.+)\\)$", "Ocultar a barra lateral ($1)"],
    ["^Show the sidebar \\((.+)\\)$", "Mostrar a barra lateral ($1)"],
    ["^Sessions, projects and actions \\((.+)\\)$", "Sessões, projetos e ações ($1)"],
    ["^((?:OpenAI|Anthropic|OpenRouter|Google Gemini|DeepSeek|Moonshot Kimi|Alibaba Qwen|Z\\.ai GLM|Zhipu "
      + "GLM|MiniMax|xAI|Groq|Mistral)(?: \\(CN\\))?) API key$",
      "Chave da API de $1"],
    ["^More providers \\((\\d+)\\)…$", "Mais provedores ($1)…"],
    ["^New sessions use the (.+) API at (.+)\\.$", "Novas sessões usam a API $1 em $2."],
    ["^New sessions use the (.+) API\\.$", "Novas sessões usam a API $1."],
    ["^No file has changed since “(.+)”\\.$", "Nenhum arquivo mudou desde “$1”."],
    ["^\\$([\\d.,]+) estimated · (\\d+) sessions?$", "US$ $1 estimados · $2 sessões"],
    ["^([\\d,]+) input tokens · ([\\d,]+) output tokens$", "$1 tokens de entrada · $2 tokens de saída"],
    ["^(.+) in managed workspaces · (.+) disk space available$",
      "$1 nas áreas de trabalho gerenciadas · $2 disponíveis em disco"],
    ["^(\\d+)% left$", "$1% restantes"],
    ["^Resets in (.+)$", "Renova em $1"],
    ["^(\\d+)h limit$", "Limite de $1 h"],
    ["^(\\d+)-day limit$", "Limite de $1 dias"],
    ["^Weekly limit$", "Limite semanal"],
    ["^(.+) · Through your gateway$", "$1 · Pelo seu gateway"],
    ["^(.+) · The (.+) API, at (.+)$", "$1 · API $2, em $3"],
    ["^(.+) · The (.+) API$", "$1 · API $2"],
    ["^The (.+) API, through your gateway$", "API $1, pelo seu gateway"],
    ["^The (.+) API, at (.+)$", "API $1, em $2"],
    ["^The (.+) API$", "API $1"],
    ["^New conversation in (.+)$", "Nova conversa em $1"],
    ["^New conversations will use (.+) with (.+)$", "Novas conversas usarão $1 com $2"],
    ["^Saved (.+) as (.+)'s default; new conversations will use (.+)$",
      "$1 foi salvo como padrão de $2. Novas conversas usarão $3"],
    ["^New conversations will use (.+)$", "Novas conversas usarão $1"],
    ["^Paste ([A-Z][A-Z0-9_]*)…$", "Cole $1…"],
    ["^(.+) saved; new conversations will use it$", "$1: salvo e disponível para novas conversas"],
    ["^Remove (.+)\\?$", "Remover $1?"],
    ["^(.+) removed$", "$1: removido"],
    ["^(.+) added$", "$1: adicionado"],
    ["^Put every file back as it was since “(.+)”$", "Restaurar todos os arquivos ao estado de “$1”"],
    ["^No file has changed since “(.+)”\\. What the model edits shows up here, to review before you keep "
      + "it\\.$",
      "Nenhum arquivo mudou desde “$1”. As alterações do modelo aparecem aqui para você revisar antes de "
      + "mantê-las."],
    ["^(.+), given to the model at the start of every conversation$",
      "$1, fornecido ao modelo no início de cada conversa"],
    ["^Not written yet\\. Write (.+) and the model reads it at the start of every conversation\\.$",
      "Ainda não há instruções. Escreva em $1 para que o modelo as leia no início de cada conversa."],
  ]);
  // PT-BR-only patterns for messages whose dynamic values come from named UI controls.
  const ptAdditionalPatterns = [
    [/^Alias for (.+)$/, "Nome alternativo de $1"],
    [/^Menu of (.+)$/, "Menu de $1"],
    [/^archived · (.+)$/, "arquivada · $1"],
    [/^Archived sessions \((\d+)\)…$/, "Sessões arquivadas ($1)…"],
    [/^Archived in (.+)$/, "Arquivadas em $1"],
    [/^(\d+) of (\d+) skills · Codex reported (\d+) discovery errors$/,
      "$1 de $2 habilidades · erros de busca no Codex: $3"],
    [/^(\d+) of (\d+) skills$/, "$1 de $2 habilidades"],
    [/^(Active|Available|Existing local copy|Edited locally|Local copy missing) · Missing from Codex · (.+)$/,
      (_, state, origin) => ptBR[state] + " · Ausente no Codex · " + origin],
    [/^(Active|Available|Existing local copy|Edited locally|Local copy missing) · (.+)$/,
      (_, state, origin) => ptBR[state] + " · " + (Object.hasOwn(ptBR, origin) ? ptBR[origin] : origin)],
    [/^Open session insights: (.+)$/, (_, value) => "Abrir análise da sessão: " + (translate(value) ?? value)],
    [/^([\d.,]+) tokens · limit unknown$/, "$1 tokens · limite desconhecido"],
    [/^([\d.,]+) cached input tokens$/, "$1 tokens de entrada em cache"],
    [/^([\d.,]+) input · ([\d.,]+) output$/, "$1 de entrada · $2 de saída"],
    [/^Edit (\d+) · Turn (\d+) · (.+)$/, "Alteração $1 · Rodada $2 · $3"],
    [/^Edit (\d+) · (.+)$/, "Alteração $1 · $2"],
    [/^−([\d.,]+) removed · \+([\d.,]+) added$/, "−$1 removidos · +$2 adicionados"],
    [/^Showing the latest (\d+) edits\.$/, "Alterações mais recentes: $1."],
    [/^Context edit (.+)$/, "Alteração no contexto $1"],
    [/^(Added|Removed) · ([\d.,]+)$/, (_, label, count) => ptBR[label] + " · " + count],
    [/^Showing (\d+) items\.$/, "Itens exibidos: $1."],
    [/^([\d.,]+) items remained in context after this edit\.$/, "Itens no contexto após esta alteração: $1."],
    [/^Showing the (\d+) sessions with the most tokens\.$/, "Sessões com o maior uso de tokens: $1."],
    [/^(.+) \(partial\)$/, "$1 (parcial)"],
    [/^Estimated tokens in current history · (.+)$/, "Estimativa do histórico atual em tokens · $1"],
    [/^(\d+) models found\.$/, "$1 modelos encontrados."],
    [new RegExp("^(.+) reports what is left of a plan only through the (.+), which is not installed on this "
      + "computer\\. Install it and sign in to see your limits here\\.$"),
      "$1 só informa o saldo do plano pelo $2, que não está instalado neste computador. Instale-o e "
        + "entre para ver os limites."],
    [/^The (.+) is installed but not signed in\.$/, "$1 está instalado, mas você ainda não entrou na conta."],
    [/^The (.+) could not report your limits\.$/, "$1 não conseguiu informar seus limites."],
    [new RegExp("^Freehand will run “(.+)” on this computer\\. That downloads OpenAI's Codex command-line program "
      + "from the npm registry and installs it for your user account, next to your other global npm programs\\. "
      + "Nothing else is changed, and Freehand does not read Codex's sign-in\\. Afterwards, run “(.+)” in a terminal "
      + "to sign in\\. You can remove it later with “npm uninstall -g @openai/codex”\\.$"),
    "O Freehand executará “$1” neste computador para baixar a CLI do Codex da OpenAI do registro npm e instalá-la "
      + "na sua conta, junto dos outros programas globais do npm. O Freehand não altera outras configurações nem "
      + "acessa o login do Codex. Depois, execute “$2” no terminal para entrar. Para remover a CLI, use "
      + "“npm uninstall -g @openai/codex”."],
    [/^Reported by the (.+) for the account it is signed in to\.$/, "Informado por $1 para a conta conectada."],
    [/^(.+) to date$/, "$1 até agora"], [/^(\d+) models$/, "$1 modelos"], [/^(\d+) conversations$/, "$1 conversas"],
    [/^(\d+) min ago$/, "há $1 min"], [/^(\d+) h ago$/, "há $1 h"], [/^(\d+) d ago$/, "há $1 d"],
    [/^Using (.+)…$/, "Usando $1…"], [/^(\d+) marked as reviewed$/, "$1 marcadas como revisadas"],
    [/^(\d+) steps$/, "$1 etapas"], [/^(.+) free on this disk$/, "$1 livres neste disco"],
    [/^Type (.+) to delete these files\. This cannot be undone\. Export anything important first\.$/,
      "Digite $1 para excluir estes arquivos. A exclusão é definitiva. Exporte os arquivos importantes antes."],
    [/^([↑↓]) (.+) on (.+)$/, "$1 $2 em relação a $3"],
    [/^“(.+)” and its history cannot be brought back\. The files it changed stay as they are\.$/,
      "Não será possível recuperar “$1” nem seu histórico. Os arquivos modificados pela conversa serão mantidos."],
    [/^Service default \((.+)\)$/, "Padrão do serviço ($1)"],
    [/^New conversations will use (.+); another can be chosen here$/, "Novas conversas usarão $1. Escolha outro aqui."],
    [/^At most 1000 models; (\d+) are ticked\.$/, "O limite é de 1.000 modelos. Selecionados: $1."],
    [/^Saved list: (\d+) models — pickers use it without asking the service$/,
      "Lista salva: $1 modelos. A seleção usa a lista sem consultar o serviço."],
    [/^Connect a compatible service$/, "Conectar um serviço compatível"], [/^Connect (.+)$/, "Conectar $1"],
    [/^From your (.+) account\.$/, "Da sua conta no serviço $1."],
    [new RegExp("^Freehand runs the official Copilot runtime with its system keychain turned off, so your "
      + "GitHub sign-in is kept in a file under (.+) instead of the keychain\\.$"),
      "O Freehand executa o ambiente oficial do Copilot com o cofre do sistema desativado. O login do GitHub "
      + "fica em um arquivo em $1."],
    [/^Enter code (.+) on GitHub\.$/, "Digite o código $1 no GitHub."], [/^Enter (.+)\.$/, "Informe $1."],
    [/^Edit (.+)$/, "Editar $1"],
    [/^(.+) must be a JSON object\.$/, "$1 precisa ser um objeto JSON."], [/^Started (.+)$/, "Iniciado em $1"],
    [/^(.+) of interface data · (\d+) terminals$/, "$1 de dados da interface · $2 terminais"],
    [/^(.+) free$/, "$1 livres"], [/^Open in (.+)$/, "Abrir em $1"],
    [/^What the files changed (.+)$/, "Alterações nos arquivos $1"],
    [/^Commit all (\d+) changed files on (.+)$/, "Criar commit com os $1 arquivos alterados em $2"],
    [/^Commit all changes and push to (.+)$/, "Criar commit com todas as alterações e enviar para $1"],
    [/^Commit, push to (.+) and open a pull request into (.+)$/,
      "Criar commit, enviar para $1 e abrir pull request em $2"],
    [/^Push (\d+) commits to (.+)$/, "Enviar $1 commits para $2"],
    [/^Push and open a pull request into (.+)$/, "Enviar ao remoto e abrir pull request em $1"],
    [/^Open a pull request into (.+)$/, "Abrir pull request em $1"],
    [/^Pull (\d+) commits from (.+)$/, "Puxar $1 commits de $2"],
    [/^All changes are committed on (.+) and pushed to (.+)\.$/,
      "Todas as alterações serão incluídas em um commit em $1 e enviadas para $2."],
    [/^(.+) is pushed to (.+) and a pull request into (.+) is opened (.+)\.$/,
      "$1 será enviado para $2 e um pull request será aberto em $3 $4."],
    [/^(\d+) commits on (.+) go to (.+)\.$/, "$1 commits de $2 serão enviados para $3."],
    [/^Fast-forward (.+) to (.+)\.$/, "Avançar $1 até $2 sem criar um commit de mesclagem."],
    [/^The commits of (.+) are merged into the branch checked out in (.+)\. A merge that conflicts is undone\.$/,
      "Os commits de $1 serão mesclados no branch ativo em $2. Em caso de conflito, a mesclagem será desfeita."],
    [/^Merged into (.+)$/, "Mesclado em $1"],
    [/^The conversation starts in a new folder on branch (.+), from (.+)$/,
      "A conversa começa em outra pasta em $1, a partir de $2"],
    [/^A worktree of (.+)$/, "Diretório de trabalho de $1"],
    [new RegExp("^The conversation gets a folder of its own on a new branch from (.+), so it can work beside "
      + "others without touching your checkout\\. Name the branch:$"),
      "A conversa terá uma pasta própria com um novo branch a partir de $1. Assim, não interfere no seu diretório "
      + "de trabalho. Nome do branch:"],
    [/^Switch to (.+)$/, "Trocar para $1"], [/^New worktree from (.+)…$/, "Novo diretório de trabalho a partir de $1…"],
    [/^On (.+)$/, "Em $1"], [/^From (.+); your changes come along\.$/,
      "A partir de $1. Suas alterações acompanham a troca."],
    [new RegExp("^Changes have not synced to the local service: (.+)\\. Retrying automatically; keep this "
      + "window open or export your draft\\.$"),
      "As alterações ainda não foram sincronizadas com o serviço local: $1. A tentativa será automática. "
      + "Mantenha a janela aberta ou exporte seu rascunho."],
  ];
  const locales = { en: "en", zh: "zh-CN", "pt-BR": "pt-BR" };
  const languages = Object.freeze([["en", "English"], ["zh", "简体中文"], ["pt-BR", "Português (Brasil)"]]);
  let language = "en", scheduled = false;
  function translate(source, locale = language) {
    const catalog = locale === "pt-BR" ? ptBR : locale === "zh" ? zh : null;
    if (!catalog || typeof source !== "string") return null;
    const key = source.trim();
    const lookup = Object.hasOwn(catalog, source) ? source : key;
    if (Object.hasOwn(catalog, lookup)) {
      const result = catalog[lookup];
      return locale === "pt-BR" && lookup !== source ? source.replace(key, () => result) : result;
    }
    if (locale === "pt-BR") {
      for (const [re, result] of ptAdditionalPatterns) {
        if (re.test(key)) return source.replace(key, () => key.replace(re, result));
      }
    }
    for (const [re, chinese] of patterns) {
      const result = locale === "pt-BR" ? ptPatterns.get(re.source) : chinese;
      if (result && re.test(source)) return source.replace(re, result);
      if (result && source !== key && re.test(key)) {
        return locale === "pt-BR" ? source.replace(key, () => key.replace(re, result)) : key.replace(re, result);
      }
    }
    return null;
  }
  // Track the last rendered value separately from the English source across locale changes and DOM edits.
  const originals = new WeakMap();
  function localize(node, key, current, set) {
    const originalsForNode = originals.get(node) || new Map();
    const previous = originalsForNode.get(key);
    const source = current === previous?.rendered ? previous.source : current;
    const rendered = source === null ? null : translate(source) ?? source;
    if (source !== rendered) {
      originalsForNode.set(key, { source, rendered });
      originals.set(node, originalsForNode);
    } else originalsForNode.delete(key);
    if (current !== rendered) set(rendered);
  }
  const excluded = "#log .say,#log .you,#log .step,code,pre,.math,textarea,.file-name,.commit-row,"
    + ".palette-option,#title,.terminal-screen,.d-body,.diagnostic,.model-status,#next-question-text,.raw,"
    + ".skills-center-heading strong,.skills-center-row > p,.skills-center [role=alert],[data-i18n-ignore]";
  const roots = "#side,#head,#drawer,#dialog,dialog,.pop,#findbar,#dock,#notice,#toasts,.termdock,#log .welcome,"
    + "#log details.work > summary,#log .turn > summary,#log .retry-status,#log .transport-warning,"
    + "#log .foot,#log .ctx,#log .tag,#log .chip,#latest,.skills-center,#insights-context";
  const attributes = ["placeholder", "aria-label", "title"];
  const attributeSelector = attributes.map((name) => `[${name}]`).join(",");
  function update() {
    scheduled = false;
    for (const root of document.querySelectorAll(roots)) {
      const walker = document.createTreeWalker(root, NodeFilter.SHOW_TEXT);
      while (walker.nextNode()) {
        const node = walker.currentNode;
        if (node.parentElement?.closest(excluded)) continue;
        localize(node, null, node.nodeValue, (value) => { node.nodeValue = value; });
      }
      for (const node of [root, ...root.querySelectorAll(attributeSelector)]) {
        if (node.closest(excluded)) continue;
        for (const key of attributes) {
          if (key === "title" && node.matches("[data-i18n-ignore-title]")) continue;
          localize(node, key, node.getAttribute(key), (value) => node.setAttribute(key, value));
        }
      }
    }
  }
  const observer = new MutationObserver(() => {
    if (!scheduled) { scheduled = true; requestAnimationFrame(update); }
  });
  observer.observe(document.body, { childList: true, subtree: true, characterData: true, attributeFilter: attributes });
  window.freehandLanguages = languages;
  window.freehandTranslate = (source) => translate(source) ?? source;
  window.freehandLanguage = (value) => {
    const next = Object.hasOwn(locales, value) ? value : "en";
    const changed = language !== next;
    language = next;
    document.documentElement.lang = locales[next];
    if (changed) update();
    window.freehandDesktop?.setLanguage?.(next);
  };
})();
