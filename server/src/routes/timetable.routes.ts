import { Router } from 'express';
import multer from 'multer';
import { uploadTimetable, getTimetable, updateTimetable, deleteTimetable } from '../controllers/timetable.controller';
import { requireAuth } from '../middleware/auth.middleware';

const router = Router();
const upload = multer({ storage: multer.memoryStorage() });

router.post('/upload', requireAuth, upload.single('file'), uploadTimetable);
router.get('/', requireAuth, getTimetable);
router.put('/', requireAuth, updateTimetable);
router.delete('/', requireAuth, deleteTimetable);

export default router;
