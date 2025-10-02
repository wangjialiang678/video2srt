# Video to SRT Subtitle Generator

使用腾讯云语音识别API将MP4视频文件转换为带时间戳的SRT字幕文件。

## 功能特点

- 从MP4视频中提取音频（直接复制音频流，不重新编码）
- 使用腾讯云 COS 上传音频文件，支持最大 1GB、5 小时时长
- 使用腾讯云录音文件识别API进行语音识别（URL方式）
- 生成标准SRT格式字幕文件
- 支持中文和英文识别

## 安装依赖

```bash
pip install -r requirements.txt
```

需要系统已安装 FFmpeg：
- macOS: `brew install ffmpeg`
- Ubuntu: `sudo apt install ffmpeg`
- Windows: 从 https://ffmpeg.org/download.html 下载

## 配置

### 1. 创建腾讯云 COS 存储桶

1. 登录 [腾讯云 COS 控制台](https://console.cloud.tencent.com/cos)
2. 点击"创建存储桶"
3. 填写配置：
   - **名称**：自定义（如 `my-asr-bucket`）
   - **所属地域**：选择与你最近的地域（如 `ap-guangzhou` 广州）
   - **访问权限**：私有读写
4. 创建完成后，记录下：
   - **存储桶名称**（Bucket）
   - **所属地域**（Region）

### 2. 配置环境变量

1. 复制环境变量文件模板：
```bash
cp .env.example .env
```

2. 编辑 `.env`，填入你的配置：
```bash
# 腾讯云密钥（在访问管理 > API密钥管理中获取）
TENCENT_SECRET_ID=your_tencent_cloud_secret_id
TENCENT_SECRET_KEY=your_tencent_cloud_secret_key

# 语音识别引擎模型
ENGINE_MODEL_TYPE=16k_zh

# COS 配置
COS_REGION=ap-guangzhou
COS_BUCKET=my-asr-bucket
```

**引擎模型说明：**
- `16k_zh`: 中文普通话
- `16k_en`: 英语
- `16k_zh_en`: 中英混合

**地域（Region）常用值：**
- `ap-guangzhou`: 广州
- `ap-shanghai`: 上海
- `ap-beijing`: 北京
- `ap-chengdu`: 成都
- 更多地域请参考 [腾讯云地域列表](https://cloud.tencent.com/document/product/436/6224)

## 使用方法

基本用法：
```bash
python main.py video.mp4
```

指定输出文件：
```bash
python main.py video.mp4 -s output.srt -a output.m4a
```

保留提取的音频文件：
```bash
python main.py video.mp4 --keep-audio
```

保留 COS 上的音频文件：
```bash
python main.py video.mp4 --keep-cos
```

## 命令行参数

- `video`: 输入视频文件路径（必需）
- `-a, --audio`: 输出音频文件路径（可选，默认为视频同名.m4a）
- `-s, --subtitle`: 输出字幕文件路径（可选，默认为视频同名.srt）
- `--keep-audio`: 保留提取的音频文件（默认会删除临时音频）
- `--keep-cos`: 保留上传到 COS 的音频文件（默认会自动删除）

## 工作流程

1. **提取音频**：从 MP4 视频中提取音频流（不重新编码）
2. **上传 COS**：将音频文件上传到腾讯云对象存储
3. **语音识别**：调用腾讯云录音文件识别 API（URL 方式）
4. **生成字幕**：将识别结果转换为 SRT 字幕文件
5. **清理文件**：删除临时音频和 COS 文件（可选保留）

## 注意事项

- **文件限制**：支持最大 1GB、时长 5 小时的音频文件
- **识别时间**：1 小时音频大约需要 1-3 分钟处理
- **费用说明**：
  - COS 存储和流量会产生少量费用（有免费额度）
  - 语音识别按时长计费（新用户有免费额度）
- **权限要求**：确保 API 密钥有 COS 和 ASR 的访问权限
- **网络环境**：需要能够访问腾讯云服务
