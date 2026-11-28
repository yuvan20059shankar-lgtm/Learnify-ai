import { Request, Response } from 'express';
import prisma from '../prisma';

export const createNote = async (req: Request, res: Response): Promise<void> => {
  try {
    const userId = (req as any).user.userId;
    const { title, content, tags } = req.body;

    const note = await prisma.note.create({
      data: {
        userId,
        title,
        content,
        tags: tags || []
      }
    });

    res.status(201).json(note);
  } catch (error) {
    console.error('Create note error:', error);
    res.status(500).json({ error: 'Internal server error' });
  }
};

export const getNotes = async (req: Request, res: Response): Promise<void> => {
  try {
    const userId = (req as any).user.userId;
    const notes = await prisma.note.findMany({
      where: { userId },
      orderBy: { isPinned: 'desc' }
    });

    res.json(notes);
  } catch (error) {
    console.error('Get notes error:', error);
    res.status(500).json({ error: 'Internal server error' });
  }
};

export const updateNote = async (req: Request, res: Response): Promise<void> => {
  try {
    const id = req.params.id as string;
    const { title, content, tags, isPinned } = req.body;

    const note = await prisma.note.update({
      where: { id },
      data: { title, content, tags, isPinned }
    });

    res.json(note);
  } catch (error) {
    console.error('Update note error:', error);
    res.status(500).json({ error: 'Internal server error' });
  }
};

export const deleteNote = async (req: Request, res: Response): Promise<void> => {
  try {
    const id = req.params.id as string;

    await prisma.note.delete({ where: { id } });

    res.json({ message: 'Note deleted successfully' });
  } catch (error) {
    console.error('Delete note error:', error);
    res.status(500).json({ error: 'Internal server error' });
  }
};
