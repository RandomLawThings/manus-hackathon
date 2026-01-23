/**
 * PDF Agent Router - Uses Claude with tool calling
 */

import { z } from 'zod';
import { protectedProcedure, router } from '../_core/trpc';
import { runPdfAgent, AgentLog } from '../services/claudeAgent';
import { storagePut } from '../storage';
import axios from 'axios';
import { randomBytes } from 'crypto';
import { ENV } from '../_core/env';

// In-memory storage for documents and logs (in production, use database)
const documents: Map<string, any> = new Map();
const operationLogs: Map<string, AgentLog[]> = new Map();

export const pdfAgentRouter = router({
  /**
   * Upload a PDF document
   */
  upload: protectedProcedure
    .input(z.object({
      filename: z.string(),
      fileData: z.string(), // Base64 encoded
      type: z.enum(['original', 'revised']).default('original')
    }))
    .mutation(async ({ input, ctx }) => {
      const buffer = Buffer.from(input.fileData, 'base64');
      const docId = randomBytes(8).toString('hex');
      const fileKey = `${ctx.user.id}-pdfs/${docId}-${input.filename}`;
      
      const { url } = await storagePut(fileKey, buffer, 'application/pdf');
      
      const document = {
        id: docId,
        name: input.filename,
        url,
        type: input.type,
        uploadedAt: new Date(),
        userId: ctx.user.id
      };
      
      documents.set(docId, document);
      
      return {
        success: true,
        document
      };
    }),

  /**
   * List all documents for the current user
   */
  listDocuments: protectedProcedure
    .query(async ({ ctx }) => {
      const userDocs = Array.from(documents.values())
        .filter(d => d.userId === ctx.user.id);
      
      return {
        original: userDocs.filter(d => d.type === 'original'),
        revised: userDocs.filter(d => d.type === 'revised')
      };
    }),

  /**
   * Chat with the PDF agent
   */
  chat: protectedProcedure
    .input(z.object({
      message: z.string(),
      conversationHistory: z.array(z.object({
        role: z.string(),
        content: z.string()
      })).optional(),
      llmProvider: z.enum(['claude', 'manus']).optional(),
      anthropicApiKey: z.string().optional()
    }))
    .mutation(async ({ input, ctx }) => {
      const userDocs = Array.from(documents.values())
        .filter(d => d.userId === ctx.user.id);
      
      const sessionId = `${ctx.user.id}-${Date.now()}`;
      const logs: AgentLog[] = [];
      
      // Callback to clear revised documents when the agent calls clear_revised_documents tool
      const clearRevisedCallback = async () => {
        const revisedDocs = Array.from(documents.entries())
          .filter(([_, d]) => d.userId === ctx.user.id && d.type === 'revised');

        let deletedCount = 0;
        for (const [docId, _] of revisedDocs) {
          documents.delete(docId);
          deletedCount++;
        }

        return { deletedCount };
      };

      // Callback to delete specific documents by ID
      const deleteDocumentsCallback = async (ids: string[]) => {
        let deletedCount = 0;
        let skippedOriginals = 0;

        for (const docId of ids) {
          const doc = documents.get(docId);
          if (doc && doc.userId === ctx.user.id) {
            if (doc.type === 'revised') {
              documents.delete(docId);
              deletedCount++;
            } else {
              skippedOriginals++;
            }
          }
        }

        return { deletedCount, skippedOriginals };
      };

      // Determine LLM config - prioritize explicit input, then env, then manus
      let llmConfig;
      if (input.llmProvider) {
        llmConfig = {
          provider: input.llmProvider,
          anthropicApiKey: input.anthropicApiKey,
          model: input.llmProvider === 'claude' ? 'claude-opus-4-20250514' : 'gemini-2.5-flash'
        };
      } else if (ENV.standaloneMode && ENV.anthropicApiKey) {
        // In standalone mode, default to Claude with env API key
        llmConfig = {
          provider: 'claude' as const,
          anthropicApiKey: ENV.anthropicApiKey,
          model: 'claude-opus-4-20250514'
        };
      }
      // If neither, llmConfig stays undefined and will use Manus default

      const result = await runPdfAgent(input.message, {
        documents: userDocs,
        userId: ctx.user.id.toString(),
        conversationHistory: input.conversationHistory,
        llmConfig,
        onLog: (log) => {
          logs.push(log);
        },
        clearRevisedCallback,
        deleteDocumentsCallback
      });
      
      // Store logs
      operationLogs.set(sessionId, logs);
      
      // Add any new revised documents from operations
      for (const op of result.operations) {
        if (op.result.url) {
          const docId = randomBytes(8).toString('hex');
          const document = {
            id: docId,
            name: op.result.filename || `${op.tool}_result.pdf`,
            url: op.result.url,
            type: 'revised' as const,
            uploadedAt: new Date(),
            userId: ctx.user.id,
            operation: op.tool
          };
          documents.set(docId, document);
        }
        
        // Handle multiple files (like split_pdf)
        if (op.result.files && Array.isArray(op.result.files)) {
          for (const file of op.result.files) {
            const docId = randomBytes(8).toString('hex');
            const document = {
              id: docId,
              name: file.filename || `${op.tool}_result.pdf`,
              url: file.url,
              type: 'revised' as const,
              uploadedAt: new Date(),
              userId: ctx.user.id,
              operation: op.tool,
              pages: file.pages
            };
            documents.set(docId, document);
          }
        }
      }
      
      return {
        response: result.response,
        sessionId,
        operations: result.operations.map(op => ({
          tool: op.tool,
          success: op.result.success !== false
        }))
      };
    }),

  /**
   * Get operation logs for a session
   */
  getLogs: protectedProcedure
    .input(z.object({
      sessionId: z.string().optional()
    }))
    .query(async ({ input }) => {
      if (input.sessionId) {
        return operationLogs.get(input.sessionId) || [];
      }
      
      // Return all logs
      const allLogs: AgentLog[] = [];
      Array.from(operationLogs.values()).forEach(logs => {
        allLogs.push(...logs);
      });
      
      // Sort by timestamp descending
      return allLogs.sort((a, b) => b.timestamp.getTime() - a.timestamp.getTime());
    }),

  /**
   * Delete a document
   */
  deleteDocument: protectedProcedure
    .input(z.object({
      documentId: z.string()
    }))
    .mutation(async ({ input, ctx }) => {
      const doc = documents.get(input.documentId);
      
      if (!doc || doc.userId !== ctx.user.id) {
        throw new Error('Document not found');
      }
      
      documents.delete(input.documentId);
      
      return {
        success: true
      };
    }),

  /**
   * Clear all revised documents for the current user
   * This is called by the agent when starting fresh work on documents
   */
  clearRevisedDocuments: protectedProcedure
    .mutation(async ({ ctx }) => {
      const userDocs = Array.from(documents.entries())
        .filter(([_, d]) => d.userId === ctx.user.id && d.type === 'revised');
      
      let deletedCount = 0;
      for (const [docId, _] of userDocs) {
        documents.delete(docId);
        deletedCount++;
      }
      
      return {
        success: true,
        deletedCount,
        message: `Cleared ${deletedCount} revised document(s)`
      };
    }),

  /**
   * Clear all documents and logs for the current user (full reset)
   */
  clearAll: protectedProcedure
    .mutation(async ({ ctx }) => {
      // Clear all documents for this user
      const userDocs = Array.from(documents.entries())
        .filter(([_, d]) => d.userId === ctx.user.id);
      
      let deletedDocs = 0;
      for (const [docId, _] of userDocs) {
        documents.delete(docId);
        deletedDocs++;
      }
      
      // Clear all logs
      operationLogs.clear();
      
      return {
        success: true,
        deletedDocuments: deletedDocs,
        message: `Session cleared: ${deletedDocs} document(s) removed`
      };
    })
});
