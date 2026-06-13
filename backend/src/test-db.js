const { Client } = require('pg');
require('dotenv').config();

const client = new Client({
  connectionString: process.env.DATABASE_URL,
});

async function main() {
  console.log("Connecting to database using client...");
  try {
    await client.connect();
    console.log("Successfully connected!");
    const res = await client.query(`
      SELECT table_name 
      FROM information_schema.tables 
      WHERE table_schema='public'
    `);
    console.log("Tables in DB:", res.rows.map(r => r.table_name));
    await client.end();
  } catch (err) {
    console.error("Query failed:", err);
  }
}

main();
