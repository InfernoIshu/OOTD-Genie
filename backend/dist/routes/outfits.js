import { Router } from 'express';
import { prisma } from '../lib/prisma.js';
const router = Router();
const AI_SERVICE_URL = process.env.AI_SERVICE_URL ?? 'http://localhost:8000';
const MOCK_OUTFIT_FALLBACK = (occasion) => ({
    outfit: {
        name: `${occasion} Look`,
        items: [
            { category: 'Top', name: 'White Cotton Shirt', emoji: '👕' },
            { category: 'Bottom', name: 'Dark Blue Jeans', emoji: '👖' },
            { category: 'Footwear', name: 'White Sneakers', emoji: '👟' },
        ],
        fashionScore: 88,
        colorHarmony: 92,
        reasoning: `Classic combination ideal for ${occasion.toLowerCase()}. Timeless white-and-blue pairing with clean sneakers.`,
    },
    missing_essentials: [
        { name: 'Minimalist Watch', category: 'Accessories', reason: 'Elevates any outfit instantly' },
        { name: 'Canvas Tote Bag', category: 'Bag', reason: 'Practical everyday companion' },
    ],
});
// POST /api/outfits/generate
router.post('/generate', async (req, res) => {
    const { clerkId, occasion, weatherContext } = req.body;
    let wardrobeItems = [];
    if (clerkId) {
        try {
            const user = await prisma.user.findUnique({
                where: { clerkId },
                include: { clothes: true },
            });
            if (user)
                wardrobeItems = user.clothes;
        }
        catch { /* no DB yet */ }
    }
    try {
        const aiRes = await fetch(`${AI_SERVICE_URL}/generate-outfit`, {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({
                wardrobe_items: wardrobeItems,
                weather_context: weatherContext ?? { temperature: 25, condition: 'Clear' },
                occasion: occasion ?? 'Casual',
            }),
        });
        if (!aiRes.ok)
            throw new Error('AI error');
        const data = await aiRes.json();
        res.json(data);
    }
    catch {
        res.json(MOCK_OUTFIT_FALLBACK(occasion ?? 'Casual'));
    }
});
// GET /api/outfits?clerkId=
router.get('/', async (req, res) => {
    const { clerkId } = req.query;
    if (!clerkId) {
        res.status(400).json({ error: 'clerkId required' });
        return;
    }
    try {
        const user = await prisma.user.findUnique({ where: { clerkId } });
        if (!user) {
            res.status(404).json({ error: 'User not found' });
            return;
        }
        const outfits = await prisma.outfit.findMany({
            where: { userId: user.id },
            include: {
                outfitItems: { include: { clothingItem: true } },
                history: { orderBy: { wornAt: 'desc' }, take: 1 },
            },
            orderBy: [{ isFavorite: 'desc' }, { createdAt: 'desc' }],
        });
        res.json(outfits);
    }
    catch (error) {
        res.status(500).json({ error: 'Failed to fetch outfits' });
    }
});
// POST /api/outfits — Save an outfit
router.post('/', async (req, res) => {
    const { clerkId, name, occasion, fashionScore, colorHarmony, clothingItemIds } = req.body;
    if (!clerkId) {
        res.status(400).json({ error: 'clerkId required' });
        return;
    }
    try {
        const user = await prisma.user.findUnique({ where: { clerkId } });
        if (!user) {
            res.status(404).json({ error: 'User not found' });
            return;
        }
        const outfit = await prisma.outfit.create({
            data: {
                userId: user.id,
                name,
                occasion,
                fashionScore,
                colorHarmony,
                outfitItems: clothingItemIds?.length
                    ? { create: clothingItemIds.map((clothingItemId) => ({ clothingItemId })) }
                    : undefined,
            },
            include: { outfitItems: { include: { clothingItem: true } } },
        });
        res.status(201).json(outfit);
    }
    catch (error) {
        console.error('Save outfit error:', error);
        res.status(500).json({ error: 'Failed to save outfit' });
    }
});
// POST /api/outfits/:id/wear — Log an outfit as worn
router.post('/:id/wear', async (req, res) => {
    const { id } = req.params;
    const { clerkId, occasion, rating, weatherContext, notes } = req.body;
    try {
        const user = await prisma.user.findUnique({ where: { clerkId } });
        if (!user) {
            res.status(404).json({ error: 'User not found' });
            return;
        }
        // Create history entry
        const history = await prisma.outfitHistory.create({
            data: {
                userId: user.id,
                outfitId: id,
                occasion,
                rating,
                weatherContext: weatherContext,
                notes,
            },
        });
        // Increment wear count on all clothing items in this outfit
        const outfit = await prisma.outfit.findUnique({
            where: { id },
            include: { outfitItems: true },
        });
        if (outfit) {
            await Promise.all(outfit.outfitItems.map((item) => prisma.clothingItem.update({
                where: { id: item.clothingItemId },
                data: { wearCount: { increment: 1 }, lastWornAt: new Date() },
            })));
        }
        res.json(history);
    }
    catch (error) {
        res.status(500).json({ error: 'Failed to log wear' });
    }
});
// PATCH /api/outfits/:id/favorite — Toggle favorite
router.patch('/:id/favorite', async (req, res) => {
    const { id } = req.params;
    try {
        const outfit = await prisma.outfit.findUnique({ where: { id } });
        if (!outfit) {
            res.status(404).json({ error: 'Outfit not found' });
            return;
        }
        const updated = await prisma.outfit.update({
            where: { id },
            data: { isFavorite: !outfit.isFavorite },
        });
        res.json(updated);
    }
    catch {
        res.status(500).json({ error: 'Failed to toggle favorite' });
    }
});
export default router;
//# sourceMappingURL=outfits.js.map