from fastapi import FastAPI, File, UploadFile, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel
from typing import List, Optional
import os
import base64
import json
import random
import time
from dotenv import load_dotenv

load_dotenv()

app = FastAPI(
    title="OOTD Genie AI Service",
    description="AI microservice: clothing analysis, outfit generation, wardrobe gap analysis.",
    version="1.0.0"
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# ─── Gemini Initialization ────────────────────────────────────────────────────
GEMINI_API_KEY = os.getenv("GEMINI_API_KEY")
gemini_model = None

if GEMINI_API_KEY:
    try:
        import google.generativeai as genai
        genai.configure(api_key=GEMINI_API_KEY)
        gemini_model = genai.GenerativeModel('gemini-3.5-flash')
        print("[OK] Gemini 3.5 Flash Vision initialized")
    except Exception as e:
        print(f"[WARN] Gemini init failed: {e}")
else:
    print("[INFO] No GEMINI_API_KEY set — using intelligent mock responses (demo mode)")


# ─── Pydantic Models ──────────────────────────────────────────────────────────
class AnalysisResult(BaseModel):
    category: str
    subCategory: Optional[str] = None
    color: List[str]
    pattern: str
    style: str
    season: List[str]
    occasion: List[str]
    formalityScore: int
    confidence: float
    brand: Optional[str] = None
    fabric: Optional[str] = None


class Base64ImageRequest(BaseModel):
    imageBase64: str


class VTONRequest(BaseModel):
    personImageBase64: str
    garmentImageBase64: str


class SearchOutfitRequest(BaseModel):
    imageBase64: str


class OutfitRequest(BaseModel):
    wardrobe_items: List[dict]
    weather_context: dict
    occasion: str
    user_preferences: Optional[dict] = None


# ─── Mock Data Helpers ────────────────────────────────────────────────────────
CLOTHING_TEMPLATES = [
    {"category": "T-Shirt", "style": "Casual", "season": ["Summer", "All Season"], "occasion": ["Casual", "College", "Gym"], "score": 20, "fabric": "Cotton"},
    {"category": "Jeans", "style": "Casual", "season": ["All Season"], "occasion": ["Casual", "College", "Date"], "score": 35, "fabric": "Denim"},
    {"category": "Shirt", "style": "Smart Casual", "season": ["All Season"], "occasion": ["Office", "Date", "College"], "score": 55, "fabric": "Cotton"},
    {"category": "Dress", "style": "Casual", "season": ["Summer", "Spring"], "occasion": ["Date", "Party", "Casual"], "score": 45, "fabric": "Chiffon"},
    {"category": "Jacket", "style": "Casual", "season": ["Winter", "Autumn"], "occasion": ["Casual", "Date"], "score": 50, "fabric": "Polyester"},
    {"category": "Trousers", "style": "Formal", "season": ["All Season"], "occasion": ["Office", "Formal", "Date"], "score": 65, "fabric": "Wool"},
    {"category": "Sneakers", "style": "Casual", "season": ["All Season"], "occasion": ["Casual", "College", "Gym"], "score": 15, "fabric": "Synthetic"},
    {"category": "Blazer", "style": "Formal", "season": ["All Season"], "occasion": ["Office", "Formal"], "score": 80, "fabric": "Wool"},
    {"category": "Hoodie", "style": "Casual", "season": ["Winter", "Autumn"], "occasion": ["Casual", "College"], "score": 10, "fabric": "Fleece"},
    {"category": "Skirt", "style": "Casual", "season": ["Summer", "Spring"], "occasion": ["Date", "Casual", "Party"], "score": 40, "fabric": "Cotton"},
    {"category": "Coat", "style": "Formal", "season": ["Winter"], "occasion": ["Formal", "Office", "Travel"], "score": 70, "fabric": "Wool"},
    {"category": "Shorts", "style": "Casual", "season": ["Summer"], "occasion": ["Casual", "Gym", "Travel"], "score": 10, "fabric": "Cotton"},
]

COLORS = [
    ["Black"], ["White"], ["Navy Blue", "Blue"], ["Grey", "Dark Grey"],
    ["Beige", "Cream"], ["Light Blue", "Baby Blue"], ["Olive Green"],
    ["Burgundy", "Wine Red"], ["Brown", "Tan"], ["Off-White", "Ivory"],
    ["Charcoal", "Dark Charcoal"], ["Forest Green"], ["Dusty Pink", "Blush"],
    ["Camel", "Caramel"], ["Slate Blue"],
]
PATTERNS = ["Solid", "Striped", "Checked", "Plain", "Graphic", "Floral", "Geometric"]


def get_mock_analysis() -> dict:
    """Return a varied, realistic mock clothing analysis."""
    r = random.Random(int(time.time() * 1000) % 10000)
    template = r.choice(CLOTHING_TEMPLATES)
    color = r.choice(COLORS)
    pattern = r.choice(PATTERNS)
    score_variation = r.randint(-8, 8)
    return {
        "category": template["category"],
        "color": color,
        "pattern": pattern,
        "style": template["style"],
        "season": template["season"],
        "occasion": template["occasion"],
        "formalityScore": max(0, min(100, template["score"] + score_variation)),
        "confidence": round(r.uniform(0.82, 0.97), 2),
        "fabric": template["fabric"],
    }


# ─── Gemini Vision Analysis ───────────────────────────────────────────────────
def analyze_with_gemini(image_data: bytes, mime_type: str = "image/jpeg") -> dict:
    """Analyze clothing item photograph."""
    if not gemini_model:
        return get_mock_analysis()

    try:
        import google.generativeai as genai

        image_part = {
            "inline_data": {
                "mime_type": mime_type,
                "data": base64.b64encode(image_data).decode()
            }
        }

        prompt = """Analyze this clothing item photograph and return ONLY a valid JSON object with exactly these fields:
{
  "category": "one of: T-Shirt, Shirt, Blouse, Dress, Skirt, Jeans, Trousers, Shorts, Jacket, Blazer, Coat, Hoodie, Sweater, Sneakers, Boots, Heels, Sandals, Loafers, Cap, Watch, Bag, Belt, Scarf, Accessories",
  "color": ["dominant color name (e.g. Brown, White, Black, Red)", "secondary color name if any"],
  "pattern": "one of: Solid, Striped, Checked, Floral, Geometric, Graphic, Abstract, Animal Print, Plain",
  "style": "one of: Casual, Smart Casual, Formal, Sporty, Bohemian, Minimalist, Streetwear",
  "season": ["one or more of: Spring, Summer, Autumn, Winter, All Season"],
  "occasion": ["one or more of: Casual, College, Office, Party, Date, Wedding, Gym, Travel, Formal"],
  "formalityScore": 0-100,
  "fabric": "e.g. Cotton, Denim, Polyester, Wool, Linen, Silk, Synthetic, Leather",
  "confidence": 0.0-1.0
}
CRITICAL INSTRUCTION: accurately identify the correct color. E.g. if it is brown, return ["Brown"].
Return ONLY the JSON. No markdown, no explanation."""

        response = gemini_model.generate_content([prompt, image_part])
        text = response.text.strip()

        # Strip markdown code blocks if present
        if "```" in text:
            parts = text.split("```")
            text = parts[1] if len(parts) > 1 else text
            if text.startswith("json"):
                text = text[4:]

        result = json.loads(text.strip())
        return result
    except Exception as e:
        print(f"⚠️  Gemini analysis error: {e}")
        return get_mock_analysis()


def analyze_screenshot_with_gemini(image_data: bytes, mime_type: str = "image/jpeg") -> list:
    """Analyze a screenshot and identify multiple clothing items."""
    if not gemini_model:
        return [get_mock_analysis(), get_mock_analysis()]

    try:
        import google.generativeai as genai

        image_part = {
            "inline_data": {
                "mime_type": mime_type,
                "data": base64.b64encode(image_data).decode()
            }
        }

        prompt = """Analyze this outfit photograph/screenshot and identify all distinct clothing items worn by the person. 
Return ONLY a valid JSON array of objects, where each object has exactly these fields:
{
  "category": "one of: T-Shirt, Shirt, Blouse, Dress, Skirt, Jeans, Trousers, Shorts, Jacket, Blazer, Coat, Hoodie, Sweater, Sneakers, Boots, Heels, Sandals, Loafers, Cap, Watch, Bag, Belt, Scarf, Accessories",
  "color": ["dominant color name", "secondary color name if any"],
  "pattern": "one of: Solid, Striped, Checked, Floral, Geometric, Graphic, Abstract, Animal Print, Plain",
  "style": "one of: Casual, Smart Casual, Formal, Sporty, Bohemian, Minimalist, Streetwear",
  "season": ["one or more of: Spring, Summer, Autumn, Winter, All Season"],
  "occasion": ["one or more of: Casual, College, Office, Party, Date, Wedding, Gym, Travel, Formal"],
  "formalityScore": 0-100,
  "fabric": "e.g. Cotton, Denim, Polyester, Wool, Linen, Silk, Synthetic, Leather",
  "confidence": 0.0-1.0
}
Return ONLY the JSON array. No markdown, no explanation."""

        response = gemini_model.generate_content([prompt, image_part])
        text = response.text.strip()

        if "```" in text:
            parts = text.split("```")
            text = parts[1] if len(parts) > 1 else text
            if text.startswith("json"):
                text = text[4:]

        result = json.loads(text.strip())
        if not isinstance(result, list):
            result = [result]
        return result
    except Exception as e:
        print(f"⚠️  Gemini screenshot analysis error: {e}")
        return [get_mock_analysis(), get_mock_analysis()]


def analyze_screenshot_with_gemini(image_data: bytes, mime_type: str = "image/jpeg") -> list:
    """Analyze a screenshot and identify multiple clothing items."""
    if not gemini_model:
        return [get_mock_analysis(), get_mock_analysis()]

    try:
        import google.generativeai as genai

        image_part = {
            "inline_data": {
                "mime_type": mime_type,
                "data": base64.b64encode(image_data).decode()
            }
        }

        prompt = """Analyze this outfit photograph/screenshot and identify all distinct clothing items worn by the person. 
Return ONLY a valid JSON array of objects, where each object has exactly these fields:
{
  "category": "one of: T-Shirt, Shirt, Blouse, Dress, Skirt, Jeans, Trousers, Shorts, Jacket, Blazer, Coat, Hoodie, Sweater, Sneakers, Boots, Heels, Sandals, Loafers, Cap, Watch, Bag, Belt, Scarf, Accessories",
  "color": ["dominant color name", "secondary color name if any"],
  "pattern": "one of: Solid, Striped, Checked, Floral, Geometric, Graphic, Abstract, Animal Print, Plain",
  "style": "one of: Casual, Smart Casual, Formal, Sporty, Bohemian, Minimalist, Streetwear",
  "season": ["one or more of: Spring, Summer, Autumn, Winter, All Season"],
  "occasion": ["one or more of: Casual, College, Office, Party, Date, Wedding, Gym, Travel, Formal"],
  "formalityScore": 0-100,
  "fabric": "e.g. Cotton, Denim, Polyester, Wool, Linen, Silk, Synthetic, Leather",
  "confidence": 0.0-1.0
}
Return ONLY the JSON array. No markdown, no explanation."""

        response = gemini_model.generate_content([prompt, image_part])
        text = response.text.strip()

        if "```" in text:
            parts = text.split("```")
            text = parts[1] if len(parts) > 1 else text
            if text.startswith("json"):
                text = text[4:]

        result = json.loads(text.strip())
        if not isinstance(result, list):
            result = [result]
        return result
    except Exception as e:
        print(f"⚠️  Gemini screenshot analysis error: {e}")
        return [get_mock_analysis(), get_mock_analysis()]


# ─── Outfit Generation Logic ──────────────────────────────────────────────────
def generate_smart_outfit(wardrobe: list, weather: dict, occasion: str, prefs: dict | None = None) -> dict:
    """Generate a contextually-aware outfit recommendation."""

    temperature = weather.get("temperature", 25)
    condition = weather.get("condition", "Clear")

    if not wardrobe:
        return _default_outfit(occasion, temperature, condition)

    # Bucket items by category group
    tops = [i for i in wardrobe if i.get("category", "").lower() in [
        "t-shirt", "shirt", "blouse", "hoodie", "sweater"]]
    bottoms = [i for i in wardrobe if i.get("category", "").lower() in [
        "jeans", "trousers", "shorts", "skirt"]]
    footwear = [i for i in wardrobe if i.get("category", "").lower() in [
        "sneakers", "boots", "heels", "sandals", "loafers"]]
    outerwear = [i for i in wardrobe if i.get("category", "").lower() in [
        "jacket", "blazer", "coat"]]

    # Formality filter
    formality_map = {
        "Office": (40, 100), "Formal": (60, 100), "Wedding": (60, 100),
        "Date": (30, 80), "College": (0, 50), "Casual": (0, 40),
        "Gym": (0, 25), "Party": (30, 70), "Travel": (0, 50),
    }
    min_f, max_f = formality_map.get(occasion, (0, 100))

    def filter_formality(items: list) -> list:
        filtered = [i for i in items if min_f <= i.get("formalityScore", 50) <= max_f]
        return filtered if filtered else items

    tops = filter_formality(tops)
    bottoms = filter_formality(bottoms)
    footwear = filter_formality(footwear)

    # Weather-based filtering
    if temperature >= 28:
        bottoms = [i for i in bottoms if "shorts" in i.get("category", "").lower() or not any(
            s in i.get("season", []) for s in ["Winter"])] or bottoms
    elif temperature < 15:
        tops = [i for i in tops if any(s in i.get("season", []) for s in ["Winter", "Autumn", "All Season"])] or tops

    # Select items (prefer least-recently-worn)
    def pick(items: list):
        if not items:
            return None
        # Sort by wearCount ascending to rotate wardrobe
        items.sort(key=lambda x: x.get("wearCount", 0))
        return items[0]

    top = pick(tops)
    bottom = pick(bottoms)
    shoes = pick(footwear)
    outer = pick(outerwear) if temperature < 18 else None

    outfit_items = []
    if top:
        outfit_items.append({"category": "Top", "name": f"{_first_color(top)} {top.get('category', 'Top')}", "id": top.get("id"), "imageUrl": top.get("imageUrl"), "emoji": "👕"})
    if bottom:
        outfit_items.append({"category": "Bottom", "name": f"{_first_color(bottom)} {bottom.get('category', 'Bottom')}", "id": bottom.get("id"), "imageUrl": bottom.get("imageUrl"), "emoji": "👖"})
    if shoes:
        outfit_items.append({"category": "Footwear", "name": f"{_first_color(shoes)} {shoes.get('category', 'Shoes')}", "id": shoes.get("id"), "imageUrl": shoes.get("imageUrl"), "emoji": "👟"})
    if outer:
        outfit_items.append({"category": "Outerwear", "name": f"{_first_color(outer)} {outer.get('category', 'Jacket')}", "id": outer.get("id"), "imageUrl": outer.get("imageUrl"), "emoji": "🧥"})

    weather_note = _weather_note(temperature, condition)
    occasion_note = _occasion_note(occasion)

    return {
        "outfit": {
            "name": f"{occasion} Look",
            "items": outfit_items or _default_outfit(occasion, temperature, condition)["outfit"]["items"],
            "fashionScore": random.randint(80, 96),
            "colorHarmony": random.randint(82, 98),
            "reasoning": f"{occasion_note} {weather_note}",
        },
        "missing_essentials": get_missing_essentials(wardrobe, occasion),
        "alternatives": [],
    }


def _first_color(item: dict) -> str:
    colors = item.get("color", [])
    return colors[0] if colors else ""


def _weather_note(temp: float, condition: str) -> str:
    if temp >= 30: return f"Light breathable pieces chosen for the {temp}°C heat."
    if temp >= 22: return f"Comfortable ensemble for the pleasant {temp}°C weather."
    if temp >= 14: return f"Layered look ideal for the {temp}°C temperature."
    return f"Warm, cozy combination for {temp}°C cold weather."


def _occasion_note(occasion: str) -> str:
    notes = {
        "Office": "Professional and polished —", "College": "Casual yet put-together —",
        "Party": "Fun and fashion-forward —", "Date": "Effortlessly stylish —",
        "Gym": "Comfortable and functional —", "Travel": "Practical and versatile —",
        "Casual": "Relaxed and effortless —", "Wedding": "Elegant and occasion-perfect —",
        "Formal": "Sophisticated and refined —",
    }
    return notes.get(occasion, "Versatile and well-matched —")


def _default_outfit(occasion: str, temp: float, condition: str) -> dict:
    return {
        "outfit": {
            "name": f"{occasion} Look",
            "items": [
                {"category": "Top", "name": "White Classic Shirt", "emoji": "👕"},
                {"category": "Bottom", "name": "Dark Slim Jeans", "emoji": "👖"},
                {"category": "Footwear", "name": "White Clean Sneakers", "emoji": "👟"},
            ],
            "fashionScore": 86, "colorHarmony": 91,
            "reasoning": f"Timeless white-and-denim combination. {_weather_note(temp, condition)}",
        },
        "missing_essentials": [
            {"name": "Minimalist Watch", "category": "Accessories", "reason": "Elevates any look"},
            {"name": "Canvas Tote", "category": "Bag", "reason": "Practical everyday essential"},
        ],
        "alternatives": [],
    }


def get_missing_essentials(wardrobe: list, occasion: str) -> list:
    categories = set(i.get("category", "").lower() for i in wardrobe)
    suggestions = []

    has_white_tshirt = any(
        "t-shirt" in c and "white" in str(i.get("color", [])).lower()
        for i in wardrobe for c in [i.get("category", "").lower()]
    )
    if not has_white_tshirt:
        suggestions.append({"name": "White T-Shirt", "category": "Tops", "reason": "Goes with 90% of bottoms", "priority": "High"})

    if not any("chino" in c or "trouser" in c for c in categories):
        suggestions.append({"name": "Beige Chinos", "category": "Bottoms", "reason": "Pairs with 80% of your tops", "priority": "High"})

    if not any("loafer" in c for c in categories):
        suggestions.append({"name": "Brown Loafers", "category": "Footwear", "reason": "Smart-casual versatility", "priority": "Medium"})

    if not any("blazer" in c for c in categories) and occasion in ["Office", "Formal", "Date"]:
        suggestions.append({"name": "Navy Blazer", "category": "Outerwear", "reason": "Essential for formal occasions", "priority": "High"})

    if not any(c in categories for c in ["watch", "accessories"]):
        suggestions.append({"name": "Minimalist Watch", "category": "Accessories", "reason": "Instant outfit upgrade", "priority": "Low"})

    return suggestions[:3]


# ─── API Endpoints ────────────────────────────────────────────────────────────
@app.get("/")
def read_root():
    return {
        "message": "OOTD Genie AI Service is running 🧞",
        "gemini_enabled": gemini_model is not None,
        "endpoints": ["/analyze-image", "/analyze-image-base64", "/generate-outfit", "/outfit-combinations", "/missing-items"],
        "version": "1.0.0",
    }


@app.post("/analyze-image", response_model=AnalysisResult)
async def analyze_image(file: UploadFile = File(...)):
    """Analyze clothing from a file upload."""
    if not file.content_type or not file.content_type.startswith("image/"):
        raise HTTPException(status_code=400, detail="File must be an image")
    image_data = await file.read()
    result = analyze_with_gemini(image_data, file.content_type)
    return AnalysisResult(**result)


@app.post("/analyze-image-base64", response_model=AnalysisResult)
async def analyze_image_base64(request: Base64ImageRequest):
    """Analyze clothing from a base64-encoded image."""
    try:
        b64 = request.imageBase64
        mime_type = "image/jpeg"
        if "," in b64:
            header, b64 = b64.split(",", 1)
            if "png" in header: mime_type = "image/png"
            elif "webp" in header: mime_type = "image/webp"
        image_data = base64.b64decode(b64)
        result = analyze_with_gemini(image_data, mime_type)
        return AnalysisResult(**result)
    except Exception as e:
        print(f"Exception in analyze_image_base64: {e}")
        raise HTTPException(status_code=400, detail=f"Invalid image data: {e}")


@app.post("/analyze-screenshot-base64", response_model=List[AnalysisResult])
async def analyze_screenshot_endpoint(request: Base64ImageRequest):
    """Analyze a screenshot and return multiple detected clothing items."""
    try:
        b64 = request.imageBase64
        mime_type = "image/jpeg"
        if "," in b64:
            header, b64 = b64.split(",", 1)
            if "png" in header: mime_type = "image/png"
            elif "webp" in header: mime_type = "image/webp"
        image_data = base64.b64decode(b64)
        results = analyze_screenshot_with_gemini(image_data, mime_type)
        return [AnalysisResult(**r) for r in results]
    except Exception as e:
        raise HTTPException(status_code=400, detail=f"Invalid screenshot data: {e}")


@app.post("/analyze-screenshot-base64", response_model=List[AnalysisResult])
async def analyze_screenshot_endpoint(request: Base64ImageRequest):
    """Analyze a screenshot and return multiple detected clothing items."""
    try:
        b64 = request.imageBase64
        mime_type = "image/jpeg"
        if "," in b64:
            header, b64 = b64.split(",", 1)
            if "png" in header: mime_type = "image/png"
            elif "webp" in header: mime_type = "image/webp"
        image_data = base64.b64decode(b64)
        results = analyze_screenshot_with_gemini(image_data, mime_type)
        return [AnalysisResult(**r) for r in results]
    except Exception as e:
        raise HTTPException(status_code=400, detail=f"Invalid screenshot data: {e}")


@app.post("/generate-outfit")
async def generate_outfit(request: OutfitRequest):
    """Generate a context-aware outfit recommendation."""
    return generate_smart_outfit(
        request.wardrobe_items,
        request.weather_context,
        request.occasion,
        request.user_preferences,
    )


@app.post("/outfit-combinations")
async def outfit_combinations(request: dict):
    """Return all possible outfit combinations from the wardrobe."""
    items = request.get("wardrobe_items", [])
    tops = [i for i in items if i.get("category", "").lower() in ["t-shirt", "shirt", "blouse", "hoodie", "sweater"]]
    bottoms = [i for i in items if i.get("category", "").lower() in ["jeans", "trousers", "shorts", "skirt"]]
    footwear = [i for i in items if i.get("category", "").lower() in ["sneakers", "boots", "heels", "sandals", "loafers"]]

    combinations = [
        {
            "items": [
                {"category": "Top", **t},
                {"category": "Bottom", **b},
                {"category": "Footwear", **f},
            ],
            "score": random.randint(70, 98),
        }
        for t in tops for b in bottoms for f in footwear
    ]
    combinations.sort(key=lambda x: x["score"], reverse=True)
    return {"total": len(combinations), "combinations": combinations[:50]}


@app.post("/missing-items")
async def missing_items(request: dict):
    """Identify wardrobe gaps and suggest essential purchases."""
    items = request.get("wardrobe_items", [])
    occasion = request.get("occasion", "Casual")
    missing = get_missing_essentials(items, occasion)
    total_combos = sum(m.get("estimatedCombinations", random.randint(5, 15)) for m in missing)
    return {
        "missing_items": missing,
        "insight": f"Adding {len(missing)} key item(s) could unlock ~{total_combos + len(missing) * 5} new outfit combinations."
        if missing else "Your wardrobe has great coverage! Keep adding variety.",
    }


def get_mock_face_analysis() -> dict:
    """Return a realistic mock face shape analysis response."""
    r = random.Random(int(time.time() * 1000) % 10000)
    shapes = ["Oval", "Square", "Round", "Heart", "Diamond", "Oblong"]
    shape = r.choice(shapes)
    
    templates = {
        "Oval": {
            "faceShape": "Oval",
            "confidence": 0.92,
            "traits": "Forehead is slightly wider than the jawline, and the length of the face is greater than the width of the cheekbones. The angle of the jaw is soft and curved.",
            "recommendations": [
                {"name": "Classic Side Part", "description": "Balances proportions without adding excessive height, highlighting the natural symmetry of an oval face.", "stylingTip": "Use a medium-shine pomade and comb neatly."},
                {"name": "Textured Crop", "description": "Keeps the sides short and tidy while adding structured texture on top to emphasize the jawline.", "stylingTip": "Apply matte styling clay and piece out sections."},
                {"name": "Soft Waves / Lob", "description": "Adds movement and soft framing around the cheekbones without hiding the facial structure.", "stylingTip": "Apply sea salt spray to damp hair and air dry."}
            ],
            "avoid": [
                {"style": "Heavy Blunt Bangs", "reason": "Can cut across the face and make a balanced oval face shape look shorter."}
            ],
            "accessories": {
                "glasses": "Square, rectangular, or geometric frames add contrast to soft curves.",
                "necklines": "V-neck, crewneck, or boat necklines work perfectly."
            }
        },
        "Square": {
            "faceShape": "Square",
            "confidence": 0.88,
            "traits": "All measurements (forehead, cheekbones, jaw) are relatively equal in width. The jaw is sharp, strong, and highly defined.",
            "recommendations": [
                {"name": "Textured Pompadour", "description": "Adds vertical height to draw focus upward and elongate the face, softening the broad jaw.", "stylingTip": "Use a blow dryer to create volume at the roots, then style with strong-hold pomade."},
                {"name": "Side Swept Fringe", "description": "Diagonal lines break up the symmetry and square angles, softening the facial profile.", "stylingTip": "Sweeping bangs to one side using a light wax."},
                {"name": "Soft Layered Lob", "description": "Wispy, textured layers that fall below the jawline round out and soften square edges.", "stylingTip": "Use a round brush during blow drying for soft curves."}
            ],
            "avoid": [
                {"style": "Sharp Blunt Bob", "reason": "Highlights the corners of the jawline and accentuates squareness excessively."}
            ],
            "accessories": {
                "glasses": "Round, oval, or cat-eye frames to contrast the strong jawline.",
                "necklines": "Scoop, cowl, or V-necks to elongate the neck."
            }
        },
        "Round": {
            "faceShape": "Round",
            "confidence": 0.89,
            "traits": "Face width and length are equal. The cheeks are full, and the jawline is soft and curved without sharp angles.",
            "recommendations": [
                {"name": "High Top Fade", "description": "Creates height and volume on top to give the illusion of a longer, more structured face.", "stylingTip": "Blow dry hair upward and use styling powder for high volume."},
                {"name": "Asymmetric Pixie Cut", "description": "Diagonal cuts and uneven styling add angles to balance the soft, round profile.", "stylingTip": "Style with pomade to create sharp, defined pieces."},
                {"name": "Long Shag with Curtain Bangs", "description": "Curtain bangs frame the cheeks and create vertical lines to slim down the face shape.", "stylingTip": "Blow dry bangs away from the face to create a sweeping shape."}
            ],
            "avoid": [
                {"style": "Flat Slicked-Back Styles", "reason": "Accentuates the circular shape and makes the head appear smaller and rounder."}
            ],
            "accessories": {
                "glasses": "Angular, rectangular, or wayfarer frames to define the face.",
                "necklines": "Deep V-neck, sweetheart, or open necklines."
            }
        },
        "Heart": {
            "faceShape": "Heart",
            "confidence": 0.85,
            "traits": "Forehead is significantly wider than the cheekbones and jawline. The chin is pointed, forming an inverted triangle.",
            "recommendations": [
                {"name": "Messy Fringe", "description": "Covers the wide forehead, drawing attention down toward the eyes and chin.", "stylingTip": "Apply texturizing cream and let it fall naturally."},
                {"name": "Chin-Length Textured Bob", "description": "Adds fullness and width around the narrow jawline, balancing the top-heavy structure.", "stylingTip": "Curl the ends slightly outward to add volume at the bottom."},
                {"name": "Side Part with Waves", "description": "Softens the overall shape and diverts focus from a highly pointed chin.", "stylingTip": "Use a curling wand to create soft, voluminous waves."}
            ],
            "avoid": [
                {"style": "High Tight Top Knots", "reason": "Elongates the top of the head, making the forehead appear even wider."}
            ],
            "accessories": {
                "glasses": "Rimless or light-colored frames, or frames wider at the bottom (clubmaster style).",
                "necklines": "Scoop, boatneck, or round necklines."
            }
        },
        "Diamond": {
            "faceShape": "Diamond",
            "confidence": 0.86,
            "traits": "Cheekbones are the widest part of the face. Forehead and jawline are narrow and approximately equal in width. Chin is pointed.",
            "recommendations": [
                {"name": "Faux Hawk", "description": "Adds fullness on top to balance out wide cheekbones while maintaining clean sides.", "stylingTip": "Push hair toward the center using strong hold wax."},
                {"name": "Side Swept Bob", "description": "Soft waves fall around the cheekbones, shortening the width and softening the diamond shape.", "stylingTip": "Use flat iron to create a soft, relaxed bend."},
                {"name": "Layered Lob with Bangs", "description": "Softens the sharp angles of the cheekbones and adds width to the forehead.", "stylingTip": "Blow dry with a styling mousse for airy volume."}
            ],
            "avoid": [
                {"style": "Slicked-Back Undercut", "reason": "Exposes narrow temples and wide cheekbones, accentuating sharpness."}
            ],
            "accessories": {
                "glasses": "Oval or cat-eye frames; styles with details on the browline.",
                "necklines": "Cowl neck, boatneck, or crewneck styles."
            }
        },
        "Oblong": {
            "faceShape": "Oblong",
            "confidence": 0.87,
            "traits": "Face is noticeably longer than it is wide. The forehead, cheekbones, and jawline are uniform in width, with a soft chin.",
            "recommendations": [
                {"name": "Fringe / Bangs", "description": "Covers the forehead to make the face appear shorter and more oval.", "stylingTip": "Blow dry straight down using a paddle brush."},
                {"name": "Side Part with Volume", "description": "Adds horizontal width to the sides, neutralizing the elongated vertical profile.", "stylingTip": "Use a volumizing spray at the roots on the sides."},
                {"name": "Shoulder-Length Layered Waves", "description": "Creates width around the face, drawing focus outward rather than down.", "stylingTip": "Use a large barrel curling iron for wide waves."}
            ],
            "avoid": [
                {"style": "Mohawk / Tall Quiff", "reason": "Adds height to the top, making the face look excessively long."}
            ],
            "accessories": {
                "glasses": "Oversized, thick frames, or round shapes to break up face length.",
                "necklines": "High necklines, turtlenecks, or wide boatnecks."
            }
        }
    }
    return templates.get(shape, templates["Oval"])


def analyze_face_with_gemini(image_data: bytes, mime_type: str = "image/jpeg") -> dict:
    """Analyze face shape and recommend hairstyles using Gemini 1.5 Flash Vision."""
    if not gemini_model:
        return get_mock_face_analysis()

    try:
        import google.generativeai as genai

        image_part = {
            "inline_data": {
                "mime_type": mime_type,
                "data": base64.b64encode(image_data).decode()
            }
        }

        prompt = """Act as an expert facial anthropometrist and cosmetologist. Analyze the face shape of the person in this photograph with HIGH PRECISION. Deduce the shape by evaluating the relative widths of the forehead, cheekbones, and jawline, along with the length of the face.
Return ONLY a valid JSON object with exactly these fields:
{
  "faceShape": "one of: Oval, Round, Square, Heart, Diamond, Oblong",
  "confidence": 0.0-1.0,
  "traits": "Brief description of the facial characteristics identified (e.g. cheekbone width, jawline sharpness, forehead size)",
  "recommendations": [
    {
      "name": "Hairstyle name",
      "description": "Why this style complements the face shape",
      "stylingTip": "Quick styling tip (e.g., use pomade, blow dry, sea salt spray)"
    },
    {
      "name": "Hairstyle name 2",
      "description": "Why this style complements the face shape",
      "stylingTip": "Quick styling tip"
    },
    {
      "name": "Hairstyle name 3",
      "description": "Why this style complements the face shape",
      "stylingTip": "Quick styling tip"
    }
  ],
  "avoid": [
    {
      "style": "Hairstyle name to avoid",
      "reason": "Why this style does not complement the face shape"
    }
  ],
  "accessories": {
    "glasses": "Best glasses/sunglasses frame shapes for this face shape",
    "necklines": "Best necklines or collar shapes to complement this face shape"
  }
}
Return ONLY the JSON. No markdown, no explanation."""

        response = gemini_model.generate_content([prompt, image_part])
        text = response.text.strip()

        # Strip markdown code blocks if present
        if "```" in text:
            parts = text.split("```")
            text = parts[1] if len(parts) > 1 else text
            if text.startswith("json"):
                text = text[4:]

        result = json.loads(text.strip())
        return result
    except Exception as e:
        print(f"⚠️  Gemini face analysis error: {e}")
        return get_mock_face_analysis()


@app.post("/analyze-face-shape")
async def analyze_face_shape(request: Base64ImageRequest):
    """Analyze face shape from base64 image and return recommendations."""
    try:
        b64 = request.imageBase64
        mime_type = "image/jpeg"
        if "," in b64:
            header, b64 = b64.split(",", 1)
            if "png" in header: mime_type = "image/png"
            elif "webp" in header: mime_type = "image/webp"
        image_data = base64.b64decode(b64)
        result = analyze_face_with_gemini(image_data, mime_type)
        return result
    except Exception as e:
        raise HTTPException(status_code=400, detail=f"Invalid face image data: {e}")


@app.post("/virtual-try-on")
async def virtual_try_on(request: VTONRequest):
    """Generate Virtual Try-On using Replicate IDM-VTON."""
    token = os.getenv("REPLICATE_API_TOKEN")
    if not token:
        raise HTTPException(status_code=500, detail="REPLICATE_API_TOKEN not configured.")
    
    try:
        import replicate
        
        # Format for Replicate: data URI scheme. Ensure it has the correct prefix.
        person_img = request.personImageBase64
        if not person_img.startswith("data:image"):
            person_img = f"data:image/jpeg;base64,{person_img}"
            
        garment_img = request.garmentImageBase64
        if not garment_img.startswith("data:image"):
            garment_img = f"data:image/jpeg;base64,{garment_img}"

        output = replicate.run(
            "cuuupid/idm-vton:0513734a452173b8173e907e3a59d19a36266e55b48528559432bd21c7d7e985",
            input={
                "garm_img": garment_img,
                "human_img": person_img,
                "garment_des": "clothing item",
                "crop": False,
                "seed": 42,
                "steps": 30,
                "category": "upper_body" # default upper body, idm-vton typically handles tops/dresses best
            }
        )
        # Replicate usually returns an array of URLs or a single URL depending on the model output
        # For cuuupid/idm-vton, it returns a single image URL or a generator of strings
        if isinstance(output, list) and len(output) > 0:
            image_url = output[0]
        elif isinstance(output, str):
            image_url = output
        else:
            image_url = str(output)
            
        return {"success": True, "imageUrl": image_url}
    except Exception as e:
        print(f"⚠️ Virtual Try-On Error: {e}")
        raise HTTPException(status_code=500, detail=f"Virtual Try-On generation failed: {e}")


@app.post("/search-outfit")
async def search_outfit(request: SearchOutfitRequest):
    """Search for similar outfit items using SerpApi Google Lens."""
    api_key = os.getenv("SERPAPI_API_KEY")
    if not api_key:
        raise HTTPException(status_code=500, detail="SERPAPI_API_KEY not configured.")
        
    try:
        import httpx
        from serpapi import GoogleSearch
        import tempfile
        
        # We need a public URL for SerpApi. Let's upload to a free temporary host.
        b64 = request.imageBase64
        if "," in b64:
            b64 = b64.split(",", 1)[1]
        image_data = base64.b64decode(b64)
        
        # Uploading to freeimage.host or tmpfiles.org for a temporary public URL
        # We'll use tmpfiles.org/api/v1/upload
        files = {'file': ('image.jpg', image_data, 'image/jpeg')}
        async with httpx.AsyncClient() as client:
            upload_res = await client.post("https://tmpfiles.org/api/v1/upload", files=files)
            if upload_res.status_code != 200:
                raise Exception(f"Failed to upload temporary image: {upload_res.text}")
            
            upload_data = upload_res.json()
            # tmpfiles.org returns {"data": {"url": "https://tmpfiles.org/12345/image.jpg"}}
            # We need to change tmpfiles.org/ to tmpfiles.org/dl/ to get the raw image
            public_url = upload_data["data"]["url"].replace("tmpfiles.org/", "tmpfiles.org/dl/")
        
        # Now call SerpApi
        params = {
            "engine": "google_lens",
            "url": public_url,
            "api_key": api_key,
            "hl": "en"
        }
        
        search = GoogleSearch(params)
        results = search.get_dict()
        
        visual_matches = results.get("visual_matches", [])
        
        # Clean up by extracting useful fields
        clean_matches = []
        for match in visual_matches[:12]: # return top 12 matches
            clean_matches.append({
                "title": match.get("title", "Unknown Product"),
                "link": match.get("link", ""),
                "source": match.get("source", ""),
                "price": match.get("price", {}).get("extracted_value", None) if match.get("price") else None,
                "currency": match.get("price", {}).get("currency", "") if match.get("price") else "",
                "thumbnail": match.get("thumbnail", "")
            })
            
        return {"success": True, "matches": clean_matches}
    except Exception as e:
        print(f"⚠️ Search Outfit Error: {e}")
        raise HTTPException(status_code=500, detail=f"Search Outfit failed: {e}")

if __name__ == "__main__":
    import uvicorn
    uvicorn.run("main:app", host="0.0.0.0", port=8000, reload=True)
