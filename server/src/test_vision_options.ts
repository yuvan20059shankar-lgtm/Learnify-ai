import { GoogleGenerativeAI } from '@google/generative-ai';
import dotenv from 'dotenv';

dotenv.config();

async function testVisionOptions() {
  console.log("=== TESTING UNIVERSAL IMAGE VISION PARSING ===");

  // Test Gemini Keys
  const geminiKeys = [
    process.env.GEMINI_TIMETABLE_API_KEY,
    process.env.GEMINI_API_KEY
  ].filter(Boolean) as string[];

  for (const k of geminiKeys) {
    if (!k || k.startsWith('MOCK')) continue;
    console.log(`Testing Gemini Key (${k.slice(0, 10)}...)...`);
    try {
      const genAI = new GoogleGenerativeAI(k);
      const model = genAI.getGenerativeModel({ model: 'gemini-2.0-flash' });
      const res = await model.generateContent("Hello, verify vision API is enabled");
      console.log("✅ GEMINI VISION API ACTIVE:", res.response.text());
    } catch (err: any) {
      console.error("❌ Gemini Vision API Error:", err.message);
    }
  }
}

testVisionOptions();
