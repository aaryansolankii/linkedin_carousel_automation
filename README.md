# LinkedIn Carousel Automation (AI-Driven Bulk Planner)

Automated daily LinkedIn carousel post generation with a "Seed-then-Approve" workflow powered by Gemini AI and Excel tracking.

## 🚀 The New Workflow

1.  **Seed**: Use `/api/campaign/seed` to generate a 30-day (or N-day) campaign plan upfront. This creates an Excel file with topics, hooks, and summaries.
2.  **Generate**: Every day (or manually), the system picks the next planned topic, uses AI to write the post content, and uses **Gemini Image Generation** to create your slides.
3.  **Approve**: You receive an email with slide previews. Click **✅ Approve** to queue it for publishing.
4.  **Publish**: The system automatically publishes approved posts to your LinkedIn Organization page at the scheduled time.

## ✨ Features

- 🎯 **Upfront Planning**: Generate a full multi-day campaign strategy in one AI call.
- 🎨 **AI-Powered Design**: 3 Design Layouts (Minimal, Dark, Educational) generated directly using Gemini Image Gen (No HTML/Pillow rendering).
- 📧 **One-Click Approval**: Manage your queue via email links.
- 📊 **Excel Database**: All campaign data is persisted in `output/campaign_plan.xlsx`.
- 🔄 **Automated Scheduling**: Daily generation and publishing sweep.

## 🛠️ Quick Start

### 1. Install Dependencies
```bash
pip install -r requirements.txt
```

### 2. Configure Environment
Copy `.env.example` to `.env` and fill in your Gemini and LinkedIn credentials.

### 3. Run the Server
```bash
cd linkedin_carousel_automation
python main_pipeline.py
```

### 4. Seed your Campaign
Open your browser to `http://127.0.0.1:8000/docs` and use the **`POST /api/campaign/seed`** endpoint.
Example:
```json
{
  "niche": "Data Analytics",
  "days": 30
}
```

## 📂 Project Structure
- `campaign_manager/`: Management logic using `ExcelManager` and `CampaignService`.
- `content_engine/`: AI logic for bulk seeding and daily post drafting.
- `carousel_generator/`: AI Image Generation for carousel slides.
- `linkedin_api/`: LinkedIn Organization API integration.
- `output/`: Folder containing the Excel database and generated carousel PDFs.

## 📊 Excel Database Schema
| Header | Description |
|---|---|
| `title` | The carousel topic title |
| `hook` | The attention-grabbing opening line |
| `about` | Short summary of the content |
| `generation_date` | When the actual content/images were created |
| `post_content` | The LinkedIn post caption |
| `image_path` | Link to the generated carousel PDF |
| `approved` | 'Yes' for queued, 'No' for pending, 'Rejected' for redo |
| `when_to_post` | Scheduled timestamp (YYYY-MM-DD HH:MM) |
| `posted` | 'Yes' if published to LinkedIn |
