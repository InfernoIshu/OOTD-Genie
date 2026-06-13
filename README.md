# OOTD Genie - Intelligent Wardrobe Management 🧞‍♂️

OOTD Genie is a full-stack, AI-powered personal stylist that digitizes your wardrobe, generates weather-aware outfit recommendations, and provides deep fashion analytics.

## System Architecture

OOTD Genie operates on a modern microservices architecture:

1. **Frontend (`/frontend`)**: A Next.js 15 application utilizing the App Router, Tailwind CSS v4, and ShadCN UI for a premium, glassmorphic dark-mode interface. 
   - Handles User Interface, Routing, and Auth UI.
   - Hosted on Vercel.

2. **Core API Backend (`/backend`)**: A Node.js + Express backend written in TypeScript.
   - Powered by Prisma ORM connecting to a PostgreSQL database.
   - Handles user preferences, wardrobe CRUD operations, and outfit history.

3. **AI Microservice (`/ai-service`)**: A Python FastAPI backend dedicated to Machine Learning tasks.
   - Exposes `/analyze-image` to run YOLOv8 and FashionCLIP for clothing classification.
   - Exposes `/generate-outfit` to run recommendation algorithms.

## Getting Started

### Prerequisites
- Node.js v18+
- Python 3.10+
- PostgreSQL
- Clerk Account (for Authentication)

### 1. Setup the AI Service
```bash
cd ai-service
python -m venv venv
source venv/bin/activate # (or .\venv\Scripts\activate on Windows)
pip install -r requirements.txt
python main.py
```
*Runs on http://localhost:8000*

### 2. Setup the Core Backend
```bash
cd backend
npm install
# Add your DATABASE_URL to .env
npx prisma migrate dev
npm run dev
```
*Runs on http://localhost:5000*

### 3. Setup the Frontend
```bash
cd frontend
npm install
# Add your Clerk API keys to .env.local
npm run dev
```
*Runs on http://localhost:3000*

## Features Implemented
- [x] Premium Dark Mode Landing Page
- [x] Digital Wardrobe Management UI
- [x] AI Image Upload Interface
- [x] Outfit Recommendation Engine UI
- [x] Fashion Analytics Dashboard UI
- [x] Prisma PostgreSQL Database Schema
- [x] Clerk Authentication Integration
- [x] Python FastAPI Microservice Skeleton

## Next Steps
To fully activate the application, please provide your `DATABASE_URL` (PostgreSQL) and `CLERK_SECRET_KEY` in the respective environment files.
