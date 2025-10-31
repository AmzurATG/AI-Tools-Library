// Type definitions for @devai/logger v1.0.0
// Project: https://github.com/AmzurATG/AmzurBot/tree/main/browserlog
// Definitions by: AmzurATG

export interface BrowserLoggerOptions {
  /**
   * Backend endpoint to receive logs
   * @default '/api/logs/browser'
   */
  endpoint?: string;

  /**
   * Minimum log level to capture
   * @default 'info'
   */
  level?: 'debug' | 'info' | 'warn' | 'error';

  /**
   * Maximum number of logs to buffer before sending
   * @default 20
   */
  maxBufferSize?: number;

  /**
   * Interval in milliseconds to send buffered logs
   * @default 5000
   */
  sendInterval?: number;

  /**
   * Custom metadata to attach to all logs
   * @default {}
   */
  metadata?: Record<string, any>;

  /**
   * Enable network request/response capture
   * @default true
   */
  captureNetwork?: boolean;
}

export interface StackFrame {
  /**
   * Function name or '<anonymous>'
   */
  function: string;

  /**
   * File path or URL
   */
  file: string;

  /**
   * Line number
   */
  line: string;

  /**
   * Column number
   */
  column: string;

  /**
   * Raw stack trace line if parsing failed
   */
  raw?: string;
}

export interface LogEntry {
  /**
   * ISO 8601 timestamp
   */
  timestamp: string;

  /**
   * Log level
   */
  level: 'debug' | 'info' | 'warn' | 'error' | 'network';

  /**
   * Log message
   */
  message: string;

  /**
   * Parsed stack trace (for errors)
   */
  stackTree?: StackFrame[];

  /**
   * Additional metadata fields
   */
  [key: string]: any;
}

export interface LogPayload {
  /**
   * Array of log entries
   */
  logs: LogEntry[];
}

/**
 * Universal browser logging library
 */
export declare class BrowserLogger {
  /**
   * Creates a new BrowserLogger instance
   * @param options - Configuration options
   */
  constructor(options?: BrowserLoggerOptions);

  /**
   * Current endpoint URL
   */
  readonly endpoint: string;

  /**
   * Current log level
   */
  readonly level: string;

  /**
   * Current buffered logs
   */
  readonly buffer: LogEntry[];

  /**
   * Maximum buffer size
   */
  readonly maxBufferSize: number;

  /**
   * Send interval in milliseconds
   */
  readonly sendInterval: number;

  /**
   * Metadata attached to all logs
   */
  readonly metadata: Record<string, any>;

  /**
   * Whether network capture is enabled
   */
  readonly captureNetwork: boolean;
}

export default BrowserLogger;
