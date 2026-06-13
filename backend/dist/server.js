import express from 'express';
import cors from 'cors';
import dotenv from 'dotenv';
import usersRouter from './routes/users.js';
import wardrobeRouter from './routes/wardrobe.js';
import outfitsRouter from './routes/outfits.js';
import analyticsRouter from './routes/analytics.js';
import aiRouter from './routes/ai.js';
dotenv.config();
const app = express();
const port = process.env.PORT || 5000;
const allowedOrigins = [
    process.env.FRONTEND_URL || 'http://localhost:3000',
    'http://localhost:3001',
];
app.use(cors({
    origin: (origin, callback) => {
        if (!origin || allowedOrigins.includes(origin)) {
            callback(null, true);
        }
        else {
            callback(new Error('Not allowed by CORS'));
        }
    },
    credentials: true,
}));
app.use(express.json({ limit: '15mb' }));
app.use(express.urlencoded({ extended: true, limit: '15mb' }));
// API Routes
app.use('/api/users', usersRouter);
app.use('/api/wardrobe', wardrobeRouter);
app.use('/api/outfits', outfitsRouter);
app.use('/api/analytics', analyticsRouter);
app.use('/api/ai', aiRouter);
// Health check
app.get('/health', (_, res) => {
    res.json({
        status: 'ok',
        service: 'OOTD Genie API',
        version: '1.0.0',
        timestamp: new Date().toISOString(),
    });
});
app.listen(port, () => {
    console.log(`\n🧞 OOTD Genie API is running`);
    console.log(`   → http://localhost:${port}`);
    console.log(`   → Health: http://localhost:${port}/health\n`);
});
//# sourceMappingURL=server.js.map