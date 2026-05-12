# 🍌 Nano Banana MCP Server

MCP Server kết nối Google AI Studio (Nano Banana) với Claude.ai

## Tools có sẵn
- `generate_image` — Tạo ảnh từ text prompt
- `edit_image` — Chỉnh sửa ảnh có sẵn
- `list_models` — Xem danh sách models

## Models hỗ trợ
| Tên | Model ID | Mô tả |
|-----|----------|-------|
| `nano-banana` | gemini-2.5-flash-image | Nhanh, tiết kiệm |
| `nano-banana-pro` | gemini-3-pro-image-preview | Chất lượng cao nhất |
| `nano-banana-2` | gemini-3.1-flash-image-preview | Cân bằng tốc độ & chất lượng |

---

## 🚀 Deploy lên Railway

### Bước 1: Tạo repo GitHub
```bash
git init
git add .
git commit -m "first commit"
gh repo create nano-banana-mcp --public --push
```

### Bước 2: Deploy Railway
1. Vào [railway.app](https://railway.app) → **New Project** → **Deploy from GitHub**
2. Chọn repo `nano-banana-mcp`
3. Vào **Variables** → thêm:
   ```
   GOOGLE_API_KEY = your_api_key_here
   ```
4. Railway sẽ tự động deploy

### Bước 3: Lấy URL
- Vào **Settings** → **Networking** → **Generate Domain**
- Copy URL dạng: `https://nano-banana-mcp-xxx.railway.app`

---

## 🔗 Kết nối với Claude.ai

1. Vào [claude.ai](https://claude.ai) → **Settings** → **Integrations**
2. Click **Add Integration**
3. Dán URL Railway của bạn vào
4. Done! Claude có thể dùng Nano Banana rồi

---

## 🧪 Test local

```bash
pip install -r requirements.txt
export GOOGLE_API_KEY="your_key_here"
python server.py
```
