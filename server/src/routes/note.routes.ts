import { Router } from 'express';
import { createNote, getNotes, updateNote, deleteNote } from '../controllers/note.controller';
import { requireAuth } from '../middleware/auth.middleware';

const router = Router();

router.post('/', requireAuth, createNote);
router.get('/', requireAuth, getNotes);
router.put('/:id', requireAuth, updateNote);
router.delete('/:id', requireAuth, deleteNote);

export default router;
