import { Router } from 'express';
import { updateProfile, getProfile } from '../controllers/profile.controller';
import { getDashboardData } from '../controllers/dashboard.controller';
import { requireAuth } from '../middleware/auth.middleware';

const router = Router();

router.put('/', requireAuth, updateProfile);
router.get('/', requireAuth, getProfile);
router.get('/dashboard', requireAuth, getDashboardData);

export default router;
