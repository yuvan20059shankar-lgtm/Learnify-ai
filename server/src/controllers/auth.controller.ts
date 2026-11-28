import { Request, Response } from 'express';
import bcrypt from 'bcrypt';
import jwt from 'jsonwebtoken';
import prisma from '../prisma';

export const register = async (req: Request, res: Response): Promise<void> => {
  try {
    const { email, password } = req.body;

    if (!email || !password) {
      res.status(400).json({ error: 'Email and password are required' });
      return;
    }

    const existingUser = await prisma.user.findUnique({ where: { email } });
    if (existingUser) {
      res.status(400).json({ error: 'Email already in use' });
      return;
    }

    const salt = await bcrypt.genSalt(10);
    const passwordHash = await bcrypt.hash(password, salt);

    const user = await prisma.user.create({
      data: {
        email,
        passwordHash,
        profile: {
          create: {}
        }
      }
    });

    const token = jwt.sign(
      { userId: user.id },
      process.env.JWT_SECRET || 'fallback_secret',
      { expiresIn: '7d' }
    );

    res.status(201).json({
      message: 'User registered successfully',
      token,
      user: { id: user.id, email: user.email }
    });
  } catch (error) {
    console.error('Register error:', error);
    res.status(500).json({ error: 'Internal server error' });
  }
};

export const login = async (req: Request, res: Response): Promise<void> => {
  try {
    const { email, password } = req.body;

    if (!email || !password) {
      res.status(400).json({ error: 'Email and password are required' });
      return;
    }

    const user = await prisma.user.findUnique({ where: { email } });
    if (!user) {
      res.status(401).json({ error: 'Invalid credentials' });
      return;
    }

    const isMatch = await bcrypt.compare(password, user.passwordHash);
    if (!isMatch) {
      res.status(401).json({ error: 'Invalid credentials' });
      return;
    }

    const token = jwt.sign(
      { userId: user.id },
      process.env.JWT_SECRET || 'fallback_secret',
      { expiresIn: '7d' }
    );

    res.json({
      message: 'Login successful',
      token,
      user: { id: user.id, email: user.email }
    });
  } catch (error) {
    console.error('Login error:', error);
    res.status(500).json({ error: 'Internal server error' });
  }
};

export const getMe = async (req: Request, res: Response): Promise<void> => {
  try {
    const userId = (req as any).user.userId;
    const user = await prisma.user.findUnique({
      where: { id: userId },
      select: { id: true, email: true, profile: true }
    });

    if (!user) {
      res.status(404).json({ error: 'User not found' });
      return;
    }

    res.json(user);
  } catch (error) {
    console.error('GetMe error:', error);
    res.status(500).json({ error: 'Internal server error' });
  }
};

export const getDemoToken = async (req: Request, res: Response): Promise<void> => {
  try {
    let demoUser = await prisma.user.findFirst({
      where: { email: 'scholar@learnify.ai' },
      include: { profile: true }
    });

    if (!demoUser) {
      const salt = await bcrypt.genSalt(10);
      const passwordHash = await bcrypt.hash('learnify123', salt);
      demoUser = await prisma.user.create({
        data: {
          email: 'scholar@learnify.ai',
          passwordHash,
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
        },
        include: { profile: true }
      });
    }

    const token = jwt.sign(
      { userId: demoUser.id },
      process.env.JWT_SECRET || 'fallback_secret',
      { expiresIn: '30d' }
    );

    res.json({
      message: 'Demo session active',
      token,
      user: {
        id: demoUser.id,
        email: demoUser.email,
        profile: demoUser.profile
      }
    });
  } catch (error) {
    console.error('getDemoToken error:', error);
    res.status(500).json({ error: 'Internal server error' });
  }
};
