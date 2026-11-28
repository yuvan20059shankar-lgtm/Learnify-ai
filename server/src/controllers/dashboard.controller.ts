import { Request, Response } from 'express';
import prisma from '../prisma';
import { generateDashboardAI } from '../services/ai.service';

export const getDashboardData = async (req: Request, res: Response): Promise<void> => {
  try {
    const userId = (req as any).user.userId;

    // 1. Fetch data from DB
    const profile = await prisma.profile.findUnique({ where: { userId } });
    const tasks = await prisma.task.findMany({ where: { userId } });
    const sessions = await prisma.studySession.findMany({ where: { userId }, orderBy: { date: 'desc' } });
    const timetables = await prisma.timetable.findFirst({ where: { userId } });
    const notes = await prisma.note.findMany({ where: { userId }, orderBy: { updatedAt: 'desc' }, take: 5 });

    // 2. Compute aggregate values for stats
    const totalTasks = tasks.length;
    const pendingTasks = tasks.filter(t => t.status !== 'Completed');
    const highPriorityTasks = pendingTasks.filter(t => t.priority === 'High');
    
    // Check if task is due today
    const today = new Date();
    today.setHours(0,0,0,0);
    const dueTodayTasks = pendingTasks.filter(t => {
      if (!t.deadline) return false;
      const dDate = new Date(t.deadline);
      dDate.setHours(0,0,0,0);
      return dDate.getTime() === today.getTime();
    });

    // Compute today's focus hours and weekly average
    const todaySessions = sessions.filter(s => {
      const sDate = new Date(s.date);
      sDate.setHours(0,0,0,0);
      return sDate.getTime() === today.getTime();
    });
    const studyHoursCompleted = todaySessions.reduce((acc, curr) => acc + (curr.duration / 60), 0);

    const weeklySessions = sessions.filter(s => {
      const sDate = new Date(s.date);
      const diffTime = Math.abs(today.getTime() - sDate.getTime());
      const diffDays = Math.ceil(diffTime / (1000 * 60 * 60 * 24));
      return diffDays <= 7;
    });
    const avgWeeklyDuration = weeklySessions.length > 0
      ? weeklySessions.reduce((acc, curr) => acc + curr.duration, 0) / 7
      : 0;

    // 3. Call AI service for dynamic recommendations
    const aiData = await generateDashboardAI(profile, tasks, sessions);

    // 4. Return combined package
    res.status(200).json({
      stats: {
        studyGoal: {
          goalHours: profile?.studyTime || 4,
          completedHours: parseFloat(studyHoursCompleted.toFixed(1)),
          remainingHours: Math.max(0, (profile?.studyTime || 4) - studyHoursCompleted)
        },
        productivity: {
          score: Math.min(100, Math.round((avgWeeklyDuration / 120) * 100)),
          weeklyComparison: "+12.4% vs last week",
          trend: "up"
        },
        knowledgeScore: [
          { subject: "Python", score: 92 },
          { subject: "React", score: 84 },
          { subject: "DSA", score: 68 }
        ],
        tasks: {
          total: totalTasks,
          pending: pendingTasks.length,
          highPriority: highPriorityTasks.length,
          dueToday: dueTodayTasks.length
        }
      },
      aiData,
      profile,
      recentNotes: notes.map(n => ({
        id: n.id,
        title: n.title,
        updatedAt: n.updatedAt
      })),
      timetable: timetables ? timetables.schedule : null
    });
  } catch (error) {
    console.error('Failed to compile dashboard details:', error);
    res.status(500).json({ error: 'Internal server error' });
  }
};
