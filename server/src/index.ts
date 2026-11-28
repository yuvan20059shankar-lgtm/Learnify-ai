import express from 'express';
import cors from 'cors';
import dotenv from 'dotenv';
import helmet from 'helmet';
import morgan from 'morgan';

dotenv.config();

const app = express();
const PORT = process.env.PORT || 5000;

app.use(cors());
app.use(helmet());
app.use(morgan('dev'));
app.use(express.json());

import authRoutes from './routes/auth.routes';
import profileRoutes from './routes/profile.routes';
import timetableRoutes from './routes/timetable.routes';
import taskRoutes from './routes/task.routes';
import noteRoutes from './routes/note.routes';
import chatRoutes from './routes/chat.routes';

app.use('/api/auth', authRoutes);
app.use('/api/profile', profileRoutes);
app.use('/api/timetable', timetableRoutes);
app.use('/api/tasks', taskRoutes);
app.use('/api/notes', noteRoutes);
app.use('/api/chat', chatRoutes);

app.get('/', (req, res) => {
  res.status(200).json({ status: 'ok', message: 'Learnify AI Backend API is online' });
});

app.get('/api/health', (req, res) => {
  res.status(200).json({ status: 'ok', message: 'Server is running' });
});

app.listen(PORT, () => {
  console.log(`Server running on port ${PORT}`);
});
