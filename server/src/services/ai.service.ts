import { GoogleGenerativeAI } from '@google/generative-ai';
import { createWorker } from 'tesseract.js';
import dotenv from 'dotenv';

dotenv.config();

// Pool of all 6 Groq API keys for Round-Robin Load Balancing
const groqKeyPool = [
  process.env.GROQ_API_KEY_1,
  process.env.GROQ_API_KEY_2,
  process.env.GROQ_API_KEY_3,
  process.env.GROQ_API_KEY_4,
  process.env.GROQ_API_KEY_5,
  process.env.GROQ_API_KEY_6,
  process.env.GROQ_API_KEY
].filter(Boolean) as string[];

let currentKeyIndex = 0;

function getNextGroqKey(overrideKey?: string): string {
  if (overrideKey && overrideKey.startsWith('gsk_')) return overrideKey.trim();
  if (groqKeyPool.length === 0) return '';
  const key = groqKeyPool[currentKeyIndex];
  currentKeyIndex = (currentKeyIndex + 1) % groqKeyPool.length;
  return key;
}

// Helper to execute Groq API requests with automatic key failover
async function callGroqAPI(
  messages: any[],
  model: string = 'llama-3.1-70b-versatile',
  overrideKey?: string
): Promise<string> {
  const attempts = Math.max(1, groqKeyPool.length);
  
  for (let i = 0; i < attempts; i++) {
    const key = getNextGroqKey(overrideKey);
    if (!key) break;

    try {
      const response = await fetch('https://api.groq.com/openai/v1/chat/completions', {
        method: 'POST',
        headers: {
          'Authorization': `Bearer ${key}`,
          'Content-Type': 'application/json'
        },
        body: JSON.stringify({
          model,
          messages,
          temperature: 0.1
        })
      });

      const data = await response.json();
      if (response.ok && data.choices && data.choices[0]?.message?.content) {
        return data.choices[0].message.content;
      }
      console.warn(`Groq key attempt #${i + 1} failed:`, data.error?.message || response.statusText);
    } catch (err: any) {
      console.error(`Groq API exception on attempt #${i + 1}:`, err.message);
    }
  }

  throw new Error("All Groq API key attempts failed or were rate limited.");
}

// Universal Tesseract OCR Grid Line Extractor
async function extractTextFromImageBuffer(buffer: Buffer): Promise<string> {
  try {
    console.log("Starting Universal Tesseract OCR on uploaded image buffer...");
    const worker = await createWorker('eng');
    const ret: any = await worker.recognize(buffer);
    await worker.terminate();

    const data = ret.data;
    if (data && data.lines && Array.isArray(data.lines) && data.lines.length > 0) {
      const structuredLines = data.lines
        .map((l: any) => (l.text || '').trim())
        .filter((t: string) => t.length > 0)
        .join('\n');
      console.log("Extracted OCR Grid Lines:\n", structuredLines.slice(0, 400));
      return structuredLines;
    }

    return (data.text || '').trim();
  } catch (err: any) {
    console.warn("Tesseract OCR Extraction Notice:", err.message);
    return '';
  }
}

// Robust JSON Extractor
function extractJSON(text: string): any {
  try {
    return JSON.parse(text.trim());
  } catch (e) {}

  const cleaned = text.replace(/```json/gi, '').replace(/```/g, '').trim();
  try {
    return JSON.parse(cleaned);
  } catch (e) {}

  const firstBrace = text.indexOf('{');
  const lastBrace = text.lastIndexOf('}');
  if (firstBrace !== -1 && lastBrace !== -1 && lastBrace > firstBrace) {
    const jsonSub = text.substring(firstBrace, lastBrace + 1);
    try {
      return JSON.parse(jsonSub);
    } catch (e) {
      const relaxed = jsonSub.replace(/,\s*([}\]])/g, '$1');
      return JSON.parse(relaxed);
    }
  }

  throw new Error("Unable to parse JSON from AI response");
}

export const parseTimetableWithAI = async (
  textOrBuffer: string | Buffer,
  mimeType?: string,
  profile?: any,
  overrideKey?: string
): Promise<any> => {
  let extractedInput = '';

  if (Buffer.isBuffer(textOrBuffer)) {
    console.log(`Processing uploaded timetable image (${textOrBuffer.length} bytes)...`);
    
    // 1. Try Gemini Vision if an active Gemini key is provided
    const geminiKey = (overrideKey && overrideKey.startsWith('AIza')) ? overrideKey : (process.env.GEMINI_TIMETABLE_API_KEY || process.env.GEMINI_API_KEY);
    if (geminiKey && geminiKey.startsWith('AIza')) {
      try {
        console.log("Attempting Gemini Vision OCR API...");
        const genAI = new GoogleGenerativeAI(geminiKey);
        const model = genAI.getGenerativeModel({ model: 'gemini-2.0-flash' });
        const visionPrompt = `You are a universal timetable image analyzer. Examine the uploaded timetable image cell-by-cell.
Extract EVERY SINGLE CLASS PERIOD for each day (Monday to Sunday). Do NOT limit or cap at 2 classes; extract ALL 4-8 classes per day shown in the image grid!
Include subject names, course codes, start and end times (HH:MM), room numbers, and professor names. Also build a study plan for free hours.
Respond ONLY with valid JSON matching:
{
  "Monday": [ { "subject": "string", "startTime": "HH:MM", "endTime": "HH:MM", "room": "string" } ],
  "Tuesday": [], "Wednesday": [], "Thursday": [], "Friday": [], "Saturday": [], "Sunday": [],
  "studyPlan": [ { "day": "string", "subject": "string", "topic": "string", "duration": "string", "activity": "string" } ]
}`;
        const result = await model.generateContent([
          visionPrompt,
          { inlineData: { data: textOrBuffer.toString('base64'), mimeType: mimeType || 'image/png' } }
        ]);
        return extractJSON(result.response.text());
      } catch (gErr: any) {
        console.error("Gemini Vision OCR Error:", gErr.message);
      }
    }

    // 2. Perform Universal Tesseract OCR Grid Extraction
    extractedInput = await extractTextFromImageBuffer(textOrBuffer);
  } else {
    extractedInput = String(textOrBuffer);
  }

  const prompt = `You are a universal AI Timetable Image Grid Parser. Analyze the raw OCR text extracted from an uploaded student timetable image document.

STUDENT PROFILE CONTEXT:
- College / University: ${profile?.university || profile?.school || 'University'}
- Branch / Degree: ${profile?.branch || profile?.course || 'Engineering'} (Semester ${profile?.semester || 3})
- Weak Engineering Topics: ${JSON.stringify(profile?.weakSubjects || [])}

RAW OCR GRID DATA FROM UPLOADED IMAGE:
"""
${extractedInput}
"""

UNIVERSAL INSTRUCTIONS:
1. Examine the raw OCR text above carefully. Look for days of the week (Monday, Tuesday, Wednesday, Thursday, Friday, Saturday, Sunday or Mo, Tu, We, Th, Fr, Sa, Su) and time headers.
2. Extract ALL classes, lectures, tutorials, and labs associated with each day in the uploaded image. Include ALL periods shown (e.g. 5, 6, 7, 8 periods per day). Do NOT truncate or restrict the number of classes per day!
3. Format start and end times in HH:MM format (e.g. 09:15 - 10:05, 10:05 - 10:55, 11:05 - 12:45, 13:35 - 14:25, 14:35 - 15:25, 15:25 - 16:15).
4. Extract course codes/titles (e.g. CSE2503, CSE2264, MAT2605, CSE2269, CSE2262, APT4004, CSE2260, CS301, EC204) and expand abbreviated codes into readable engineering course names. Include room/lab numbers if present.
5. Identify free non-lecture hours during the week and construct 3-5 structured self-study blocks targeting their weak subjects.

RESPOND STRICTLY WITH RAW VALID JSON matching this exact structure:
{
  "Monday": [
    { "subject": "Course Code: Full Subject Name", "startTime": "09:15", "endTime": "10:05", "room": "Room Number / Building" }
  ],
  "Tuesday": [],
  "Wednesday": [],
  "Thursday": [],
  "Friday": [],
  "Saturday": [],
  "Sunday": [],
  "studyPlan": [
    { "day": "Day Name", "subject": "Subject Name", "topic": "Topic Name", "duration": "Duration", "activity": "Activity" }
  ]
}`;

  try {
    const responseText = await callGroqAPI([
      { role: 'system', content: 'You are a universal JSON parser that converts timetable OCR text into exact structured JSON without markdown.' },
      { role: 'user', content: prompt }
    ], 'llama-3.1-70b-versatile', overrideKey);

    return extractJSON(responseText);
  } catch (err: any) {
    console.error("Universal AI Timetable Parsing Error:", err.message);
    throw err;
  }
};

export const chatWithAI = async (
  profile: any,
  conversationHistory: { role: string; content: string }[],
  userMessage: string
): Promise<string> => {
  const systemPrompt = `You are an expert AI Academic Mentor for Engineering Students. You are speaking to a student with the following profile:
- Name: ${profile?.firstName} ${profile?.lastName}
- College: ${profile?.university || profile?.school || 'University'}
- Branch: ${profile?.branch || profile?.course || 'Engineering'} (Semester ${profile?.semester || 3})
- Career Goals: ${Array.isArray(profile?.careerGoals) ? profile.careerGoals.join(', ') : ''}
- Strong Subjects: ${Array.isArray(profile?.strongSubjects) ? profile.strongSubjects.join(', ') : ''}
- Weak Subjects: ${Array.isArray(profile?.weakSubjects) ? profile.weakSubjects.join(', ') : ''}

Personalize all explanations, step-by-step engineering proofs, code snippets, and study advice specifically to their profile. Be encouraging, precise, and academic.`;

  const messages = [
    { role: 'system', content: systemPrompt },
    ...conversationHistory.map(msg => ({
      role: msg.role === 'ai' ? 'assistant' : 'user',
      content: msg.content
    })),
    { role: 'user', content: userMessage }
  ];

  try {
    return await callGroqAPI(messages, 'llama-3.1-70b-versatile');
  } catch (err: any) {
    console.error("Groq Chat Error:", err.message);
    return `Hello ${profile?.firstName || 'Scholar'}! I am your AI Study Mentor. I know you are studying ${profile?.branch || profile?.course || 'Engineering'}. How can I assist you with your studies today?`;
  }
};

export const generateDashboardAI = async (
  profile: any,
  tasks: any[],
  sessions: any[]
): Promise<any> => {
  const branch = profile?.branch || profile?.course || 'Computer Science Engineering';
  
  const prompt = `You are an elite AI Study Planner and Academic Tutor specialized in Engineering Undergraduates.
Based on the student's profile:
- University / College: ${profile?.university || profile?.school || 'University'}
- Branch: ${branch} (Semester ${profile?.semester || 3})
- Career Goals: ${JSON.stringify(profile?.careerGoals || [])}
- Weak Engineering Subjects: ${JSON.stringify(profile?.weakSubjects || [])}
- Strong Engineering Subjects: ${JSON.stringify(profile?.strongSubjects || [])}
- Recent Tasks: ${JSON.stringify(tasks.slice(0, 5))}
- Recent Study Sessions: ${JSON.stringify(sessions.slice(0, 5))}

Generate today's personalized engineering learning dashboard packet in valid JSON format. Provide standard engineering reference textbooks (e.g. Cormen CLRS for CS, Tanenbaum for Networks, Sedra Smith for ECE, etc.) tailored to their branch/semester.
The response must exactly match this JSON schema:
{
  "todayMission": [
    { "text": "string (action item like 'Read Chapter X of Y')", "isCompleted": false }
  ],
  "recommendedTextbook": {
    "title": "string",
    "author": "string",
    "difficulty": "string (Beginner/Intermediate/Advanced)",
    "rating": number (between 4.0 and 5.0),
    "reason": "string (why recommended)",
    "coverUrl": "string"
  },
  "learningPackage": {
    "book": { "name": "string", "url": "string" },
    "documentation": { "name": "string", "url": "string" },
    "videoPlaylist": { "name": "string", "url": "string" },
    "practiceWebsite": { "name": "string", "url": "string" },
    "quiz": { "name": "string", "url": "string" },
    "flashcards": { "name": "string", "url": "string" }
  },
  "learningRoadmap": {
    "subject": "string",
    "completed": ["string"],
    "current": "string",
    "upcoming": ["string"],
    "progress": number (0-100),
    "estimatedCompletion": "string"
  },
  "weakTopics": [
    { "name": "string", "confidence": number (0-100), "action": "string", "time": "string" }
  ],
  "insights": {
    "bestStudyTime": "string",
    "mostProductiveDay": "string",
    "averageFocusScore": number,
    "averageDailyStudyTime": number,
    "estimatedGoalCompletionDate": "string",
    "learningSpeed": "string"
  },
  "upcomingSessions": [
    { "subject": "string", "topic": "string", "time": "string", "duration": "string" }
  ],
  "quickQuiz": {
    "type": "MCQ",
    "question": "string",
    "options": ["string"],
    "correctAnswerIndex": number,
    "explanation": "string"
  }
}

Respond ONLY with raw JSON. No markdown code blocks.`;

  try {
    const responseText = await callGroqAPI([
      { role: 'system', content: 'You respond strictly in raw valid JSON format.' },
      { role: 'user', content: prompt }
    ], 'llama-3.1-70b-versatile');

    return extractJSON(responseText);
  } catch (err: any) {
    console.error("Groq Dashboard AI Error, using default fallback:", err.message);

    let weakList: string[] = ["Dynamic Programming", "Subnetting", "Deadlocks"];
    if (Array.isArray(profile?.weakSubjects)) {
      weakList = profile.weakSubjects;
    } else if (typeof profile?.weakSubjects === 'string') {
      try {
        const parsed = JSON.parse(profile.weakSubjects);
        if (Array.isArray(parsed) && parsed.length > 0) weakList = parsed;
      } catch (e) {
        if (profile.weakSubjects.trim()) weakList = [profile.weakSubjects];
      }
    }

    return {
      todayMission: [
        { text: "Review Chapter 3 of Design & Analysis of Algorithms", isCompleted: false },
        { text: "Solve 5 practice numerical problems on Discrete Mathematics", isCompleted: false },
        { text: "Complete Computer Networks packet analysis", isCompleted: false },
        { text: "Review Operating Systems process synchronization", isCompleted: false },
        { text: "Complete Daily Mini-Quiz", isCompleted: false }
      ],
      recommendedTextbook: {
        title: "Introduction to Algorithms (CLRS)",
        author: "Cormen, Leiserson, Rivest, Stein",
        difficulty: "Intermediate",
        rating: 4.9,
        reason: "Standard reference textbook for algorithms curriculum.",
        coverUrl: "https://images.unsplash.com/photo-1544716278-ca5e3f4abd8c?auto=format&fit=crop&q=80&w=300"
      },
      learningPackage: {
        book: { name: "CLRS Introduction to Algorithms", url: "#" },
        documentation: { name: "Java & C++ Standard Template Library Specs", url: "https://docs.oracle.com" },
        videoPlaylist: { name: "NPTEL Design & Analysis of Algorithms Series", url: "https://youtube.com" },
        practiceWebsite: { name: "LeetCode & GeeksForGeeks Problem Workbench", url: "https://leetcode.com" },
        quiz: { name: "Daily Algorithms & Networks Quiz", url: "#" },
        flashcards: { name: "Spaced Repetition Computer Science Cards", url: "#" }
      },
      learningRoadmap: {
        subject: "Computer Science Engineering",
        completed: ["Core Programming", "Digital Logic", "Basic Data Structures"],
        current: weakList[0] || "Design & Analysis of Algorithms",
        upcoming: ["Web Technologies", "Full Stack Lab", "Electives"],
        progress: 78,
        estimatedCompletion: "End of Semester"
      },
      weakTopics: weakList.map((w: string, idx: number) => ({
        name: w,
        confidence: 42 + idx * 12,
        action: "Practice interactive numerical exercises & solved examples",
        time: "45m"
      })),
      insights: {
        bestStudyTime: "8:00 PM - 10:00 PM",
        mostProductiveDay: "Tuesday",
        averageFocusScore: 86,
        averageDailyStudyTime: (profile?.studyTime || 4) * 60,
        estimatedGoalCompletionDate: "Nov 30, 2026",
        learningSpeed: "Optimal"
      },
      upcomingSessions: [
        { subject: "Algorithms", topic: "Divide and Conquer & DP", time: "Today, 6:00 PM", duration: "60m" },
        { subject: "Discrete Math", topic: "Graph Theory proofs", time: "Tomorrow, 10:00 AM", duration: "45m" }
      ],
      quickQuiz: {
        type: "MCQ",
        question: "What is the worst-case time complexity of QuickSort?",
        options: ["O(n log n)", "O(n²)", "O(n)", "O(log n)"],
        correctAnswerIndex: 1,
        explanation: "QuickSort exhibits O(n²) worst-case performance when the pivot selected is consistently the smallest or largest element."
      }
    };
  }
};

export const explainCodeWithAI = async (
  language: string,
  code: string
): Promise<any> => {
  const prompt = `You are an expert ${language} programmer and algorithm analyzer.
Analyze the following code snippet:
\`\`\`${language}
${code}
\`\`\`

Explain the code and provide a dry-run trace.
Respond ONLY with raw JSON matching this schema:
{
  "overview": "string (1-2 sentences explaining what the code does)",
  "timeComplexity": "string (e.g. O(N) or O(N^2))",
  "spaceComplexity": "string",
  "dryRunTrace": [
    { "step": 1, "state": "string (what is happening at this step)" }
  ]
}`;

  try {
    const responseText = await callGroqAPI([
      { role: 'system', content: 'You respond strictly in raw valid JSON format without markdown code blocks.' },
      { role: 'user', content: prompt }
    ], 'llama-3.1-70b-versatile');

    return extractJSON(responseText);
  } catch (err: any) {
    console.error("Groq Code Explain AI Error:", err.message);
    throw err;
  }
};

export const analyzeDocumentWithAI = async (
  documentText: string
): Promise<any> => {
  const prompt = `You are an expert AI academic summarizer. 
Read the following document text and extract the most important information for a student to study.
The document text is:
"""
${documentText.substring(0, 15000)}
"""

Respond ONLY with raw JSON matching this schema:
{
  "summary": ["string (key point 1)", "string (key point 2)", "string (key point 3)", "string (key point 4)"],
  "formulas": ["string (key formula or definition 1)", "string (key formula or definition 2)"],
  "examKeywords": ["string (keyword 1)", "string (keyword 2)", "string (keyword 3)"]
}`;

  try {
    const responseText = await callGroqAPI([
      { role: 'system', content: 'You respond strictly in raw valid JSON format without markdown code blocks.' },
      { role: 'user', content: prompt }
    ], 'llama-3.1-70b-versatile');

    return extractJSON(responseText);
  } catch (err: any) {
    console.error("Groq Document Analyzer Error:", err.message);
    throw err;
  }
};

export const answerDocumentQuestionWithAI = async (
  documentText: string,
  question: string
): Promise<string> => {
  const prompt = `You are an AI teaching assistant. Use the following document text as context to answer the student's question.
If the answer is not in the text, use your general knowledge but mention that it is not explicitly stated in the document.

Context Document:
"""
${documentText.substring(0, 15000)}
"""

Student Question: ${question}

Provide a clear, concise, and academic answer.`;

  try {
    const responseText = await callGroqAPI([
      { role: 'system', content: 'You are a helpful AI tutor.' },
      { role: 'user', content: prompt }
    ], 'llama-3.1-70b-versatile');

    return responseText;
  } catch (err: any) {
    console.error("Groq Document QA Error:", err.message);
    throw err;
  }
};

export const generateExamPlanWithAI = async (
  examName: string,
  examDaysLeft: string,
  selectedSubjects: string
): Promise<any> => {
  const prompt = `You are an expert academic planner. Create a targeted ${examDaysLeft}-day exam revision schedule for a student.
Exam Title: ${examName}
Subjects to cover: ${selectedSubjects}
Days Remaining: ${examDaysLeft}

Generate a JSON object with a single key "revisionPlan" which contains an array of objects for the schedule. Distribute the subjects evenly across the days. Group days if needed (e.g., "Day 1-2").
Each object in the array MUST have the exact following string fields:
- "day": e.g., "Day 1", "Day 2-3"
- "subject": the subject being studied
- "focus": the main topics or chapter focus
- "activity": a concrete actionable study task (e.g., "Solve 10 numericals", "Review chapter notes")

Return ONLY valid JSON. Do not return markdown code blocks, do not return any other text.
Example structure:
{
  "revisionPlan": [
    { "day": "Day 1-2", "subject": "Math", "focus": "Calculus", "activity": "Solve 20 derivatives" }
  ]
}`;

  try {
    const responseText = await callGroqAPI([
      { role: 'system', content: 'You are an academic planner AI that ONLY outputs raw valid JSON.' },
      { role: 'user', content: prompt }
    ], 'llama-3.1-70b-versatile');

    return extractJSON(responseText);
  } catch (err: any) {
    console.error("Groq Exam Plan Error:", err.message);
    throw err;
  }
};
