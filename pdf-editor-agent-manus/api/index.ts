// Vercel serverless function entry point
// Re-exports the Express app for Vercel's serverless runtime

import app from '../server/_core/index';

export default app;
