# OOTD Genie — Full-Stack Implementation Plan (Phase A Check & Phase B Start)

## Overview

OOTD Genie is an AI-powered personal wardrobe assistant. Phase A laid the foundation: Next.js 15/16 frontend, Node.js/Express backend, Python FastAPI AI service, and Postgres/Prisma DB. 
This document outlines the verification of Phase A and the planned implementation of Phase B (Body Shape Styling Assistant and Hair Style Recommendation).

---

## User Review Required

> [!IMPORTANT]
> **Please review the following prior to starting Phase B:**
> 1. **Gemini API Key**: Face shape detection uses the Gemini 1.5 Flash Vision API. Ensure `GEMINI_API_KEY` is set in `ai-service/.env` (or `frontend/.env.local` as `NEXT_PUBLIC_GEMINI_API_KEY`) to run real image analysis. If not provided, it will fallback to a premium mock analysis.
> 2. **DialogTrigger Fix**: The project uses `@base-ui/react/dialog` where `DialogTrigger` does not accept `asChild`. We will fix the TypeScript error by using the standard `render` prop (`render={<Button ... />}`).
> 3. **Sidebar Updates**: We will add two new tabs to the Sidebar Navigation: **Body Shape** and **Hair Stylist**.

---

## Proposed Changes

### Phase A Verification & Cleanup

#### [MODIFY] [schema.prisma](file:///c:/Users/avani/OOTD%20Genie/backend/prisma/schema.prisma)
- Add `url = env("DATABASE_URL")` to the `datasource db` block to make the Prisma schema valid.

#### [MODIFY] [page.tsx (Wardrobe)](file:///c:/Users/avani/OOTD%20Genie/frontend/src/app/dashboard/wardrobe/page.tsx)
- Replace `<DialogTrigger asChild>` with `<DialogTrigger render={<Button ...>}>` to resolve the TypeScript compilation error.

#### [MODIFY] [api.ts](file:///c:/Users/avani/OOTD%20Genie/frontend/src/lib/api.ts)
- Add backend helper endpoints to sync profile data to the PostgreSQL database if backend is running (otherwise fallback to local storage).

---

### Phase B — Advanced Modules

#### 1. Sidebar Integration

#### [MODIFY] [sidebar-nav.tsx](file:///c:/Users/avani/OOTD%20Genie/frontend/src/components/sidebar-nav.tsx)
- Add new sidebar items:
  - `Body Shape` (pointing to `/dashboard/bodyshape`, icon: `Sparkles` or `User`)
  - `Hair Stylist` (pointing to `/dashboard/hairstyle`, icon: `Camera` or `Wand2`)

---

#### 2. Body Shape Styling Assistant

#### [NEW] [page.tsx (Body Shape)](file:///c:/Users/avani/OOTD%20Genie/frontend/src/app/dashboard/bodyshape/page.tsx)
- Interactive, responsive styling engine.
- Renders detailed custom advice matching the user's selected body shape from their Profile (Hourglass, Pear, Apple, Rectangle, Inverted Triangle for women; Rectangle, Inverted Triangle, Triangle, Oval, Trapezoid for men).
- Displays visual diagrams (using elegant, custom SVG representations for each body shape).
- Shows:
  - **Do's & Don'ts**: Best necklines, sleeve types, silhouettes, and patterns.
  - **Flattering Cuts**: Best trousers, skirts, dresses, or outerwear cuts.
  - **AI Styling Rule**: Dynamic outfit formulas matching their shape.
  - Quick link to change body shape in the profile page if needed.

---

#### 3. Hair Style Recommendation

#### [MODIFY] [main.py](file:///c:/Users/avani/OOTD%20Genie/ai-service/main.py)
- Create a new endpoint `POST /analyze-face-shape` that accepts a base64 face image.
- Send the image to Gemini 1.5 Flash Vision using a detailed prompt to identify:
  - Face Shape (Oval, Round, Square, Heart, Diamond, Oblong)
  - Key facial characteristics
  - Recommended hairstyles (including descriptions of why they fit)
  - Hairstyles to avoid (with warnings)
  - Best accessory shapes (glasses, necklines, earrings)
- Provide a robust mock fallback returning the same structured JSON format if the Gemini API key is missing.

#### [NEW] `backend/src/routes/ai.ts`
- Create a backend route for AI-related auxiliary requests.
- Add `POST /api/ai/analyze-face-shape` which proxies requests to the Python AI service.

#### [MODIFY] [server.ts](file:///c:/Users/avani/OOTD%20Genie/backend/src/server.ts)
- Mount the new `/api/ai` router.

#### [MODIFY] [api.ts](file:///c:/Users/avani/OOTD%20Genie/frontend/src/lib/api.ts)
- Add type definitions for `FaceShapeResult` and `HairRecommendation`.
- Add `analyzeFaceShape(imageBase64: string): Promise<FaceShapeResult>` which calls `/api/ai/analyze-face-shape` (or falls back to the Python AI service).

#### [NEW] [page.tsx (Hairstyle)](file:///c:/Users/avani/OOTD%20Genie/frontend/src/app/dashboard/hairstyle/page.tsx)
- Upload zone: Beautiful face portrait drag-and-drop / selector.
- Visual scan: Displays a glowing, animated neon scanner line crossing the image while the analysis is executing.
- Results deck:
  - Detected face shape badge and structural characteristics.
  - Card carousel of recommended hairstyles with description and tips.
  - "Avoid" warnings with stylistic reasoning.
  - Accessory matching panel (ideal glasses frame style, sunglasses shape).

---

## Verification Plan

### Automated Tests
- Run `npm run build` inside `frontend` and ensure compilation finishes with zero errors.
- Run `npm run build` inside `backend` and check for compiling issues.
- Start the server services (`npm run dev` in `/backend`, `python main.py` in `/ai-service`) and test connectivity.

### Manual Verification
- Verify compiler errors in `wardrobe/page.tsx` are gone.
- Go to `/dashboard/profile` and verify body shape options render and save correctly.
- Go to `/dashboard/bodyshape`, select various shapes, and verify that SVGs and recommendations update dynamically.
- Go to `/dashboard/hairstyle`, upload a portrait photo, verify scanning animation is visible, and confirm that results (detected shape, do's/don'ts, accessory shapes) display correctly.
