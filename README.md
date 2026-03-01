# 📌 Pinterest SEO Description Writer

AI-powered **OpenClaw-compatible skill** that generates **Pinterest SEO-optimized pin and board descriptions** to improve discoverability in Pinterest search and recommendations.

Designed for creators, ecommerce brands, marketers, and automation workflows.

---

## ✨ Features

- ✅ Pinterest search–optimized titles and descriptions
- ✅ Keyword + hashtag generation
- ✅ Pin and Board SEO modes
- ✅ Bulk CSV generation
- ✅ Structured schema validation (Pydantic)
- ✅ Retry + exponential backoff handling
- ✅ Safe fallback outputs
- ✅ Unit tested
- ✅ Production-ready CLI workflow

---

## 🧠 What This Agent Does

Transforms a topic or product idea into a complete Pinterest SEO package:

- Pin title
- Pin description
- Board name
- Board description
- Keywords
- Hashtags

Optimized for Pinterest ranking and engagement.

---

## 🏗 Architecture

```
Topic / CSV
      ↓
Prompt Engineering
      ↓
LLM Generation
      ↓
JSON Validation
      ↓
Retry / Fallback Logic
      ↓
Pinterest SEO Output
```

---

## 📂 Project Structure

```
pinterest-seo-writer/
│
├── pinterest_writer.py
├── requirements.txt
├── SKILL.md
│
└── tests/
    └── test_pinterest_writer.py
```

---

## ⚙️ Installation

### Clone repository

```bash
git clone https://github.com/mirelagrigoras/pinterest-seo-writer.git
cd pinterest-seo-writer
```

---

### Create virtual environment

```bash
python3 -m venv .venv
source .venv/bin/activate
```

---

### Install dependencies

```bash
pip install -r requirements.txt
```

---

### Configure OpenAI API key

```bash
export OPENAI_API_KEY="your_api_key"
```

(Optional)

```bash
export OPENAI_MODEL="gpt-4o-mini"
```

---

## 🚀 Usage

---

### ✅ Generate SEO for a Single Pin

```bash
python pinterest_writer.py \
  --topic "minimal desk setup ideas"
```

Example output:

```json
{
  "pin_title": "Minimal Desk Setup Ideas for a Clean Workspace",
  "pin_description": "...",
  "keywords": ["minimal desk setup", "home office ideas"],
  "hashtags": ["#desksetup", "#homeoffice"]
}
```

---

### ✅ Generate Pinterest Board SEO

```bash
python pinterest_writer.py \
  --topic "minimal workspace inspiration" \
  --mode board
```

---

### ✅ Bulk CSV Mode

Input CSV must contain:

```csv
topic
minimal desk setup
boho bedroom decor
small kitchen organization
```

Run:

```bash
python pinterest_writer.py \
  --in topics.csv \
  --out output.csv
```

Output CSV will include:

- pin_title
- pin_description
- keywords_json
- hashtags_json
- board_name
- board_description
- needs_review
- error_reason

---

## 🎨 Brand Voice Support

Guide generation style:

```bash
python pinterest_writer.py \
  --topic "modern living room decor" \
  --brand-voice "minimal, warm, modern"
```

---

## 🧪 Testing

Run unit tests:

```bash
python -m unittest -v
```

---

## 📊 Test Coverage

Generate coverage report:

```bash
coverage run --branch -m unittest
coverage report -m
coverage html
```

Open HTML report:

```bash
xdg-open htmlcov/index.html
```

---

## 🛡 Reliability & Safety

This agent prevents:

- keyword stuffing
- spam hashtags
- fabricated claims
- invalid JSON outputs

Failures automatically return safe structured results:

```
needs_review = true
```

---

## ⚡ Performance

Bulk generation supported via CSV processing.

Performance depends on API limits and model latency.

---

## 🔧 CLI Options

| Flag | Description |
|------|-------------|
| `--topic` | Single Pinterest topic |
| `--mode` | `pin` or `board` |
| `--in` | Input CSV file |
| `--out` | Output CSV file |
| `--brand-voice` | Tone guidance |
| `--retries` | Retry attempts |
| `--temperature` | Creativity level |
| `--verbose` | Debug logging |

---

## 🧩 OpenClaw Integration

This repository provides an **OpenClaw-compatible skill** via:

```
SKILL.md
```

Suitable for integration into OpenClaw agent ecosystems and automation pipelines.

---

## 🤝 Contributing

Contributions welcome.

Potential improvements:

- Pinterest trend ingestion
- Auto keyword research
- Scheduling integrations
- Image metadata generation
- Multi-language SEO

---

## 📜 License

MIT License.

---

## 👩‍💻 Author

**Mirela Grigoras**  
Python Developer · Data Engineer

GitHub: https://github.com/mirelagrigoras

---

## ⭐ Acknowledgements

Built as part of experimentation and contribution within the OpenClaw agent ecosystem.