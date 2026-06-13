import { Router } from 'express';
import type { Request, Response } from 'express';
import { prisma } from '../lib/prisma.js';

const router = Router();

// POST /api/users/sync — Upsert a Clerk user into our DB
router.post('/sync', async (req: Request, res: Response) => {
  const { clerkId, email, firstName, lastName, avatarUrl } = req.body as {
    clerkId: string;
    email: string;
    firstName?: string;
    lastName?: string;
    avatarUrl?: string;
  };

  if (!clerkId || !email) {
    res.status(400).json({ error: 'clerkId and email are required' });
    return;
  }

  try {
    const user = await prisma.user.upsert({
      where: { clerkId },
      update: { email, firstName, lastName, avatarUrl },
      create: { clerkId, email, firstName, lastName, avatarUrl },
      include: { preference: true },
    });
    res.json(user);
  } catch (error) {
    console.error('Failed to sync user:', error);
    res.status(500).json({ error: 'Failed to sync user' });
  }
});

// GET /api/users/:clerkId — Get user with preferences
router.get('/:clerkId', async (req: Request, res: Response) => {
  const { clerkId } = req.params as { clerkId: string };
  try {
    const user = await prisma.user.findUnique({
      where: { clerkId },
      include: { preference: true },
    });
    if (!user) { res.status(404).json({ error: 'User not found' }); return; }
    res.json(user);
  } catch (error) {
    res.status(500).json({ error: 'Failed to fetch user' });
  }
});

// GET /api/users/:clerkId/preferences
router.get('/:clerkId/preferences', async (req: Request, res: Response) => {
  const { clerkId } = req.params as { clerkId: string };
  try {
    const user = await prisma.user.findUnique({
      where: { clerkId },
      include: { preference: true },
    });
    if (!user) { res.status(404).json({ error: 'User not found' }); return; }
    res.json(user.preference ?? {});
  } catch (error) {
    res.status(500).json({ error: 'Failed to fetch preferences' });
  }
});

// PUT /api/users/:clerkId/preferences
router.put('/:clerkId/preferences', async (req: Request, res: Response) => {
  const { clerkId } = req.params as { clerkId: string };
  const {
    favoriteColors, favoriteStyles,
    gender, age, height, weight, bodyShape, location,
  } = req.body as {
    favoriteColors?: string[];
    favoriteStyles?: string[];
    gender?: string;
    age?: number;
    height?: number;
    weight?: number;
    bodyShape?: string;
    location?: string;
  };

  try {
    const user = await prisma.user.findUnique({ where: { clerkId } });
    if (!user) { res.status(404).json({ error: 'User not found' }); return; }

    const data = {
      favoriteColors: favoriteColors ?? [],
      favoriteStyles: favoriteStyles ?? [],
      gender: gender ?? undefined,
      age: age != null ? Number(age) : undefined,
      height: height != null ? Number(height) : undefined,
      weight: weight != null ? Number(weight) : undefined,
      bodyShape: bodyShape ?? undefined,
      location: location ?? undefined,
    };

    const preference = await prisma.userPreference.upsert({
      where: { userId: user.id },
      update: data,
      create: { userId: user.id, ...data },
    });
    res.json(preference);
  } catch (error) {
    console.error('Failed to update preferences:', error);
    res.status(500).json({ error: 'Failed to update preferences' });
  }
});

export default router;
