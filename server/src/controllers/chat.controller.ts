import { Request, Response } from 'express';
import prisma from '../prisma';
import { chatWithAI, analyzeDocumentWithAI, answerDocumentQuestionWithAI, explainCodeWithAI, generateExamPlanWithAI } from '../services/ai.service';
import pdfParse from 'pdf-parse';
export const startConversation = async (req: Request, res: Response): Promise<void> => {
  try {
    const userId = (req as any).user.userId;
    const { title } = req.body;

    const conversation = await prisma.conversation.create({
      data: {
        userId,
        title: title || 'New Session'
      }
    });

    res.status(201).json(conversation);
  } catch (error) {
    console.error('Start conversation error:', error);
    res.status(500).json({ error: 'Internal server error' });
  }
};

export const getConversations = async (req: Request, res: Response): Promise<void> => {
  try {
    const userId = (req as any).user.userId;
    const conversations = await prisma.conversation.findMany({
      where: { userId },
      orderBy: { updatedAt: 'desc' }
    });

    res.json(conversations);
  } catch (error) {
    console.error('Get conversations error:', error);
    res.status(500).json({ error: 'Internal server error' });
  }
};

export const getMessages = async (req: Request, res: Response): Promise<void> => {
  try {
    const conversationId = req.params.conversationId as string;
    const messages = await prisma.message.findMany({
      where: { conversationId },
      orderBy: { createdAt: 'asc' }
    });

    res.json(messages);
  } catch (error) {
    console.error('Get messages error:', error);
    res.status(500).json({ error: 'Internal server error' });
  }
};

export const sendMessage = async (req: Request, res: Response): Promise<void> => {
  try {
    const userId = (req as any).user.userId;
    const conversationId = req.params.conversationId as string;
    const { content } = req.body;

    // 1. Get profile for personalization
    const profile = await prisma.profile.findUnique({ where: { userId } });

    // 2. Get past messages in this conversation for history
    const pastMessages = await prisma.message.findMany({
      where: { conversationId },
      orderBy: { createdAt: 'asc' }
    });

    // 3. Save User message to db
    const userMessage = await prisma.message.create({
      data: {
        conversationId,
        role: 'user',
        content
      }
    });

    // 4. Generate response with AI
    const conversationHistory = pastMessages.map(msg => ({
      role: msg.role,
      content: msg.content
    }));

    const aiResponseText = await chatWithAI(profile, conversationHistory, content);

    // 5. Save AI message to db
    const aiMessage = await prisma.message.create({
      data: {
        conversationId,
        role: 'ai',
        content: aiResponseText
      }
    });

    // 6. Update conversation timestamp
    await prisma.conversation.update({
      where: { id: conversationId },
      data: { updatedAt: new Date() }
    });

    res.status(201).json({ userMessage, aiMessage });
  } catch (error) {
    console.error('Send message error:', error);
    res.status(500).json({ error: 'Internal server error' });
  }
};

export const explainCode = async (req: Request, res: Response): Promise<void> => {
  try {
    const { language, code } = req.body;
    if (!code) {
      res.status(400).json({ error: 'Code snippet is required' });
      return;
    }

    const explanation = await explainCodeWithAI(language || 'cpp', code);
    res.json(explanation);
  } catch (error) {
    console.error('Explain code error:', error);
    res.status(500).json({ error: 'Failed to explain code' });
  }
};

export const analyzeDocument = async (req: Request, res: Response): Promise<void> => {
  try {
    let documentText = '';

    if (req.file) {
      if (req.file.mimetype === 'application/pdf') {
        const pdfData = await pdfParse(req.file.buffer);
        documentText = pdfData.text;
      } else {
        documentText = req.file.buffer.toString('utf-8');
      }
    } else if (req.body.content) {
      documentText = req.body.content;
    }

    if (!documentText || documentText.trim().length === 0) {
      res.status(400).json({ error: 'No document content provided' });
      return;
    }

    const analysis = await analyzeDocumentWithAI(documentText);
    res.json(analysis);
  } catch (error) {
    console.error('Analyze document error:', error);
    res.status(500).json({ error: 'Failed to analyze document' });
  }
};

export const askDocumentQuestion = async (req: Request, res: Response): Promise<void> => {
  try {
    const { documentText, question } = req.body;

    if (!question) {
      res.status(400).json({ error: 'Question is required' });
      return;
    }

    const answer = await answerDocumentQuestionWithAI(documentText || '', question);
    res.json({ reply: answer });
  } catch (error) {
    console.error('Document QA error:', error);
    res.status(500).json({ error: 'Failed to answer question' });
  }
};

export const generateExamPlan = async (req: Request, res: Response): Promise<void> => {
  try {
    const { examName, examDaysLeft, selectedSubjects } = req.body;
    
    if (!examName || !examDaysLeft || !selectedSubjects) {
      res.status(400).json({ error: 'examName, examDaysLeft, and selectedSubjects are required' });
      return;
    }

    const plan = await generateExamPlanWithAI(examName, examDaysLeft, selectedSubjects);
    res.json(plan);
  } catch (error) {
    console.error('Generate exam plan error:', error);
    res.status(500).json({ error: 'Failed to generate exam plan' });
  }
};
