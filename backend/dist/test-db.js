import { Client } from 'pg';
import dotenv from 'dotenv';
dotenv.config();
const client = new Client({
    connectionString: process.env.DATABASE_URL,
});
async function main() {
    console.log("Connecting to database using client...");
    console.log("URL:", process.env.DATABASE_URL);
    try {
        await client.connect();
        console.log("Successfully connected!");
        const res = await client.query('SELECT NOW()');
        console.log("Time from DB:", res.rows[0]);
        await client.end();
    }
    catch (err) {
        console.error("Connection failed:", err);
    }
}
main();
//# sourceMappingURL=test-db.js.map