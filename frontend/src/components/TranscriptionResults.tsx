import { FileText, Sparkles, Download } from 'lucide-react';
import styles from './TranscriptionResults.module.css';
import type { TranscriptionResultsProps } from '../types';
import { TextBox } from './TextBox';
import { Box } from './Box';

function wordCount(text: string): number {
  return text.trim() === '' ? 0 : text.trim().split(/\s+/).length;
}

function readingTime(words: number): string {
  const mins = Math.ceil(words / 200);
  return mins === 1 ? '~1 min read' : `~${mins} min read`;
}

function downloadText(text: string, filename: string) {
  const blob = new Blob([text], { type: 'text/plain' });
  const url = URL.createObjectURL(blob);
  const a = document.createElement('a');
  a.href = url;
  a.download = filename;
  a.click();
  URL.revokeObjectURL(url);
}

export function TranscriptionResults({
  rawText,
  cleanedText,
  useLLM,
  isCopied,
  isCleaningWithLLM,
  isStreaming,
  isProcessing,
  isOriginalExpanded,
  onCopy,
  onToggleOriginalExpanded,
}: TranscriptionResultsProps) {
  if (!isProcessing && !rawText) {
    return null;
  }

  const displayText = useLLM && cleanedText ? cleanedText : rawText;
  const words = displayText ? wordCount(displayText) : 0;

  return (
    <div className={styles.container}>
      <Box
        header="Original Transcription"
        icon={FileText}
        collapsible={true}
        isExpanded={isOriginalExpanded}
        onToggleExpanded={onToggleOriginalExpanded}
      >
        <TextBox
          mode="display"
          variant="default"
          value={rawText || ''}
          isLoading={isProcessing && !rawText}
          maxHeight="300px"
        />
      </Box>

      {/* Cleaned transcription (if LLM is enabled) */}
      {useLLM && (cleanedText !== null || isCleaningWithLLM) && (
        <Box header="Cleaned Transcription" icon={Sparkles}>
          <div className={styles.streamWrapper}>
            <TextBox
              mode="display"
              variant="default"
              value={cleanedText || ''}
              isLoading={isCleaningWithLLM && !cleanedText}
              showCopyButton={!!cleanedText && !isStreaming}
              isCopied={isCopied}
              onCopy={() => cleanedText && onCopy(cleanedText)}
              maxHeight="300px"
            />
            {isStreaming && (
              <span className={styles.cursor} aria-hidden="true" />
            )}
          </div>

          {cleanedText && !isStreaming && (
            <div className={styles.meta}>
              <span className={styles.wordCount}>
                {words} words · {readingTime(words)}
              </span>
              <button
                className={styles.exportButton}
                onClick={() =>
                  downloadText(
                    cleanedText,
                    `transcript-${new Date().toISOString().slice(0, 10)}.txt`
                  )
                }
                title="Download as .txt"
              >
                <Download size={14} />
                Export .txt
              </button>
            </div>
          )}
        </Box>
      )}

      {/* Copy/export for non-LLM case */}
      {!useLLM && displayText && (
        <div>
          <TextBox
            mode="display"
            variant="default"
            value={displayText}
            showCopyButton={true}
            isCopied={isCopied}
            onCopy={() => onCopy(displayText)}
            maxHeight="300px"
          />
          <div className={styles.meta}>
            <span className={styles.wordCount}>
              {words} words · {readingTime(words)}
            </span>
            <button
              className={styles.exportButton}
              onClick={() =>
                downloadText(
                  displayText,
                  `transcript-${new Date().toISOString().slice(0, 10)}.txt`
                )
              }
              title="Download as .txt"
            >
              <Download size={14} />
              Export .txt
            </button>
          </div>
        </div>
      )}
    </div>
  );
}
