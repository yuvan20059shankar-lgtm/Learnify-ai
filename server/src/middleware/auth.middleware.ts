import { Request, Response, NextFunction } from 'express';
import jwt from 'jsonwebtoken';
import prisma from '../prisma';

export const requireAuth = async (req: Request, res: Response, next: NextFunction): Promise<void> => {
  const authHeader = req.headers.authorization;
  if (authHeader && authHeader.startsWith('Bearer ')) {
    const token = authHeader.split(' ')[1];
    try {
      const decoded = jwt.verify(token, process.env.JWT_SECRET || 'fallback_secret');
      (req as any).user = decoded;
      return next();
    } catch (error) {
      // In production, reject invalid tokens
      if (process.env.NODE_ENV === 'production') {
        res.status(401).json({ error: 'Unauthorized: Invalid token' });
        return;
      }
    }
  }

  // Development / Local environment fallback: automatically use or create the default scholar user
  try {
    let demoUser = await prisma.user.findFirst({
      where: { email: 'scholar@learnify.ai' }
    });

    if (!demoUser) {
      demoUser = await prisma.user.create({
        data: {
          email: 'scholar@learnify.ai',
          passwordHash: 'demo',
          profile: {
            create: {
              firstName: 'Scholar',
              lastName: 'Student',
              university: 'Presidency University',
              school: 'Presidency University',
              course: 'B.Tech CSE - Sem 4',
              branch: 'Computer Science & Engineering (CSE)',
              semester: 4,
              year: 2,
              studyTime: 4,
              careerGoals: JSON.stringify(['Campus Placements (Software / Tech)']),
              weakSubjects: JSON.stringify(['Fourier Series', 'Compiler Design', 'Dynamic Programming']),
              strongSubjects: JSON.stringify(['Data Structures', 'Python', 'Logic Gates'])
            }
          }
        }
      });
    }

    (req as any).user = { userId: demoUser.id };
    return next();
  } catch (fallbackError) {
    console.error('Dev auth fallback error:', fallbackError);
    res.status(401).json({ error: 'Unauthorized: No token provided' });
  }
};

