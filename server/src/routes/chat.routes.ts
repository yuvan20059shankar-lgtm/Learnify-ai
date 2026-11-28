import { Router } from 'express';
import multer from 'multer';
import { startConversation, getConversations, getMessages, sendMessage, explainCode, analyzeDocument, askDocumentQuestion, generateExamPlan } from '../controllers/chat.controller';
import { requireAuth } from '../middleware/auth.middleware';

const router = Router();
const upload = multer({ storage: multer.memoryStorage() });

router.post('/session/analyze-doc', requireAuth, upload.single('file'), analyzeDocument);
router.post('/session/doc-qa', requireAuth, askDocumentQuestion);
router.post('/session/code-explain', requireAuth, explainCode);
router.post('/session/exam-plan', requireAuth, generateExamPlan);
router.post('/', requireAuth, startConversation);
router.get('/', requireAuth, getConversations);
router.get('/:conversationId/messages', requireAuth, getMessages);
router.post('/:conversationId/messages', requireAuth, sendMessage);

export default router;
