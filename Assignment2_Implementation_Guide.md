# Assignment 2 实施指南 - 姿势识别系统

## 📝 作业概览

构建一个运动分类系统，识别5种姿势：
- `standing` (站立)
- `jumping_jack` (开合跳) 
- `squat` (深蹲)
- `lunge` (弓步)
- `arms_overhead` (手臂举过头顶，类似开合跳手臂但不跳)

---

## 🎯 任务清单

### ✅ Task 1: 数据采集 (10%)
- [ ] 每个姿势至少采集5个样本（共25个）
- [ ] 变化距离、角度、光照条件
- [ ] 确保姿势执行一致

### ✅ Task 2: 特征工程 (25%)
- [ ] 实现改进的特征提取函数
- [ ] 添加标准差、速度、关节角度、归一化特征
- [ ] 文档化每个特征的作用

### ✅ Task 3: 模型训练与对比 (25%)
- [ ] 测试至少3种不同的分类器
- [ ] 使用交叉验证评估
- [ ] 达到90%+准确率
- [ ] 生成混淆矩阵

### ✅ Task 4: Whisplay集成 (10%)
- [ ] 在LCD显示屏上显示预测结果
- [ ] 或/和 使用扬声器播放音频反馈

### ✅ Demo (10%)
- [ ] 准备实时演示
- [ ] 展示摄像头实时分类
- [ ] 展示Whisplay反馈

---

## 📋 详细实施步骤

### Step 1: 环境设置

```bash
# 1. 连接到Raspberry Pi
ssh pi@10.12.194.1
# 密码: abc029

# 2. 更新代码
cd ~/CMUSensingSystems  # 或你的仓库路径
GIT_SSH_COMMAND='ssh -i ~/.ssh/sensingsystems-github-deploykey -o IdentitiesOnly=yes' git pull

# 3. 启动摄像头UI（终端1）
cd backend
source .venv/bin/activate
python3 -m camera.ui

# 4. 启动Jupyter（终端2 - 新终端）
cd backend
source .venv/bin/activate
jupyter notebook
```

**验证**：能看到摄像头画面和姿态骨架叠加

---

### Step 2: 数据采集（约20分钟）

在Camera UI中：
1. 点击 **Gesture Tools** → **Data Recording**
2. 选择姿势标签
3. 点击 **Start Recording**
4. 在4秒窗口内执行姿势
5. 每个姿势重复5-10次

**采集技巧**：
- 站在摄像头前不同距离（2-4米）
- 尝试不同角度（正面、稍微侧面）
- 确保全身可见
- 动作执行标准一致

**姿势要点**：
- `standing`: 自然站立，手臂放松
- `jumping_jack`: 完整的开合跳动作
- `squat`: 深蹲，臀部低于膝盖
- `lunge`: 弓步，一腿在前弯曲
- `arms_overhead`: 只做手臂上举动作，不跳

数据保存在：`backend/gesture_data/<gesture_name>/`

---

### Step 3: 更新特征提取代码

**重要**：`extract_features()` 必须在两个文件中完全一致！

#### 文件1: `backend/camera/processors/gesture_classifier.py`

打开文件，找到 `extract_features()` 函数，替换为改进版本（见附件代码）

#### 文件2: `backend/notebooks/gesture_training.ipynb`

在notebook中也更新相同的 `extract_features()` 函数

---

### Step 4: 训练模型

在 `gesture_training.ipynb` 中：

```python
# 1. 加载数据
from pathlib import Path
import numpy as np

data_dir = Path("../gesture_data")
X, y = load_all_data(data_dir)  # notebook中已有此函数

# 2. 提取特征
X_features = [extract_features(seq) for seq in X]
X_features = np.array(X_features)

# 3. 测试多个分类器
from sklearn.ensemble import RandomForestClassifier, GradientBoostingClassifier
from sklearn.svm import SVC
from sklearn.neighbors import KNeighborsClassifier
from sklearn.neural_network import MLPClassifier
from sklearn.linear_model import LogisticRegression
from sklearn.model_selection import cross_val_score
import joblib

models = {
    'Random Forest': RandomForestClassifier(n_estimators=100, random_state=42),
    'Gradient Boosting': GradientBoostingClassifier(n_estimators=100, random_state=42),
    'SVM': SVC(kernel='rbf', probability=True, random_state=42),
    'KNN': KNeighborsClassifier(n_neighbors=5),
    'MLP': MLPClassifier(hidden_layers=(100, 50), max_iter=1000, random_state=42),
    'Logistic Regression': LogisticRegression(max_iter=1000, random_state=42)
}

# 4. 评估每个模型
results = {}
for name, model in models.items():
    scores = cross_val_score(model, X_features, y, cv=5)
    results[name] = {
        'mean': scores.mean(),
        'std': scores.std()
    }
    print(f"{name}: {scores.mean():.3f} (+/- {scores.std():.3f})")

# 5. 选择最佳模型并训练
best_model_name = max(results, key=lambda k: results[k]['mean'])
best_model = models[best_model_name]
best_model.fit(X_features, y)

# 6. 生成混淆矩阵
from sklearn.metrics import confusion_matrix, classification_report
from sklearn.model_selection import cross_val_predict

y_pred = cross_val_predict(best_model, X_features, y, cv=5)
print(classification_report(y, y_pred))
print(confusion_matrix(y, y_pred))

# 7. 保存模型
joblib.dump(best_model, 'gesture_model.joblib')
```

---

### Step 5: Whisplay集成

更新 `predict_gesture()` 函数添加显示/音频输出：

```python
def predict_gesture(keypoints_list, model_path):
    """Predict gesture and show on Whisplay."""
    import joblib
    from pathlib import Path
    
    # 添加这些导入
    import sys
    sys.path.append('../whisplay')
    from display_client import DisplayClient
    from audio_client import AudioClient
    
    model_path = Path(model_path)
    if not model_path.exists():
        return None, 0.0
    
    if len(keypoints_list) < 10:
        return None, 0.0
    
    # 预测
    features = extract_features(keypoints_list)
    features_array = np.array(features).reshape(1, -1)
    model = joblib.load(model_path)
    prediction = model.predict(features_array)[0]
    
    if hasattr(model, 'predict_proba'):
        confidence = float(max(model.predict_proba(features_array)[0]))
    else:
        confidence = 1.0
    
    # ===== 添加Whisplay输出 =====
    try:
        # 显示在LCD上
        display = DisplayClient(pi_ip='10.12.194.1')
        display.show_text(
            line1=f"Gesture: {prediction}",
            line2=f"Conf: {confidence:.0%}"
        )
        
        # 播放音频（可选）
        if confidence > 0.8:  # 只在高置信度时播放
            audio = AudioClient(pi_ip='10.12.194.1')
            audio.speak(f"Detected {prediction.replace('_', ' ')}")
    except Exception as e:
        print(f"Whisplay error: {e}")
    
    return prediction, confidence
```

---

## 🎯 特征工程说明

### 1. Mean Positions (34 features)
**作用**：捕捉关键点的平均位置
**为什么有用**：不同姿势的关键点位置不同（如squat vs standing）

### 2. Standard Deviation (34 features)
**作用**：捕捉运动幅度
**为什么有用**：区分静态（standing）vs 动态（jumping_jack）动作

### 3. Velocity (34 features)
**作用**：帧间运动速度
**为什么有用**：快速动作（jumping_jack）vs 慢速动作（squat）

### 4. Joint Angles (16 features)
**作用**：身体配置角度（肘、膝、肩、髋）
**为什么有用**：
- `squat`: 膝盖角度小（弯曲）
- `standing`: 膝盖角度大（伸直）
- `arms_overhead`: 肩膀角度接近180度

### 5. Normalized Positions (34 features)
**作用**：相对于躯干的归一化位置
**为什么有用**：与摄像头距离无关，提高泛化能力

---

## 🔍 调试技巧

### 数据检查
```python
# 查看采集的数据
import os
for gesture in ['standing', 'jumping_jack', 'squat', 'lunge', 'arms_overhead']:
    path = f"gesture_data/{gesture}"
    if os.path.exists(path):
        count = len(os.listdir(path))
        print(f"{gesture}: {count} samples")
```

### 特征维度检查
```python
# 确保特征维度正确
features = extract_features(X[0])
print(f"Feature count: {len(features)}")
# 应该是 152 features
```

### 可视化混淆矩阵
```python
import matplotlib.pyplot as plt
import seaborn as sns

cm = confusion_matrix(y, y_pred)
plt.figure(figsize=(10, 8))
sns.heatmap(cm, annot=True, fmt='d', cmap='Blues',
            xticklabels=np.unique(y),
            yticklabels=np.unique(y))
plt.ylabel('True')
plt.xlabel('Predicted')
plt.title('Confusion Matrix')
plt.show()
```

---

## 🎬 Demo准备

1. **测试实时预测**
   ```bash
   python -m camera.ui
   # 在UI中加载训练好的模型
   # 执行不同姿势，观察预测结果
   ```

2. **检查Whisplay输出**
   - LCD显示屏是否显示预测结果？
   - 置信度是否正确？
   - 音频反馈是否清晰？

3. **准备演示脚本**
   - 依次演示5种姿势
   - 每个姿势保持2-3秒
   - 展示LCD/音频反馈

---

## 📊 预期结果

- **准确率目标**: ≥90%
- **特征数量**: ~152 features（vs baseline 34）
- **最佳模型**: 通常Random Forest或Gradient Boosting表现最好
- **实时性能**: 应该能实时预测（<100ms）

---

## ⚠️ 常见问题

### Q: 准确率太低怎么办？
A: 
1. 采集更多数据（每类10-15个样本）
2. 检查姿势执行是否标准
3. 尝试不同的模型超参数
4. 添加更多区分性特征

### Q: 某些姿势总是混淆？
A: 查看混淆矩阵，针对性添加特征
- `jumping_jack` vs `arms_overhead`: 添加垂直位移特征
- `squat` vs `lunge`: 强调左右腿的不对称性

### Q: 实时预测很慢？
A: 
1. 使用更快的模型（Random Forest vs MLP）
2. 减少特征数量（移除不重要的特征）

---

## 📚 参考资源

- YOLO姿态估计: https://docs.ultralytics.com/tasks/pose/
- Scikit-learn分类器: https://scikit-learn.org/stable/supervised_learning.html
- 特征工程技巧: 见 `improved_gesture_features.py`

---

## ✅ 提交清单

- [ ] 完整的特征提取代码
- [ ] 训练notebook（带结果输出）
- [ ] 至少3个模型的对比结果
- [ ] 混淆矩阵
- [ ] Whisplay集成代码
- [ ] Demo视频或现场演示

Good luck! 🚀
