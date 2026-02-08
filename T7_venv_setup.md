# T7 迁移后：虚拟环境说明与重建步骤

## 虚拟环境在迁移时是怎么处理的？

1. **虚拟环境不在 Git 里**  
   项目 `.gitignore` 已包含 `.venv`、`venv/`，所以虚拟环境从未被提交到仓库。

2. **rsync 迁移时**  
   没有排除 `.venv`。如果你本机在项目里创建过 `.venv`，它会被一起拷到 T7。但虚拟环境里写死了**绝对路径**（如 Python 解释器路径、激活脚本里的项目路径），所以：
   - 即使拷过去了，在 T7 的新路径下也**不能直接使用**；
   - 正确做法是：**在 T7 上重新创建虚拟环境**。

---

## 在 T7 上重建虚拟环境（推荐）

只用 T7 这份代码时，在 T7 的项目目录里新建环境并安装依赖即可。

### 1. 进入 T7 上的项目目录

```bash
cd "/Volumes/T7/CMU /spring/sensor"
```

### 2. Backend（主开发环境）

```bash
cd backend

# 若已有从旧路径拷过来的 .venv，先删掉（可选）
# rm -rf .venv

# 用 uv 创建虚拟环境并安装依赖（与 README 一致）
uv venv --python 3.10.17
source .venv/bin/activate   # macOS/Linux
# Windows: .venv\Scripts\activate

uv sync
```

之后运行 IMU/Camera 等：

```bash
python -m imu.ui
# 或 python -m camera.ui 等
```

### 3. 若使用 sensing/picam3/pose（可选）

该子项目有独立的 `pyproject.toml` 和 `uv.lock`，若需要在其目录下单独建环境：

```bash
cd "/Volumes/T7/CMU /spring/sensor/sensing/picam3/pose"
uv venv --python 3.10
source .venv/bin/activate
uv sync
```

---

## 小结

| 项目 | 说明 |
|------|------|
| 迁移时对 venv 的处理 | 没有单独处理；若本机有 `.venv` 会被拷过去，但**不能直接使用**。 |
| 推荐做法 | 在 T7 上删掉旧的 `.venv`（如有），按上面步骤用 `uv venv` + `uv sync` 重建。 |
| 依赖来源 | 使用仓库里已有的 `backend/pyproject.toml` 和 `backend/uv.lock`，无需从本机再拷。 |

这样 T7 上的虚拟环境就只包含新路径，可以正常使用。
