import { Card } from "@/components/ui/card";
import { Button } from "@/components/ui/button";
import { FileText, Upload, Download, Trash2, Loader2, FolderOpen } from "lucide-react";
import { trpc } from "@/lib/trpc";
import { toast } from "sonner";
import { useState, useRef } from "react";
import { ScrollArea } from "@/components/ui/scroll-area";

interface Document {
  id: string;
  name: string;
  url: string;
  type: 'original' | 'revised';
  uploadedAt: Date;
  operation?: string;
  pages?: string;
}

interface DocumentListProps {
  disabled?: boolean;
  onDocumentClick?: (docId: string) => void;
}

export function DocumentList({ disabled = false, onDocumentClick }: DocumentListProps) {
  const [uploading, setUploading] = useState(false);
  const fileInputRef = useRef<HTMLInputElement>(null);
  const utils = trpc.useUtils();

  const { data: documents, isLoading } = trpc.pdfAgent.listDocuments.useQuery(undefined, {
    refetchInterval: 2000 // Refresh every 2 seconds to show new results
  });

  const uploadMutation = trpc.pdfAgent.upload.useMutation({
    onSuccess: () => {
      toast.success("PDF uploaded successfully!");
      utils.pdfAgent.listDocuments.invalidate();
    },
    onError: (error: any) => {
      toast.error(`Upload failed: ${error.message}`);
    },
    onSettled: () => {
      setUploading(false);
    }
  });

  const deleteMutation = trpc.pdfAgent.deleteDocument.useMutation({
    onSuccess: () => {
      toast.success("Document deleted");
      utils.pdfAgent.listDocuments.invalidate();
    },
    onError: (error: any) => {
      toast.error(`Delete failed: ${error.message}`);
    }
  });

  const handleFileSelect = async (e: React.ChangeEvent<HTMLInputElement>) => {
    const file = e.target.files?.[0];
    if (!file) return;

    if (!file.type.includes('pdf')) {
      toast.error("Please select a PDF file");
      return;
    }

    setUploading(true);

    const reader = new FileReader();
    reader.onload = async (event) => {
      const base64 = event.target?.result as string;
      const base64Data = base64.split(',')[1];

      uploadMutation.mutate({
        filename: file.name,
        fileData: base64Data,
        type: 'original'
      });
    };
    reader.readAsDataURL(file);

    // Reset input
    if (fileInputRef.current) {
      fileInputRef.current.value = '';
    }
  };

  const renderDocumentItem = (doc: Document) => (
    <div 
      key={doc.id} 
      className="flex items-center gap-2 py-1.5 px-2 rounded hover:bg-accent/50 group cursor-pointer"
      onClick={() => onDocumentClick?.(doc.id)}
    >
      <FileText className="w-4 h-4 text-muted-foreground shrink-0" />
      <div className="flex-1 min-w-0">
        <p className="text-sm truncate">{doc.name}</p>
        {(doc.operation || doc.pages) && (
          <p className="text-[11px] text-muted-foreground truncate">
            {doc.operation && `${doc.operation}`}
            {doc.operation && doc.pages && ' · '}
            {doc.pages && `Pages: ${doc.pages}`}
          </p>
        )}
      </div>
      <div className="flex gap-0.5 opacity-0 group-hover:opacity-100 transition-opacity">
        <Button
          size="icon"
          variant="ghost"
          className="h-6 w-6"
          onClick={(e) => {
            e.stopPropagation();
            doc.url && window.open(doc.url, '_blank');
          }}
          disabled={!doc.url}
        >
          <Download className="w-3 h-3" />
        </Button>
        <Button
          size="icon"
          variant="ghost"
          className="h-6 w-6"
          onClick={(e) => {
            e.stopPropagation();
            deleteMutation.mutate({ documentId: doc.id });
          }}
          disabled={deleteMutation.isPending}
        >
          <Trash2 className="w-3 h-3" />
        </Button>
      </div>
    </div>
  );

  return (
    <Card className="h-full flex flex-col">
      {/* Header - h-10 to match other panels */}
      <div className="flex items-center justify-between px-3 border-b h-10">
        <div className="flex items-center gap-1.5">
          <FolderOpen className="w-4 h-4 text-muted-foreground" />
          <span className="text-sm font-medium">Documents</span>
        </div>
        <Button
          size="sm"
          variant="default"
          className="h-7 text-xs"
          onClick={() => fileInputRef.current?.click()}
          disabled={uploading || disabled}
        >
          {uploading ? (
            <Loader2 className="w-3 h-3 animate-spin" />
          ) : (
            <>
              <Upload className="w-3 h-3 mr-1" />
              Upload
            </>
          )}
        </Button>
      </div>

      <input
        ref={fileInputRef}
        type="file"
        accept=".pdf"
        onChange={handleFileSelect}
        className="hidden"
      />

      {isLoading ? (
        <div className="flex items-center justify-center flex-1">
          <Loader2 className="w-5 h-5 animate-spin text-muted-foreground" />
        </div>
      ) : (
        <div className="flex-1 flex flex-col overflow-hidden">
          {/* Original Documents */}
          <div className="flex-1 min-h-0">
            <div className="px-3 py-1.5 bg-muted/30">
              <span className="text-xs font-medium text-muted-foreground uppercase tracking-wide">Original</span>
            </div>
            <ScrollArea className="h-[calc(100%-28px)]">
              <div className="p-1">
                {(documents?.original || []).length === 0 ? (
                  <p className="text-xs text-muted-foreground text-center py-4">No documents uploaded</p>
                ) : (
                  (documents?.original || []).map(renderDocumentItem)
                )}
              </div>
            </ScrollArea>
          </div>

          {/* Revised Documents */}
          <div className="flex-1 min-h-0 border-t">
            <div className="px-3 py-1.5 bg-muted/30">
              <span className="text-xs font-medium text-muted-foreground uppercase tracking-wide">Revised</span>
            </div>
            <ScrollArea className="h-[calc(100%-28px)]">
              <div className="p-1">
                {(documents?.revised || []).length === 0 ? (
                  <p className="text-xs text-muted-foreground text-center py-4">No revised documents yet</p>
                ) : (
                  (documents?.revised || []).map(renderDocumentItem)
                )}
              </div>
            </ScrollArea>
          </div>
        </div>
      )}
    </Card>
  );
}
