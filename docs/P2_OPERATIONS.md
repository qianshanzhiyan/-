# P2 运维与安全说明（规模化前）

## 图上批注与量规

- 批注数据保存在 `ScoringFeedback.ImageAnnotations`（JSON 数组）。
- 每项含 `page`（页序，从 1 起）、`imageKey`（多页为 `StudentAnswerImage.ImageID`，单图旧数据为 `legacy`）、`nx`/`ny`（0~1 相对显示区域）、`rubricId`（须为本题量规已配置 id，可为空）、`note`（短备注）。
- 教师端在「评价答案」页开启「图上批注」后打点；学生端在成绩可见后对锚点只读展示。

## 审计日志（SecurityAuditLog）

- 记录登录成功/失败、登出、阅卷草稿保存、阅卷发布等（不含密码与邮箱正文）。
- Django Admin 中可检索；默认禁止手工增改，仅超级用户可删单条（便于合规应急）。
- 环境变量 `MMSTAR_AUDIT_RETENTION_DAYS`（默认 365）控制建议保留期；定时执行：

```bash
python manage.py prune_security_audit_logs
python manage.py prune_security_audit_logs --days 180 --dry-run
```

## 最小权限建议（部署侧）

- 生产环境关闭 `DEBUG`，收紧 `ALLOWED_HOSTS`，使用 HTTPS 与反向代理传递 `X-Forwarded-For` 以便审计 IP。
- 数据库与媒体文件备份策略由部署方制定；审计表可单独备份或归档到对象存储。

## 质量门禁

- CI 工作流：`.github/workflows/ci.yml`（`migrate` + `pytest`）。
- 本地：`pip install -r requirements-ci.txt && pytest -q`。
- 浏览器 E2E（Playwright 等）可在后续接入同一流水线第二阶段；当前以 HTTP 回归为主以降低维护成本。
