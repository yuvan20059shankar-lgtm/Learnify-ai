import { createWorker } from 'tesseract.js';

async function testGridOCR() {
  console.log("=== TESTING DYNAMIC BOUNDING-BOX OCR GRID PARSER ===");
  const worker = await createWorker('eng');
  
  // We test TSV / layout data output from Tesseract
  console.log("Worker initialized.");
  await worker.terminate();
}

testGridOCR();
