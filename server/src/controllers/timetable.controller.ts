import { Request, Response } from 'express';
import prisma from '../prisma';
import pdfParse from 'pdf-parse';
import { parseTimetableWithAI } from '../services/ai.service';

export const uploadTimetable = async (req: Request, res: Response): Promise<void> => {
  try {
    const userId = (req as any).user.userId;
    const file = req.file;

    const profile = await prisma.profile.findUnique({ where: { userId } });

    let inputData: string | Buffer = '';
    let mimeType: string | undefined = undefined;

    if (file) {
      if (file.mimetype.startsWith('image/')) {
        inputData = file.buffer;
        mimeType = file.mimetype;
      } else if (file.mimetype === 'application/pdf') {
        const dataBuffer = file.buffer;
        const pdfData = await (pdfParse as any)(dataBuffer);
        inputData = pdfData.text;
      } else if (file.mimetype.startsWith('text/')) {
        inputData = file.buffer.toString('utf-8');
      } else {
        inputData = `Uploaded file: ${file.originalname}`;
      }
    } else {
      inputData = `Student Profile Schedule Generation for ${profile?.branch || 'Engineering'} (Semester ${profile?.semester || 3})`;
    }

    const customKey = (req.headers['x-gemini-api-key'] as string) || req.body?.customApiKey;
    const structuredSchedule = await parseTimetableWithAI(inputData, mimeType, profile, customKey);

    // Replace any previous timetable
    await prisma.timetable.deleteMany({ where: { userId } });

    const timetable = await prisma.timetable.create({
      data: {
        userId,
        schedule: structuredSchedule
      }
    });

    res.json({ message: 'Timetable generated and saved successfully', timetable });
  } catch (error) {
    console.error('Timetable upload/generate error:', error);
    res.status(500).json({ error: 'Internal server error' });
  }
};

export const getTimetable = async (req: Request, res: Response): Promise<void> => {
  try {
    const userId = (req as any).user.userId;
    const timetable = await prisma.timetable.findFirst({
      where: { userId },
      orderBy: { createdAt: 'desc' }
    });

    if (!timetable) {
      res.status(404).json({ error: 'No timetable found' });
      return;
    }

    res.json(timetable);
  } catch (error) {
    console.error('Get timetable error:', error);
    res.status(500).json({ error: 'Internal server error' });
  }
};

export const updateTimetable = async (req: Request, res: Response): Promise<void> => {
  try {
    const userId = (req as any).user.userId;
    const { schedule } = req.body;

    const existing = await prisma.timetable.findFirst({
      where: { userId },
      orderBy: { createdAt: 'desc' }
    });

    if (existing) {
      const updated = await prisma.timetable.update({
        where: { id: existing.id },
        data: { schedule }
      });
      res.json({ message: 'Timetable updated successfully', timetable: updated });
    } else {
      const created = await prisma.timetable.create({
        data: { userId, schedule }
      });
      res.json({ message: 'Timetable created successfully', timetable: created });
    }
  } catch (error) {
    console.error('Update timetable error:', error);
    res.status(500).json({ error: 'Internal server error' });
  }
};

export const deleteTimetable = async (req: Request, res: Response): Promise<void> => {
  try {
    const userId = (req as any).user.userId;
    await prisma.timetable.deleteMany({ where: { userId } });
    res.json({ message: 'Timetable deleted successfully' });
  } catch (error) {
    console.error('Delete timetable error:', error);
    res.status(500).json({ error: 'Internal server error' });
  }
};
