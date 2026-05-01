# street-gen

AI 生成街景城市治理数据集（合成 310 条样本，覆盖 7 大类 31 子问题）。基于 [街景数据集生成方案.md](街景数据集生成方案.md) 实现。

## 流程

```
plan(场景变量采样)
  -> 描述生成 (Qwen-Plus)
  -> 街景图像生成 (Qwen-Image / wan2.2-t2i)
  -> 自动质检 (Qwen-VL-Max)
  -> 行级落盘 metadata.jsonl (支持断点续跑)
```

## 安装

```bash
# 1. 安装 uv
curl -LsSf https://astral.sh/uv/install.sh | sh
export PATH="$HOME/.local/bin:$PATH"

# 2. 同步依赖（含 dev）
uv sync

# 3. 配置环境变量（拷贝模板后填写 API Key）
cp .env.example .env
# 编辑 .env 写入 QWEN_API_KEY
```

## 使用

```bash
# 仅生成任务清单（不调用模型）：data/tasks.jsonl
uv run street-gen plan

# 小批量真实跑通（仅前 5 条）
uv run street-gen run --limit 5

# 全量跑（断点续跑）
uv run street-gen run --workers 8

# 按一级类别 / 子问题筛选跑
uv run street-gen run --category 交通秩序
uv run street-gen run --subcategory 车辆违停

# 查看完成情况与质检通过率
uv run street-gen stats

# 重跑所有 error / fail 记录（先删后跑）
uv run street-gen redo --status error
uv run street-gen redo --status fail
uv run street-gen run
```

## 测试

```bash
uv run pytest -q
uv run ruff check .
```

## 输出物

- `data/tasks.jsonl` — 全部 310 条任务清单（含场景变量、seed）
- `data/images/{category_slug}/{id}.jpg` — 生成的街景图片
- `data/metadata.jsonl` — 每行一条样本（id / category / image_path / scene_description / short_caption / qa_result / qa_notes / 模型版本 / prompt 哈希 等）
- `logs/run_*.log` — 运行日志

## 项目结构

```
street-gen/
├── pyproject.toml
├── .env.example
├── configs/
│   ├── categories.yaml      # 7 大类 × 子类 × 10 条
│   └── scene_variables.yaml # 5 维场景变量取值池
├── prompts/
│   ├── description_system.txt
│   ├── image_system.txt
│   └── qa_system.txt
├── src/street_gen/
│   ├── cli.py
│   ├── config.py / schema.py / planner.py / storage.py
│   ├── clients/{base, qwen_text, qwen_image, qwen_vlm}.py
│   ├── pipeline/{description, image, qa, runner, prompts}.py
│   └── utils/{logging, rate_limit, io}.py
└── tests/
```

## 约定

- **失败处理**：API 层 tenacity 指数退避重试；业务级失败写入 `error` 字段保留，由 `redo` 显式重跑
- **质检不通过**：`qa_result=fail` 的样本保留在 jsonl，统计通过率，不自动删除
- **断点续跑**：runner 启动时扫描 metadata.jsonl 跳过 status ∈ {ok, error} 的 id
- **复现**：每条记录写入 `text_model / image_model / review_model / *_prompt_version / seed`



uv run python scripts/expand_image_paths.py
uv run python scripts/count_subcategories.py