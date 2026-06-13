import { Router } from 'express';
import { prisma } from '../lib/prisma.js';
const router = Router();
// GET /api/analytics?clerkId=
router.get('/', async (req, res) => {
    const { clerkId } = req.query;
    if (!clerkId) {
        res.status(400).json({ error: 'clerkId required' });
        return;
    }
    try {
        const user = await prisma.user.findUnique({
            where: { clerkId },
            include: {
                clothes: true,
                outfits: true,
                history: { orderBy: { wornAt: 'desc' } },
            },
        });
        if (!user) {
            res.status(404).json({ error: 'User not found' });
            return;
        }
        const { clothes, outfits, history } = user;
        // Category breakdown
        const categoryBreakdown = {};
        clothes.forEach((item) => {
            categoryBreakdown[item.category] = (categoryBreakdown[item.category] ?? 0) + 1;
        });
        // Color distribution
        const colorCount = {};
        clothes.forEach((item) => {
            item.color.forEach((c) => { colorCount[c] = (colorCount[c] ?? 0) + 1; });
        });
        // Season distribution
        const seasonCount = {};
        clothes.forEach((item) => {
            item.season.forEach((s) => { seasonCount[s] = (seasonCount[s] ?? 0) + 1; });
        });
        // Style breakdown
        const styleCount = {};
        clothes.forEach((item) => {
            if (item.style)
                styleCount[item.style] = (styleCount[item.style] ?? 0) + 1;
        });
        // Most worn items (top 10)
        const mostWorn = [...clothes]
            .sort((a, b) => b.wearCount - a.wearCount)
            .slice(0, 10)
            .map((i) => ({ id: i.id, category: i.category, color: i.color, imageUrl: i.imageUrl, wearCount: i.wearCount }));
        // Least worn (not worn at all)
        const leastWorn = clothes
            .filter((i) => i.wearCount === 0)
            .slice(0, 5)
            .map((i) => ({ id: i.id, category: i.category, color: i.color, imageUrl: i.imageUrl, wearCount: i.wearCount }));
        // Total wardrobe value
        const totalValue = Math.round(clothes.reduce((s, i) => s + (i.price ?? 0), 0));
        // Cost per wear for most worn items
        const costPerWear = clothes
            .filter((i) => i.wearCount > 0 && i.price)
            .map((i) => ({ category: i.category, cost: Math.round((i.price / i.wearCount) * 100) / 100 }));
        // Wardrobe usage: % worn in last 90 days
        const ninetyDaysAgo = new Date();
        ninetyDaysAgo.setDate(ninetyDaysAgo.getDate() - 90);
        const wornRecently = clothes.filter((i) => i.lastWornAt && i.lastWornAt >= ninetyDaysAgo).length;
        const usageRate = clothes.length > 0 ? Math.round((wornRecently / clothes.length) * 100) : 0;
        // Consecutive outfit streak
        let streak = 0;
        const today = new Date();
        today.setHours(0, 0, 0, 0);
        for (let day = 0; day < 365; day++) {
            const check = new Date(today);
            check.setDate(check.getDate() - day);
            const worn = history.some((h) => {
                const d = new Date(h.wornAt);
                d.setHours(0, 0, 0, 0);
                return d.getTime() === check.getTime();
            });
            if (worn)
                streak++;
            else if (day > 0)
                break; // streak broken
        }
        res.json({
            totalItems: clothes.length,
            totalOutfits: outfits.length,
            totalWears: history.length,
            streak,
            usageRate,
            totalValue,
            categoryBreakdown,
            colorCount,
            seasonCount,
            styleCount,
            mostWorn,
            leastWorn,
            costPerWear,
        });
    }
    catch (error) {
        console.error('Analytics error:', error);
        res.status(500).json({ error: 'Failed to fetch analytics' });
    }
});
export default router;
//# sourceMappingURL=analytics.js.map