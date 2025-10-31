// browserlog.js - Universal browser logging library
class BrowserLogger {
  constructor(options = {}) {
    this.endpoint = options.endpoint || '/api/logs/browser';
    this.level = options.level || 'info';
    this.buffer = [];
    this.maxBufferSize = options.maxBufferSize || 20;
    this.sendInterval = options.sendInterval || 5000;
    this.metadata = options.metadata || {};
    this.captureNetwork = options.captureNetwork !== false; // default true
    this._patchConsole();
    this._patchErrors();
      if (this.captureNetwork) {
        this._patchFetch();
        this._patchXHR();
      }
    this._startSender();
      // Check endpoint availability on init
      this._checkEndpoint();
  }
  _checkEndpoint() {
    // Try a HEAD request to the endpoint
    fetch(this.endpoint, { method: 'HEAD' })
      .then(res => {
        if (!res.ok) {
          console.warn('[BrowserLogger] Backend endpoint is required for log delivery. Endpoint unreachable:', this.endpoint);
        }
      })
      .catch(() => {
        console.warn('[BrowserLogger] Backend endpoint is required for log delivery. Endpoint unreachable:', this.endpoint);
      });
  }
  _captureNetworkLog(event, details) {
    this.buffer.push({
      timestamp: new Date().toISOString(),
      level: 'network',
      event,
      ...details,
      ...this.metadata
    });
    if (this.buffer.length >= this.maxBufferSize) {
      this._sendLogs();
    }
  }
  _patchFetch() {
    if (!window.fetch) return;
    const origFetch = window.fetch;
    window.fetch = (...args) => {
      const [input, init] = args;
      const method = (init && init.method) || 'GET';
      const url = typeof input === 'string' ? input : input.url;
      const start = Date.now();
      let requestBody = (init && init.body) || null;
      this._captureNetworkLog('fetch-request', { url, method, requestBody });
      return origFetch(...args)
        .then(response => {
          const duration = Date.now() - start;
          response.clone().text().then(body => {
            this._captureNetworkLog('fetch-response', {
              url,
              method,
              status: response.status,
              duration,
              responseBody: body
            });
          });
          return response;
        })
        .catch(error => {
          const duration = Date.now() - start;
          this._captureNetworkLog('fetch-error', { url, method, error: error && error.message, duration });
          throw error;
        });
    };
  }

  _patchXHR() {
    if (!window.XMLHttpRequest) return;
    const origOpen = XMLHttpRequest.prototype.open;
    const origSend = XMLHttpRequest.prototype.send;
    const self = this;
    
    XMLHttpRequest.prototype.open = function(method, url, ...rest) {
      this._browserlog_url = url;
      this._browserlog_method = method;
      return origOpen.apply(this, [method, url, ...rest]);
    };
    
    XMLHttpRequest.prototype.send = function(body) {
      const start = Date.now();
      const url = this._browserlog_url;
      const method = this._browserlog_method;
      
      if (self) self._captureNetworkLog('xhr-request', { url, method, requestBody: body });
      
      this.addEventListener('loadend', function() {
        const duration = Date.now() - start;
        if (self) self._captureNetworkLog('xhr-response', {
          url,
          method,
          status: this.status,
          duration,
          responseBody: this.responseText
        });
      });
      
      return origSend.apply(this, [body]);
    };
  }

  _patchConsole() {
    ['log', 'info', 'warn', 'error', 'debug'].forEach((method) => {
      const orig = console[method];
      console[method] = (...args) => {
        let stack = new Error().stack;
        // If any argument is an Error object, use its stack
        for (const arg of args) {
          if (arg instanceof Error && arg.stack) {
            stack = arg.stack;
            break;
          }
        }
        this._captureLog(method, [...args, stack], this._parseStackTree(stack));
        orig.apply(console, args);
        if (method === 'error' || method === 'warn') {
          this._captureLog('error', [`[Console.${method}] Runtime exception`, ...args, stack], this._parseStackTree(stack));
        }
      };
    });
  }

  _patchErrors() {
    window.addEventListener('error', (e) => {
      let stackTree = [];
      if (e.error && e.error.stack) {
        stackTree = this._parseStackTree(e.error.stack);
      }
      this._captureLog('error', [e.message, e.filename, e.lineno, e.colno, e.error], stackTree);
    });
    window.addEventListener('unhandledrejection', (e) => {
      let stackTree = [];
      if (e.reason && e.reason.stack) {
        stackTree = this._parseStackTree(e.reason.stack);
      }
      this._captureLog('error', ['Unhandled rejection', e.reason], stackTree);
    });
  }

  _captureLog(level, args, stackTree = []) {
    let errorStack = null;
    for (const arg of args) {
      if (arg instanceof Error && arg.stack) {
        errorStack = arg.stack;
        break;
      }
    }
    if (!stackTree.length && errorStack) {
      stackTree = this._parseStackTree(errorStack);
    }
    if (this._shouldLog(level)) {
      const logEntry = {
        timestamp: new Date().toISOString(),
        level,
        message: args.map(a => {
          if (a instanceof Error && a.stack) {
            return `${a.toString()}\nStack: ${a.stack}`;
          }
          return typeof a === 'object' ? JSON.stringify(a) : a;
        }).join(' '),
        ...this.metadata
      };
      if ((level === 'error' || level === 'warn') && stackTree.length > 0) {
        logEntry.stackTree = stackTree;
      }
      this.buffer.push(logEntry);
      if (this.buffer.length >= this.maxBufferSize) {
        this._sendLogs();
      }
    }
  }

  _parseStackTree(stack) {
    // Parse stack trace string into tree format
    // Example: [ { function, file, line, column } ]
    return stack.split('\n').slice(1).map(line => {
      // Example stack line: "    at functionName (file.js:10:15)"
      const match = line.match(/at\s+(.*?)\s+\((.*?):(\d+):(\d+)\)/) || line.match(/at\s+(.*?):(\d+):(\d+)/);
      if (match) {
        if (match.length === 5) {
          return {
            function: match[1],
            file: match[2],
            line: match[3],
            column: match[4]
          };
        } else if (match.length === 4) {
          return {
            function: '<anonymous>',
            file: match[1],
            line: match[2],
            column: match[3]
          };
        }
      }
      return { raw: line.trim() };
    });
  }

  _shouldLog(level) {
    const levels = ['debug', 'info', 'warn', 'error'];
    return levels.indexOf(level) >= levels.indexOf(this.level);
  }

  _startSender() {
    setInterval(() => {
      if (this.buffer.length > 0) this._sendLogs();
    }, this.sendInterval);
  }

  _sendLogs() {
    const logs = this.buffer.slice();
    this.buffer = [];
    fetch(this.endpoint, {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ logs })
    }).catch(() => {
      // Optionally re-buffer logs on failure
      this.buffer = logs.concat(this.buffer);
    });
  }

}

