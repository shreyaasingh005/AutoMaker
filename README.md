# Auto-Marketer AI Content Orchestration Pipeline
**Submitted by:** Shreya singh

Welcome to the **Auto-Marketer AI Content Orchestration Pipeline**, a resilient, production-grade AI marketing orchestration engine that automatically scrapes landing pages and generates optimized marketing copy (tailored to specific platforms and tones) alongside customized visual ad graphics from a single URL.

The project is fully customized and enhanced for submission, offering both a resilient Command Line Interface (CLI) and a premium, responsive glassmorphic web dashboard with real-time logging and campaign auditing.

---

## Key Features

1. **Robust Landing Page Scraper (`scraper.py`)**
   * **Multi-Agent Rotating Headers**: Rotates modern User-Agent strings and headers to prevent IP blocking/throttling.
   * **Structured JSON-LD Extractor**: Extracts rich schema data (products, brand details, article copy) directly from `<script type="application/ld+json">` blocks before parsing raw HTML.
   * **Metadata & Keyword Parser**: Prioritizes OpenGraph (`og:description`, `og:title`) and metadata keywords.
   * **URL-Heuristic Fallback**: Generates clean fallback descriptions from sub-path keywords if requests are blocked or offline.

2. **Platform & Tone-Aware Copywriter (`llm.py`)**
   * **Gemini AI Integration**: Uses `gemini-2.5-flash` to execute structured JSON queries analyzing domain, title, and body text.
   * **Multi-Channel Copy Synthesis**: Adapces social captions and CTA layouts based on the target platform:
     * *Instagram*: Emoji-focused copy with custom hashtags and direct CTA.
     * *LinkedIn*: Bulleted, professional, industry-oriented insights.
     * *X (Twitter)*: Strictly character-bounded (under 280 chars) high-engagement hook copy.
     * *Facebook*: Conversational, community-building hooks with CTAs.
   * **Customizable Tone Control**: Supports brand tone overrides (*Professional*, *Quirky & Playful*, *Minimalist & Luxurious*, *Bold & Energetic*, or *Auto-Detect*).
   * **Resilient Copy Templates**: Includes procedural copywriting fallbacks mapped by platform and tone if APIs are offline.

3. **Tone-Aware Visual Asset Generator (`image_generator.py`)**
   * **Stable Diffusion XL API**: Generates visual graphic backdrops from AI-translated prompts using Hugging Face models (SDXL 1.0, SD 2.1, and SD 1.5 failover).
   * **Dynamic Pillow Fallback Drawing**: Programmatically renders visual banners offline. Customizes geometric layouts and gradient backdrops depending on the campaign tone:
     * *Professional/Clean*: Cool Deep Blue to Indigo gradient.
     * *Minimalist/Luxury*: Charcoal to Rich Black gradient with Gold accents.
     * *Bold/Vibrant*: Sunset Coral to Neon Orchid/Pink gradient.
     * *Default*: Royal Violet to Deep Indigo.

4. **Enterprise Logging & Audit Trail (`main.py` & `app.py`)**
   * **Directory-Bound Logging**: Creates a persistent `pipeline.log` inside each campaign's output directory.
   * **Console UTF-8 Encoding Safeguard**: Auto-configures stdout/stderr to UTF-8 on Windows, preventing shell encoding crashes from emojis.
   * **Visual Logs Accordion**: Users can view the execution pipeline logs side-by-side with the campaign results directly on the web dashboard.

---

## Project Structure

```text
├── app.py                  # Flask web backend & REST API server
├── scraper.py              # Website scraper, URL validator & JSON-LD parser
├── llm.py                  # Gemini copywriting API client & rules fallback
├── image_generator.py      # HuggingFace Stable Diffusion client & Pillow renderer
├── main.py                 # Unified CLI orchestrator & log manager
├── templates/
│   └── index.html          # Glassmorphic dark-mode web dashboard & log viewer
├── output/                 # Output root containing generated campaigns
│   ├── campaign_[slug]_[timestamp]/
│   │   ├── scraped_content.txt
│   │   ├── caption.txt
│   │   ├── image_prompt.txt
│   │   ├── marketing_image.png
│   │   ├── metadata.json
│   │   └── pipeline.log    # execution logs for audit trails
│   └── latest/             # Shortcut to the last executed run
└── README.md               # User guide & documentation
```

---

## Setup & Installation

### 1. Prerequisites
Ensure you have **Python 3.9+** installed on your system.

### 2. Install Dependencies
Run the package installer from your terminal in the project directory:

```bash
pip install beautifulsoup4 google-generativeai python-dotenv requests pillow flask
```

### 3. API Keys Configuration
Create a file named `.env` in the root directory and specify your API credentials:

```ini
GEMINI_API_KEY="your-gemini-api-key"
HF_API_TOKEN="your-huggingface-api-token"
```

*Note: If no API keys are provided, the pipeline executes successfully using local rule-based fallbacks for copywriting and Pillow graphic vectors, ensuring 100% offline functionality.*

---

## Execution Guide

### 1. Command Line Interface (CLI)
You can run the script directly from your shell:

```bash
# Run with command arguments
python main.py --url https://github.com --platform LinkedIn --tone Professional

# Customize output directory
python main.py -u https://apple.com -o custom_output_folder -p Instagram -t "Quirky & Fun"

# Run interactively (will prompt for choices if arguments are omitted)
python main.py
```

### 2. Premium Web Dashboard
Run the Flask server locally:

```bash
python app.py
```

1. Open your browser and navigate to **`http://localhost:5000`**.
2. Paste any website URL, choose a **Target Platform** and a **Preferred Tone**, and hit **Generate Campaign**.
3. View the live process tracker as it scrapes page text, synthesizes social media copy, and generates the visual graphic.
4. Expand the **SDXL Image Generator Prompt** or the **Execution Pipeline Audit Log** to inspect how the assets were compiled.
5. Browse previous runs in the **Generated Campaigns Gallery** dynamically loaded from your local files.

---

## Pipeline & Resilience Architecture

```mermaid
graph TD
    A[Input URL] --> B[URL Validator]
    B -->|Valid URL| C[BS4 Scraper]
    B -->|Malformed URL| B_Err[Raise ValueError]
    
    C -->|Extract Metas, JSON-LD & Content| D[Gemini Copywriter]
    C -->|Fetch Blocked or Offline| C_Fall[URL Heuristic Parser] --> D
    
    D -->|Success JSON Response| E[Hugging Face API]
    D -->|Quota Blocked or Offline| D_Fall[Platform Templates Fallback] --> E
    
    E -->|Success Image| F[Asset Pack Compilation]
    E -->|503 Model Loading| E_Retry[Exponential Backoff] --> E
    E -->|Inference Fails / No Key| E_Fall[Pillow Tone-Aware Card Draw] --> F
    
    F --> G[Save Output Files]
    F --> H[Write pipeline.log]
```

1. **resilient Scraping**: rotating User-Agents, extracting JSON-LD scripts, and falling back to subpath text decoding guarantees text is extracted under all circumstances.
2. **Platform Copywriting**: Chaining tone and platform arguments into Gemini prompts creates highly targeted copy. Fallbacks construct social posts based on structured templates.
3. **Visual Failover**: If Stable Diffusion fails or quota is exhausted, Pillow draws geometric vectors with soft-gradient backdrops color-matched to the detected brand tone.

---

## Future Improvements

1. **Puppeteer/Playwright Scraper**: Integrate a headless browser to scrape dynamic single-page applications (SPAs) that require Javascript rendering.
2. **Imagen 3 Integration**: Add support for Google's own native Imagen 3 API in `image_generator.py` for text-guided asset generation.
3. **Editable Outputs**: Add edit buttons on the web UI to let copywriters tweak captions or re-generate specific images with modified prompts before downloading.
4. **Multi-Image Carousels**: Allow the generation of a gallery/carousel sequence (e.g. story mode, square post, header banner) rather than a single graphic format.
