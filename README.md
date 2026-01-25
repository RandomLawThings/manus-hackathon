# PDF Editor Agent

AI-powered PDF editing with natural language. Built with React, Claude AI, and Node.js.

## Features

- **Split PDF** - Divide PDFs by page ranges
- **Combine PDFs** - Merge multiple PDFs into one
- **Add Watermark** - Text watermarks with configurable opacity
- **Add Page Numbers** - 6 position options
- **Add Stamps** - Auto-positioned stamps with date (e.g., "EXHIBIT A")
- **Extract Text** - Pull text content from PDFs
- **Find Whitespace** - Locate clear areas for stamps/signatures
- **Check Margins** - Detect content that might be cut off when printing

## Tech Stack

**Frontend:** React 19, Tailwind CSS 4, shadcn/ui, assistant-ui, tRPC

**Backend:** Express, tRPC, Claude AI (Anthropic SDK), pdf-lib, sharp

## Quick Start

```bash
pnpm install
pnpm dev
```

Enter your Anthropic API key in the UI to start chatting.

## Project Structure

```
client/src/
  pages/Home.tsx              # Main app layout
  components/
    ChatPanel.tsx             # AI chat interface
    DocumentList.tsx          # PDF upload/management
    OperationsReport.tsx      # Operation logs + PDF viewer
    AssistantRuntimeProvider.tsx

server/
  routes/pdfAgentRouter.ts    # tRPC API endpoints
  services/
    claudeAgent.ts            # Claude with tool calling
    pdfMcpTools.ts            # PDF tool implementations
    pdfOperations.ts          # Core PDF operations (pdf-lib)
    llmService.ts             # LLM abstraction (Claude/Manus)
```

## API

All endpoints under `pdfAgent.*`:

| Endpoint | Description |
|----------|-------------|
| `upload` | Upload a PDF |
| `listDocuments` | Get user's documents |
| `chat` | Send message to AI agent |
| `getLogs` | Get operation logs |
| `deleteDocument` | Delete a document |
| `clearAll` | Reset session |

## License

MIT
