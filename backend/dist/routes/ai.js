import { Router } from 'express';
const router = Router();
const AI_SERVICE_URL = process.env.AI_SERVICE_URL ?? 'http://localhost:8000';
// POST /api/ai/analyze-face-shape — Forward face image to AI service for face shape & hairstyle analysis
router.post('/analyze-face-shape', async (req, res) => {
    const { imageBase64 } = req.body;
    if (!imageBase64) {
        res.status(400).json({ error: 'imageBase64 required' });
        return;
    }
    try {
        const aiRes = await fetch(`${AI_SERVICE_URL}/analyze-face-shape`, {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({ imageBase64 }),
        });
        if (!aiRes.ok)
            throw new Error(`AI service responded ${aiRes.status}`);
        const data = await aiRes.json();
        res.json(data);
    }
    catch (error) {
        console.error('AI service unavailable for face analysis, returning mock:', error);
        // fallback mock face shape analysis
        const mocks = [
            {
                faceShape: 'Oval',
                confidence: 0.92,
                traits: 'Slightly wider forehead than jaw, with soft curved jawline. Balanced proportions.',
                recommendations: [
                    { name: 'Classic Side Part', description: 'Timeless style that adds subtle volume on top and complements oval symmetry.', stylingTip: 'Use light pomade.' },
                    { name: 'Textured Crop', description: 'Draws attention upward, keeping sides clean to emphasize balanced face height.', stylingTip: 'Apply matte clay.' },
                    { name: 'Soft Waves / Lob', description: 'Frames the face perfectly without overwhelming facial details.', stylingTip: 'Use sea salt spray for texture.' }
                ],
                avoid: [
                    { style: 'Heavy Straight Bangs', reason: 'Can shorten the face appearance unnecessarily.' }
                ],
                accessories: {
                    glasses: 'Geometric, rectangular, or slightly rounded frames work beautifully.',
                    necklines: 'Crewneck, V-neck, or scoop necks all complement oval shapes.'
                }
            },
            {
                faceShape: 'Square',
                confidence: 0.88,
                traits: 'Broad forehead and strong, sharp jawline. Width and length are almost equal.',
                recommendations: [
                    { name: 'Undercut with Textured Top', description: 'Softens strong jawlines by adding vertical volume on top.', stylingTip: 'Blow dry up and back.' },
                    { name: 'Buzz Cut', description: 'Showcases strong bone structures clean and clear.', stylingTip: 'Low maintenance, keep it neat.' },
                    { name: 'Layered Shag', description: 'Soft, wispy layers fall around the jaw to round out sharp corners.', stylingTip: 'Add texturizing spray.' }
                ],
                avoid: [
                    { style: 'Blunt Bob / Sharp Fringe', reason: 'Accentuates jaw blockiness rather than softening it.' }
                ],
                accessories: {
                    glasses: 'Round or oval frames to soften the square angles.',
                    necklines: 'V-neck, scoop neck, or cowl necklines.'
                }
            }
        ];
        res.json(mocks[Math.floor(Math.random() * mocks.length)]);
    }
});
export default router;
//# sourceMappingURL=ai.js.map