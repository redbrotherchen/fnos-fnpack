# Generation Info（生成层 / 手写层约定）

本技能的知识来自飞牛应用开放平台在线文档。上游不是 git 仓库（无公开 GitHub 镜像），
无法用 submodule 锁定快照，因此采用「手写提炼层 + 可重建生成层」的双层结构。

- **提炼基础**：官方技能 `fnnas-docs` v1.1.4 镜像（2026-10-19 同步快照，
  源自 https://developer.fnnas.com/llms.txt 与 https://developer.fnnas.com/llms-full.txt ）。
- **当前版本**：`1.1.0`

## 层分离约定（重要）

| 层 | 路径 | 写入者 | 规则 |
| --- | --- | --- | --- |
| 手写层 | `references/dev-guide.md`、`advanced.md`、`cli-tools.md`、`open-api.md`、`examples.md`、`release.md` + `SKILL.md` + 本文件 | 人工 / Agent | **`scripts/sync-docs.py` 永不触碰**。实战经验、决策工作流、踩坑铁律只写在这里。 |
| 生成层 | `references/upstream/` | 仅 `scripts/sync-docs.py` | 每次运行**清空重建**，内容为官方逐篇原文（带 `source:` 溯源头）。可随时删除，不随包分发要求。 |

不要把人工补充的经验写进生成层；不要手工编辑 `references/upstream/`。

## 同步方法

```bash
python3 scripts/sync-docs.py
```

同步后如版本相关表述（API 字段、模板结构、系统版本要求）有变化，人工核对手写层
是否需要跟随调整（尤其 `SKILL.md` 的两条「关键约束」）。

## 版本历史

- `1.0.0`：初版。manifest/权限/资源/环境变量/生命周期、CLI、开放 API、HelloFnos 与 CGI/API/SDK 模板。
- `1.1.0`：吸收官方生命周期与目录安全硬约束（7 条）；新增统一网关（含 WebSocket 与
  `X-Trim-*` 用户 Header）、应用入口进阶、index.cgi 边界、依赖顺序规则、中间件
  （Redis/MinIO/RabbitMQ）、运行时（python312/nodejs_v22/java-21-openjdk）、图标规范；
  新增测试与上架流程；新增网关型 Native 骨架与 Docker 应用案例精要；SKILL.md 增加
  意图映射路由表；新增同步脚本与生成层。
