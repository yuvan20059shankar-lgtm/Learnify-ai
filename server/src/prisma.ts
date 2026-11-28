import { PrismaClient } from '@prisma/client';
import { PrismaBetterSqlite3 } from '@prisma/adapter-better-sqlite3';
import path from 'path';

const getDatabaseUrl = () => {
  const envUrl = process.env.DATABASE_URL || 'file:./dev.db';
  if (envUrl.startsWith('file:')) {
    const relativePath = envUrl.replace(/^file:/, '');
    // Resolve relative to process.cwd() (the server directory)
    return path.resolve(process.cwd(), relativePath);
  }
  return envUrl;
};

const adapter = new PrismaBetterSqlite3({
  url: getDatabaseUrl(),
});

const prisma = new PrismaClient({ adapter });

export default prisma;
