import { Router } from 'express';
import { createTask, getTasks, updateTaskStatus, deleteTask } from '../controllers/task.controller';
import { requireAuth } from '../middleware/auth.middleware';

const router = Router();

router.post('/', requireAuth, createTask);
router.get('/', requireAuth, getTasks);
router.patch('/:id', requireAuth, updateTaskStatus);
router.delete('/:id', requireAuth, deleteTask);

export default router;
